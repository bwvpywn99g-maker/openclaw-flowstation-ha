"""Persistent text fields used by the message dashboard."""
from homeassistant.components.text import TextEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.const import EntityCategory

from .const import DOMAIN


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities([
        MessageText(entry, "sds_message", "TETRA Nachricht", 160),
        MessageText(entry, "callout_message", "Callout Text", 120),
        MessageText(entry, "callout_source_issi", "Callout Absender-ISSI", 8),
        MessageText(entry, "dapnet_message", "DAPNET Nachricht", 80),
    ])


class MessageText(TextEntity, RestoreEntity):
    _attr_has_entity_name = True
    _attr_mode = "text"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, entry: ConfigEntry, key: str, name: str, max_length: int) -> None:
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_suggested_object_id = f"flowstation_{key}"
        self._attr_name = name
        self._attr_native_max = max_length
        self._value = ""

    @property
    def native_value(self) -> str:
        return self._value

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        if last := await self.async_get_last_state():
            self._value = last.state

    async def async_set_value(self, value: str) -> None:
        self._value = value[: self._attr_native_max]
        self.async_write_ha_state()
