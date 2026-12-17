import asyncio
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

import flet as ft

from core.theme import is_dark, toggle_theme
from schemas.wheater import WeatherInfo
from services.lists import ServiceLists
from services.wheater import WeatherService
from views.common import format_money, get_argentina_tz, soft_shadow

THREADS = 28  # hilos de la franja tejida
FILTERS = ["Todas", "Pendientes", "Completadas"]
TZ_AR = get_argentina_tz()
_DAYS_ES = ("Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo")
_MONTHS_ES = (
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
)


def greeting_for_hour(hour: int, name: str = "Mariela") -> str:
    """Saludo según la hora del día; después de las 23:00 pregunta si está madrugando."""
    if hour >= 23 or hour < 5:
        return f"¿Madrugando, {name}?"
    if hour < 12:
        return f"Buenos días, {name}"
    if hour < 20:
        return f"Buenas tardes, {name}"
    return f"Buenas noches, {name}"


def _spanish_date(dt: datetime) -> str:
    return f"{_DAYS_ES[dt.weekday()]} {dt.day} de {_MONTHS_ES[dt.month - 1]}"


def _weather_icon(info: WeatherInfo | None, hour: int) -> ft.IconData:
    if info is None:
        return ft.Icons.NIGHTLIGHT_ROUND if (hour >= 20 or hour < 6) else ft.Icons.WB_SUNNY_OUTLINED
    code = info.condition_code
    if code == 1000:
        return ft.Icons.WB_SUNNY_ROUNDED if info.is_day else ft.Icons.NIGHTLIGHT_ROUND
    if code == 1003:
        return ft.Icons.WB_CLOUDY_OUTLINED
    if code in {1006, 1009, 1030, 1135, 1147}:
        return ft.Icons.CLOUD_OUTLINED
    if code in {1087, 1273, 1276, 1279, 1282}:
        return ft.Icons.THUNDERSTORM_OUTLINED
    if code in {1063, 1150, 1153, 1180, 1183, 1186, 1189, 1192, 1195, 1240, 1243, 1246}:
        return ft.Icons.WATER_DROP_OUTLINED
    return ft.Icons.WB_CLOUDY_OUTLINED


