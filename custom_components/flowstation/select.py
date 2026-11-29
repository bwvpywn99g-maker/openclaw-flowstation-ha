"""Dropdown entities backed by recipient lists configured in integration options."""
from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN


from .recipients import parse_recipients


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities([
        RecipientSelect(entry, "sds_recipients", "TETRA Empfänger", "ISSI"),
        RecipientSelect(entry, "dapnet_recipients", "DAPNET Empfänger", "Rufzeichen"),
        RecipientSelect(entry, "dapnet_groups", "DAPNET Sendergruppe", "Gruppe"),
        RecipientSelect(entry, "tetra_groups", "TETRA Gruppe", "GSSI"),
    ])


class RecipientSelect(SelectEntity):
    _attr_has_entity_name = True

    def __init__(self, entry: ConfigEntry, key: str, label: str, kind: str) -> None:
        self._entry = entry
        self._key = key
        self._attr_name = label
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_suggested_object_id = f"flowstation_{key}"
        self._attr_icon = "mdi:account-box-multiple"
        self._kind = kind
        self._attr_options = []
        self._target_by_option = {}
        self._refresh_options()

    def _refresh_options(self) -> None:
        rows = parse_recipients(self._entry.options.get(self._key, ""))
        self._target_by_option = {f"{name} — {target}": target for name, target in rows}
        self._attr_options = list(self._target_by_option)
        if getattr(self, "_attr_current_option", None) not in self._attr_options:
            self._attr_current_option = self._attr_options[0] if self._attr_options else None

    @property
    def current_option(self):
        return self._attr_current_option

    @property
    def extra_state_attributes(self):
        if self._attr_current_option in self._target_by_option:
            return {"recipient_name": self._attr_current_option.split(" — ", 1)[0],
                    "recipient_id": self._target_by_option[self._attr_current_option],
                    "recipient_type": self._kind}
        return {}

    async def async_select_option(self, option: str) -> None:
        self._attr_current_option = option
        self.async_write_ha_state()
