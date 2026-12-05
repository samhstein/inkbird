"""Home Assistant integration for the Inkbird ISC-027BW."""

import asyncio
import logging
from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http.server import StaticPathConfig
from homeassistant.loader import async_get_integration

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_DEVICE_ID, CONF_HOST, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .presets import async_setup_presets
from .client import (
    CONF_LOCAL_KEY,
    DOMAIN,
    AuthenticationFailed,
    Client,
    ConnectionFailed,
    SettingsUnavailable,
    Telemetry,
    TemperatureStale,
)

_LOGGER = logging.getLogger(__name__)
PLATFORMS = [Platform.SENSOR, Platform.NUMBER, Platform.SWITCH, Platform.BUTTON]


class InkbirdCoordinator(DataUpdateCoordinator[Telemetry]):
    """Share updates from one local session across the entities."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(hass, _LOGGER, name=DOMAIN, config_entry=entry)
        self.client = Client(
            entry.data[CONF_DEVICE_ID], entry.data[CONF_HOST], entry.data[CONF_LOCAL_KEY]
        )
        self.stop = asyncio.Event()
        self._wake = asyncio.Event()
        self._connection_lock = asyncio.Lock()
        self._in_session = False
        self._connected = False
        self._auth_failed = False
        self.settings_store = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}.settings")
        self.cached_settings = Telemetry()

    async def load_settings(self) -> None:
        if (saved := await self.settings_store.async_load()) is not None:
            self.cached_settings = Telemetry(
                settings=tuple(saved["settings"]),
                fan_enabled=saved["fan_enabled"],
            )

    def publish(self, data: Telemetry) -> None:
        if data.settings_reported_at is not None:
            snapshot = Telemetry(settings=data.settings, fan_enabled=data.fan_enabled)
            if snapshot != self.cached_settings:
                self.cached_settings = snapshot
                self.settings_store.async_delay_save(
                    lambda: {"settings": snapshot.settings, "fan_enabled": snapshot.fan_enabled},
                    1,
                )
        self.async_set_updated_data(data)

    @property
    def connected(self) -> bool:
        return self._connected

    @property
    def connecting(self) -> bool:
        return self._in_session and not self._connected

    def request_stop(self) -> None:
        self.stop.set()
        self._wake.set()

    def connect(self) -> None:
        """Open one session. Further presses do nothing until it ends."""
        if self._in_session or self.stop.is_set() or self._auth_failed:
            return
        self._wake.set()

    async def change_setting(self, **setting) -> None:
        """Serialize a confirmed write with regular reads."""
        async with self._connection_lock:
            if self.stop.is_set() or not self._in_session:
                raise HomeAssistantError("Inkbird is off. Connect when you plug it in.")
            try:
                reports = await self.hass.async_add_executor_job(
                    lambda: self.client.change_setting(**setting)
                )
            except SettingsUnavailable:
                raise HomeAssistantError(
                    "Change a setting on the grill or save settings in the Inkbird app, then try again."
                ) from None
            except TemperatureStale:
                raise HomeAssistantError("Inkbird has not sent a recent temperature reading.") from None
            except ValueError as error:
                raise HomeAssistantError(str(error)) from None
            except ConnectionFailed:
                await self.hass.async_add_executor_job(self.client.close)
                raise HomeAssistantError(
                    "Inkbird did not confirm the change. Check the controller before trying again."
                ) from None
            data = self.data
            for report in reports:
                data = data.update(report)
            if reports:
                self.publish(data)

    async def _session(self) -> None:
        loop = asyncio.get_running_loop()
        query_at = loop.time()
        while not self.stop.is_set():
            async with self._connection_lock:
                try:
                    if loop.time() >= query_at:
                        dps = await self.hass.async_add_executor_job(self.client.status)
                        query_at = loop.time() + 15
                    else:
                        dps = await self.hass.async_add_executor_job(self.client.receive)
                    if dps is not None and not self.stop.is_set():
                        self._connected = True
                        base = self.data if self.data is not None else self.cached_settings
                        self.publish(base.update(dps))
                except AuthenticationFailed:
                    self._auth_failed = True
                    self.async_set_update_error(UpdateFailed("Local key rejected"))
                    if not self.stop.is_set():
                        self.config_entry.async_start_reauth(self.hass)
                    return
                except ConnectionFailed:
                    return

    async def listen(self) -> None:
        """Stay idle until Connect, then follow one session and stop when it drops."""
        while not self.stop.is_set():
            await self._wake.wait()
            self._wake.clear()
            if self.stop.is_set():
                return
            self._in_session = True
            self.publish(self.data if self.data is not None else self.cached_settings)
            try:
                await self._session()
            finally:
                self._in_session = False
                self._connected = False
                async with self._connection_lock:
                    if not self._auth_failed:
                        self.publish(self.cached_settings)
                    await self.hass.async_add_executor_job(self.client.close)
            if self._auth_failed:
                return


type InkbirdEntry = ConfigEntry[InkbirdCoordinator]


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Register the bundled Lovelace card once for the whole integration."""
    root = Path(__file__).parent
    integration = await async_get_integration(hass, DOMAIN)
    url = f"/{DOMAIN}/pit-card.js"
    await hass.http.async_register_static_paths(
        [StaticPathConfig(url, str(root / "frontend" / "pit-card.js"), False)]
    )
    add_extra_js_url(hass, f"{url}?v={integration.version}")
    async_setup_presets(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: InkbirdEntry) -> bool:
    coordinator = InkbirdCoordinator(hass, entry)
    await coordinator.load_settings()
    coordinator.publish(coordinator.cached_settings)
    entry.runtime_data = coordinator
    try:
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    except (Exception, asyncio.CancelledError):
        await hass.async_add_executor_job(coordinator.client.close)
        raise
    entry.async_on_unload(coordinator.request_stop)
    entry.async_create_background_task(hass, coordinator.listen(), "Inkbird telemetry")
    return True


async def async_unload_entry(hass: HomeAssistant, entry: InkbirdEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
