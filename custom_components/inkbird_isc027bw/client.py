"""Local transport and telemetry for the ISC-027BW."""

import base64
import binascii
from dataclasses import dataclass, replace
import struct
import time

import tinytuya

DOMAIN = "inkbird_isc027bw"
CONF_LOCAL_KEY = "local_key"
MIN_TARGET_F = 68
MAX_TARGET_F = 572
MIN_PROBE_TARGET_F = 32
TEMPERATURE_MAX_AGE = 120
# DP107 tenths at byte 6: grill target, high alarm, meat 1–3, low alarm.
GRILL_TARGET, HIGH_ALARM, MEAT_1, MEAT_2, MEAT_3, LOW_ALARM = range(6)
MEAT_SETTING = {1: MEAT_1, 2: MEAT_2, 3: MEAT_3}


class ConnectionFailed(Exception):
    """The controller did not return a usable response."""


class AuthenticationFailed(ConnectionFailed):
    """Tuya rejected the key or protocol version."""


class SettingsUnavailable(Exception):
    """A current configuration report is required to change a setting."""


class TemperatureStale(Exception):
    """A recent temperature report is required to change a setting."""


class SettingsUnconfirmed(ConnectionFailed):
    """The controller did not confirm the new configuration."""


def _crc16(data: bytes) -> int:
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = (crc >> 1) ^ (0xA001 if crc & 1 else 0)
    return crc


def _decode_frame(encoded: object) -> bytes | None:
    if not isinstance(encoded, str):
        return None
    try:
        raw = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError):
        return None
    if len(raw) != 42 or _crc16(raw[:40]) != int.from_bytes(raw[40:], "little"):
        return None
    return raw[:40]


def _temperatures(frame: bytes) -> tuple[float | None, ...]:
    return tuple(
        value / 10 if value not in (0, 0xFFFE, 0xFFFF) else None
        for value in struct.unpack_from("<6H", frame, 6)
    )


def decode_settings(encoded: str) -> tuple[float | None, ...] | None:
    """Read grill target, high, meat 1–3 and low thresholds from DP107."""
    frame = _decode_frame(encoded)
    return _temperatures(frame) if frame is not None else None


def _live_readings(encoded: object) -> tuple[int, ...] | None:
    if not isinstance(encoded, str):
        return None
    try:
        return struct.unpack_from("<4HB", base64.b64decode(encoded, validate=True))
    except (binascii.Error, struct.error, ValueError):
        return None


@dataclass(frozen=True)
class Telemetry:
    temperatures: tuple[float | None, ...] = (None, None, None, None)
    fan: int | None = None
    disconnected: int = 0
    settings: tuple[float | None, ...] = (None,) * 6
    fan_enabled: bool | None = None
    settings_reported_at: float | None = None

    def update(self, dps: dict) -> "Telemetry":
        result = self
        if (frame := _decode_frame(dps.get("107"))) is not None:
            result = replace(
                result,
                settings=_temperatures(frame),
                settings_reported_at=time.time(),
                fan_enabled=bool(frame[0]) if frame[0] in (0, 1) else None,
            )
        if type(mask := dps.get("108")) is int:
            result = replace(
                result,
                disconnected=mask & 0xF00,
                temperatures=tuple(
                    None if mask & (0x100 << index) else value
                    for index, value in enumerate(result.temperatures)
                ),
            )
        if (readings := _live_readings(dps.get("101"))) is not None:
            *values, fan = readings
            result = replace(
                result,
                temperatures=tuple(
                    None if value == 6000 or result.disconnected & (0x100 << index)
                    else value / 10
                    for index, value in enumerate(values)
                ),
                fan=fan if fan <= 100 else None,
            )
        return result


