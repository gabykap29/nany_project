import random
import sqlite3
from collections.abc import Callable

import flet as ft

from schemas.lists import InsertLists, RenameList
from services.lists import ServiceLists
from services.market import MarketService
from views.common import format_date, soft_shadow


SHOPPING_ICONS = [
    ft.Icons.SHOPPING_BAG_OUTLINED,
    ft.Icons.SHOPPING_CART_OUTLINED,
    ft.Icons.SHOPPING_BASKET_OUTLINED,
    ft.Icons.LOCAL_GROCERY_STORE_OUTLINED,
    ft.Icons.STOREFRONT_OUTLINED,
    ft.Icons.RECEIPT_LONG_OUTLINED,
    ft.Icons.LOCAL_OFFER_OUTLINED,
    ft.Icons.SELL_OUTLINED,
    ft.Icons.REDEEM_OUTLINED,
    ft.Icons.LOCAL_MALL_OUTLINED,
    ft.Icons.ADD_SHOPPING_CART,
]


def _icon_for(list_id: int) -> ft.IconData:
    """Icono "aleatorio" pero estable: la misma lista siempre muestra el mismo."""
    return random.Random(list_id).choice(SHOPPING_ICONS)


def _items_label(n: int) -> str:
    return "Sin ítems" if n == 0 else ("1 ítem" if n == 1 else f"{n} ítems")


