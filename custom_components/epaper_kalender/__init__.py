"""Kalender als Schwarz-Weiß-Bild für E-Paper-Displays."""

from __future__ import annotations

from datetime import date, timedelta
import os

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError
import homeassistant.helpers.config_validation as cv
from homeassistant.helpers.typing import ConfigType
from homeassistant.util import dt as dt_util

from . import epaper, werte
from .const import DEFAULT_PATH, DEFAULT_VALUES_PATH, DOMAIN, SERVICE_RENDER_IMAGE, SERVICE_RENDER_VALUES

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

RENDER_SCHEMA = vol.Schema({
    vol.Required(ATTR_ENTITY_ID): cv.entity_ids,
    vol.Optional("path", default=DEFAULT_PATH): cv.string,
    vol.Optional("day_offset", default=0): vol.All(vol.Coerce(int), vol.Range(min=-7, max=30)),
    vol.Optional("show_location", default=True): cv.boolean,
    vol.Optional("preview_entity_id", default=[]): cv.entity_ids,
    vol.Optional("preview_days", default=1): vol.All(vol.Coerce(int), vol.Range(min=1, max=14)),
    vol.Optional("upcoming_entity_id", default=[]): cv.entity_ids,
    vol.Optional("upcoming_days", default=0): vol.All(vol.Coerce(int), vol.Range(min=0, max=90)),
    vol.Optional("width", default=272): vol.All(vol.Coerce(int), vol.Range(min=100, max=2000)),
    vol.Optional("height", default=792): vol.All(vol.Coerce(int), vol.Range(min=100, max=2000)),
    vol.Optional("font_scale", default=1.0): vol.All(vol.Coerce(float), vol.Range(min=0.5, max=3)),
    vol.Optional("rotate", default=0): vol.All(vol.Coerce(int), vol.In([0, 90, 180, 270])),
})


def _item(value):
    """Ein Wert: entweder nur die entity_id oder ein Eintrag mit Einstellungen."""
    if isinstance(value, str):
        value = {"entity": value}
    return ITEM_SCHEMA(value)


ITEM_SCHEMA = vol.Schema({
    vol.Required("entity"): cv.entity_id,
    vol.Optional("name"): cv.string,
    vol.Optional("attribute"): cv.string,
    vol.Optional("unit"): vol.Any(cv.string, None),
    vol.Optional("decimals"): vol.All(vol.Coerce(int), vol.Range(min=0, max=4)),
    vol.Optional("invert", default=False): cv.boolean,
    vol.Optional("bar"): cv.boolean,
})

SECTION_SCHEMA = vol.Schema({
    vol.Optional("title", default=""): cv.string,
    vol.Required("items"): vol.All(cv.ensure_list, [_item]),
})

VALUES_SCHEMA = vol.All(
    vol.Schema({
        vol.Optional("title", default="Werte"): cv.string,
        vol.Optional("sections"): vol.All(cv.ensure_list, [SECTION_SCHEMA]),
        vol.Optional(ATTR_ENTITY_ID): cv.entity_ids,
        vol.Optional("path", default=DEFAULT_VALUES_PATH): cv.string,
        vol.Optional("width", default=272): vol.All(vol.Coerce(int), vol.Range(min=100, max=2000)),
        vol.Optional("height", default=792): vol.All(vol.Coerce(int), vol.Range(min=100, max=2000)),
        vol.Optional("font_scale", default=1.0): vol.All(vol.Coerce(float), vol.Range(min=0.5, max=3)),
        vol.Optional("rotate", default=0): vol.All(vol.Coerce(int), vol.In([0, 90, 180, 270])),
    }),
    cv.has_at_least_one_key("sections", ATTR_ENTITY_ID),
)


def _save(img, path: str, rotate: int) -> None:
    if rotate:
        img = img.rotate(-rotate, expand=True)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.tmp"
    img.save(tmp, format="PNG")
    os.replace(tmp, path)  # nie ein halb geschriebenes Bild ausliefern


