"""Werte-Seite für E-Paper-Anzeigen: frei gewählte Sensoren groß und gut lesbar."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from PIL import Image, ImageDraw

from .termine import WOCHENTAGE, _font

MARGIN = 10


@dataclass
class Wert:
    """Eine Zeile: Name, fertig formatierter Wert, Einheit, optional Füllstand 0..1."""

    name: str
    value: str
    unit: str = ""
    level: float | None = None


def format_number(value: float, unit: str, decimals: int | None) -> tuple[str, str]:
    """Zahl mit deutschem Komma; Watt ab 1000 als kW."""
    if unit == "W" and decimals is None and abs(value) >= 1000:
        value, unit, decimals = value / 1000, "kW", 2
    if decimals is None:
        if unit in ("W", "%", "Wh"):
            decimals = 0
        elif unit in ("kWh", "kW"):
            decimals = 2 if abs(value) < 10 else 1
        elif unit == "€":
            decimals = 2
        elif unit == "°C":
            decimals = 1
        else:
            decimals = 0 if float(value).is_integer() else 1
    text = f"{value:,.{decimals}f}".replace(",", " ").replace(".", ",").replace(" ", ".")
    if text.lstrip("-").strip("0,") == "":
        text = text.lstrip("-")
    return text.replace("-", "−"), unit  # echtes Minuszeichen


def _fit(draw: ImageDraw.ImageDraw, text: str, font, width: int) -> str:
    if draw.textlength(text, font=font) <= width:
        return text
    while len(text) > 1 and draw.textlength(text + "…", font=font) > width:
        text = text[:-1]
    return text + "…"


def render_values(
    title: str,
    sections: list[tuple[str, list[Wert]]],
    *,
    updated: datetime | None = None,
    width: int = 272,
    height: int = 792,
    scale: float = 1.0,
) -> Image.Image:
    """Zeichnet Überschrift, Abschnittsbalken und je Wert Name (klein) und Zahl (groß)."""
    f_head = _font(round(30 * scale), True)
    f_date = _font(round(17 * scale))
    f_small = _font(round(14 * scale))
    f_bar = _font(round(16 * scale), True)
    f_name = _font(round(16 * scale))
    f_value = _font(round(34 * scale), True)
    f_unit = _font(round(18 * scale))
    gap = round(8 * scale)
    inner = width - 2 * MARGIN

    img = Image.new("1", (width, height), 1)
    d = ImageDraw.Draw(img)

    y = MARGIN
    d.text((MARGIN, y), _fit(d, title, f_head, inner), font=f_head, fill=0)
    y += round(36 * scale)
    if updated:
        stamp = f"{updated:%H:%M}"
        stamp_w = d.textlength(stamp, font=f_small) + round(8 * scale)
        day = f"{WOCHENTAGE[updated.weekday()]}, {updated.day}.{updated.month}."
        d.text((MARGIN, y), _fit(d, day, f_date, inner - stamp_w), font=f_date, fill=0)
        d.text((width - MARGIN, y + round(2 * scale)), stamp, font=f_small, fill=0, anchor="ra")
    y += round(30 * scale)

    footer = round(14 * scale)
    for section_title, rows in sections:
        bar_h = round(24 * scale)
        if section_title:
            if y + bar_h + gap > height - footer:
                break
            d.rectangle((MARGIN, y, width - MARGIN, y + bar_h), fill=0)
            d.text((MARGIN + 8, y + bar_h // 2), _fit(d, section_title, f_bar, inner - 16),
                   font=f_bar, fill=1, anchor="lm")
            y += bar_h + gap
        for row in rows:
            row_h = round(62 * scale) + (round(14 * scale) if row.level is not None else 0)
            if y + row_h > height - footer:
                break
            d.text((MARGIN, y), _fit(d, row.name, f_name, inner), font=f_name, fill=0)
            base = y + round(56 * scale)  # Grundlinie der großen Zahl
            unit_w = d.textlength(row.unit, font=f_unit) + (round(5 * scale) if row.unit else 0)
            value = _fit(d, row.value, f_value, inner - unit_w)
            right = width - MARGIN
            if row.unit:
                d.text((right, base), row.unit, font=f_unit, fill=0, anchor="rs")
            d.text((right - unit_w, base), value, font=f_value, fill=0, anchor="rs")
            y = base + round(6 * scale)
            if row.level is not None:  # Füllstand, z. B. Akku
                h = round(10 * scale)
                d.rectangle((MARGIN, y, width - MARGIN, y + h), outline=0, width=1)
                fill = round((inner - 4) * max(0.0, min(1.0, row.level)))
                if fill > 0:
                    d.rectangle((MARGIN + 2, y + 2, MARGIN + 2 + fill, y + h - 2), fill=0)
                y += h + round(4 * scale)
            d.line((MARGIN, y + gap // 2, width - MARGIN, y + gap // 2), fill=0, width=1)
            y += gap
        y += round(6 * scale)

    d.line((MARGIN, height - 8, width - MARGIN, height - 8), fill=0, width=1)
    return img
