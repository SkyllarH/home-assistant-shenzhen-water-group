"""Configure or reconnect a Shenzhen Water account."""

from datetime import date
import hashlib
import math

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    DateSelector,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import SESSION_FIELDS, WaterAuthError, WaterClient, WaterError, configuration
from .const import (
    BILLING_START_DATE,
    STARTING_METER_READING,
    DEFAULT_DETAIL_PERIODS,
    DEFAULT_IMPORT_HISTORY,
    DEFAULT_REFRESH_HOURS,
    DETAIL_PERIODS,
    DOMAIN,
    ENABLE_METER,
    IMPORT_DAILY,
    IMPORT_HISTORY,
    REFRESH_HOURS,
    SESSION_TOOL_URL,
)


def parse_tracking_options(user_input):
    """Validate optional settings without losing an explicit zero reading."""
    options = dict(user_input)
    errors = {}
    for key in (BILLING_START_DATE, STARTING_METER_READING):
        value = options.pop(key, "").strip()
        if not value:
            continue
        try:
            if key == BILLING_START_DATE:
                options[key] = date.fromisoformat(value).isoformat()
            else:
                reading = float(value)
                if not math.isfinite(reading) or reading < 0:
                    raise ValueError
                options[key] = reading
        except ValueError:
            errors[key] = "invalid_start_date" if key == BILLING_START_DATE else "invalid_baseline"
    return options, errors


def tracking_schema(values):
    return {
        vol.Optional(BILLING_START_DATE): DateSelector(),
        vol.Optional(STARTING_METER_READING, default=str(values.get(STARTING_METER_READING, ""))): TextSelector(),
    }


class WaterConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1
    MINOR_VERSION = 3

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return WaterOptionsFlow()

    async def async_step_user(self, user_input=None):
        return await self._async_session_form("user", user_input)

    async def async_step_reauth(self, entry_data):
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None):
        return await self._async_session_form("reauth_confirm", user_input)

    async def async_step_reconfigure(self, user_input=None):
        return await self._async_session_form("reconfigure", user_input)

    async def _async_session_form(self, step, user_input):
        errors = {}
        options = {}
        if user_input is not None and step == "user":
            options, errors = parse_tracking_options(user_input)
            for key in SESSION_FIELDS:
                options.pop(key, None)
        if user_input is not None and not errors:
            try:
                config = configuration(user_input)
            except WaterError:
                errors["base"] = "invalid_session"
            else:
                account = config["customercode"]
                identity = hashlib.sha256(account.encode()).hexdigest()
                await self.async_set_unique_id(identity, raise_on_progress=step == "user")
                if step != "user":
                    self._abort_if_unique_id_mismatch()
                client = WaterClient(async_get_clientsession(self.hass), config)
                client.detail_periods = 0
                try:
                    await client.refresh()
                except WaterAuthError:
                    errors["base"] = "invalid_auth"
                except WaterError:
                    errors["base"] = "cannot_connect"
                else:
                    if step == "reauth_confirm":
                        return self.async_update_reload_and_abort(
                            self._get_reauth_entry(), data=client.config
                        )
                    if step == "reconfigure":
                        return self.async_update_reload_and_abort(
                            self._get_reconfigure_entry(), data=client.config
                        )
                    self._abort_if_unique_id_configured()
                    return self.async_create_entry(title="深圳水务", data=client.config, options=options)
        tracking = user_input or {}
        schema = {vol.Required(field): TextSelector() for field in SESSION_FIELDS}
        schema[vol.Required("utoken")] = TextSelector(
            TextSelectorConfig(type=TextSelectorType.PASSWORD)
        )
        if step == "user":
            schema.update(tracking_schema(tracking))
            suggested = {"channel": "wxxcx"}
        else:
            entry = self._get_reauth_entry() if step == "reauth_confirm" else self._get_reconfigure_entry()
            suggested = {**entry.data.get("headers", {}), **entry.data}
            if "templates" in entry.data:
                suggested["customercode"] = entry.data["templates"].get("token", {}).get("customercode")
        suggested.update(tracking)
        suggested = {
            key: str(value) for key, value in suggested.items()
            if key in (*SESSION_FIELDS, BILLING_START_DATE) and key != "utoken" and value
        }
        return self.async_show_form(
            step_id=step,
            description_placeholders={"session_tool_url": SESSION_TOOL_URL},
            data_schema=self.add_suggested_values_to_schema(vol.Schema(schema), suggested),
            errors=errors,
        )


class WaterOptionsFlow(config_entries.OptionsFlowWithReload):
    async def async_step_init(self, user_input=None):
        errors = {}
        options = self.config_entry.options if user_input is None else user_input
        if user_input is not None:
            parsed, errors = parse_tracking_options(user_input)
            if not errors:
                return self.async_create_entry(data=parsed)
        schema = vol.Schema({
            vol.Required(REFRESH_HOURS, default=options.get(REFRESH_HOURS, DEFAULT_REFRESH_HOURS)):
                vol.All(int, vol.Range(min=1, max=168)),
            vol.Required(DETAIL_PERIODS, default=options.get(DETAIL_PERIODS, DEFAULT_DETAIL_PERIODS)):
                vol.All(int, vol.Range(min=1, max=60)),
            vol.Required(ENABLE_METER, default=options.get(ENABLE_METER, False)): bool,
            vol.Required(IMPORT_DAILY, default=options.get(IMPORT_DAILY, False)): bool,
            vol.Required(IMPORT_HISTORY, default=options.get(IMPORT_HISTORY, DEFAULT_IMPORT_HISTORY)): bool,
            **tracking_schema(options),
        })
        suggested = {BILLING_START_DATE: options[BILLING_START_DATE]} if options.get(BILLING_START_DATE) else {}
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(schema, suggested),
            errors=errors,
        )