def _value_row(hass: HomeAssistant, item: dict) -> werte.Wert:
    """Zustand eines Sensors als Zeile für die Werte-Seite."""
    state = hass.states.get(item["entity"])
    name = item.get("name") or (state.attributes.get("friendly_name") if state else None) or item["entity"]
    if state is None:
        return werte.Wert(name, "–")
    raw = state.attributes.get(item["attribute"]) if "attribute" in item else state.state
    unit = item["unit"] if "unit" in item else (
        "" if "attribute" in item else state.attributes.get("unit_of_measurement", "")
    )
    unit = unit or ""
    if raw is None or str(raw) in ("unavailable", "unknown", ""):
        return werte.Wert(name, "–", unit)
    try:
        number = float(raw)
    except (TypeError, ValueError):
        return werte.Wert(name, str(raw))
    if item["invert"]:
        number = -number
    text, shown_unit = werte.format_number(number, unit, item.get("decimals"))
    level = None
    if item.get("bar", unit == "%"):
        level = number / 100 if unit == "%" else None
    return werte.Wert(name, text, shown_unit, level)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Aktion registrieren (unabhängig vom Konfigurationseintrag)."""

    async def fetch(ids: list[str], first: date, days: int) -> dict:
        """Termine mehrerer Kalender: entity_id -> (Anzeigename, Ereignisliste)."""
        if not ids:
            return {}
        begin = dt_util.start_of_local_day(first)
        # 1 s vor Mitternacht enden: sonst zählt HA Termine, die um 0:00 beginnen, noch mit
        stop = dt_util.start_of_local_day(first + timedelta(days=days)) - timedelta(seconds=1)
        response = await hass.services.async_call(
            "calendar", "get_events",
            {ATTR_ENTITY_ID: ids, "start_date_time": begin, "end_date_time": stop},
            blocking=True, return_response=True,
        )
        result = {}
        for eid in ids:
            state = hass.states.get(eid)
            name = state.attributes.get("friendly_name", eid) if state else eid
            result[eid] = (name, (response or {}).get(eid, {}).get("events", []))
        return result

    async def render_image(call: ServiceCall) -> None:
        """Kalenderseite als PNG speichern."""
        path = call.data["path"]
        if not hass.config.is_allowed_path(path):
            raise ServiceValidationError(f"Pfad {path} ist nicht freigegeben (allowlist_external_dirs)")
        now = dt_util.now()
        day = now.date() + timedelta(days=call.data["day_offset"])
        preview_days: int = call.data["preview_days"]
        calendars = await fetch(call.data[ATTR_ENTITY_ID], day, 1)
        preview = await fetch(call.data.get("preview_entity_id", []), day + timedelta(days=1), preview_days)
        upcoming = {}
        if call.data["upcoming_days"]:
            upcoming = await fetch(
                call.data.get("upcoming_entity_id") or call.data[ATTR_ENTITY_ID],
                day + timedelta(days=1 + preview_days), call.data["upcoming_days"],
            )

        def _render_and_save() -> None:
            img = epaper.render_epaper(
                day, calendars, preview, tz=dt_util.get_default_time_zone(),
                preview_days=preview_days, show_location=call.data["show_location"],
                updated=now, width=call.data["width"], height=call.data["height"],
                scale=call.data["font_scale"], upcoming=upcoming,
            )
            _save(img, path, call.data["rotate"])

        await hass.async_add_executor_job(_render_and_save)

    hass.services.async_register(DOMAIN, SERVICE_RENDER_IMAGE, render_image, RENDER_SCHEMA)

    async def render_values(call: ServiceCall) -> None:
        """Seite mit frei gewählten Werten als PNG speichern."""
        path = call.data["path"]
        if not hass.config.is_allowed_path(path):
            raise ServiceValidationError(f"Pfad {path} ist nicht freigegeben (allowlist_external_dirs)")
        sections_cfg = list(call.data.get("sections", []))
        if call.data.get(ATTR_ENTITY_ID):
            sections_cfg.insert(0, {"title": "", "items": [_item(e) for e in call.data[ATTR_ENTITY_ID]]})
        sections = [(sec["title"], [_value_row(hass, it) for it in sec["items"]]) for sec in sections_cfg]
        now = dt_util.now()

        def _render() -> None:
            img = werte.render_values(
                call.data["title"], sections, updated=now,
                width=call.data["width"], height=call.data["height"], scale=call.data["font_scale"],
            )
            _save(img, path, call.data["rotate"])

        await hass.async_add_executor_job(_render)

    hass.services.async_register(DOMAIN, SERVICE_RENDER_VALUES, render_values, VALUES_SCHEMA)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Der Eintrag dient nur dazu, die Integration in der Oberfläche hinzuzufügen."""
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    return True
