"""Grill and probe target temperature controls."""

from homeassistant.components.number import NumberDeviceClass, NumberEntity, NumberMode
from homeassistant.const import UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import InkbirdEntry
from .client import GRILL_TARGET, MAX_TARGET_F, MEAT_SETTING, MIN_PROBE_TARGET_F, MIN_TARGET_F
from .entity import InkbirdControl


async def async_setup_entry(
    hass: HomeAssistant, entry: InkbirdEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities([GrillSetpoint(entry), *(ProbeTarget(entry, probe) for probe in MEAT_SETTING)])


class InkbirdNumber(InkbirdControl, NumberEntity):
    """A Fahrenheit target stored in the controller's configuration frame."""

    _attr_device_class = NumberDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.FAHRENHEIT
    _attr_native_max_value = MAX_TARGET_F
    _attr_native_step = 1
    _attr_mode = NumberMode.BOX


class GrillSetpoint(InkbirdNumber):
    """Set the grill temperature in whole degrees Fahrenheit."""

    _attr_name = "Grill setpoint"
    _attr_native_min_value = MIN_TARGET_F

    def __init__(self, entry: InkbirdEntry) -> None:
        super().__init__(entry, "grill_setpoint_control")

    @property
    def native_value(self) -> float | None:
        return self.coordinator.data.settings[GRILL_TARGET]

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.change_setting(target_f=value)


class ProbeTarget(InkbirdNumber):
    """Set a meat probe alarm threshold."""

    _attr_native_min_value = MIN_PROBE_TARGET_F

    def __init__(self, entry: InkbirdEntry, probe: int) -> None:
        super().__init__(entry, f"meat_{probe}_target_control", f"Meat {probe} target")
        self._probe = probe

    @property
    def native_value(self) -> float | None:
        return self.coordinator.data.settings[MEAT_SETTING[self._probe]]

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.change_setting(probe_target=(self._probe, value))
