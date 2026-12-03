"""Shenzhen Water bill and meter sensors."""

from datetime import date
from decimal import Decimal

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import UnitOfVolume
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import BILLING_START_DATE, DOMAIN, ENABLE_METER, IMPORT_DAILY, STARTING_METER_READING
from .statistics import SHENZHEN_TZ


BILLING_TOTAL_SUFFIX = "cumulative_billed_volume"
DAILY_TOTAL_SUFFIX = "cumulative_daily_volume"


def device_info(entry):
    return {
        "identifiers": {(DOMAIN, entry.unique_id)},
        "name": "深圳水务",
        "manufacturer": "深圳水务集团",
    }


async def async_setup_entry(hass, entry, async_add_entities):
    entities = [
        WaterBillSensor(entry),
        BillFieldSensor(
            entry, "usage", "最近一期用水量", "cubicMeters", SensorDeviceClass.WATER,
            icon="mdi:water",
        ),
        BillFieldSensor(
            entry, "due", "当前应缴", "due", SensorDeviceClass.MONETARY,
            icon="mdi:cash-clock",
        ),
        BillFieldSensor(
            entry, "payment_status", "缴费状态", "status",
            icon="mdi:receipt-text-outline",
        ),
        BillFieldSensor(
            entry, "water_cost", "本期水费", "waterCost", SensorDeviceClass.MONETARY,
            icon="mdi:water",
        ),
        BillFieldSensor(
            entry, "sewage_cost", "本期污水处理费", "sewageCost", SensorDeviceClass.MONETARY,
            icon="mdi:water-pump",
        ),
        BillFieldSensor(
            entry, "garbage_cost", "本期垃圾处理费", "garbageCost", SensorDeviceClass.MONETARY,
            icon="mdi:trash-can-outline",
        ),
        BillFieldSensor(
            entry, "arrears", "历史欠款", "arrears", SensorDeviceClass.MONETARY,
            icon="mdi:cash-remove",
        ),
        BillFieldSensor(
            entry, "late_fee", "本期违约金", "lateFee", SensorDeviceClass.MONETARY,
            icon="mdi:cash-multiple",
        ),
        BillFieldSensor(
            entry, "billing_month", "最近账期", "month", icon="mdi:calendar-month",
        ),
        WaterReadingDateSensor(entry),
        WaterDailyUsageSensor(entry),
        WaterUpdateSensor(entry),
        WaterUsageSinceStartSensor(entry),
    ]
    if entry.options.get(ENABLE_METER) or STARTING_METER_READING in entry.options:
        entities.append(WaterMeterSensor(entry))
    billing_total = WaterBillingTotalSensor(entry)
    registry = er.async_get(hass)
    _sync_total_entities(registry, entry.entry_id, BILLING_TOTAL_SUFFIX, billing_total.unique_id)
    entities.append(billing_total)
    daily_total = WaterDailyTotalSensor(entry) if entry.options.get(IMPORT_DAILY) else None
    _sync_total_entities(
        registry, entry.entry_id, DAILY_TOTAL_SUFFIX, daily_total.unique_id if daily_total else None
    )
    if daily_total:
        entities.append(daily_total)
    async_add_entities(entities)


def _sync_total_entities(registry, entry_id, suffix, active_unique_id):
    """Retire superseded sources without removing their Recorder history."""
    prefix = f"{entry_id}_{suffix}"
    for registered in er.async_entries_for_config_entry(registry, entry_id):
        if registered.platform != DOMAIN or not registered.entity_id.startswith("sensor."):
            continue
        if registered.unique_id == active_unique_id:
            if registered.disabled_by is er.RegistryEntryDisabler.INTEGRATION:
                registry.async_update_entity(registered.entity_id, disabled_by=None)
        elif registered.unique_id == prefix or registered.unique_id.startswith(prefix + "_"):
            if registered.disabled_by is None:
                registry.async_update_entity(
                    registered.entity_id, disabled_by=er.RegistryEntryDisabler.INTEGRATION
                )


class WaterSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True

    def __init__(self, entry, suffix):
        super().__init__(entry.runtime_data)
        self._attr_unique_id = f"{entry.entry_id}_{suffix}"
        self._attr_device_info = device_info(entry)

    @property
    def latest(self):
        bills = self.coordinator.data["bills"]
        return bills[-1] if bills else {}


class WaterBillSensor(WaterSensor):
    _attr_name = "本期账单合计"
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_native_unit_of_measurement = "CNY"
    _attr_icon = "mdi:currency-cny"

    def __init__(self, entry):
        super().__init__(entry, "bills")

    @property
    def native_value(self):
        return self.latest.get("totalCost")

    @property
    def extra_state_attributes(self):
        return self.coordinator.data


