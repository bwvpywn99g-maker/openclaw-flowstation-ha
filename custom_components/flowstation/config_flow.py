"""UI configuration and recipient-list flows."""
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_HOST

from .client import FlowStationClient
from .const import CONF_PASSWORD, CONF_PORT, CONF_USERNAME, DEFAULT_PORT, DOMAIN


class FlowStationConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            client = FlowStationClient(
                user_input[CONF_HOST], user_input[CONF_PORT],
                user_input[CONF_USERNAME], user_input[CONF_PASSWORD],
            )
            try:
                await client.connect()
                info = await client.check()
            except Exception:
                await client.close()
                errors["base"] = "cannot_connect"
            else:
                await client.close()
                await self.async_set_unique_id(f"{user_input[CONF_HOST]}:{user_input[CONF_PORT]}")
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title=info.get("hostname") or "FlowStation", data=user_input)
        schema = vol.Schema({
            vol.Required(CONF_HOST): str,
            vol.Optional(CONF_PORT, default=DEFAULT_PORT): vol.All(int, vol.Range(min=1, max=65535)),
            vol.Optional(CONF_USERNAME, default=""): str,
            vol.Optional(CONF_PASSWORD, default=""): str,
        })
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    @staticmethod
    def async_get_options_flow(config_entry):
        return FlowStationOptionsFlow()


class FlowStationOptionsFlow(config_entries.OptionsFlow):
    """Manage user-friendly radio and DAPNET recipient lists."""

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        current = self.config_entry.options
        schema = vol.Schema({
            vol.Optional("sds_recipients", default=current.get("sds_recipients", "")): str,
            vol.Optional("dapnet_recipients", default=current.get("dapnet_recipients", "")): str,
            vol.Optional("dapnet_groups", default=current.get("dapnet_groups", "")): str,
            vol.Optional("tetra_groups", default=current.get("tetra_groups", "")): str,
        })
        return self.async_show_form(step_id="init", data_schema=schema)