def build_lists(
    page: ft.Page,
    lists_service: ServiceLists,
    market_service: MarketService,
    go_to_markets: Callable[[], None],
    open_list: Callable[[sqlite3.Row], None] | None = None,
    initial_market_id: int | None = None,
) -> ft.Control:
    """CRUD de listas: listar, crear, renombrar y eliminar (con deshacer)."""

    body = ft.Column(spacing=14)

    def toast(message: str, action: str | None = None, on_action=None) -> None:
        page.show_dialog(
            ft.SnackBar(ft.Text(message), duration=5000, action=action, on_action=on_action)
        )

    # ---------- crear / renombrar ----------
    def open_form(lst: sqlite3.Row | None = None, default_market_id: int | None = None) -> None:
        editing = lst is not None
        markets = market_service.get_markets() or []
        if not editing and not markets:
            toast("Primero agrega un mercado", "Ir a Mercados", lambda e: go_to_markets())
            return

        selected_market = str(markets[0]["id"]) if markets else None
        if not editing and default_market_id is not None:
            candidate = str(default_market_id)
            if any(str(m["id"]) == candidate for m in markets):
                selected_market = candidate

        name_field = ft.TextField(
            label="Nombre de la lista",
            value=lst["name"] if editing else "",
            autofocus=True,
            capitalization=ft.TextCapitalization.SENTENCES,
            max_length=255,
            border_radius=16,
        )
        market_field = ft.Dropdown(
            label="Mercado",
            value=selected_market,
            options=[ft.DropdownOption(key=str(m["id"]), text=m["name"]) for m in markets],
            border_radius=16,
            visible=not editing,
        )

        def save(e=None) -> None:
            name = (name_field.value or "").strip()
            if not name:
                name_field.error = "Escribe un nombre"
                name_field.update()
                return
            if editing:
                lists_service.rename_list(RenameList(id=lst["id"], name=name))
            else:
                if not market_field.value:
                    market_field.error = "Elige un mercado"
                    market_field.update()
                    return
                lists_service.insert_list(
                    InsertLists(market_id=int(market_field.value), name=name)
                )
            page.pop_dialog()
            toast("Lista actualizada" if editing else "Lista creada")
            refresh()

        name_field.on_submit = save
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
                                "Renombrar lista" if editing else "Nueva lista",
                                size=20,
                                weight=ft.FontWeight.W_700,
                            ),
                            name_field,
                            market_field,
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

    # ---------- eliminar (borrado lógico, con deshacer) ----------
    def delete(lst: sqlite3.Row) -> None:
        lists_service.delete_list(lst["id"])
        refresh()

        def undo(e) -> None:
            lists_service.restart_list(lst["id"])
            refresh()

        toast(f"«{lst['name']}» eliminada", "Deshacer", undo)

    # ---------- tarjetas ----------
    def card(lst: sqlite3.Row) -> ft.Control:
        menu_items = []
        if open_list is not None:
            menu_items.append(
                ft.PopupMenuItem(
                    content="Ver ítems",
                    icon=ft.Icons.SHOPPING_BASKET_OUTLINED,
                    on_click=lambda e, l=lst: open_list(l),
                )
            )
        menu_items.extend(
            [
                ft.PopupMenuItem(
                    content="Renombrar",
                    icon=ft.Icons.EDIT_OUTLINED,
                    on_click=lambda e, l=lst: open_form(l),
                ),
                ft.PopupMenuItem(
                    content="Eliminar",
                    icon=ft.Icons.DELETE_OUTLINE,
                    on_click=lambda e, l=lst: delete(l),
                ),
            ]
        )

        return ft.Container(
            padding=ft.Padding(left=16, top=14, right=4, bottom=14),
            border_radius=22,
            bgcolor=ft.Colors.SURFACE_CONTAINER_LOWEST,
            shadow=soft_shadow(),
            ink=open_list is not None,
            on_click=(lambda e, l=lst: open_list(l)) if open_list is not None else None,
            content=ft.Row(
                spacing=12,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Container(
                        width=48,
                        height=48,
                        border_radius=16,
                        bgcolor=ft.Colors.SECONDARY_CONTAINER,
                        alignment=ft.Alignment.CENTER,
                        content=ft.Icon(
                            ft.Icons.LIST_ALT_OUTLINED,
                            color=ft.Colors.ON_SECONDARY_CONTAINER,
                        ),
                    ),
                    ft.Column(
                        expand=True,
                        spacing=2,
                        controls=[
                            ft.Text(
                                lst["name"],
                                size=16,
                                weight=ft.FontWeight.W_700,
                                max_lines=1,
                                overflow=ft.TextOverflow.ELLIPSIS,
                            ),
                            ft.Text(
                                f"{lst['market_name']} · {_items_label(lst['total_items'])}",
                                size=13,
                                color=ft.Colors.ON_SURFACE_VARIANT,
                                max_lines=2,
                                overflow=ft.TextOverflow.ELLIPSIS,
                            ),
                            ft.Text(
                                f"Creada el {format_date(lst['created_at'])}",
                                size=12,
                                color=ft.Colors.ON_SURFACE_VARIANT,
                            ),
                        ],
                    ),
                    # Icono decorativo de fondo: tiene su propio espacio, no tapa el texto.
                    ft.Icon(
                        _icon_for(lst["id"]),
                        size=44,
                        color=ft.Colors.with_opacity(0.13, ft.Colors.ON_SURFACE),
                    ),
                    ft.PopupMenuButton(
                        tooltip="Opciones",
                        items=menu_items,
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
                    ft.Icon(ft.Icons.LIST_ALT_OUTLINED, size=56, color=ft.Colors.OUTLINE),
                    ft.Text("Aún no tienes listas", size=18, weight=ft.FontWeight.W_700),
                    ft.Text(
                        "Crea una lista para empezar a organizar tu próxima compra.",
                        size=14,
                        color=ft.Colors.ON_SURFACE_VARIANT,
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.FilledButton(
                        "Crear lista",
                        icon=ft.Icons.ADD,
                        height=52,
                        style=ft.ButtonStyle(shape=ft.StadiumBorder()),
                        on_click=lambda e: open_form(),
                    ),
                ],
            ),
        )

    def load_controls() -> list[ft.Control]:
        try:
            rows = lists_service.get_lists() or []
        except sqlite3.Error:
            return [ft.Text("No se pudieron cargar las listas.", color=ft.Colors.TERTIARY)]
        return [card(r) for r in rows] if rows else [empty_state()]

    def refresh() -> None:
        body.controls = load_controls()
        page.update()

    page.appbar = ft.AppBar(
        title=ft.Text("Listas", size=20, weight=ft.FontWeight.W_800, color=ft.Colors.PRIMARY),
        center_title=True,
        bgcolor=ft.Colors.SURFACE,
    )
    page.floating_action_button = ft.FloatingActionButton(
        icon=ft.Icons.ADD,
        content=ft.Text("Nueva lista", weight=ft.FontWeight.W_700),
        bgcolor=ft.Colors.PRIMARY,
        foreground_color=ft.Colors.ON_PRIMARY,
        shape=ft.StadiumBorder(),
        width=170,
        on_click=lambda e: open_form(),
    )
    page.floating_action_button_location = ft.FloatingActionButtonLocation.CENTER_FLOAT

    body.controls = load_controls()

    if initial_market_id is not None:
        open_form(default_market_id=initial_market_id)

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