def _weather_backdrop(kind: str) -> tuple[list[ft.Control], Callable[[int], None], float]:
    """Crea los controles de fondo animado según el clima ('sunny', 'cloudy', 'rain', 'clear_night')."""
    
    if kind == "sunny":
        anim = ft.Animation(duration=1600, curve=ft.AnimationCurve.EASE_IN_OUT)
        outer = ft.Container(
            right=-24,
            top=-24,
            width=120,
            height=120,
            border_radius=60,
            bgcolor=ft.Colors.with_opacity(0.14, "#FDB813"),
            opacity=0.8,
            animate_size=anim,
            animate_position=anim,
            animate_opacity=anim,
        )
        inner = ft.Container(
            right=4,
            top=4,
            width=64,
            height=64,
            border_radius=32,
            bgcolor=ft.Colors.with_opacity(0.24, "#F59E0B"),
            opacity=0.9,
            animate_size=anim,
            animate_position=anim,
            animate_opacity=anim,
        )

        def step(tick: int) -> None:
            expand = tick % 2 == 1
            outer.width = 140 if expand else 116
            outer.height = 140 if expand else 116
            outer.border_radius = 70 if expand else 58
            outer.right = -34 if expand else -22
            outer.top = -34 if expand else -22
            outer.opacity = 1.0 if expand else 0.72

            inner.width = 58 if expand else 70
            inner.height = 58 if expand else 70
            inner.border_radius = 29 if expand else 35
            inner.right = 7 if expand else 1
            inner.top = 7 if expand else 1
            inner.opacity = 0.75 if expand else 1.0

        return [outer, inner], step, 1.6

    if kind == "clear_night":
        anim = ft.Animation(duration=1400, curve=ft.AnimationCurve.EASE_IN_OUT)
        moon = ft.Container(
            right=-14,
            top=-14,
            width=84,
            height=84,
            border_radius=42,
            bgcolor=ft.Colors.with_opacity(0.14, ft.Colors.PRIMARY),
            opacity=0.85,
            animate_size=anim,
            animate_position=anim,
            animate_opacity=anim,
        )
        stars_pos = [(28, 16), (92, 28), (156, 14), (220, 32)]
        stars = [
            ft.Container(
                left=x,
                top=y,
                width=5,
                height=5,
                border_radius=3,
                bgcolor=ft.Colors.with_opacity(0.45, ft.Colors.PRIMARY),
                opacity=1.0 if i % 2 == 0 else 0.25,
                animate_opacity=anim,
            )
            for i, (x, y) in enumerate(stars_pos)
        ]

        def step(tick: int) -> None:
            expand = tick % 2 == 1
            moon.width = 94 if expand else 82
            moon.height = 94 if expand else 82
            moon.border_radius = 47 if expand else 41
            moon.right = -19 if expand else -13
            moon.top = -19 if expand else -13
            moon.opacity = 1.0 if expand else 0.75
            for i, star in enumerate(stars):
                star.opacity = 0.2 if (tick + i) % 2 == 0 else 0.85

        return [moon, *stars], step, 1.4

    if kind == "rain":
        anim_move = ft.Animation(duration=650, curve=ft.AnimationCurve.LINEAR)
        anim_fade = ft.Animation(duration=220, curve=ft.AnimationCurve.EASE_IN_OUT)
        tint = ft.Container(
            left=0,
            top=0,
            right=0,
            bottom=0,
            bgcolor=ft.Colors.with_opacity(0.05, ft.Colors.PRIMARY),
        )
        x_positions = [26, 74, 122, 174, 224, 272, 318]
        drops = [
            ft.Container(
                left=x,
                top=-16 if i % 2 == 0 else 36,
                width=2.5,
                height=14 if i % 2 == 0 else 11,
                border_radius=2,
                bgcolor=ft.Colors.with_opacity(0.32, ft.Colors.PRIMARY),
                opacity=0.85 if i % 2 == 0 else 0.0,
                animate_position=anim_move,
                animate_opacity=anim_fade,
            )
            for i, x in enumerate(x_positions)
        ]

        def step(tick: int) -> None:
            for i, drop in enumerate(drops):
                phase = (tick + i) % 3
                if phase == 0:
                    drop.opacity = 0.0
                    drop.top = -16
                elif phase == 1:
                    drop.opacity = 0.85
                    drop.top = 48
                else:
                    drop.opacity = 0.0
                    drop.top = 128

        return [tint, *drops], step, 0.55

    # cloudy
    anim = ft.Animation(duration=2600, curve=ft.AnimationCurve.EASE_IN_OUT)
    clouds_spec = [
        (16, -6, 68, 0.10),
        (135, 8, 54, 0.08),
        (240, -10, 76, 0.12),
    ]
    clouds = [
        ft.Container(
            left=x,
            top=y,
            opacity=op,
            animate_position=anim,
            content=ft.Icon(ft.Icons.CLOUD, size=size, color=ft.Colors.PRIMARY),
        )
        for x, y, size, op in clouds_spec
    ]

    def step(tick: int) -> None:
        forward = tick % 2 == 1
        for i, (base_x, _, _, _) in enumerate(clouds_spec):
            shift = 22 if i % 2 == 0 else -18
            clouds[i].left = base_x + (shift if forward else 0)

    return clouds, step, 2.6


