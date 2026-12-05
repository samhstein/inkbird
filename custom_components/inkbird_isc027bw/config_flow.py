"""Set up and update a controller using its local credentials."""

from ipaddress import IPv4Address

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow
from homeassistant.const import CONF_DEVICE_ID, CONF_HOST
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .client import CONF_LOCAL_KEY, DOMAIN, AuthenticationFailed, Client, ConnectionFailed
from .setup_code import decode_setup_code


def _ipv4(value: str) -> str:
    return str(IPv4Address(value.strip()))


class InkbirdConfigFlow(ConfigFlow, domain=DOMAIN):
    """Validate credentials over the LAN before saving them."""

    async def async_step_user(self, user_input=None):
        return self.async_show_menu(
            step_id="user", menu_options=["tuya_import", "manual", "setup_code"]
        )

    async def async_step_tuya_import(self, user_input=None):
        entries = self.hass.config_entries.async_loaded_entries("tuya")
        if not entries:
            return self.async_abort(reason="tuya_not_loaded")

        devices = {}
        for entry in entries:
            for device in entry.runtime_data.manager.device_map.values():
                names = (getattr(device, "model", ""), getattr(device, "product_name", ""))
                key = getattr(device, "local_key", None)
                if isinstance(key, str) and len(key.encode()) == 16 and any(
                    "isc027bw" in (name or "").lower().replace("-", "").replace(" ", "")
                    for name in names
                ):
                    devices[device.id] = device
        if not devices:
            return self.async_abort(reason="tuya_no_inkbird")

        errors = {}
        suggested = {CONF_DEVICE_ID: next(iter(devices))} if len(devices) == 1 else {}
        if user_input is not None:
            suggested = user_input
            device = devices.get(user_input[CONF_DEVICE_ID])
            if device is None:
                errors[CONF_DEVICE_ID] = "tuya_device_unavailable"
            try:
                host = _ipv4(user_input[CONF_HOST])
            except ValueError:
                errors[CONF_HOST] = "invalid_host"
            if not errors:
                result, error = await self._save(host, device.id, device.local_key)
                if error is None:
                    return result
                errors["base"] = error

        schema = vol.Schema({
            vol.Required(CONF_DEVICE_ID): SelectSelector(SelectSelectorConfig(options=[
                SelectOptionDict(
                    value=device.id,
                    label=f"{device.name or 'Inkbird ISC-027BW'} ({device.id[-4:]})",
                )
                for device in devices.values()
            ])),
            vol.Required(CONF_HOST): str,
        })
        return self.async_show_form(
            step_id="tuya_import",
            data_schema=self.add_suggested_values_to_schema(schema, suggested),
            errors=errors,
        )

    async def async_step_setup_code(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                host, device_id, local_key = decode_setup_code(user_input["setup_code"])
            except ValueError:
                errors["setup_code"] = "invalid_setup_code"
            else:
                result, error = await self._save(host, device_id, local_key)
                if error is None:
                    return result
                errors["base"] = error
        return self.async_show_form(
            step_id="setup_code",
            data_schema=vol.Schema({
                vol.Required("setup_code"): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.PASSWORD)
                )
            }),
            errors=errors,
        )

    async def async_step_manual(self, user_input=None):
        return await self._configure("manual", user_input)

    async def _save(self, host, device_id, local_key, entry=None):
        if entry is None:
            await self.async_set_unique_id(device_id)
            self._abort_if_unique_id_configured()
        try:
            client = Client(device_id, host, local_key)
            await self.hass.async_add_executor_job(client.validate)
        except AuthenticationFailed:
            return None, "invalid_auth"
        except ConnectionFailed:
            return None, "cannot_connect"

        data = {CONF_DEVICE_ID: device_id, CONF_HOST: host, CONF_LOCAL_KEY: local_key}
        if entry:
            return self.async_update_reload_and_abort(entry, data_updates=data), None
        return self.async_create_entry(title="Inkbird ISC-027BW", data=data), None

    async def async_step_reconfigure(self, user_input=None):
        return await self._configure("reconfigure", user_input, self._get_reconfigure_entry())

    async def async_step_reauth(self, entry_data):
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None):
        return await self._configure("reauth_confirm", user_input, self._get_reauth_entry())

    async def _configure(self, step, user_input, entry=None):
        errors = {}
        if user_input is not None:
            device_id = entry.data[CONF_DEVICE_ID] if entry else user_input[CONF_DEVICE_ID].strip()
            local_key = user_input[CONF_LOCAL_KEY]
            try:
                host = _ipv4(user_input[CONF_HOST])
            except ValueError:
                errors[CONF_HOST] = "invalid_host"
            if not device_id:
                errors[CONF_DEVICE_ID] = "required"
            if len(local_key.encode()) != 16:
                errors[CONF_LOCAL_KEY] = "invalid_key"
            if not errors:
                result, error = await self._save(host, device_id, local_key, entry)
                if error is None:
                    return result
                errors["base"] = error

        fields = {}
        if entry is None:
            fields[vol.Required(CONF_DEVICE_ID)] = str
        host = vol.Required(CONF_HOST)
        fields[host] = str
        fields[vol.Required(CONF_LOCAL_KEY)] = TextSelector(
            TextSelectorConfig(type=TextSelectorType.PASSWORD)
        )
        schema = vol.Schema(fields)
        host_value = (user_input or {}).get(CONF_HOST) or (entry.data[CONF_HOST] if entry else None)
        suggested = {CONF_HOST: host_value} if host_value else {}
        if entry is None and user_input:
            suggested[CONF_DEVICE_ID] = user_input[CONF_DEVICE_ID]
        return self.async_show_form(
            step_id=step,
            data_schema=self.add_suggested_values_to_schema(schema, suggested),
            errors=errors,
        )
