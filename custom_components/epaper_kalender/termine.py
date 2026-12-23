"""Termine aufbereiten (ohne Home-Assistant-Abhängigkeit)."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from pathlib import Path

from PIL import ImageFont

FONT_DIR = Path(__file__).parent / "fonts"

WOCHENTAGE = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]
MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli",
          "August", "September", "Oktober", "November", "Dezember"]


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    try:
        return ImageFont.truetype(str(FONT_DIR / name), size)
    except OSError:
        return ImageFont.load_default(size)


KURZTAGE = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]


def _parse(value: str, tz=None) -> tuple[datetime | date, bool]:
    if len(value) == 10:
        return date.fromisoformat(value), True
    dt = datetime.fromisoformat(value)
    if tz is not None and dt.tzinfo is not None:
        dt = dt.astimezone(tz)  # immer in Ortszeit rechnen
    return dt, False


def _short(d: date) -> str:
    return f"{KURZTAGE[d.weekday()]} {d.day:02d}.{d.month:02d}."


def _entries(day: date, calendars: dict[str, tuple[str, list[dict]]], show_location: bool,
             show_source: bool, tz, always_date: bool = False) -> list[tuple[tuple, str, str, str]]:
    entries = []
    for name, events in calendars.values():
        for ev in events:
            start, all_day = _parse(ev["start"], tz)
            end, _ = _parse(ev.get("end", ev["start"]), tz)
            if all_day:
                last = end - timedelta(days=1) if end > start else start  # Ende ist exklusiv
                if start == day and last == day and not always_date:
                    when = "ganztägig"
                elif start == last:
                    when = f"{_short(start)} ganztägig"
                else:
                    when = f"{_short(start)}–{_short(last)}"
                key = (max(start, day), -1)
            else:
                sd, ed = start.date(), end.date()
                if sd == day and ed == day and not always_date:
                    when = f"{start:%H:%M}–{end:%H:%M}"
                elif sd < day:
                    when = f"bis {_short(ed) + ' ' if ed != day else ''}{end:%H:%M}"
                else:
                    when = f"{_short(sd)} {start:%H:%M}–{end:%H:%M}"
                key = (max(sd, day), start.hour * 60 + start.minute if sd >= day else 0)
            title = (ev.get("summary") or "(ohne Titel)").strip()
            location = (ev.get("location") or "").strip()
            if location and title.endswith(f" / {location}"):
                title = title[: -len(location) - 3].rstrip()  # "… / Ort" am Titelende kürzen
            extra = []
            if show_location and location:
                extra.append(location)
            if show_source:
                extra.append(f"[{name}]")
            if all_day and title.startswith("★") and start == last:
                # Geburtstag: eine fette Zeile, bei anderen Tagen mit Datum davor
                if when != "ganztägig":
                    title = f"{_short(start)}  {title}"
                when, extra = "", []
            entries.append((key, when, title, " · ".join(extra)))
    entries.sort(key=lambda e: e[0])
    return entries