def _welcome_card(
    info: WeatherInfo | None,
    now: datetime,
) -> tuple[ft.Container, tuple[Callable[[int], None], float] | None]:
    greeting = greeting_for_hour(now.hour)
    icon_data = _weather_icon(info, now.hour)

    if info is not None:
        subtitle: ft.Control = ft.Row(
            spacing=4,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Icon(ft.Icons.LOCATION_ON_OUTLINED, size=15, color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Text(
                    f"{info.city} · {info.condition_text}"
                    if info.condition_text
                    else info.city,
                    size=13,
                    color=ft.Colors.ON_SURFACE_VARIANT,
                    max_lines=1,
                    overflow=ft.TextOverflow.ELLIPSIS,
                ),
            ],
        )
        badge: ft.Control = ft.Container(
            padding=ft.Padding.symmetric(horizontal=12, vertical=8),
            border_radius=18,
            bgcolor=ft.Colors.SECONDARY_CONTAINER,
            content=ft.Row(
                tight=True,
                spacing=6,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Icon(icon_data, size=22, color=ft.Colors.ON_SECONDARY_CONTAINER),
                    ft.Text(
                        f"{round(info.temp_c)}°C",
                        size=19,
                        weight=ft.FontWeight.W_800,
                        color=ft.Colors.ON_SECONDARY_CONTAINER,
                    ),
                ],
            ),
        )
    else:
        subtitle = ft.Text(
            _spanish_date(now),
            size=13,
            color=ft.Colors.ON_SURFACE_VARIANT,
        )
        badge = ft.Container(
            width=44,
            height=44,
            border_radius=14,
            bgcolor=ft.Colors.SECONDARY_CONTAINER,
            alignment=ft.Alignment.CENTER,
            content=ft.Icon(icon_data, size=22, color=ft.Colors.ON_SECONDARY_CONTAINER),
        )

    card_controls: list[ft.Control] = [
        ft.Row(
            spacing=12,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Column(
                    expand=True,
                    spacing=4,
                    controls=[
                        ft.Text(greeting, size=21, weight=ft.FontWeight.W_800),
                        subtitle,
                    ],
                ),
                badge,
            ],
        )
    ]

    if info is not None:
        def _metric(icon: ft.IconData, label: str) -> ft.Control:
            return ft.Row(
                tight=True,
                spacing=4,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Icon(icon, size=15, color=ft.Colors.ON_SURFACE_VARIANT),
                    ft.Text(label, size=12, weight=ft.FontWeight.W_600, color=ft.Colors.ON_SURFACE_VARIANT),
                ],
            )

        card_controls.append(
            ft.Container(
                padding=ft.Padding.symmetric(horizontal=12, vertical=8),
                border_radius=14,
                bgcolor=ft.Colors.with_opacity(0.75, ft.Colors.SURFACE_CONTAINER_LOW),
                content=ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        _metric(ft.Icons.THERMOSTAT_OUTLINED, f"Sensación {round(info.feelslike_c)}°C"),
                        _metric(ft.Icons.WATER_DROP_OUTLINED, f"Humedad {info.humidity}%"),
                        _metric(ft.Icons.AIR, f"{round(info.wind_kph)} km/h"),
                    ],
                ),
            )
        )

    foreground = ft.Container(
        padding=ft.Padding.all(18),
        content=ft.Column(spacing=12, controls=card_controls),
    )

    if info is not None:
        backdrop_controls, step_fn, interval = _weather_backdrop(info.weather_kind)
        card = ft.Container(
            border_radius=24,
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            bgcolor=ft.Colors.SURFACE_CONTAINER_LOWEST,
            shadow=soft_shadow(),
            content=ft.Stack(controls=[*backdrop_controls, foreground]),
        )
        return card, (step_fn, interval)

    card = ft.Container(
        border_radius=24,
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOWEST,
        shadow=soft_shadow(),
        content=foreground,
    )
    return card, None


@dataclass
class ShoppingList:
    id: int
    name: str
    market: str
    items: int
    done: int
    estimated: float
    spent: float
    row: sqlite3.Row | None = None

    @property
    def status(self) -> str:
        if self.items == 0 or self.done == 0:
            return "Pendiente"
        if self.done >= self.items:
            return "Completada"
        return "En curso"

    @property
    def over(self) -> bool:
        return self.estimated > 0 and self.spent > self.estimated


def _from_row(row: sqlite3.Row) -> ShoppingList:
    return ShoppingList(
        id=int(row["id"]),
        name=str(row["name"]),
        market=str(row["market_name"]),
        items=int(row["total_items"] or 0),
        done=int(row["done_items"] or 0),
        estimated=float(row["estimated_total"] or 0),
        spent=float(row["spent_total"] or 0),
        row=row,
    )


