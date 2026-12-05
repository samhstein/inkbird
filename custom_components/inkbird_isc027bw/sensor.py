"""Temperature and fan-output sensors."""

from dataclasses import dataclass

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import PERCENTAGE, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import InkbirdEntry
from .client import GRILL_TARGET, HIGH_ALARM, LOW_ALARM, MEAT_1, MEAT_2, MEAT_3
from .entity import InkbirdEntity


@dataclass(frozen=True)
class _Channel:
    key: str
    name: str
    source: str
    index: int = 0


_CHANNELS = (
    _Channel("grill", "Grill temperature", "temperature", 0),
    _Channel("meat_1", "Meat 1 temperature", "temperature", 1),
    _Channel("meat_2", "Meat 2 temperature", "temperature", 2),
    _Channel("meat_3", "Meat 3 temperature", "temperature", 3),
    _Channel("fan_output", "Fan output", "fan"),
    _Channel("grill_target", "Grill set temperature", "setting", GRILL_TARGET),
    _Channel("grill_high_alarm", "Grill high alarm threshold", "setting", HIGH_ALARM),
    _Channel("meat_1_alarm", "Meat 1 alarm threshold", "setting", MEAT_1),
    _Channel("meat_2_alarm", "Meat 2 alarm threshold", "setting", MEAT_2),
    _Channel("meat_3_alarm", "Meat 3 alarm threshold", "setting", MEAT_3),
    _Channel("grill_low_alarm", "Grill low alarm threshold", "setting", LOW_ALARM),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: InkbirdEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities(InkbirdSensor(entry, channel) for channel in _CHANNELS)


class InkbirdSensor(InkbirdEntity, SensorEntity):
    """An individual channel from the shared telemetry stream."""

    def __init__(self, entry: InkbirdEntry, channel: _Channel) -> None:
        super().__init__(entry, channel.key, channel.name)
        self._channel = channel
        if channel.source != "setting":
            self._attr_state_class = SensorStateClass.MEASUREMENT
        if channel.source == "fan":
            self._attr_native_unit_of_measurement = PERCENTAGE
        else:
            self._attr_device_class = SensorDeviceClass.TEMPERATURE
            self._attr_native_unit_of_measurement = UnitOfTemperature.FAHRENHEIT

    @property
    def available(self) -> bool:
        return super().available and self.native_value is not None

    @property
    def extra_state_attributes(self) -> dict[str, bool] | None:
        if self._channel.source == "setting" and self.native_value is not None:
            return {"last_known": self.coordinator.data.settings_reported_at is None}
        return None

    @property
    def native_value(self) -> float | int | None:
        data = self.coordinator.data
        if self._channel.source == "temperature":
            return data.temperatures[self._channel.index]
        if self._channel.source == "fan":
            return data.fan
        return data.settings[self._channel.index]