class BillFieldSensor(WaterSensor):
    def __init__(self, entry, suffix, name, field, device_class=None, *, icon):
        super().__init__(entry, suffix)
        self._attr_name = name
        self._attr_icon = icon
        self._field = field
        self._attr_device_class = device_class
        if device_class == SensorDeviceClass.MONETARY:
            self._attr_native_unit_of_measurement = "CNY"
        elif device_class == SensorDeviceClass.WATER:
            self._attr_native_unit_of_measurement = UnitOfVolume.CUBIC_METERS

    @property
    def native_value(self):
        return self.latest.get(self._field)

    @property
    def extra_state_attributes(self):
        attributes = {"billing_month": self.latest.get("month")}
        if self._field == "cubicMeters":
            attributes["meter_readings"] = self.latest.get("readings", [])
        return attributes


class WaterDailyUsageSensor(WaterSensor):
    """Expose the latest date present in the daily calendar."""

    _attr_name = "最近日用水量"
    _attr_icon = "mdi:water-outline"
    _attr_device_class = SensorDeviceClass.WATER
    _attr_native_unit_of_measurement = UnitOfVolume.CUBIC_METERS

    def __init__(self, entry):
        super().__init__(entry, "daily_usage")

    @property
    def latest_day(self):
        months = (self.coordinator.data or {}).get("calendar", {}).get("months", {})
        for month in sorted(months, reverse=True):
            if rows := months[month]["days"]:
                return f"{month}-{rows[-1]['day']:02d}", rows[-1]["quantity"]
        return None, None

    @property
    def native_value(self):
        return self.latest_day[1]

    @property
    def extra_state_attributes(self):
        calendar = (self.coordinator.data or {}).get("calendar", {})
        return {
            "date": self.latest_day[0],
            "calendar_status": calendar.get("status"),
            "statistic_id": self.coordinator.data.get("daily_statistic_id"),
            "statistics_status": self.coordinator.data.get("daily_statistics_status", "disabled"),
        }


class WaterReadingDateSensor(WaterSensor):
    _attr_name = "最近一期抄表日期"
    _attr_icon = "mdi:calendar-clock"
    _attr_device_class = SensorDeviceClass.DATE

    def __init__(self, entry):
        super().__init__(entry, "reading_date")

    @property
    def native_value(self):
        dates = [
            reading["currentDate"] for reading in self.latest.get("readings", [])
            if reading.get("currentDate")
        ]
        return date.fromisoformat(max(dates)) if dates else None

    @property
    def extra_state_attributes(self):
        return {
            "billing_month": self.latest.get("month"),
            "meter_readings": self.latest.get("readings", []),
        }


class WaterUpdateSensor(WaterSensor):
    _attr_name = "最近成功刷新"
    _attr_icon = "mdi:clock-check-outline"
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, entry):
        super().__init__(entry, "last_success")

    @property
    def available(self):
        # Keep the last successful timestamp visible during failures.
        return self.coordinator.last_success is not None

    @property
    def native_value(self):
        return self.coordinator.last_success

    @property
    def extra_state_attributes(self):
        data = self.coordinator.data or {}
        last_success = self.coordinator.last_success
        return {
            "last_refresh_ok": self.coordinator.last_update_success,
            "stale_after": (
                (last_success + 2 * self.coordinator.update_interval).isoformat()
                if last_success else None
            ),
            "missing_detail_months": data.get("missing_detail_months", []),
            "partial": data.get("partial", False),
            "history_bill_count": data.get("history_bill_count"),
            "bill_count": len(data.get("bills", [])),
            "statistic_id": data.get("statistic_id"),
            "statistics_status": data.get("statistics_status"),
        }


class WaterMeterSensor(WaterSensor):
    _attr_name = "水表行度"
    _attr_icon = "mdi:gauge"
    _attr_device_class = SensorDeviceClass.WATER
    _attr_native_unit_of_measurement = UnitOfVolume.CUBIC_METERS
    _attr_state_class = SensorStateClass.TOTAL_INCREASING

    def __init__(self, entry, suffix="cumulative_meter"):
        super().__init__(entry, suffix)

    def valid_reading(self, bill):
        readings = bill.get("readings", [])
        if len(readings) != 1:
            return {}
        reading = readings[0]
        previous, current = reading.get("previous"), reading.get("current")
        previous_date, current_date = reading.get("previousDate"), reading.get("currentDate")
        if (
            current is None or current < 0 or not current_date
            or current_date > dt_util.utcnow().astimezone(SHENZHEN_TZ).date().isoformat()
            or (previous is None and not self.coordinator.data.get("billing_start_date"))
            or (previous is not None and (not previous_date or not 0 <= previous <= current
                                         or previous_date >= current_date))
        ):
            return {}
        return reading

    @property
    def reading(self):
        return self.valid_reading(self.latest)

    @property
    def native_value(self):
        return self.reading.get("current")

    @property
    def extra_state_attributes(self):
        return {
            "billing_month": self.latest.get("month"),
            "meter_read_date": self.reading.get("currentDate"),
        }


