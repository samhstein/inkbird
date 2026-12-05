"""Cook presets, stored by the integration so no helper entities are needed."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .client import DOMAIN

SLOTS = 8
MAX_NAME = 40
STORAGE_VERSION = 1

DEFAULT_SLOTS: list[dict[str, Any] | None] = [
    {"name": "Brisket", "grill": 225, "m1": 203, "m2": None, "m3": None},
    {"name": "Pork butt", "grill": 225, "m1": 203, "m2": None, "m3": None},
    {"name": "Spare ribs", "grill": 225, "m1": 200, "m2": 200, "m3": None},
    {"name": "Baby backs", "grill": 225, "m1": 190, "m2": None, "m3": None},
    {"name": "Bone-in thighs", "grill": 325, "m1": 185, "m2": None, "m3": None},
    {"name": "Whole chicken", "grill": 325, "m1": 165, "m2": 180, "m3": None},
    {"name": "Tri-tip", "grill": 260, "m1": 133, "m2": None, "m3": None},
    {"name": "Turkey", "grill": 325, "m1": 165, "m2": 175, "m3": None},
]

SLOT = vol.All(int, vol.Range(min=1, max=SLOTS))
TEMP = vol.Any(None, vol.Coerce(float))
PRESET = {
    vol.Required("name"): vol.All(str, vol.Strip, vol.Length(min=1, max=MAX_NAME)),
    vol.Required("grill"): vol.Coerce(float),
    vol.Required("m1"): TEMP,
    vol.Required("m2"): TEMP,
    vol.Required("m3"): TEMP,
}


class PresetStore:
    """Holds the eight preset slots and which one was last applied."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._store: Store = Store(hass, STORAGE_VERSION, f"{DOMAIN}.presets")
        self._data: dict[str, Any] | None = None

    async def _load(self) -> dict[str, Any]:
        if self._data is None:
            saved = await self._store.async_load()
            if saved and "slots" in saved:
                self._data = {"slots": saved["slots"], "active": saved.get("active")}
            else:
                self._data = {"slots": [dict(p) if p else None for p in DEFAULT_SLOTS], "active": None}
        return self._data

    async def view(self) -> dict[str, Any]:
        data = await self._load()
        return {"slots": data["slots"], "active": data["active"]}

    async def save_slot(self, slot: int, preset: dict[str, Any]) -> None:
        data = await self._load()
        data["slots"][slot - 1] = preset
        await self._store.async_save(data)

    async def activate(self, slot: int) -> None:
        data = await self._load()
        data["active"] = str(slot)
        await self._store.async_save(data)


def _store(hass: HomeAssistant) -> PresetStore:
    return hass.data[DOMAIN]["presets"]


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/presets/list"})
@websocket_api.async_response
async def ws_list(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    connection.send_result(msg["id"], await _store(hass).view())


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/presets/save",
        vol.Required("slot"): SLOT,
        vol.Required("preset"): PRESET,
    }
)
@websocket_api.async_response
async def ws_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    store = _store(hass)
    preset = {
        "name": msg["preset"]["name"],
        "grill": msg["preset"]["grill"],
        "m1": msg["preset"]["m1"],
        "m2": msg["preset"]["m2"],
        "m3": msg["preset"]["m3"],
    }
    await store.save_slot(msg["slot"], preset)
    connection.send_result(msg["id"], await store.view())


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/presets/activate", vol.Required("slot"): SLOT}
)
@websocket_api.async_response
async def ws_activate(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    store = _store(hass)
    await store.activate(msg["slot"])
    connection.send_result(msg["id"], await store.view())


def async_setup_presets(hass: HomeAssistant) -> None:
    """Create the store and register the websocket commands once."""
    hass.data.setdefault(DOMAIN, {})["presets"] = PresetStore(hass)
    websocket_api.async_register_command(hass, ws_list)
    websocket_api.async_register_command(hass, ws_save)
    websocket_api.async_register_command(hass, ws_activate)
