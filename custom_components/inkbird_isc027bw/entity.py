"""Shared identity for entities on one controller."""

from homeassistant.const import CONF_DEVICE_ID
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import InkbirdCoordinator, InkbirdEntry
from .client import DOMAIN


class InkbirdEntity(CoordinatorEntity[InkbirdCoordinator]):
    """One channel of a controller, registered as the same device."""

    _attr_has_entity_name = True

    def __init__(self, entry: InkbirdEntry, key: str, name: str | None = None) -> None:
        super().__init__(entry.runtime_data)
        device_id = entry.data[CONF_DEVICE_ID]
        self._attr_unique_id = f"{device_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, device_id)},
            manufacturer="Inkbird",
            model="ISC-027BW",
            name=entry.title,
        )
        if name is not None:
            self._attr_name = name


class InkbirdControl(InkbirdEntity):
    """A setting that can be changed once the controller has reported in."""

    @property
    def extra_state_attributes(self) -> dict:
        data = self.coordinator.data
        remembered = any(value is not None for value in data.settings) or data.fan_enabled is not None
        return {
            "settings_reported_at": data.settings_reported_at,
            "settings_ready": self.coordinator.client.settings_ready,
            "temperature_reported_at": self.coordinator.client.temperature_reported_at,
            "connected": self.coordinator.connected,
            "connecting": self.coordinator.connecting,
            "last_known": data.settings_reported_at is None and remembered,
        }
