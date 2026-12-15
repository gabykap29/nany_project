from dataclasses import dataclass

import flet as ft

from core.theme import is_dark, toggle_theme
from views.common import soft_shadow

THREADS = 28  # hilos de la franja tejida


@dataclass
class ShoppingList:
    name: str
    market: str
    items: int
    done: int
    estimated: int
    spent: int

    @property
    def status(self) -> str:
        if self.spent == 0:
            return "Pendiente"
        if self.done >= self.items:
            return "Completada"
        return "En curso"

    @property
    def over(self) -> bool:
        return self.spent > self.estimated


# Datos de ejemplo (sintéticos): se reemplazarán con los de la base de datos.
ACTIVE = ShoppingList("Compra semanal", "Supermercado Central", 12, 7, 62000, 48200)
OTHERS = [
    ShoppingList("Frutas y verduras", "Mercado Municipal", 7, 7, 24000, 26500),
    ShoppingList("Limpieza del hogar", "Farmacia y Hogar", 5, 5, 31000, 28900),
    ShoppingList("Cumpleaños", "Supermercado Central", 14, 0, 85000, 0),
    ShoppingList("Desayunos", "Panadería La Espiga", 6, 0, 18000, 0),
]
WEEK_SPENT, WEEK_ESTIMATED = 103600, 118000

FILTERS = ["Todas", "Pendientes", "Completadas"]


def money(value: int) -> str:
    return "$" + f"{value:,}".replace(",", ".")


def weave(estimated: int, spent: int, small: bool = False) -> ft.Control:
    """Franja tejida: el contorno es lo estimado, el relleno lo gastado.
    Lo que pasa del estimado va en rojo."""
    scale = max(estimated, spent, 1)
    est_n = round(estimated / scale * THREADS)
    spent_n = round(spent / scale * THREADS)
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
                    border=ft.Border.all(1.5, ft.Colors.with_opacity(0.55, ft.Colors.ON_PRIMARY_CONTAINER)),
                    border_radius=3,
                )
            )
        else:
            threads.append(ft.Container(expand=True, height=h))
    return ft.Row(spacing=3, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=threads)


def progress_bar(estimated: int, spent: int, over: bool) -> ft.Control:
    scale = max(estimated, spent, 1)
    fill = spent / scale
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


