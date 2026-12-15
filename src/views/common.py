from datetime import datetime

import flet as ft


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
