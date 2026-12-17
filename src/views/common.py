from datetime import datetime, timedelta, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import flet as ft


def get_argentina_tz():
    try:
        return ZoneInfo("America/Argentina/Buenos_Aires")
    except ZoneInfoNotFoundError:
        return timezone(timedelta(hours=-3))


def soft_shadow() -> ft.BoxShadow:
    return ft.BoxShadow(
        blur_radius=24,
        spread_radius=0,
        color=ft.Colors.with_opacity(0.14, "#3F2F7A"),
        offset=ft.Offset(0, 8),
    )


def format_date(value: str | None) -> str:
    try:
        return datetime.fromisoformat(value).strftime("%d/%m/%Y")
    except (TypeError, ValueError):
        return ""


def format_money(value: float | int | Decimal | None) -> str:
    amount = Decimal(str(value or 0)).quantize(Decimal("0.01"))
    whole, cents = divmod(abs(int(amount * 100)), 100)
    sign = "-" if amount < 0 else ""
    whole_txt = f"{whole:,}".replace(",", ".")
    if cents:
        return f"{sign}${whole_txt},{cents:02d}"
    return f"{sign}${whole_txt}"