def weave(estimated: int | float, spent: int | float, small: bool = False) -> ft.Control:
    """Franja tejida: el contorno es lo estimado, el relleno lo gastado.
    Lo que pasa del estimado va en rojo."""
    scale = max(float(estimated), float(spent), 1.0)
    est_n = round(float(estimated) / scale * THREADS)
    spent_n = round(float(spent) / scale * THREADS)
    tall, short = (18, 14) if small else (36, 28)
    threads = []
    for i in range(THREADS):
        h = tall if i % 2 == 0 else short
        within = i < est_n
        if i < spent_n:
            color = ft.Colors.ON_PRIMARY_CONTAINER if within else ft.Colors.TERTIARY
            threads.append(ft.Container(expand=True, height=h, bgcolor=color, border_radius=3))
        elif within:
            threads.append(
                ft.Container(
                    expand=True,
                    height=h,
                    border=ft.Border.all(
                        1.5, ft.Colors.with_opacity(0.55, ft.Colors.ON_PRIMARY_CONTAINER)
                    ),
                    border_radius=3,
                )
            )
        else:
            threads.append(ft.Container(expand=True, height=h))
    return ft.Row(spacing=3, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=threads)


def progress_bar(estimated: int | float, spent: int | float, over: bool) -> ft.Control:
    scale = max(float(estimated), float(spent), 1.0)
    fill = float(spent) / scale
    return ft.Container(
        height=8,
        border_radius=4,
        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
        content=ft.Row(
            spacing=0,
            controls=[
                ft.Container(
                    expand=max(int(fill * 100), 0) or None,
                    height=8,
                    border_radius=4,
                    bgcolor=ft.Colors.TERTIARY if over else ft.Colors.PRIMARY,
                ),
                ft.Container(expand=max(int((1 - fill) * 100), 0) or None),
            ],
        ),
    )


def _pill(text: str, bg, fg) -> ft.Control:
    return ft.Container(
        padding=ft.Padding.symmetric(horizontal=10, vertical=4),
        border_radius=20,
        bgcolor=bg,
        content=ft.Text(text, size=11, weight=ft.FontWeight.W_700, color=fg),
    )


def _figure(label, value, color, label_color, align=ft.CrossAxisAlignment.START) -> ft.Control:
    return ft.Column(
        spacing=0,
        horizontal_alignment=align,
        controls=[
            ft.Text(label, size=12, color=label_color),
            ft.Text(value, size=22, weight=ft.FontWeight.W_700, color=color),
        ],
    )


