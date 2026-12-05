"""Enable or disable automatic fan control."""

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import InkbirdEntry
from .entity import InkbirdControl


async def async_setup_entry(
    hass: HomeAssistant, entry: InkbirdEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities([FanControl(entry)])


class FanControl(InkbirdControl, SwitchEntity):
    """Enable the controller's automatic fan output."""

    _attr_name = "Fan control"

    def __init__(self, entry: InkbirdEntry) -> None:
        super().__init__(entry, "fan_control")

    @property
    def is_on(self) -> bool | None:
        return self.coordinator.data.fan_enabled

    async def async_turn_on(self, **kwargs) -> None:
        await self.coordinator.change_setting(fan_enabled=True)

    async def async_turn_off(self, **kwargs) -> None:
        await self.coordinator.change_setting(fan_enabled=False)
