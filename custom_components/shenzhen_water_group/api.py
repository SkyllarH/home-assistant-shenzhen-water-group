"""Read-only 环水管家 API, verified against client version 202."""
import asyncio
import base64
import json
import math
import secrets
from calendar import monthrange
from datetime import date, datetime

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.padding import PKCS7

PATHS = {
    "renew": "CustomerInfo/generaterUtoken",
    "token": "CustomerInfo/generaterCtoken",
    "latest": "BillInfo/GetLatestBillDetails2V30",
    "history": "BillInfo/GetPaidBillDetailListByYearV302",
    "calendar_meters": "user/GetWaterUsageCalendarWaterMeterV20",
    "calendar": "user/GetWaterUsageCalendarV20",
    "detail": "user/billInfo/BillingInfoBycustomerCodesV30",
}
BASE = "https://szgk.sz-water.com.cn/api/wechat/op/"


class WaterError(Exception):
    """Safe error without server payloads or account credentials."""


class WaterAuthError(WaterError):
    pass


def key(seed):
    if not isinstance(seed, str) or len(seed) < 24:
        raise WaterError("接口密钥格式异常")
    return ("CD3AA097" + seed[8:24] + "CE92AD77").encode()


def encode(body, seed):
    pad = PKCS7(128).padder()
    raw = json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode()
    cipher = Cipher(algorithms.AES(key(seed)), modes.ECB()).encryptor()
    return base64.b64encode(cipher.update(pad.update(raw) + pad.finalize()) + cipher.finalize()).decode()


def decode(body, seed):
    if not isinstance(body, str):
        return body
    raw = base64.b64decode(body[:7] + body[20:] + body[7:20], validate=True)
    cipher = Cipher(algorithms.AES(key(seed)), modes.ECB()).decryptor()
    unpad = PKCS7(128).unpadder()
    return json.loads(unpad.update(cipher.update(raw) + cipher.finalize()) + unpad.finalize())


SESSION_HEADERS = ("utoken", "openid", "tenantid", "channel")
SESSION_FIELDS = (*SESSION_HEADERS, "customercode", "guid")


def configuration(values):
    """Validate the six user-facing fields and normalize the stored entry."""
    try:
        fields = {field: str(values[field]).strip() for field in SESSION_FIELDS}
        if any(values[field] is None or not fields[field] for field in SESSION_FIELDS):
            raise ValueError
        if not fields["customercode"].isascii() or not fields["customercode"].isdigit():
            raise ValueError
        if not fields["guid"].isascii() or not fields["guid"].isdigit():
            raise ValueError
        guid = int(fields["guid"])
        if guid <= 0:
            raise ValueError
    except (ValueError, KeyError, TypeError):
        raise WaterError("会话字段格式不正确") from None
    return {
        "headers": {field: fields[field] for field in SESSION_HEADERS},
        "customercode": fields["customercode"],
        "guid": guid,
    }


def migrate_configuration(data):
    """Recover the same account and billing identity from a legacy entry."""
    if "templates" not in data:
        return configuration({**data, **data["headers"]})
    templates = data["templates"]
    return configuration({
        **data["headers"],
        "customercode": templates["token"]["customercode"],
        "guid": templates["history"].get("guid") or templates["detail"].get("guid")
        or templates["latest"].get("guid") or "",
    })


def number(value):
    if isinstance(value, bool):
        return None
    try:
        n = float(value)
        return n if math.isfinite(n) else None
    except (ValueError, TypeError):
        return None


def bill(row):
    """Explicit allowlist: never expose customer names, addresses or meter IDs."""
    if not isinstance(row, dict):
        return None
    period = str(row.get("costDate", ""))
    try:
        month = datetime.strptime(period, "%Y%m").strftime("%Y-%m")
        if len(period) != 6:
            return None
    except ValueError:
        return None
    result = {"month": month}
    for out, source in {"cubicMeters": "waterConsumption", "waterCost": "waterAmount", "sewageCost": "sewageAmount", "garbageCost": "garbageAmount", "totalCost": "totalAmount", "due": "needpay", "arrears": "hisnetAmount", "lateFee": "lateFee"}.items():
        result[out] = number(row.get(source))
    result["status"] = row.get("paymentStatus") if row.get("paymentStatus") in ("已缴清", "未缴清", "未缴费", "部分缴费") else None
    result["readings"] = []
    meters = row.get("meterWaterUses")
    if not isinstance(meters, list):
        return result
    for meter in meters:
        # Keep malformed rows as placeholders so a multi-meter bill cannot
        # accidentally become a valid single-meter reading.
        if not isinstance(meter, dict):
            result["readings"].append({})
            continue
        item = {"previous": number(meter.get("waterNumberPreTime")), "current": number(meter.get("waterNumber")), "cubicMeters": number(meter.get("waterConsumption"))}
        for out, source in (("previousDate", "meterCheckPreDate"), ("currentDate", "meterCheckMonDate")):
            try:
                item[out] = datetime.fromisoformat(str(meter.get(source)).replace("Z", "+00:00")).date().isoformat()
            except ValueError:
                item[out] = None
        result["readings"].append(item)
    return result


