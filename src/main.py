import flet as ft

from core.theme import apply_theme
from database.db import Database
from services.lists import ServiceLists
from services.market import MarketService
from views.home import build_home
from views.lists import build_lists
from views.markets import build_markets
from views.placeholder import build_placeholder

TABS = [
    ("Inicio", ft.Icons.HOME_OUTLINED, ft.Icons.HOME),
    ("Listas", ft.Icons.LIST_ALT_OUTLINED, ft.Icons.LIST_ALT),
    ("Mercados", ft.Icons.STOREFRONT_OUTLINED, ft.Icons.STOREFRONT),
    ("Gastos", ft.Icons.PAYMENTS_OUTLINED, ft.Icons.PAYMENTS),
]


def main(page: ft.Page):
    page.title = "APP NANY"
    page.padding = 0
    apply_theme(page)

    db = Database()
    market_service = MarketService(db)
    lists_service = ServiceLists(db)
    page.on_disconnect = lambda e: db.close()

    def show(index: int) -> None:
        page.floating_action_button = None
        page.controls.clear()
        if index == 0:
            view = build_home(page)
        elif index == 1:
            view = build_lists(page, lists_service, market_service, go_to_markets)
        elif index == 2:
            view = build_markets(page, market_service)
        else:
            view = build_placeholder(page, TABS[index][0])
        page.add(view)

    def go_to_markets() -> None:
        page.navigation_bar.selected_index = 2
        show(2)

    page.navigation_bar = ft.NavigationBar(
        selected_index=0,
        on_change=lambda e: show(e.control.selected_index),
        destinations=[
            ft.NavigationBarDestination(icon=icon, selected_icon=selected, label=label)
            for label, icon, selected in TABS
        ],
    )
    show(0)


if __name__ == "__main__":
    ft.run(main)