def _hero(lst: ShoppingList) -> ft.Control:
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
                                            ft.Icon(ft.Icons.STOREFRONT_OUTLINED, size=16, color=soft),
                                            ft.Text(lst.market, size=14, color=soft),
                                        ],
                                    ),
                                ],
                            ),
                            weave(lst.estimated, lst.spent),
                            ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                controls=[
                                    _figure("Gastado", money(lst.spent), ft.Colors.TERTIARY if lst.over else fg, soft),
                                    _figure("Estimado", money(lst.estimated), fg, soft, ft.CrossAxisAlignment.END),
                                ],
                            ),
                            ft.Row(
                                controls=[
                                    ft.FilledButton(
                                        "Continuar lista",
                                        icon=ft.Icons.ARROW_FORWARD,
                                        height=52,
                                        expand=True,
                                        style=ft.ButtonStyle(
                                            bgcolor=ft.Colors.ON_PRIMARY_CONTAINER,
                                            color=ft.Colors.SECONDARY,
                                            shape=ft.StadiumBorder(),
                                            text_style=ft.TextStyle(size=16, weight=ft.FontWeight.W_700),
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


def _figure(label, value, color, label_color, align=ft.CrossAxisAlignment.START) -> ft.Control:
    return ft.Column(
        spacing=0,
        horizontal_alignment=align,
        controls=[
            ft.Text(label, size=12, color=label_color),
            ft.Text(value, size=22, weight=ft.FontWeight.W_700, color=color),
        ],
    )


def _list_card(lst: ShoppingList) -> ft.Control:
    if lst.over:
        badge = _pill("Excedida", ft.Colors.with_opacity(0.14, ft.Colors.TERTIARY), ft.Colors.TERTIARY)
    elif lst.status == "Completada":
        badge = _pill("Completada", ft.Colors.PRIMARY_CONTAINER, ft.Colors.ON_PRIMARY_CONTAINER)
    else:
        badge = _pill("Pendiente", ft.Colors.SECONDARY_CONTAINER, ft.Colors.ON_SECONDARY_CONTAINER)
    amount = money(lst.spent) if lst.spent else money(lst.estimated)
    caption = "Gastado" if lst.spent else "Estimado"
    return ft.Container(
        expand=True,
        padding=ft.Padding.all(16),
        border_radius=22,
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOWEST,
        shadow=soft_shadow(),
        ink=True,
        content=ft.Column(
            spacing=10,
            controls=[
                ft.Row(controls=[badge]),
                ft.Column(
                    spacing=2,
                    controls=[
                        ft.Text(lst.name, size=16, weight=ft.FontWeight.W_700, max_lines=2,
                                overflow=ft.TextOverflow.ELLIPSIS),
                        ft.Text(lst.market, size=12, color=ft.Colors.ON_SURFACE_VARIANT, max_lines=1,
                                overflow=ft.TextOverflow.ELLIPSIS),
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


def _grid(lists: list[ShoppingList]) -> ft.Control:
    if not lists:
        return ft.Container(
            padding=ft.Padding.symmetric(vertical=24),
            alignment=ft.Alignment.CENTER,
            content=ft.Text("No hay listas en esta categoría.", color=ft.Colors.ON_SURFACE_VARIANT),
        )
    rows = []
    for i in range(0, len(lists), 2):
        pair = lists[i : i + 2]
        cards = [_list_card(l) for l in pair]
        if len(cards) == 1:
            cards.append(ft.Container(expand=True))
        rows.append(ft.Row(spacing=14, vertical_alignment=ft.CrossAxisAlignment.START, controls=cards))
    return ft.Column(spacing=14, controls=rows)


def _week_summary() -> ft.Control:
    saved = WEEK_ESTIMATED - WEEK_SPENT
    return ft.Container(
        padding=ft.Padding.all(20),
        border_radius=24,
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOWEST,
        shadow=soft_shadow(),
        content=ft.Column(
            spacing=8,
            controls=[
                ft.Text("Gastos de la semana", size=14, color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.END,
                    controls=[
                        ft.Text(money(WEEK_SPENT), size=32, weight=ft.FontWeight.W_700),
                        ft.Text(
                            f"de {money(WEEK_ESTIMATED)}",
                            size=14,
                            color=ft.Colors.ON_SURFACE_VARIANT,
                        ),
                    ],
                ),
                progress_bar(WEEK_ESTIMATED, WEEK_SPENT, saved < 0),
                ft.Text(
                    f"{money(abs(saved))} {'por debajo' if saved >= 0 else 'por encima'} de lo estimado",
                    size=14,
                    weight=ft.FontWeight.W_600,
                    color=ft.Colors.PRIMARY if saved >= 0 else ft.Colors.TERTIARY,
                ),
            ],
        ),
    )


def build_home(page: ft.Page) -> ft.Control:
    """Vista de inicio de APP NANY. Los colores salen del tema, así que
    funciona igual en modo claro y oscuro."""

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
    page.floating_action_button = ft.FloatingActionButton(
        icon=ft.Icons.ADD,
        content=ft.Text("Nueva lista", weight=ft.FontWeight.W_700),
        bgcolor=ft.Colors.PRIMARY,
        foreground_color=ft.Colors.ON_PRIMARY,
        shape=ft.StadiumBorder(),
        width=170,
    )
    page.floating_action_button_location = ft.FloatingActionButtonLocation.CENTER_FLOAT

    selected = {"filter": "Todas"}
    grid_slot = ft.Container()
    chips_row = ft.Row(spacing=8)

    def visible_lists() -> list[ShoppingList]:
        f = selected["filter"]
        if f == "Pendientes":
            return [l for l in OTHERS if l.status != "Completada"]
        if f == "Completadas":
            return [l for l in OTHERS if l.status == "Completada"]
        return OTHERS

    def chip(label: str) -> ft.Control:
        active = selected["filter"] == label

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
            bgcolor=ft.Colors.PRIMARY if active else ft.Colors.SURFACE_CONTAINER_LOWEST,
            border=None if active else ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
            content=ft.Text(
                label,
                size=14,
                weight=ft.FontWeight.W_600,
                color=ft.Colors.ON_PRIMARY if active else ft.Colors.ON_SURFACE_VARIANT,
            ),
        )

    def refresh():
        chips_row.controls = [chip(f) for f in FILTERS]
        grid_slot.content = _grid(visible_lists())
        page.update()

    chips_row.controls = [chip(f) for f in FILTERS]
    grid_slot.content = _grid(visible_lists())

    def pad(content: ft.Control, **kw) -> ft.Control:
        return ft.Container(padding=ft.Padding.symmetric(horizontal=16), content=content, **kw)

    return ft.SafeArea(
        expand=True,
        content=ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            spacing=20,
            controls=[
                pad(_hero(ACTIVE)),
                pad(
                    ft.Column(
                        spacing=12,
                        controls=[
                            ft.Text("Mis listas", size=20, weight=ft.FontWeight.W_700),
                            ft.Row(scroll=ft.ScrollMode.AUTO, controls=[chips_row]),
                        ],
                    )
                ),
                pad(grid_slot),
                pad(_week_summary()),
                ft.Container(height=88),  # espacio para el botón flotante
            ],
        ),
    )