def _hero(
    lst: ShoppingList,
    open_list: Callable[[sqlite3.Row], None] | None = None,
) -> ft.Control:
    fg = ft.Colors.ON_PRIMARY_CONTAINER
    soft = ft.Colors.with_opacity(0.82, fg)
    return ft.Container(
        border_radius=28,
        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        shadow=soft_shadow(),
        gradient=ft.LinearGradient(
            begin=ft.Alignment.TOP_LEFT,
            end=ft.Alignment.BOTTOM_RIGHT,
            colors=[ft.Colors.PRIMARY_CONTAINER, ft.Colors.TERTIARY_CONTAINER],
        ),
        content=ft.Stack(
            controls=[
                ft.Container(
                    right=-24,
                    top=-18,
                    content=ft.Icon(
                        ft.Icons.SHOPPING_BASKET,
                        size=150,
                        color=ft.Colors.with_opacity(0.10, fg),
                    ),
                ),
                ft.Container(
                    padding=ft.Padding.all(20),
                    content=ft.Column(
                        spacing=16,
                        controls=[
                            ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                controls=[
                                    _pill("LISTA ACTIVA", ft.Colors.with_opacity(0.18, fg), fg),
                                    ft.Text(f"{lst.done} de {lst.items} ítems", size=13, color=soft),
                                ],
                            ),
                            ft.Column(
                                spacing=2,
                                controls=[
                                    ft.Text(lst.name, size=26, weight=ft.FontWeight.W_700, color=fg),
                                    ft.Row(
                                        spacing=6,
                                        controls=[
                                            ft.Icon(
                                                ft.Icons.STOREFRONT_OUTLINED, size=16, color=soft
                                            ),
                                            ft.Text(lst.market, size=14, color=soft),
                                        ],
                                    ),
                                ],
                            ),
                            weave(lst.estimated, lst.spent),
                            ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                controls=[
                                    _figure(
                                        "Gastado",
                                        format_money(lst.spent),
                                        ft.Colors.TERTIARY if lst.over else fg,
                                        soft,
                                    ),
                                    _figure(
                                        "Estimado",
                                        format_money(lst.estimated),
                                        fg,
                                        soft,
                                        ft.CrossAxisAlignment.END,
                                    ),
                                ],
                            ),
                            ft.Row(
                                controls=[
                                    ft.FilledButton(
                                        "Continuar lista",
                                        icon=ft.Icons.ARROW_FORWARD,
                                        height=52,
                                        expand=True,
                                        on_click=(
                                            (lambda e: open_list(lst.row))
                                            if open_list is not None and lst.row is not None
                                            else None
                                        ),
                                        style=ft.ButtonStyle(
                                            bgcolor=ft.Colors.ON_PRIMARY_CONTAINER,
                                            color=ft.Colors.SECONDARY,
                                            shape=ft.StadiumBorder(),
                                            text_style=ft.TextStyle(
                                                size=16, weight=ft.FontWeight.W_700
                                            ),
                                        ),
                                    )
                                ]
                            ),
                        ],
                    ),
                ),
            ]
        ),
    )


