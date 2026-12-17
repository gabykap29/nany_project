import sqlite3
from collections.abc import Callable

import flet as ft

from schemas.market import InsertMarket, UpdateMarket
from services.market import MarketService
from views.common import format_date, soft_shadow


def _lists_label(n: int) -> str:
    return "Sin listas" if n == 0 else ("1 lista" if n == 1 else f"{n} listas")


def build_markets(
    page: ft.Page,
    service: MarketService,
    on_market_created: Callable[[int], None] | None = None,
) -> ft.Control:
    """CRUD de mercados: listar, crear, editar y eliminar."""

    body = ft.Column(spacing=14)

    def toast(message: str) -> None:
        page.show_dialog(ft.SnackBar(ft.Text(message), duration=3000))

    # ---------- crear / editar ----------
    def open_form(market: sqlite3.Row | None = None) -> None:
        editing = market is not None
        field = ft.TextField(
            label="Nombre del mercado",
            value=market["name"] if editing else "",
            autofocus=True,
            capitalization=ft.TextCapitalization.WORDS,
            max_length=255,
            border_radius=16,
        )

        def save(e=None) -> None:
            name = (field.value or "").strip()
            if not name:
                field.error = "Escribe un nombre"
                field.update()
                return
            try:
                if editing:
                    service.edit_market(UpdateMarket(id=market["id"], name=name))
                    created_id = None
                else:
                    created_id = service.create_market(InsertMarket(name=name))
            except sqlite3.IntegrityError:
                field.error = "Ya existe un mercado con ese nombre"
                field.update()
                return
            page.pop_dialog()
            if not editing and on_market_created is not None and created_id is not None:
                on_market_created(created_id)
                return
            toast("Mercado actualizado" if editing else "Mercado creado")
            refresh()

        field.on_submit = save
        page.show_dialog(
            ft.BottomSheet(
                scrollable=True,
                content=ft.Container(
                    padding=ft.Padding(left=20, top=20, right=20, bottom=28),
                    content=ft.Column(
                        tight=True,
                        spacing=16,
                        controls=[
                            ft.Text(
                                "Editar mercado" if editing else "Nuevo mercado",
                                size=20,
                                weight=ft.FontWeight.W_700,
                            ),
                            field,
                            ft.Row(
                                controls=[
                                    ft.OutlinedButton(
                                        "Cancelar",
                                        height=52,
                                        expand=True,
                                        style=ft.ButtonStyle(shape=ft.StadiumBorder()),
                                        on_click=lambda e: page.pop_dialog(),
                                    ),
                                    ft.FilledButton(
                                        "Guardar",
                                        height=52,
                                        expand=True,
                                        style=ft.ButtonStyle(shape=ft.StadiumBorder()),
                                        on_click=save,
                                    ),
                                ]
                            ),
                        ],
                    ),
                ),
            )
        )

    # ---------- eliminar ----------
    def confirm_delete(market: sqlite3.Row) -> None:
        total = market["list_total"]
        detail = (
            f"También se borrarán sus {total} listas y los ítems de cada una."
            if total > 1
            else "También se borrará su lista y los ítems que contiene."
            if total == 1
            else "Esta acción no se puede deshacer."
        )

        def delete(e) -> None:
            service.delete_market(market["id"])
            page.pop_dialog()
            toast(f"«{market['name']}» eliminado")
            refresh()

        page.show_dialog(
            ft.AlertDialog(
                title=ft.Text(f"¿Eliminar «{market['name']}»?"),
                content=ft.Text(detail),
                actions=[
                    ft.TextButton("Cancelar", on_click=lambda e: page.pop_dialog()),
                    ft.TextButton(
                        "Eliminar",
                        style=ft.ButtonStyle(color=ft.Colors.TERTIARY),
                        on_click=delete,
                    ),
                ],
            )
        )

    # ---------- lista ----------
    def card(market: sqlite3.Row) -> ft.Control:
        def on_menu(action):
            return lambda e: open_form(market) if action == "edit" else confirm_delete(market)

        return ft.Container(
            padding=ft.Padding(left=16, top=14, right=4, bottom=14),
            border_radius=22,
            bgcolor=ft.Colors.SURFACE_CONTAINER_LOWEST,
            shadow=soft_shadow(),
            content=ft.Row(
                spacing=14,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Container(
                        width=48,
                        height=48,
                        border_radius=16,
                        bgcolor=ft.Colors.SECONDARY_CONTAINER,
                        alignment=ft.Alignment.CENTER,
                        content=ft.Icon(ft.Icons.STOREFRONT_OUTLINED, color=ft.Colors.ON_SECONDARY_CONTAINER),
                    ),
                    ft.Column(
                        expand=True,
                        spacing=2,
                        controls=[
                            ft.Text(
                                market["name"],
                                size=16,
                                weight=ft.FontWeight.W_700,
                                max_lines=1,
                                overflow=ft.TextOverflow.ELLIPSIS,
                            ),
                            ft.Text(
                                f"{_lists_label(market['list_total'])} · creado el {format_date(market['created_at'])}",
                                size=12,
                                color=ft.Colors.ON_SURFACE_VARIANT,
                                max_lines=1,
                                overflow=ft.TextOverflow.ELLIPSIS,
                            ),
                        ],
                    ),
                    ft.PopupMenuButton(
                        tooltip="Opciones",
                        items=[
                            ft.PopupMenuItem(
                                content="Editar", icon=ft.Icons.EDIT_OUTLINED, on_click=on_menu("edit")
                            ),
                            ft.PopupMenuItem(
                                content="Eliminar", icon=ft.Icons.DELETE_OUTLINE, on_click=on_menu("delete")
                            ),
                        ],
                    ),
                ],
            ),
        )

    def empty_state() -> ft.Control:
        return ft.Container(
            padding=ft.Padding.symmetric(vertical=56, horizontal=24),
            alignment=ft.Alignment.CENTER,
            content=ft.Column(
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=12,
                controls=[
                    ft.Icon(ft.Icons.STOREFRONT_OUTLINED, size=56, color=ft.Colors.OUTLINE),
                    ft.Text("Aún no tienes mercados", size=18, weight=ft.FontWeight.W_700),
                    ft.Text(
                        "Agrega la tienda o el mercado donde compras para organizar tus listas.",
                        size=14,
                        color=ft.Colors.ON_SURFACE_VARIANT,
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.FilledButton(
                        "Agregar mercado",
                        icon=ft.Icons.ADD,
                        height=52,
                        style=ft.ButtonStyle(shape=ft.StadiumBorder()),
                        on_click=lambda e: open_form(),
                    ),
                ],
            ),
        )

    def refresh() -> None:
        try:
            markets = service.get_markets() or []
        except sqlite3.Error:
            body.controls = [
                ft.Text("No se pudieron cargar los mercados.", color=ft.Colors.TERTIARY)
            ]
            page.update()
            return
        body.controls = [card(m) for m in markets] if markets else [empty_state()]
        page.update()

    page.appbar = ft.AppBar(
        title=ft.Text("Mercados", size=20, weight=ft.FontWeight.W_800, color=ft.Colors.PRIMARY),
        center_title=True,
        bgcolor=ft.Colors.SURFACE,
    )
    page.floating_action_button = ft.FloatingActionButton(
        icon=ft.Icons.ADD,
        content=ft.Text("Nuevo mercado", weight=ft.FontWeight.W_700),
        bgcolor=ft.Colors.PRIMARY,
        foreground_color=ft.Colors.ON_PRIMARY,
        shape=ft.StadiumBorder(),
        width=190,
        on_click=lambda e: open_form(),
    )
    page.floating_action_button_location = ft.FloatingActionButtonLocation.CENTER_FLOAT

    # La primera carga se hace al montar para que page.update() tenga la vista ya puesta.
    try:
        initial = service.get_markets() or []
        body.controls = [card(m) for m in initial] if initial else [empty_state()]
    except sqlite3.Error:
        body.controls = [ft.Text("No se pudieron cargar los mercados.", color=ft.Colors.TERTIARY)]

    return ft.SafeArea(
        expand=True,
        content=ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            controls=[
                ft.Container(padding=ft.Padding.symmetric(horizontal=16), content=body),
                ft.Container(height=88),  # espacio para el botón flotante
            ],
        ),
    )