def billing_in_range(month, start_date):
    """Include only full billing months from the selected date."""
    return start_date is None or f"{month}-01" >= start_date


def readings_in_range(readings, start_date):
    if not start_date:
        return readings
    # Preserve unrecognized rows so an incomplete multi-meter bill never
    # becomes eligible as a single-meter total after filtering.
    return [
        {
            **reading,
            **({"previousDate": None, "previous": None}
               if (reading.get("previousDate") or "") < start_date else {}),
        }
        if (reading.get("currentDate") or "") >= start_date else {}
        for reading in readings
    ]


def merge_bill(summary, update):
    """Prefer provided values and keep known fields when a response is partial."""
    return {
        field: value if value is not None and (field != "readings" or value)
        else summary[field]
        for field, value in update.items()
    }


class WaterClient:
    def __init__(self, session, config, *, start_date=None):
        self.session = session
        self.detail_periods = 60
        self.start_date = start_date
        self.config = {**config, "headers": dict(config.get("headers", {}))}
        self.ctoken = None
        self.details = {}
        self.calendar_meter = None

    async def request(self, name, body, *, include_metadata=False):
        seed = secrets.token_hex(16)
        headers = {**self.config["headers"], "04A52C9F": seed}
        if name == "renew":
            headers.pop("utoken", None)
        elif self.ctoken:
            headers["Ctoken"] = self.ctoken
        try:
            async with asyncio.timeout(20):
                async with self.session.post(BASE + PATHS[name], headers=headers,
                    json=encode(body, seed), allow_redirects=False) as response:
                    if response.status in (401, 403):
                        raise WaterAuthError("深圳水务登录已失效，请重新认证")
                    if response.status != 200:
                        raise WaterError(f"水务接口 HTTP {response.status}")
                    data = decode(await response.json(content_type=None), response.headers.get("04A52C9F"))
            if data.get("code") in (401, "401", 403, "403"):
                raise WaterAuthError("深圳水务登录已失效，请重新认证")
            if data.get("code") != 0:
                raise WaterError("水务接口拒绝请求，请检查登录状态")
            return data if include_metadata else data["data"]
        except WaterError:
            raise
        except Exception:
            raise WaterError("水务接口读取或解码失败") from None

    async def refresh(self):
        try:
            return await self._refresh_bills()
        except WaterAuthError:
            pass
        old_token = self.config["headers"].get("utoken")
        self.ctoken = None
        token = await self.request("renew", {
            "openid": self.config["headers"]["openid"],
            "channel": self.config["headers"]["channel"],
        })
        if not isinstance(token, dict) or not isinstance(token.get("token"), str) or not token["token"].strip():
            raise WaterAuthError("水务自动续期失败，请重新认证")
        self.config["headers"]["utoken"] = token["token"]
        try:
            return await self._refresh_bills()
        except BaseException:
            self.config["headers"]["utoken"] = old_token
            self.ctoken = None
            raise

    async def refresh_calendar(self, today, previous=None):
        """Read the current month and three preceding calendar months."""
        months = {}
        start_date = date.fromisoformat(self.start_date) if self.start_date else date.min
        month_indices = range(today.year * 12 + today.month - 4, today.year * 12 + today.month)
        requested = [
            (year, index + 1)
            for year, index in (divmod(value, 12) for value in month_indices)
            if (year, index + 1) >= (start_date.year, start_date.month)
        ]
        if today < start_date or not requested:
            return {"months": {}, "status": "before_start"}
        requested_keys = {f"{year:04d}-{month:02d}" for year, month in requested}
        previous_months = {
            key: {**value, "days": [
                row for row in value["days"] if f"{key}-{row['day']:02d}" >= start_date.isoformat()
            ]}
            for key, value in (previous or {}).get("months", {}).items()
            if key in requested_keys
        }
        statuses = {}
        params = {
            "channel": self.config["headers"]["channel"],
            "openid": self.config["headers"]["openid"],
            "guid": self.config["guid"],
            "customerCode": self.config["customercode"],
        }
        try:
            meters = await self.request("calendar_meters", params)
        except WaterError:
            return {"months": previous_months, "status": "unavailable"}
        if not isinstance(meters, list) or not meters:
            return {"months": {}, "status": "no_meter"}
        if len(meters) != 1 or not isinstance(meters[0], str) or not meters[0]:
            return {"months": {}, "status": "unsupported_meter"}

        meter = meters[0]
        if self.calendar_meter != meter:
            previous_months = {}
        self.calendar_meter = meter
        for year, month in requested:
            key = f"{year:04d}-{month:02d}"
            try:
                response = await self.request("calendar", {
                    **params, "waterMeter": meter, "billMonth": f"{year:04d}{month:02d}",
                }, include_metadata=True)
                rows = response.get("data")
                if not isinstance(rows, list):
                    raise WaterError("用水日历响应格式异常")
                days = {}
                for row in rows:
                    if not isinstance(row, dict):
                        continue
                    day = row.get("day")
                    value = number(row.get("waterQuantity"))
                    if type(day) is not int or not 1 <= day <= monthrange(year, month)[1]:
                        continue
                    if value is None or value < 0 or not start_date <= date(year, month, day) <= today:
                        continue
                    ladder = row.get("ladder")
                    days[day] = {"day": day, "quantity": value,
                                 "ladder": ladder if type(ladder) is int else None}
                try:
                    loaded = date.fromisoformat(str(response.get("dataLoadDate")).replace(".", "-")).isoformat()
                except ValueError:
                    loaded = None
                months[key] = {"days": [days[day] for day in sorted(days)], "loaded_date": loaded}
            except WaterError:
                if key in previous_months:
                    months[key] = previous_months[key]
                statuses[key] = "stale" if key in months else "unavailable"
        return {"months": months, "month_status": statuses, "status": "partial" if statuses else "ok"}

    async def _refresh_bills(self):
        headers = self.config["headers"]
        common = {"channel": headers["channel"], "openid": headers["openid"]}
        account = self.config["customercode"]
        billing = {**common, "guid": self.config["guid"]}
        token = await self.request("token", {**common, "customercode": account})
        if not isinstance(token, dict) or not token.get("token"):
            raise WaterAuthError("无法获取户号查询令牌，请重新认证")
        self.ctoken = token["token"]
        latest = await self.request("latest", {
            **billing, "customercodelist": [account],
            "customerType": "details", "isLimitRequest": "1",
        })
        history = await self.request("history", {**billing, "customercode": account, "year": 0})
        if not isinstance(latest, list) or not isinstance(history, list):
            raise WaterError("账单列表格式异常")
        bills = {}
        for row in history:
            if (item := bill(row)) and billing_in_range(item["month"], self.start_date):
                bills[item["month"]] = item
        history_count = len(bills)
        for row in latest:
            if (item := bill(row)) and billing_in_range(item["month"], self.start_date):
                month = item["month"]
                bills[month] = merge_bill(bills.get(month, item), item)
        missing = []
        for month in sorted(bills, reverse=True)[:self.detail_periods]:
            summary = bills[month]
            cached = self.details.get(month)
            if month != max(bills) and cached is not None and cached[0] == summary:
                bills[month] = cached[1]
                continue
            try:
                rows = await self.request("detail", {
                    **billing, "customerCodes": [account],
                    "costdate": int(month.replace("-", "")),
                })
                detail = next((b for row in rows if (b := bill(row)) and b["month"] == month), None)
                if detail is None:
                    raise WaterError("缺少抄表明细")
                merged = merge_bill(summary, detail)
                merged["readings"] = readings_in_range(merged["readings"], self.start_date)
                self.details[month] = (summary, merged)
                bills[month] = merged
            except WaterAuthError:
                raise
            except (WaterError, TypeError):
                missing.append(month)
        data = {
            "bills": [
                {**bills[month], "readings": readings_in_range(bills[month]["readings"], self.start_date)}
                for month in sorted(bills)
            ],
            "partial": bool(missing),
            "history_bill_count": history_count,
        }
        if missing:
            data["missing_detail_months"] = missing
        return data
