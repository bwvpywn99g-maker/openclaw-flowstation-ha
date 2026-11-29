"""Home Assistant integration for a remote FlowStation."""
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError
import voluptuous as vol

from .client import FlowStationClient
from .const import CONF_HOST, CONF_PASSWORD, CONF_PORT, CONF_USERNAME, DOMAIN, PLATFORMS
from .recipients import resolve_recipient


def _client(entry: ConfigEntry) -> FlowStationClient:
    return FlowStationClient(
        entry.data[CONF_HOST], entry.data[CONF_PORT],
        entry.data.get(CONF_USERNAME, ""), entry.data.get(CONF_PASSWORD, ""),
    )


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    client = _client(entry)
    try:
        await client.connect()
        await client.check()
    except Exception:
        await client.close()
        raise
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_options_updated))
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = client

    def target_from_option(key: str, option: str) -> str:
        return resolve_recipient(entry.options.get(key, ""), option)

    async def send_sds(call: ServiceCall) -> None:
        dest = call.data.get("dest_issi")
        if call.data.get("recipient"):
            dest = int(target_from_option("sds_recipients", call.data["recipient"]))
        if not dest:
            raise ValueError("Wähle einen Empfänger oder gib eine ISSI an")
        await client.send_ws({"type": "sds", "dest_issi": dest, "message": call.data["message"]})

    async def send_callout(call: ServiceCall) -> None:
        payload = dict(call.data)
        recipient = payload.pop("recipient", None)
        if recipient:
            payload["dest_issi"] = int(target_from_option("sds_recipients", recipient))
        if not payload.get("dest_issi"):
            raise ValueError("Wähle einen Empfänger oder gib eine ISSI an")
        await client.send_ws({"type": "sds_callout", **payload})

    async def send_dgna(call: ServiceCall) -> None:
        payload = dict(call.data)
        radio = payload.pop("radio", None)
        group = payload.pop("group", None)
        if radio:
            payload["issi"] = int(target_from_option("sds_recipients", radio))
        if group:
            payload["gssi"] = int(target_from_option("tetra_groups", group))
        if not payload.get("issi") or not payload.get("gssi"):
            raise ValueError("Wähle Funkgerät und Gruppe oder gib ISSI/GSSI ein")
        await client.send_ws({"type": "dgna", **payload})

    async def send_dapnet(call: ServiceCall) -> None:
        callsigns = list(call.data.get("callsigns", []))
        groups = list(call.data.get("groups", []))
        callsigns.extend(target_from_option("dapnet_recipients", x) for x in call.data.get("recipients", []))
        groups.extend(target_from_option("dapnet_groups", x) for x in call.data.get("group_recipients", []))
        callsigns = list(dict.fromkeys(x.strip().upper() for x in callsigns if x.strip()))
        groups = list(dict.fromkeys(x.strip() for x in groups if x.strip()))
        if not callsigns and not groups:
            raise HomeAssistantError("Mindestens einen DAPNET-Empfänger oder eine Gruppe auswählen")
        await client.send_dapnet(text=call.data["text"], callsigns=callsigns, groups=groups, emergency=call.data.get("emergency", False))

    hass.services.async_register(DOMAIN, "send_sds", send_sds, schema=vol.Schema({
        vol.Optional("dest_issi"): vol.All(vol.Coerce(int), vol.Range(min=1, max=16777215)),
        vol.Optional("recipient"): str,
        vol.Required("message"): vol.All(str, vol.Length(min=1, max=160)),
    }))
    hass.services.async_register(DOMAIN, "send_callout", send_callout, schema=vol.Schema({
        vol.Optional("dest_issi"): vol.All(vol.Coerce(int), vol.Range(min=1, max=16777215)),
        vol.Optional("recipient"): str,
        vol.Required("source_issi"): vol.All(vol.Coerce(int), vol.Range(min=1, max=16777215)),
        vol.Required("incident"): vol.All(vol.Coerce(int), vol.Range(min=1, max=256)),
        vol.Required("message"): vol.All(str, vol.Length(min=1, max=120)),
        vol.Optional("raw_hex", default=""): str,
    }))
    hass.services.async_register(DOMAIN, "send_dgna", send_dgna, schema=vol.Schema({
        vol.Optional("issi"): vol.All(vol.Coerce(int), vol.Range(min=1, max=16777215)),
        vol.Optional("radio"): str,
        vol.Optional("gssi"): vol.All(vol.Coerce(int), vol.Range(min=1, max=16777215)),
        vol.Optional("group"): str,
        vol.Optional("mnemonic", default=""): vol.All(str, vol.Length(max=15)),
        vol.Optional("attachment_mode", default=0): vol.All(vol.Coerce(int), vol.Range(min=0, max=5)),
        vol.Optional("attach", default=True): bool,
    }))
    hass.services.async_register(DOMAIN, "send_dapnet", send_dapnet, schema=vol.Schema({
        vol.Required("text"): vol.All(str, vol.Length(min=1, max=80)),
        vol.Optional("callsigns", default=[]): [str],
        vol.Optional("recipients", default=[]): [str],
        vol.Optional("groups", default=[]): [str],
        vol.Optional("group_recipients", default=[]): [str],
        vol.Optional("emergency", default=False): bool,
    }))
    return True


async def _options_updated(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    client = hass.data[DOMAIN].pop(entry.entry_id)
    await client.close()
    if not hass.data[DOMAIN]:
        hass.data.pop(DOMAIN)
        for service in ("send_sds", "send_callout", "send_dgna", "send_dapnet"):
            hass.services.async_remove(DOMAIN, service)
    return unload_ok
