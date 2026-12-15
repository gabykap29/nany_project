import flet as ft

# Tejido de mercado en violeta: ciruela profunda, violeta eléctrico y rojo solo para alertas.
# Sin rosado (decisión de la usuaria).
_VIOLET_DEEP = "#3F2F7A"
_VIOLET = "#2F00FF"  # violeta eléctrico de marca
_ALERT_LIGHT = "#C0392B"
_ALERT_DARK = "#FF8A80"
_SOFT_WHITE = "#F3EFFF"

LIGHT_SCHEME = ft.ColorScheme(
    primary=_VIOLET_DEEP,
    on_primary=_SOFT_WHITE,
    primary_container=_VIOLET_DEEP,
    on_primary_container=_SOFT_WHITE,
    secondary=_VIOLET,
    on_secondary="#FFFFFF",
    secondary_container="#E4DEFF",
    on_secondary_container="#1B0070",
    tertiary=_ALERT_LIGHT,
    on_tertiary="#FFFFFF",
    tertiary_container="#5A78F2",
    on_tertiary_container="#FFFFFF",
    surface="#F7F6FC",
    on_surface="#1E1A2B",
    on_surface_variant="#4F4A63",
    outline="#7B7590",
    outline_variant="#D0CAE0",
    surface_container_lowest="#FFFFFF",
    surface_container_low="#EFEBF7",
    surface_container="#E8E3F2",
    surface_container_high="#E0DAEE",
    error="#B3261E",
)

DARK_SCHEME = ft.ColorScheme(
    primary="#C8BDFF",
    on_primary="#2A1B6B",
    primary_container="#3B2D7A",
    on_primary_container="#EFEAFF",
    secondary=_VIOLET,
    on_secondary="#FFFFFF",
    secondary_container="#2A1F66",
    on_secondary_container="#E4DEFF",
    tertiary=_ALERT_DARK,
    on_tertiary="#4A0A05",
    tertiary_container="#3A55B8",
    on_tertiary_container="#F3F5FF",
    surface="#14111F",
    on_surface="#E9E5F5",
    on_surface_variant="#B9B3CE",
    outline="#8A84A3",
    outline_variant="#3A3452",
    surface_container_lowest="#1D1830",
    surface_container_low="#1B1729",
    surface_container="#211D32",
    surface_container_high="#28233B",
    error="#F2B8B5",
)

LIGHT_THEME = ft.Theme(color_scheme=LIGHT_SCHEME, use_material3=True)
DARK_THEME = ft.Theme(color_scheme=DARK_SCHEME, use_material3=True)


def apply_theme(page: ft.Page) -> None:
    """Configura ambos temas; el usuario elige cuál usar (por defecto, el del sistema)."""
    page.theme = LIGHT_THEME
    page.dark_theme = DARK_THEME
    page.theme_mode = ft.ThemeMode.SYSTEM


def is_dark(page: ft.Page) -> bool:
    if page.theme_mode == ft.ThemeMode.SYSTEM:
        return page.platform_brightness == ft.Brightness.DARK
    return page.theme_mode == ft.ThemeMode.DARK


def toggle_theme(page: ft.Page) -> None:
    page.theme_mode = ft.ThemeMode.LIGHT if is_dark(page) else ft.ThemeMode.DARK
    page.update()
