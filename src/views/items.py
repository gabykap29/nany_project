import sqlite3
from collections.abc import Callable, Mapping
from decimal import Decimal, InvalidOperation
from typing import Any

import flet as ft

from schemas.items import ItemInsert, ItemUpdate
from services.items import ItemService
from views.common import format_money, soft_shadow
from views.home import weave

FILTERS = ["Todos", "Pendientes", "Comprados"]


def _raw_price(value: float | int | None) -> str:
    if not value:
        return ""
    dec = Decimal(str(value)).quantize(Decimal("0.01"))
    if dec == dec.to_integral_value():
        return str(int(dec))
    return f"{dec:.2f}"


def _parse_price(raw: str | None, allow_empty: bool = False) -> str | None:
    text = (raw or "").replace("$", "").strip()
    if not text:
        return "0" if allow_empty else None
    if "," in text and "." in text:
        text = text.replace(".", "").replace(",", ".")
    elif "," in text:
        text = text.replace(",", ".")
    try:
        dec = Decimal(text)
    except InvalidOperation:
        return None
    if dec < 0:
        return None
    return str(dec.quantize(Decimal("0.01")))


def build_items(
    page: ft.Page,
    lst: sqlite3.Row | Mapping[str, Any],
    items_service: ItemService,
    on_back: Callable[[], None],
) -> ft.Control:
    """Vista de ítems de una lista: resumen tejido, filtros y CRUD con comparación de precios."""

    list_id = int(lst["id"])
    list_name = str(lst["name"])
    market_name = str(lst["market_name"]) if "market_name" in lst.keys() else ""

    selected = {"filter": "Todos"}
    summary_slot = ft.Container()
    chips_slot = ft.Container()
    body = ft.Column(spacing=14)

    def toast(message: str, action: str | None = None, on_action=None) -> None:
        page.show_dialog(
            ft.SnackBar(ft.Text(message), duration=5000, action=action, on_action=on_action)
        )

    # ---------- formulario completo (crear / editar) ----------
    def open_form(item: sqlite3.Row | None = None) -> None:
        editing = item is not None

        name_field = ft.TextField(
            label="Nombre del ítem",
            value=item["name"] if editing else "",
            autofocus=True,
            capitalization=ft.TextCapitalization.SENTENCES,
            max_length=255,
            border_radius=16,
        )
        amount_field = ft.TextField(
            label="Cantidad",
            value=str(item["ammount"]) if editing else "1",
            keyboard_type=ft.KeyboardType.NUMBER,
            border_radius=16,
            expand=1,
        )
        approx_field = ft.TextField(
            label="Precio aproximado",
            value=_raw_price(item["approximate_price"]) if editing else "",
            prefix="$ ",
            keyboard_type=ft.KeyboardType.NUMBER,
            border_radius=16,
            expand=2,
        )
        actual_field = ft.TextField(
            label="Precio real (opcional)",
            value=_raw_price(item["actual_price"]) if editing else "",
            prefix="$ ",
            helper="Déjalo vacío si aún no lo compras",
            keyboard_type=ft.KeyboardType.NUMBER,
            border_radius=16,
        )
        desc_field = ft.TextField(
            label="Descripción o nota (opcional)",
            value=(item["description"] or "") if editing else "",
            capitalization=ft.TextCapitalization.SENTENCES,
            border_radius=16,
        )

        def save(e=None) -> None:
            name = (name_field.value or "").strip()
            if not name:
                name_field.error = "Escribe un nombre"
                name_field.update()
                return
            name_field.error = None

            raw_qty = (amount_field.value or "").strip()
            if not raw_qty.isdigit() or int(raw_qty) < 1:
                amount_field.error = "Mínimo 1"
                amount_field.update()
                return
            amount_field.error = None
            qty = int(raw_qty)

            approx = _parse_price(approx_field.value, allow_empty=True)
            if approx is None:
                approx_field.error = "Monto inválido"
                approx_field.update()
                return
            approx_field.error = None

            actual = _parse_price(actual_field.value, allow_empty=True)
            if actual is None:
                actual_field.error = "Monto inválido"
                actual_field.update()
                return
            actual_field.error = None

            desc = (desc_field.value or "").strip() or None

            if editing:
                items_service.update_item(
                    ItemUpdate(
                        id=item["id"],
                        name=name,
                        ammount=qty,
                        aproximate_price=approx,
                        actual_price=actual,
                        description=desc,
                    )
                )
            else:
                items_service.insert_item(
                    ItemInsert(
                        list_id=list_id,
                        name=name,
                        ammount=qty,
                        aproximate_price=approx,
                        actual_price=actual,
                        description=desc,
                    )
                )

            page.pop_dialog()
            toast("Ítem actualizado" if editing else "Ítem agregado")
            refresh()

        name_field.on_submit = save
        actual_field.on_submit = save
        page.show_dialog(
            ft.BottomSheet(
                scrollable=True,
                content=ft.Container(
                    padding=ft.Padding(left=20, top=20, right=20, bottom=28),
                    content=ft.Column(
                        tight=True,
                        spacing=14,
                        controls=[
                            ft.Text(
                                "Editar ítem" if editing else "Nuevo ítem",
                                size=20,
                                weight=ft.FontWeight.W_700,
                            ),
                            name_field,
                            ft.Row(spacing=12, controls=[amount_field, approx_field]),
                            actual_field,
                            desc_field,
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

    # ---------- edición rápida de precio (una mano en el mercado) ----------
    def open_price_sheet(item: sqlite3.Row, kind: str = "actual") -> None:
        is_actual = kind == "actual"
        current = item["actual_price"] if is_actual else item["approximate_price"]
        approx_ref = float(item["approximate_price"] or 0)

        price_field = ft.TextField(
            label="Precio real unitario" if is_actual else "Precio aproximado unitario",
            value=_raw_price(current) if current else (_raw_price(approx_ref) if is_actual else ""),
            prefix="$ ",
            helper=(
                f"Estimado: {format_money(approx_ref)} c/u"
                if is_actual and approx_ref > 0
                else None
            ),
            autofocus=True,
            keyboard_type=ft.KeyboardType.NUMBER,
            border_radius=16,
        )

        def save_price(e=None) -> None:
            parsed = _parse_price(price_field.value, allow_empty=False)
            if parsed is None:
                price_field.error = "Ingresa un monto válido"
                price_field.update()
                return
            if is_actual:
                items_service.update_price_actual(parsed, item["id"])
            else:
                items_service.update_aproximate_price(parsed, item["id"])
            page.pop_dialog()
            toast("Precio real guardado" if is_actual else "Precio aproximado actualizado")
            refresh()

        def clear_actual(e) -> None:
            items_service.update_price_actual("0", item["id"])
            page.pop_dialog()
            toast(f"«{item['name']}» marcado como pendiente")
            refresh()

        price_field.on_submit = save_price

        controls: list[ft.Control] = [
            ft.Text(
                f"Precio real · {item['name']}" if is_actual else f"Precio aprox. · {item['name']}",
                size=19,
                weight=ft.FontWeight.W_700,
                max_lines=1,
                overflow=ft.TextOverflow.ELLIPSIS,
            ),
            price_field,
        ]
        if is_actual and float(current or 0) > 0:
            controls.append(
                ft.TextButton(
                    "Quitar precio real (marcar pendiente)",
                    icon=ft.Icons.UNDO,
                    on_click=clear_actual,
                )
            )
        controls.append(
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
                        on_click=save_price,
                    ),
                ]
            )
        )

        page.show_dialog(
            ft.BottomSheet(
                scrollable=True,
                content=ft.Container(
                    padding=ft.Padding(left=20, top=20, right=20, bottom=28),
                    content=ft.Column(tight=True, spacing=14, controls=controls),
                ),
            )
        )

    # ---------- cantidad rápida y borrado lógico ----------
    def change_amount(item: sqlite3.Row, delta: int) -> None:
        current = int(item["ammount"] or 1)
        new_qty = max(1, current + delta)
        if new_qty == current:
            return
        items_service.update_ammount(new_qty, item["id"])
        refresh()

    def delete(item: sqlite3.Row) -> None:
        items_service.delete_item(item["id"])
        refresh()

        def undo(e) -> None:
            items_service.restart_item(item["id"])
            refresh()

        toast(f"«{item['name']}» eliminado", "Deshacer", undo)

    # ---------- resumen tejido de la lista ----------
    def summary_card(rows: list[sqlite3.Row]) -> ft.Control:
        total = len(rows)
        done = sum(1 for r in rows if float(r["actual_price"] or 0) > 0)
        estimated = sum(int(r["ammount"] or 0) * float(r["approximate_price"] or 0) for r in rows)
        spent = sum(int(r["ammount"] or 0) * float(r["actual_price"] or 0) for r in rows)
        over = spent > estimated and estimated > 0

        fg = ft.Colors.ON_PRIMARY_CONTAINER
        soft = ft.Colors.with_opacity(0.82, fg)

        return ft.Container(
            border_radius=26,
            padding=ft.Padding.all(18),
            shadow=soft_shadow(),
            gradient=ft.LinearGradient(
                begin=ft.Alignment.TOP_LEFT,
                end=ft.Alignment.BOTTOM_RIGHT,
                colors=[ft.Colors.PRIMARY_CONTAINER, ft.Colors.TERTIARY_CONTAINER],
            ),
            content=ft.Column(
                spacing=12,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Row(
                                spacing=6,
                                controls=[
                                    ft.Icon(ft.Icons.STOREFRONT_OUTLINED, size=16, color=soft),
                                    ft.Text(
                                        market_name or "Lista de compras",
                                        size=13,
                                        weight=ft.FontWeight.W_600,
                                        color=soft,
                                    ),
                                ],
                            ),
                            ft.Text(
                                f"{done} de {total} comprados" if total else "Sin ítems aún",
                                size=13,
                                color=soft,
                            ),
                        ],
                    ),
                    weave(round(estimated), round(spent), small=True),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Column(
                                spacing=0,
                                controls=[
                                    ft.Text("Gastado", size=12, color=soft),
                                    ft.Text(
                                        format_money(spent),
                                        size=22,
                                        weight=ft.FontWeight.W_700,
                                        color=ft.Colors.TERTIARY if over else fg,
                                    ),
                                ],
                            ),
                            ft.Column(
                                spacing=0,
                                horizontal_alignment=ft.CrossAxisAlignment.END,
                                controls=[
                                    ft.Text("Estimado", size=12, color=soft),
                                    ft.Text(
                                        format_money(estimated),
                                        size=22,
                                        weight=ft.FontWeight.W_700,
                                        color=fg,
                                    ),
                                ],
                            ),
                        ],
                    ),
                ],
            ),
        )

    def chip(label: str) -> ft.Control:
        active = selected["filter"] == label

        def on_click(e) -> None:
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

    # ---------- tarjeta de ítem ----------
    def card(item: sqlite3.Row) -> ft.Control:
        qty = max(int(item["ammount"] or 1), 1)
        approx_unit = float(item["approximate_price"] or 0)
        actual_unit = float(item["actual_price"] or 0)
        approx_total = approx_unit * qty
        actual_total = actual_unit * qty
        bought = actual_unit > 0
        over = bought and approx_unit > 0 and actual_unit > approx_unit

        status_box = ft.Container(
            width=44,
            height=44,
            border_radius=14,
            ink=True,
            tooltip="Registrar precio real",
            on_click=lambda e, it=item: open_price_sheet(it, "actual"),
            bgcolor=ft.Colors.PRIMARY_CONTAINER if bought else ft.Colors.SECONDARY_CONTAINER,
            alignment=ft.Alignment.CENTER,
            content=ft.Icon(
                ft.Icons.CHECK_ROUNDED if bought else ft.Icons.SHOPPING_BASKET_OUTLINED,
                color=(
                    ft.Colors.ON_PRIMARY_CONTAINER if bought else ft.Colors.ON_SECONDARY_CONTAINER
                ),
            ),
        )

        title_controls: list[ft.Control] = [
            ft.Text(
                item["name"],
                size=16,
                weight=ft.FontWeight.W_700,
                max_lines=2,
                overflow=ft.TextOverflow.ELLIPSIS,
            )
        ]
        if item["description"]:
            title_controls.append(
                ft.Text(
                    item["description"],
                    size=13,
                    color=ft.Colors.ON_SURFACE_VARIANT,
                    max_lines=2,
                    overflow=ft.TextOverflow.ELLIPSIS,
                )
            )
        if qty > 1 and (approx_unit > 0 or actual_unit > 0):
            unit_note = f"{format_money(approx_unit)} c/u aprox."
            if bought:
                unit_note += f" · {format_money(actual_unit)} c/u real"
            title_controls.append(
                ft.Text(unit_note, size=12, color=ft.Colors.ON_SURFACE_VARIANT)
            )

        stepper = ft.Container(
            height=40,
            border_radius=20,
            bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
            padding=ft.Padding.symmetric(horizontal=4),
            content=ft.Row(
                tight=True,
                spacing=2,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.IconButton(
                        icon=ft.Icons.REMOVE,
                        icon_size=18,
                        tooltip="Restar cantidad",
                        disabled=qty <= 1,
                        on_click=lambda e, it=item: change_amount(it, -1),
                    ),
                    ft.Text(
                        str(qty),
                        size=15,
                        weight=ft.FontWeight.W_700,
                        text_align=ft.TextAlign.CENTER,
                        width=24,
                    ),
                    ft.IconButton(
                        icon=ft.Icons.ADD,
                        icon_size=18,
                        tooltip="Sumar cantidad",
                        on_click=lambda e, it=item: change_amount(it, 1),
                    ),
                ],
            ),
        )

        approx_block = ft.Container(
            ink=True,
            border_radius=12,
            padding=ft.Padding.symmetric(horizontal=8, vertical=4),
            tooltip="Editar precio aproximado",
            on_click=lambda e, it=item: open_price_sheet(it, "approx"),
            content=ft.Column(
                spacing=0,
                horizontal_alignment=ft.CrossAxisAlignment.END,
                controls=[
                    ft.Text("Aprox.", size=11, color=ft.Colors.ON_SURFACE_VARIANT),
                    ft.Text(
                        format_money(approx_total),
                        size=14,
                        weight=ft.FontWeight.W_600,
                        color=ft.Colors.ON_SURFACE_VARIANT,
                    ),
                ],
            ),
        )

        if bought:
            actual_block: ft.Control = ft.Container(
                ink=True,
                border_radius=14,
                padding=ft.Padding.symmetric(horizontal=10, vertical=4),
                tooltip="Editar precio real",
                bgcolor=(
                    ft.Colors.with_opacity(0.14, ft.Colors.TERTIARY)
                    if over
                    else ft.Colors.SECONDARY_CONTAINER
                ),
                on_click=lambda e, it=item: open_price_sheet(it, "actual"),
                content=ft.Column(
                    spacing=0,
                    horizontal_alignment=ft.CrossAxisAlignment.END,
                    controls=[
                        ft.Text(
                            "Excedido" if over else "Real",
                            size=11,
                            weight=ft.FontWeight.W_600,
                            color=ft.Colors.TERTIARY if over else ft.Colors.ON_SECONDARY_CONTAINER,
                        ),
                        ft.Text(
                            format_money(actual_total),
                            size=16,
                            weight=ft.FontWeight.W_700,
                            color=ft.Colors.TERTIARY if over else ft.Colors.ON_SECONDARY_CONTAINER,
                        ),
                    ],
                ),
            )
        else:
            actual_block = ft.Container(
                height=40,
                padding=ft.Padding.symmetric(horizontal=14),
                border_radius=20,
                bgcolor=ft.Colors.SECONDARY_CONTAINER,
                alignment=ft.Alignment.CENTER,
                ink=True,
                on_click=lambda e, it=item: open_price_sheet(it, "actual"),
                content=ft.Row(
                    tight=True,
                    spacing=6,
                    controls=[
                        ft.Icon(
                            ft.Icons.SELL_OUTLINED,
                            size=16,
                            color=ft.Colors.ON_SECONDARY_CONTAINER,
                        ),
                        ft.Text(
                            "Precio real",
                            size=13,
                            weight=ft.FontWeight.W_700,
                            color=ft.Colors.ON_SECONDARY_CONTAINER,
                        ),
                    ],
                ),
            )

        return ft.Container(
            padding=ft.Padding(left=16, top=14, right=8, bottom=14),
            border_radius=22,
            bgcolor=ft.Colors.SURFACE_CONTAINER_LOWEST,
            shadow=soft_shadow(),
            content=ft.Column(
                spacing=12,
                controls=[
                    ft.Row(
                        spacing=12,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            status_box,
                            ft.Column(expand=True, spacing=2, controls=title_controls),
                            ft.PopupMenuButton(
                                tooltip="Opciones",
                                items=[
                                    ft.PopupMenuItem(
                                        content="Precio real",
                                        icon=ft.Icons.SELL_OUTLINED,
                                        on_click=lambda e, it=item: open_price_sheet(it, "actual"),
                                    ),
                                    ft.PopupMenuItem(
                                        content="Precio aproximado",
                                        icon=ft.Icons.CALCULATE_OUTLINED,
                                        on_click=lambda e, it=item: open_price_sheet(it, "approx"),
                                    ),
                                    ft.PopupMenuItem(
                                        content="Editar ítem",
                                        icon=ft.Icons.EDIT_OUTLINED,
                                        on_click=lambda e, it=item: open_form(it),
                                    ),
                                    ft.PopupMenuItem(
                                        content="Eliminar",
                                        icon=ft.Icons.DELETE_OUTLINE,
                                        on_click=lambda e, it=item: delete(it),
                                    ),
                                ],
                            ),
                        ],
                    ),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            stepper,
                            ft.Row(
                                spacing=8,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[approx_block, actual_block],
                            ),
                        ],
                    ),
                ],
            ),
        )

    def empty_state(filtered: bool = False) -> ft.Control:
        if filtered:
            return ft.Container(
                padding=ft.Padding.symmetric(vertical=36, horizontal=24),
                alignment=ft.Alignment.CENTER,
                content=ft.Text(
                    "No hay ítems en este filtro.",
                    size=14,
                    color=ft.Colors.ON_SURFACE_VARIANT,
                    text_align=ft.TextAlign.CENTER,
                ),
            )
        return ft.Container(
            padding=ft.Padding.symmetric(vertical=48, horizontal=24),
            alignment=ft.Alignment.CENTER,
            content=ft.Column(
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=12,
                controls=[
                    ft.Icon(ft.Icons.SHOPPING_BASKET_OUTLINED, size=56, color=ft.Colors.OUTLINE),
                    ft.Text("Esta lista aún no tiene ítems", size=18, weight=ft.FontWeight.W_700),
                    ft.Text(
                        "Agrega productos con su precio aproximado y anota el precio real en el mercado.",
                        size=14,
                        color=ft.Colors.ON_SURFACE_VARIANT,
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.FilledButton(
                        "Agregar ítem",
                        icon=ft.Icons.ADD,
                        height=52,
                        style=ft.ButtonStyle(shape=ft.StadiumBorder()),
                        on_click=lambda e: open_form(),
                    ),
                ],
            ),
        )

    def filter_rows(rows: list[sqlite3.Row]) -> list[sqlite3.Row]:
        f = selected["filter"]
        if f == "Pendientes":
            return [r for r in rows if float(r["actual_price"] or 0) == 0]
        if f == "Comprados":
            return [r for r in rows if float(r["actual_price"] or 0) > 0]
        return rows

    def render() -> None:
        try:
            rows = items_service.get_items(list_id) or []
        except sqlite3.Error:
            summary_slot.content = None
            chips_slot.content = None
            body.controls = [
                ft.Text("No se pudieron cargar los ítems.", color=ft.Colors.TERTIARY)
            ]
            return

        summary_slot.content = summary_card(rows)
        chips_slot.content = (
            ft.Row(scroll=ft.ScrollMode.AUTO, controls=[ft.Row(spacing=8, controls=[chip(f) for f in FILTERS])])
            if rows
            else None
        )
        visible = filter_rows(rows)
        body.controls = [card(r) for r in visible] if visible else [empty_state(filtered=bool(rows))]

    def refresh() -> None:
        render()
        page.update()

    page.appbar = ft.AppBar(
        leading=ft.IconButton(
            icon=ft.Icons.ARROW_BACK,
            tooltip="Volver a listas",
            on_click=lambda e: on_back(),
        ),
        title=ft.Text(
            list_name,
            size=20,
            weight=ft.FontWeight.W_800,
            color=ft.Colors.PRIMARY,
            max_lines=1,
            overflow=ft.TextOverflow.ELLIPSIS,
        ),
        center_title=True,
        bgcolor=ft.Colors.SURFACE,
    )
    page.floating_action_button = ft.FloatingActionButton(
        icon=ft.Icons.ADD,
        content=ft.Text("Nuevo ítem", weight=ft.FontWeight.W_700),
        bgcolor=ft.Colors.PRIMARY,
        foreground_color=ft.Colors.ON_PRIMARY,
        shape=ft.StadiumBorder(),
        width=170,
        on_click=lambda e: open_form(),
    )
    page.floating_action_button_location = ft.FloatingActionButtonLocation.CENTER_FLOAT

    render()

    return ft.SafeArea(
        expand=True,
        content=ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            spacing=16,
            controls=[
                ft.Container(padding=ft.Padding.symmetric(horizontal=16), content=summary_slot),
                ft.Container(padding=ft.Padding.symmetric(horizontal=16), content=chips_slot),
                ft.Container(padding=ft.Padding.symmetric(horizontal=16), content=body),
                ft.Container(height=88),  # espacio para el botón flotante
            ],
        ),
    )