class Client:
    """Own one TinyTuya connection, used serially from worker threads."""

    def __init__(self, device_id: str, host: str, local_key: str) -> None:
        self._device = tinytuya.Device(
            device_id, host, local_key, version=3.4, connection_timeout=3
        )
        self._device.set_socketPersistent(True)
        self._device.set_socketRetryLimit(1)
        self._baseline: tuple[object, bytes] | None = None
        self._temperature_report: tuple[object, float, float] | None = None

    @property
    def settings_ready(self) -> bool:
        return (self._baseline is not None and self._device.socket is not None
                and self._baseline[0] is self._device.socket
                and self._baseline[1][0] in (0, 1))

    @property
    def temperature_reported_at(self) -> float | None:
        report = self._temperature_report
        if report is not None and report[0] is self._device.socket:
            return report[2]
        return None

    def _read(self, operation, *, allow_idle: bool = False) -> dict | None:
        try:
            response = operation()
        except (OSError, ValueError):
            raise ConnectionFailed from None
        if allow_idle and response is None:
            return None
        if not isinstance(response, dict):
            raise ConnectionFailed
        if str(response.get("Err")) == "914":
            raise AuthenticationFailed
        if "Err" in response:
            raise ConnectionFailed
        dps = response.get("dps")
        if not isinstance(dps, dict):
            return {}
        if (frame := _decode_frame(dps.get("107"))) is not None:
            self._baseline = (self._device.socket, frame)
        readings = _live_readings(dps.get("101"))
        if self._device.socket is not None and readings and any(
            reading != 6000 for reading in readings[:4]
        ):
            self._temperature_report = (self._device.socket, time.monotonic(), time.time())
        return dps

    def status(self) -> dict:
        return self._read(self._device.status) or {}

    def receive(self) -> dict | None:
        return self._read(self._device.receive, allow_idle=True)

    def change_setting(self, *, target_f: float | None = None,
                       fan_enabled: bool | None = None,
                       probe_target: tuple[int, float] | None = None) -> list[dict]:
        """Change one field and require a matching configuration report."""
        if sum(value is not None for value in (target_f, fan_enabled, probe_target)) != 1:
            raise ValueError("Exactly one setting is required")
        if target_f is not None and not MIN_TARGET_F <= target_f <= MAX_TARGET_F:
            raise ValueError("Grill set temperature is outside the supported range")
        if probe_target is not None:
            probe, probe_target_f = probe_target
            if probe not in MEAT_SETTING or not MIN_PROBE_TARGET_F <= probe_target_f <= MAX_TARGET_F:
                raise ValueError("Probe target is outside the supported range")
        if not self.settings_ready or self._baseline is None:
            raise SettingsUnavailable
        connection, original = self._baseline
        temperature_report = self._temperature_report
        if (temperature_report is None or temperature_report[0] is not connection
                or time.monotonic() - temperature_report[1] > TEMPERATURE_MAX_AGE):
            raise TemperatureStale

        desired = bytearray(original)
        if fan_enabled is not None:
            desired[0] = int(fan_enabled)
        else:
            if target_f is not None:
                index, degrees = GRILL_TARGET, target_f
            else:
                probe, degrees = probe_target
                index = MEAT_SETTING[probe]
            struct.pack_into("<H", desired, 6 + 2 * index, round(degrees * 10))
        if desired == original:
            return []

        encoded = base64.b64encode(desired + struct.pack("<H", _crc16(desired))).decode()
        self._baseline = None
        self._device.set_sendRetryLimit(0)
        try:
            dps = self._read(lambda: self._device.set_value(107, encoded, nowait=True),
                             allow_idle=True)
            deadline = time.monotonic() + 10
            reports = []
            while time.monotonic() < deadline:
                if dps:
                    reports.append(dps)
                    frame = _decode_frame(dps.get("107"))
                    if frame == desired and self._device.socket is connection:
                        return reports
                dps = self.receive()
            self._baseline = None
            raise SettingsUnconfirmed
        finally:
            self._device.set_sendRetryLimit(None)

    def close(self) -> None:
        self._baseline = None
        self._temperature_report = None
        self._device.close()

    def validate(self) -> None:
        try:
            self.status()
        finally:
            self.close()
