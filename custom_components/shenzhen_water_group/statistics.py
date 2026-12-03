"""Import dated water-usage observations into Recorder."""

from datetime import datetime, timedelta, timezone
import logging
from math import isfinite

from homeassistant.components.recorder.statistics import (
    StatisticMeanType,
    async_add_external_statistics,
)
from homeassistant.const import UnitOfVolume
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.storage import Store
from homeassistant.util.unit_conversion import VolumeConverter

from .api import billing_in_range
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)
SHENZHEN_TZ = timezone(timedelta(hours=8))


def usage_statistics(volumes):
    """Build two hourly observations per known day, preserving gaps."""
    records = []
    total = 0.0
    for day, volume in sorted(volumes.items()):
        start = datetime.fromisoformat(f"{day}T12:00:00").replace(tzinfo=SHENZHEN_TZ)
        records.append({"start": start - timedelta(hours=1), "state": total, "sum": total})
        total += volume
        records.append({"start": start, "state": total, "sum": total})
    return records


class BillingStatistics:
    def __init__(self, hass, entry_id, start_date=None, *, import_history=False):
        self.hass = hass
        self.statistic_id = f"{DOMAIN}:billing_water_{entry_id.lower()}"
        if start_date:
            self.statistic_id += "_" + start_date.replace("-", "")
        self.start_date = start_date
        self.import_history = import_history
        self.store = Store(hass, 1, f"{DOMAIN}.billing_water.{entry_id}")
        self.volumes = None
        self.submitted = None

    @property
    def selected_volumes(self):
        # Monthly records are assigned to the first day of their billing month.
        return {
            month: volume for month, volume in (self.volumes or {}).items()
            if billing_in_range(month, self.start_date)
        }

    @property
    def cumulative_volume(self):
        selected = self.selected_volumes
        return sum(selected.values()) if selected else None

    async def async_update(self, bills):
        try:
            if self.volumes is None:
                self.volumes = await self.store.async_load() or {}
            volumes = self.selected_volumes
            for bill in bills:
                volume = bill.get("cubicMeters")
                if (billing_in_range(bill["month"], self.start_date)
                    and volume is not None and isfinite(volume) and volume >= 0):
                    volumes[bill["month"]] = volume
            if volumes != self.volumes:
                await self.store.async_save(volumes)
                self.volumes = volumes
            volumes = self.selected_volumes
            if not self.import_history:
                return "disabled"
            if not volumes or volumes == self.submitted:
                return "waiting" if not volumes else "submitted"
            async_add_external_statistics(
                self.hass,
                {
                    "statistic_id": self.statistic_id,
                    "source": DOMAIN,
                    "name": (
                        f"深圳水务 账期用水量（自 {self.start_date}）"
                        if self.start_date else "深圳水务 账期用水量"
                    ),
                    "unit_of_measurement": UnitOfVolume.CUBIC_METERS,
                    "unit_class": VolumeConverter.UNIT_CLASS,
                    "has_sum": True,
                    "mean_type": StatisticMeanType.NONE,
                },
                usage_statistics({month + "-01": volume for month, volume in volumes.items()}),
            )
            self.submitted = volumes
            return "submitted"
        except (HomeAssistantError, OSError):
            _LOGGER.warning("账期用水量统计提交失败，下次刷新时重试")
            return "error"


class DailyWaterStatistics:
    """Keep known calendar days and resubmit totals when the service revises them."""

    def __init__(self, hass, entry_id, start_date=None):
        self.hass = hass
        self.start_date = start_date
        self.statistic_id = f"{DOMAIN}:daily_water_{entry_id.lower()}"
        if start_date:
            self.statistic_id += "_" + start_date.replace("-", "")
        self.store = Store(hass, 1, f"{DOMAIN}.daily_water.{entry_id}")
        self.volumes = None
        self.submitted = None

    @property
    def cumulative_volume(self):
        values = {
            day: volume for day, volume in (self.volumes or {}).items()
            if self.start_date is None or day >= self.start_date
        }
        return round(sum(values.values()), 6) if values else None

    async def async_update(self, calendar, today):
        try:
            if self.volumes is None:
                self.volumes = await self.store.async_load() or {}
            volumes = {
                day: volume for day, volume in self.volumes.items()
                if self.start_date is None or day >= self.start_date
            }
            for month, data in calendar.get("months", {}).items():
                for row in data["days"]:
                    day = f"{month}-{row['day']:02d}"
                    if day < today and (self.start_date is None or day >= self.start_date):
                        volumes[day] = row["quantity"]
            if volumes != self.volumes:
                await self.store.async_save(volumes)
                self.volumes = volumes
            if not volumes:
                return "waiting"
            if volumes != self.submitted:
                async_add_external_statistics(
                    self.hass,
                    {
                        "statistic_id": self.statistic_id,
                        "source": DOMAIN,
                        "name": (
                            f"深圳水务 每日用水量（自 {self.start_date}）"
                            if self.start_date else "深圳水务 每日用水量"
                        ),
                        "unit_of_measurement": UnitOfVolume.CUBIC_METERS,
                        "unit_class": VolumeConverter.UNIT_CLASS,
                        "has_sum": True,
                        "mean_type": StatisticMeanType.NONE,
                    },
                    usage_statistics(volumes),
                )
                self.submitted = volumes
            return "submitted"
        except (HomeAssistantError, OSError):
            _LOGGER.warning("每日用水量统计提交失败，下次刷新时重试")
            return "error"
