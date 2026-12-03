"""Shenzhen Water coordinator and platform setup."""

from datetime import timedelta
import logging
from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig

from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import WaterAuthError, WaterClient, WaterError, migrate_configuration
from .const import (
    BILLING_START_DATE,
    DEFAULT_DETAIL_PERIODS,
    DEFAULT_IMPORT_HISTORY,
    DEFAULT_REFRESH_HOURS,
    DETAIL_PERIODS,
    DOMAIN,
    IMPORT_DAILY,
    IMPORT_HISTORY,
    REFRESH_HOURS,
    STARTING_METER_READING,
)
from .statistics import SHENZHEN_TZ, BillingStatistics, DailyWaterStatistics

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
PLATFORMS = ["sensor", "button"]
CARD_URL = "/shenzhen_water_group/shenzhen-water-dashboard-1.2.3.js"


async def async_setup(hass, config):
    component_path = Path(__file__).parent
    card_path = component_path / "www" / "shenzhen-water-card.js"
    await hass.http.async_register_static_paths([
        StaticPathConfig(CARD_URL, str(card_path), False),
        StaticPathConfig("/shenzhen_water_group/shenzhen-water-card.js", str(card_path), False),
        StaticPathConfig("/shenzhen_water_group/icon.png", str(component_path / "brand/icon.png"), False),
    ])
    add_extra_js_url(hass, CARD_URL)
    return True


class WaterCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry):
        super().__init__(
            hass,
            logging.getLogger(__name__),
            name=DOMAIN,
            config_entry=entry,
            update_interval=timedelta(hours=entry.options.get(REFRESH_HOURS, DEFAULT_REFRESH_HOURS)),
        )
        self.session_config = entry.data
        self.start_date = entry.options.get(BILLING_START_DATE)
        self.client = WaterClient(async_get_clientsession(hass), entry.data, start_date=self.start_date)
        self.client.detail_periods = entry.options.get(DETAIL_PERIODS, DEFAULT_DETAIL_PERIODS)
        self.entry = entry
        self.statistics = BillingStatistics(
            hass, entry.entry_id, self.start_date,
            import_history=entry.options.get(IMPORT_HISTORY, DEFAULT_IMPORT_HISTORY),
        )
        self.daily_statistics = (
            DailyWaterStatistics(hass, entry.entry_id, self.start_date) if entry.options.get(IMPORT_DAILY) else None
        )
        self.last_success = None

    async def _async_update_data(self):
        try:
            data = await self.client.refresh()
        except WaterAuthError as error:
            raise ConfigEntryAuthFailed(str(error)) from None
        except WaterError as error:
            raise UpdateFailed(str(error)) from None

        headers = self.client.config["headers"]
        if self.entry.data == self.session_config and headers != self.session_config["headers"]:
            self.hass.config_entries.async_update_entry(
                self.entry, data={**self.entry.data, "headers": dict(headers)}
            )
            self.session_config = self.entry.data
        self.last_success = dt_util.utcnow()
        data["last_refresh"] = self.last_success.isoformat()
        data["billing_start_date"] = self.start_date
        today = self.last_success.astimezone(SHENZHEN_TZ).date()
        data["calendar"] = await self.client.refresh_calendar(
            today,
            (self.data or {}).get("calendar"),
        )
        if self.daily_statistics is not None:
            data["daily_statistic_id"] = self.daily_statistics.statistic_id
            data["daily_statistics_status"] = await self.daily_statistics.async_update(
                data["calendar"], today.isoformat()
            )
            data["daily_cumulative_volume"] = self.daily_statistics.cumulative_volume
        # Keep compatibility with clients that read the existing bills attribute.
        data["statistics_status"] = await self.statistics.async_update(data["bills"])
        data["statistic_id"] = (
            self.statistics.statistic_id if self.statistics.import_history else None
        )
        data["billing_cumulative_volume"] = self.statistics.cumulative_volume
        return data


async def async_migrate_entry(hass, entry):
    """Rename the tracking options while keeping existing values and entity IDs."""
    if entry.version != 1:
        return False
    if entry.minor_version >= 3:
        return True
    options = dict(entry.options)
    if entry.minor_version < 2:
        for previous, current in (
            ("billing_start", BILLING_START_DATE),
            ("meter_baseline", STARTING_METER_READING),
        ):
            if previous in options:
                value = options.pop(previous)
                options.setdefault(current, value)
    try:
        data = migrate_configuration(entry.data)
    except (KeyError, TypeError, WaterError):
        # Retain the legacy data so reauthentication can repair incomplete entries.
        data = entry.data
    hass.config_entries.async_update_entry(entry, data=data, options=options, minor_version=3)
    return True


async def async_setup_entry(hass, entry):
    if "templates" in entry.data:
        raise ConfigEntryAuthFailed("请重新填写深圳水务会话字段")
    coordinator = WaterCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