class WaterUsageSinceStartSensor(WaterMeterSensor):
    _attr_name = "累积用水量"
    _attr_icon = "mdi:water"
    _attr_state_class = None

    def __init__(self, entry):
        super().__init__(entry, "meter_usage_since_start")
        self.configured_baseline = entry.options.get(STARTING_METER_READING)
        start_date = entry.options.get(BILLING_START_DATE)
        if start_date:
            self._attr_name = f"累积用水量（自{start_date}）"
        elif self.configured_baseline is not None:
            reading_label = str(self.configured_baseline).removesuffix(".0")
            self._attr_name = f"累积用水量（自{reading_label} m³）"

    @property
    def reading(self):
        # An available preceding reading is useful when the newest bill has
        # no meter details. A multi-meter or invalid detail stops the search.
        for bill in reversed(self.coordinator.data["bills"]):
            if bill.get("readings"):
                reading = self.valid_reading(bill)
                return {**reading, "billing_month": bill["month"]} if reading else {}
        return {}

    def starting_reading(self, current):
        if self.configured_baseline is not None:
            return self.configured_baseline, None
        if not current:
            return None, None
        start = current
        for bill in reversed(self.coordinator.data["bills"]):
            if not bill.get("readings"):
                continue
            older = self.valid_reading(bill)
            if not older:
                break
            if older["currentDate"] >= start["currentDate"]:
                continue
            # Require both the boundary date and the reading to match.
            # Meter identifiers are intentionally not exposed by the client.
            if (
                older["currentDate"] != start["previousDate"]
                or older["current"] != start["previous"]
            ):
                break
            start = older
        if start.get("previous") is None:
            return start["current"], start["currentDate"]
        return start["previous"], start["previousDate"]

    @property
    def native_value(self):
        recent = self.reading
        current = recent.get("current")
        baseline, _ = self.starting_reading(recent)
        if current is None or baseline is None or current < baseline:
            return None
        return float(Decimal(str(current)) - Decimal(str(baseline)))

    @property
    def extra_state_attributes(self):
        recent = self.reading
        baseline, baseline_date = self.starting_reading(recent)
        return {
            "billing_month": recent.get("billing_month"),
            "meter_read_date": recent.get("currentDate"),
            "starting_meter_reading": baseline,
            "starting_meter_read_date": baseline_date,
            "starting_meter_reading_source": (
                "manual" if self.configured_baseline is not None else "earliest_linked_reading"
            ),
            "current_meter_reading": recent.get("current"),
        }


class WaterBillingTotalSensor(WaterSensor):
    """Expose a regular Energy-compatible entity when external statistics are hidden."""

    _attr_name = "账单累计用水量"
    _attr_icon = "mdi:chart-bar"
    _attr_device_class = SensorDeviceClass.WATER
    _attr_native_unit_of_measurement = UnitOfVolume.CUBIC_METERS
    # Bill corrections can decrease the archived total. Record them as corrections.
    _attr_state_class = SensorStateClass.TOTAL

    def __init__(self, entry):
        self.start_date = entry.options.get(BILLING_START_DATE)
        suffix = BILLING_TOTAL_SUFFIX
        if self.start_date:
            suffix += "_" + self.start_date.replace("-", "")
            self._attr_name = f"账单累计用水量（自 {self.start_date}）"
        super().__init__(entry, suffix)

    @property
    def native_value(self):
        return self.coordinator.data.get("billing_cumulative_volume")

    @property
    def extra_state_attributes(self):
        return {"billing_month": self.latest.get("month"), "billing_start_date": self.start_date}


class WaterDailyTotalSensor(WaterSensor):
    """Expose an Energy-compatible total sampled by HA Recorder."""

    _attr_name = "每日用水累计量"
    _attr_icon = "mdi:water-plus"
    _attr_device_class = SensorDeviceClass.WATER
    _attr_native_unit_of_measurement = UnitOfVolume.CUBIC_METERS
    _attr_state_class = SensorStateClass.TOTAL

    def __init__(self, entry):
        self.start_date = entry.options.get(BILLING_START_DATE)
        suffix = DAILY_TOTAL_SUFFIX
        if self.start_date:
            suffix += "_" + self.start_date.replace("-", "")
            self._attr_name = f"每日用水累计量（自 {self.start_date}）"
        super().__init__(entry, suffix)

    @property
    def native_value(self):
        return self.coordinator.data.get("daily_cumulative_volume")

    @property
    def extra_state_attributes(self):
        return {
            "billing_start_date": self.start_date,
            "historical_statistic_id": self.coordinator.data.get("daily_statistic_id"),
            "statistics_status": self.coordinator.data.get("daily_statistics_status"),
            "calendar_status": self.coordinator.data.get("calendar", {}).get("status"),
        }
