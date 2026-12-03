"""Offline tests using synthetic water bills and a stubbed transport."""
from datetime import date
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import AsyncMock

path = Path(__file__).resolve().parents[1] / "custom_components/shenzhen_water_group/api.py"
spec = importlib.util.spec_from_file_location("water_api", path)
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)


class WaterTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.fields = {
            "utoken": "test-session", "openid": "test-user", "tenantid": "test-tenant",
            "channel": "wxxcx", "customercode": "001234", "guid": "210",
        }
        self.client = api.WaterClient(None, api.configuration(self.fields))
        self.summary = {
            "costDate": "202611",
            "needpay": "0",
            "waterConsumption": "12",
            "totalAmount": "47.50",
            "waterAmount": "25",
            "sewageAmount": "14",
            "garbageAmount": "8.50",
            "hisnetAmount": "0",
            "lateFee": "0",
            "paymentStatus": "已缴清",
            "customerName": "synthetic private name",
        }
        self.meter = {
            "waterNumberPreTime": "120",
            "waterNumber": "132",
            "meterCheckPreDate": "2026-10-01",
            "meterCheckMonDate": "2026-11-01",
            "waterConsumption": "12",
            "meterId": "synthetic private meter",
        }

    async def test_partial_detail_keeps_summary_and_sanitizes_reading(self):
        self.client.request = AsyncMock(side_effect=[
            {"token": "test"}, [self.summary], [{"costDate": "202610"}],
            [{"costDate": "202611", "meterWaterUses": [self.meter]}], [],
        ])
        result = await self.client.refresh()
        old, current = result["bills"]
        self.assertEqual(old["month"], "2026-10")
        self.assertEqual(result["history_bill_count"], 1)
        self.assertTrue(result["partial"])
        self.assertEqual(result["missing_detail_months"], ["2026-10"])
        self.assertEqual(
            [current[field] for field in (
                "cubicMeters", "totalCost", "due", "waterCost", "sewageCost",
                "garbageCost", "arrears", "lateFee", "status",
            )],
            [12, 47.5, 0, 25, 14, 8.5, 0, 0, "已缴清"],
        )
        self.assertNotIn("customerName", current)
        self.assertEqual(current["readings"], [{
            "previous": 120, "current": 132, "cubicMeters": 12,
            "previousDate": "2026-10-01", "currentDate": "2026-11-01",
        }])

    async def test_detail_zero_takes_precedence_over_nonzero_summary(self):
        self.client.request = AsyncMock(side_effect=[
            {"token": "test"}, [{**self.summary, "needpay": "5"}], [],
            [{"costDate": "202611", "needpay": "0"}],
        ])
        result = await self.client.refresh()
        self.assertEqual(result["bills"][0]["due"], 0)
        self.assertFalse(result["partial"])

    async def test_newest_bill_keeps_fields_from_matching_history(self):
        self.client.detail_periods = 0
        self.client.request = AsyncMock(side_effect=[
            {"token": "test"}, [{"costDate": "202611", "needpay": "5"}], [self.summary],
        ])
        result = await self.client.refresh()
        self.assertEqual(len(result["bills"]), 1)
        self.assertEqual(result["bills"][0]["due"], 5)
        self.assertEqual(result["bills"][0]["cubicMeters"], 12)

    def test_legacy_session_migrates_without_templates(self):
        legacy = {
            "headers": {key: self.fields[key] for key in api.SESSION_HEADERS},
            "templates": {"token": {"customercode": "001234"}, "history": {"guid": 210}},
        }
        self.assertEqual(api.migrate_configuration(legacy), api.configuration(self.fields))
        self.assertNotIn("templates", api.migrate_configuration(legacy))

    async def test_requests_generated_from_six_fields(self):
        self.client.request = AsyncMock(side_effect=[
            {"token": "test"}, [self.summary], [], [{"costDate": "202611"}],
        ])
        await self.client.refresh()
        common = {"channel": "wxxcx", "openid": "test-user"}
        billing = {**common, "guid": 210}
        self.assertEqual([call.args for call in self.client.request.call_args_list], [
            ("token", {**common, "customercode": "001234"}),
            ("latest", {**billing, "customercodelist": ["001234"],
                        "customerType": "details", "isLimitRequest": "1"}),
            ("history", {**billing, "customercode": "001234", "year": 0}),
            ("detail", {**billing, "customerCodes": ["001234"], "costdate": 202611}),
        ])

    async def test_calendar_preserves_zero_and_keeps_last_result_on_partial_failure(self):
        previous = {"months": {"2026-11": {"days": [{"day": 2, "quantity": 0.64}]}}}
        self.client.calendar_meter = "opaque-meter-id"
        rows = [{"day": 1, "waterQuantity": 0, "ladder": 1},
                {"day": 2, "waterQuantity": 0.06, "ladder": 2},
                {"day": 4, "waterQuantity": 1},
                {"day": 3, "waterQuantity": None}]
        self.client.request = AsyncMock(side_effect=[
            ["opaque-meter-id"], {"data": []}, {"data": []}, api.WaterError(),
            {"data": rows, "dataLoadDate": "2026.12.03"},
        ])
        result = await self.client.refresh_calendar(date(2026, 12, 3), previous)
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["month_status"], {"2026-11": "stale"})
        self.assertEqual(result["months"]["2026-11"], previous["months"]["2026-11"])
        self.assertEqual(result["months"]["2026-12"], {
            "days": [{"day": 1, "quantity": 0, "ladder": 1},
                     {"day": 2, "quantity": 0.06, "ladder": 2}],
            "loaded_date": "2026-12-03",
        })
        self.assertNotIn("opaque-meter-id", str(result))
        self.assertEqual(
            [req.args[1]["billMonth"] for req in self.client.request.call_args_list[1:]],
            ["202609", "202610", "202611", "202612"],
        )

    async def test_calendar_meter_failure_and_multiple_meters(self):
        self.client.request = AsyncMock(side_effect=api.WaterAuthError)
        self.assertEqual(
            (await self.client.refresh_calendar(date(2026, 12, 3)))["status"], "unavailable",
        )
        self.client.request = AsyncMock(return_value=["first", "second"])
        self.assertEqual(
            (await self.client.refresh_calendar(date(2026, 12, 3)))["status"], "unsupported_meter",
        )
        self.client.request.assert_awaited_once()

    async def test_cutoff_keeps_full_billing_months_and_trims_old_meter_values(self):
        client = api.WaterClient(None, api.configuration(self.fields), start_date="2026-10-15")
        client.request = AsyncMock(side_effect=[
            {"token": "test"}, [self.summary], [{"costDate": "202609"}, {"costDate": "202610"}],
            [{"costDate": "202611", "meterWaterUses": [self.meter]}],
        ])
        result = await client.refresh()
        self.assertEqual(result["history_bill_count"], 0)
        self.assertEqual([row["month"] for row in result["bills"]], ["2026-11"])
        reading = result["bills"][0]["readings"][0]
        self.assertIsNone(reading["previousDate"])
        self.assertIsNone(reading["previous"])
        self.assertEqual(reading["currentDate"], "2026-11-01")
        self.assertEqual([call.args[0] for call in client.request.call_args_list],
                         ["token", "latest", "history", "detail"])

    async def test_calendar_cutoff_includes_start_day_and_ignores_earlier_months(self):
        client = api.WaterClient(None, api.configuration(self.fields), start_date="2026-12-02")
        client.request = AsyncMock(side_effect=[
            ["test-meter"], {"data": [
                {"day": 1, "waterQuantity": 10},
                {"day": 2, "waterQuantity": 0},
                {"day": 3, "waterQuantity": 2},
            ]},
        ])
        result = await client.refresh_calendar(date(2026, 12, 3))
        self.assertEqual(list(result["months"]), ["2026-12"])
        self.assertEqual([row["day"] for row in result["months"]["2026-12"]["days"]], [2, 3])
        self.assertEqual(client.request.await_count, 2)

    def test_missing_and_malformed_values_remain_unknown(self):
        bill = api.bill({
            "costDate": "202611", "needpay": "", "waterAmount": True,
            "lateFee": "NaN", "meterWaterUses": [self.meter, None],
        })
        self.assertIsNone(bill["due"])
        self.assertIsNone(bill["waterCost"])
        self.assertIsNone(bill["lateFee"])
        self.assertEqual(len(bill["readings"]), 2)
        self.assertEqual(bill["readings"][1], {})
        self.assertIsNone(api.bill(None))
        self.assertIsNone(api.bill({"costDate": "202613"}))
