"""Start a session when the controller is plugged in."""

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import InkbirdEntry
from .entity import InkbirdEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: InkbirdEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities([ConnectButton(entry)])


class ConnectButton(InkbirdEntity, ButtonEntity):
    """Open one local session. The session ends when the controller drops off."""

    _attr_name = "Connect"

    def __init__(self, entry: InkbirdEntry) -> None:
        super().__init__(entry, "connect")

    async def async_press(self) -> None:
        self.coordinator.connect()