def _list_card(
    lst: ShoppingList,
    open_list: Callable[[sqlite3.Row], None] | None = None,
) -> ft.Control:
    if lst.over:
        badge = _pill(
            "Excedida", ft.Colors.with_opacity(0.14, ft.Colors.TERTIARY), ft.Colors.TERTIARY
        )
    elif lst.status == "Completada":
        badge = _pill("Completada", ft.Colors.PRIMARY_CONTAINER, ft.Colors.ON_PRIMARY_CONTAINER)
    elif lst.status == "En curso":
        badge = _pill("En curso", ft.Colors.SECONDARY_CONTAINER, ft.Colors.ON_SECONDARY_CONTAINER)
    else:
        badge = _pill("Pendiente", ft.Colors.SECONDARY_CONTAINER, ft.Colors.ON_SECONDARY_CONTAINER)

    amount = format_money(lst.spent) if lst.spent > 0 else format_money(lst.estimated)
    caption = "Gastado" if lst.spent > 0 else "Estimado"
    return ft.Container(
        expand=True,
        padding=ft.Padding.all(16),
        border_radius=22,
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOWEST,
        shadow=soft_shadow(),
        ink=open_list is not None and lst.row is not None,
        on_click=(
            (lambda e, r=lst.row: open_list(r))
            if open_list is not None and lst.row is not None
            else None
        ),
        content=ft.Column(
            spacing=10,
            controls=[
                ft.Row(controls=[badge]),
                ft.Column(
                    spacing=2,
                    controls=[
                        ft.Text(
                            lst.name,
                            size=16,
                            weight=ft.FontWeight.W_700,
                            max_lines=2,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                        ft.Text(
                            lst.market,
                            size=12,
                            color=ft.Colors.ON_SURFACE_VARIANT,
                            max_lines=1,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                    ],
                ),
                progress_bar(lst.estimated, lst.spent, lst.over),
                ft.Column(
                    spacing=0,
                    controls=[
                        ft.Text(caption, size=11, color=ft.Colors.ON_SURFACE_VARIANT),
                        ft.Text(
                            amount,
                            size=18,
                            weight=ft.FontWeight.W_700,
                            color=ft.Colors.TERTIARY if lst.over else ft.Colors.PRIMARY,
                        ),
                    ],
                ),
            ],
        ),
    )


def _grid(
    lists: list[ShoppingList],
    open_list: Callable[[sqlite3.Row], None] | None = None,
) -> ft.Control | None:
    if not lists:
        return None
    rows = []
    for i in range(0, len(lists), 2):
        pair = lists[i : i + 2]
        cards = [_list_card(l, open_list) for l in pair]
        if len(cards) == 1:
            cards.append(ft.Container(expand=True))
        rows.append(
            ft.Row(spacing=14, vertical_alignment=ft.CrossAxisAlignment.START, controls=cards)
        )
    return ft.Column(spacing=14, controls=rows)


def _week_summary(week_spent: float, week_estimated: float) -> ft.Control:
    saved = week_estimated - week_spent
    over = week_estimated > 0 and saved < 0
    controls: list[ft.Control] = [
        ft.Text("Gastos de la semana", size=14, color=ft.Colors.ON_SURFACE_VARIANT),
        ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.END,
            controls=[
                ft.Text(format_money(week_spent), size=32, weight=ft.FontWeight.W_700),
                ft.Text(
                    f"de {format_money(week_estimated)}",
                    size=14,
                    color=ft.Colors.ON_SURFACE_VARIANT,
                )
                if week_estimated > 0
                else ft.Container(),
            ],
        ),
        progress_bar(week_estimated, week_spent, over),
    ]
    if week_estimated > 0:
        controls.append(
            ft.Text(
                f"{format_money(abs(saved))} {'por debajo' if saved >= 0 else 'por encima'} de lo estimado",
                size=14,
                weight=ft.FontWeight.W_600,
                color=ft.Colors.PRIMARY if saved >= 0 else ft.Colors.TERTIARY,
            )
        )
    return ft.Container(
        padding=ft.Padding.all(20),
        border_radius=24,
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOWEST,
        shadow=soft_shadow(),
        content=ft.Column(spacing=8, controls=controls),
    )


def _split_lists(
    all_lists: list[ShoppingList],
) -> tuple[ShoppingList | None, list[ShoppingList]]:
    """Separa la lista activa (priorizando 'En curso' y luego 'Pendiente') del resto."""
    active = next((l for l in all_lists if l.status == "En curso"), None)
    if active is None:
        active = next((l for l in all_lists if l.status == "Pendiente"), None)
    others = [l for l in all_lists if active is None or l.id != active.id]
    return active, others


def build_home(
    page: ft.Page,
    lists_service: ServiceLists | None = None,
    open_list: Callable[[sqlite3.Row], None] | None = None,
    go_to_lists: Callable[[], None] | None = None,
    weather_service: WeatherService | None = None,
    now: datetime | None = None,
) -> ft.Control:
    """Vista de inicio de APP NANY con bienvenida horaria, clima y datos reales."""

    def icon_for_mode() -> ft.IconData:
        return ft.Icons.LIGHT_MODE_OUTLINED if is_dark(page) else ft.Icons.DARK_MODE_OUTLINED

    theme_button = ft.IconButton(icon=icon_for_mode(), tooltip="Cambiar tema", icon_size=26)

    def on_toggle(e: ft.Event[ft.IconButton]):
        toggle_theme(page)
        theme_button.icon = icon_for_mode()
        theme_button.update()

    theme_button.on_click = on_toggle

    page.appbar = ft.AppBar(
        leading=ft.IconButton(icon=ft.Icons.MENU, tooltip="Menú"),
        title=ft.Text("APP NANY", size=20, weight=ft.FontWeight.W_800, color=ft.Colors.PRIMARY),
        center_title=True,
        bgcolor=ft.Colors.SURFACE,
        actions=[theme_button, ft.Container(width=8)],
    )

    all_lists: list[ShoppingList] = []
    week_spent, week_estimated = 0.0, 0.0
    if lists_service is not None:
        try:
            rows = lists_service.get_dashboard_lists() or []
            all_lists = [_from_row(r) for r in rows]
            week_spent, week_estimated = lists_service.get_week_totals()
        except sqlite3.Error:
            all_lists = []
            week_spent, week_estimated = 0.0, 0.0

    active, others = _split_lists(all_lists)

    if all_lists and go_to_lists is not None:
        page.floating_action_button = ft.FloatingActionButton(
            icon=ft.Icons.ADD,
            content=ft.Text("Nueva lista", weight=ft.FontWeight.W_700),
            bgcolor=ft.Colors.PRIMARY,
            foreground_color=ft.Colors.ON_PRIMARY,
            shape=ft.StadiumBorder(),
            width=170,
            on_click=lambda e: go_to_lists(),
        )
        page.floating_action_button_location = ft.FloatingActionButtonLocation.CENTER_FLOAT
    else:
        page.floating_action_button = None

    def pad(content: ft.Control, **kw) -> ft.Control:
        return ft.Container(padding=ft.Padding.symmetric(horizontal=16), content=content, **kw)

    current_dt = now or datetime.now(TZ_AR)
    cached_weather = weather_service.get_cached() if weather_service is not None else None
    initial_card, initial_anim = _welcome_card(cached_weather, current_dt)
    welcome_slot = ft.Container(content=initial_card)

    def start_weather_anim(
        card: ft.Control,
        animator: tuple[Callable[[int], None], float] | None,
    ) -> None:
        if animator is None:
            return
        step_fn, interval = animator

        async def _animate() -> None:
            await asyncio.sleep(0.15)
            tick = 1
            while card.page is not None:
                step_fn(tick)
                tick += 1
                try:
                    card.update()
                except Exception:
                    break
                await asyncio.sleep(interval)

        page.run_task(_animate)

    if initial_anim is not None:
        start_weather_anim(initial_card, initial_anim)

    if weather_service is not None and cached_weather is None:
        def _load_weather() -> None:
            fetched = weather_service.get_current_weather()
            if fetched is not None:
                card, anim = _welcome_card(fetched, current_dt)
                welcome_slot.content = card
                try:
                    page.update()
                except Exception:
                    return
                start_weather_anim(card, anim)

        page.run_thread(_load_weather)

    sections: list[ft.Control] = [pad(welcome_slot)]

    if active is not None:
        sections.append(pad(_hero(active, open_list)))

    if others:
        selected = {"filter": "Todas"}
        grid_slot = ft.Container()
        chips_row = ft.Row(spacing=8)

        def visible_lists() -> list[ShoppingList]:
            f = selected["filter"]
            if f == "Pendientes":
                return [l for l in others if l.status != "Completada"]
            if f == "Completadas":
                return [l for l in others if l.status == "Completada"]
            return others

        def chip(label: str) -> ft.Control:
            is_active = selected["filter"] == label

            def on_click(e):
                selected["filter"] = label
                refresh()

            return ft.Container(
                height=40,
                padding=ft.Padding.symmetric(horizontal=18),
                border_radius=20,
                alignment=ft.Alignment.CENTER,
                ink=True,
                on_click=on_click,
                bgcolor=ft.Colors.PRIMARY if is_active else ft.Colors.SURFACE_CONTAINER_LOWEST,
                border=None if is_active else ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                content=ft.Text(
                    label,
                    size=14,
                    weight=ft.FontWeight.W_600,
                    color=ft.Colors.ON_PRIMARY if is_active else ft.Colors.ON_SURFACE_VARIANT,
                ),
            )

        def refresh():
            chips_row.controls = [chip(f) for f in FILTERS]
            grid_slot.content = _grid(visible_lists(), open_list)
            page.update()

        chips_row.controls = [chip(f) for f in FILTERS]
        grid_slot.content = _grid(visible_lists(), open_list)

        sections.append(
            pad(
                ft.Column(
                    spacing=12,
                    controls=[
                        ft.Text("Mis listas", size=20, weight=ft.FontWeight.W_700),
                        ft.Row(scroll=ft.ScrollMode.AUTO, controls=[chips_row]),
                    ],
                )
            )
        )
        sections.append(pad(grid_slot))

    if week_spent > 0:
        sections.append(pad(_week_summary(week_spent, week_estimated)))

    if sections and page.floating_action_button is not None:
        sections.append(ft.Container(height=88))

    return ft.SafeArea(
        expand=True,
        content=ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            spacing=20,
            controls=sections,
        ),
    )
