"""Manually fetch the data for this account."""

from homeassistant.components.button import ButtonEntity
from homeassistant.helpers.entity import EntityCategory

from .sensor import device_info


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([WaterRefreshButton(entry)])


class WaterRefreshButton(ButtonEntity):
    _attr_name = "刷新深圳水务数据"
    _attr_has_entity_name = True
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:refresh"

    def __init__(self, entry):
        self.coordinator = entry.runtime_data
        self._attr_unique_id = f"{entry.entry_id}_refresh"
        self._attr_device_info = device_info(entry)

    async def async_press(self):
        await self.coordinator.async_request_refresh()
