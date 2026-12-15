import flet as ft


def build_placeholder(page: ft.Page, title: str) -> ft.Control:
    page.appbar = ft.AppBar(
        title=ft.Text(title, size=20, weight=ft.FontWeight.W_800, color=ft.Colors.PRIMARY),
        center_title=True,
        bgcolor=ft.Colors.SURFACE,
    )
    page.floating_action_button = None
    return ft.SafeArea(
        expand=True,
        content=ft.Container(
            expand=True,
            alignment=ft.Alignment.CENTER,
            content=ft.Text("Próximamente", size=16, color=ft.Colors.ON_SURFACE_VARIANT),
        ),
    )
