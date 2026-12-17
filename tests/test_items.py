from datetime import datetime
from unittest.mock import MagicMock

import flet as ft
import requests

from database.db import Database
from schemas.items import ItemInsert, ItemUpdate
from schemas.lists import InsertLists
from schemas.market import InsertMarket
from schemas.wheater import WeatherInfo
from services.items import ItemService
from services.lists import ServiceLists
from services.market import MarketService
from services.wheater import WeatherService
from views.common import format_money
from views.home import TZ_AR, _weather_backdrop, build_home, greeting_for_hour
from views.items import _parse_price, build_items
from views.lists import build_lists
from views.markets import build_markets


def _make_db(tmp_path, monkeypatch) -> Database:
    monkeypatch.setattr("database.db.BASE_PATH", str(tmp_path / "test_products.db"))
    return Database()


def test_item_service_crud(tmp_path, monkeypatch):
    db = _make_db(tmp_path, monkeypatch)
    try:
        market_id = MarketService(db).create_market(InsertMarket(name="Super Central"))
        list_id = ServiceLists(db).insert_list(
            InsertLists(market_id=market_id, name="Compra semanal")
        )
        items = ItemService(db)

        item_id = items.insert_item(
            ItemInsert(
                list_id=list_id,
                name="  Leche entera  ",
                ammount=2,
                aproximate_price="1450.50",
                actual_price=None,
                description="1 litro",
            )
        )
        assert item_id is not None

        rows = items.get_items(list_id)
        assert len(rows) == 1
        assert rows[0]["name"] == "Leche entera"
        assert rows[0]["ammount"] == 2
        assert rows[0]["approximate_price"] == 1450.5
        assert rows[0]["aproximate_price"] == 1450.5
        assert rows[0]["actual_price"] == 0.0
        assert rows[0]["description"] == "1 litro"

        items.update_ammount(3, item_id)
        items.update_aproximate_price("1500", item_id)
        items.update_price_actual("1480.25", item_id)
        row = items.get_items(list_id)[0]
        assert row["ammount"] == 3
        assert row["approximate_price"] == 1500.0
        assert row["actual_price"] == 1480.25

        items.update_item(
            ItemUpdate(
                id=item_id,
                name="Leche descremada",
                ammount=1,
                aproximate_price="1550",
                actual_price="1600",
                description="Cartón",
            )
        )
        row = items.get_items(list_id)[0]
        assert row["name"] == "Leche descremada"
        assert row["ammount"] == 1
        assert row["approximate_price"] == 1550.0
        assert row["actual_price"] == 1600.0
        assert row["description"] == "Cartón"

        items.delete_item(item_id)
        assert items.get_items(list_id) == []

        items.restart_item(item_id)
        assert len(items.get_items(list_id)) == 1
    finally:
        db.close()


def test_build_items_view_and_price_helpers(tmp_path, monkeypatch):
    assert format_money(1500) == "$1.500"
    assert format_money(1450.5) == "$1.450,50"
    assert _parse_price("1.250,50") == "1250.50"
    assert _parse_price("980") == "980.00"
    assert _parse_price("-5") is None

    db = _make_db(tmp_path, monkeypatch)
    try:
        market_id = MarketService(db).create_market(InsertMarket(name="Mercado Sur"))
        lists_service = ServiceLists(db)
        list_id = lists_service.insert_list(InsertLists(market_id=market_id, name="Verdulería"))
        items_service = ItemService(db)
        items_service.insert_item(
            ItemInsert(
                list_id=list_id,
                name="Tomates",
                ammount=2,
                aproximate_price="1200",
                actual_price="1100",
                description="Perita",
            )
        )

        lst_row = lists_service.get_lists()[0]
        page = MagicMock(spec=ft.Page)
        control = build_items(page, lst_row, items_service, on_back=lambda: None)
        assert isinstance(control, ft.SafeArea)
        assert page.appbar.title.value == "Verdulería"
        assert page.floating_action_button is not None

        # Verificar que abrir los BottomSheet no falle en ninguna vista
        page.floating_action_button.on_click(None)
        assert isinstance(page.show_dialog.call_args.args[0], ft.BottomSheet)

        build_lists(page, lists_service, MarketService(db), lambda: None, lambda l: None)
        page.floating_action_button.on_click(None)
        assert isinstance(page.show_dialog.call_args.args[0], ft.BottomSheet)

        build_markets(page, MarketService(db))
        page.floating_action_button.on_click(None)
        assert isinstance(page.show_dialog.call_args.args[0], ft.BottomSheet)
    finally:
        db.close()


def test_home_empty_and_real_data(tmp_path, monkeypatch):
    db = _make_db(tmp_path, monkeypatch)
    try:
        lists_service = ServiceLists(db)
        page = MagicMock(spec=ft.Page)

        # Sin datos en BD: solo muestra la tarjeta de bienvenida (sin secciones vacías ni FAB)
        empty_home = build_home(page, lists_service, open_list=lambda r: None, go_to_lists=lambda: None)
        assert len(empty_home.content.controls) == 1
        assert page.floating_action_button is None

        # Con datos reales: lista activa + otra lista + gastos de la semana
        market_id = MarketService(db).create_market(InsertMarket(name="Super Central"))
        list1_id = lists_service.insert_list(InsertLists(market_id=market_id, name="Compra grande"))
        list2_id = lists_service.insert_list(InsertLists(market_id=market_id, name="Panadería"))

        items_service = ItemService(db)
        items_service.insert_item(
            ItemInsert(
                list_id=list1_id,
                name="Arroz",
                ammount=2,
                aproximate_price="1500",
                actual_price="1400",
            )
        )
        items_service.insert_item(
            ItemInsert(
                list_id=list1_id,
                name="Aceite",
                ammount=1,
                aproximate_price="3000",
                actual_price=None,
            )
        )
        items_service.insert_item(
            ItemInsert(
                list_id=list2_id,
                name="Pan",
                ammount=1,
                aproximate_price="2000",
                actual_price=None,
            )
        )

        populated_home = build_home(
            page, lists_service, open_list=lambda r: None, go_to_lists=lambda: None
        )
        # Bienvenida (1) + Hero (1) + Mis listas (1) + grilla (1) + gastos semana (1) + spacer FAB (1)
        assert len(populated_home.content.controls) == 6
        assert page.floating_action_button is not None

        week_spent, week_est = lists_service.get_week_totals()
        assert week_spent == 2800.0
        assert week_est == 8000.0
    finally:
        db.close()


def test_greeting_and_weather_service(monkeypatch):
    assert greeting_for_hour(8) == "Buenos días, Mariela"
    assert greeting_for_hour(14) == "Buenas tardes, Mariela"
    assert greeting_for_hour(21) == "Buenas noches, Mariela"
    assert greeting_for_hour(23) == "¿Madrugando, Mariela?"
    assert greeting_for_hour(2) == "¿Madrugando, Mariela?"

    sample_payload = {
        "location": {
            "name": "Formosa",
            "region": "Formosa",
            "country": "Argentina",
            "localtime": "2026-12-17 13:33",
        },
        "current": {
            "temp_c": 31.7,
            "is_day": 1,
            "condition": {
                "text": "Sunny",
                "icon": "//cdn.weatherapi.com/weather/64x64/day/113.png",
                "code": 1000,
            },
            "wind_kph": 12.2,
            "humidity": 51,
            "feelslike_c": 34.1,
            "uv": 14,
            "chance_of_rain": 3,
        },
    }

    calls = {"count": 0}

    class DummyResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return sample_payload

    def fake_get(url, params=None, timeout=None):
        calls["count"] += 1
        assert params["q"] == "Formosa"
        assert params["lang"] == "es"
        return DummyResponse()

    monkeypatch.setattr("services.wheater.requests.get", fake_get)
    svc = WeatherService(api_key="test-key", default_city="Formosa")
    info = svc.get_current_weather()
    assert isinstance(info, WeatherInfo)
    assert info.city == "Formosa"
    assert info.temp_c == 31.7
    assert info.feelslike_c == 34.1
    assert info.condition_text == "Soleado"
    assert info.icon_url.startswith("https://")
    assert calls["count"] == 1

    # Segunda llamada usa caché
    cached = svc.get_current_weather()
    assert cached == info
    assert calls["count"] == 1

    # Si expira caché y falla la red, devuelve el último valor conocido sin romper
    svc.ttl_seconds = -1
    monkeypatch.setattr(
        "services.wheater.requests.get",
        lambda *a, **kw: (_ for _ in ()).throw(requests.ConnectionError("offline")),
    )
    fallback = svc.get_current_weather()
    assert fallback == info

    # Verificar renderizado en Home con clima cacheado y hora nocturna (> 23:00)
    svc.ttl_seconds = 600
    page = MagicMock(spec=ft.Page)
    late_dt = datetime(2026, 12, 17, 23, 30, tzinfo=TZ_AR)
    home_ctrl = build_home(page, weather_service=svc, now=late_dt)
    assert len(home_ctrl.content.controls) == 1
    assert page.run_task.called

    # Verificar clasificación y pasos de animación para sol, lluvia, nublado y noche despejada
    assert WeatherInfo(city="Formosa", temp_c=32, feelslike_c=34, condition_text="Soleado", condition_code=1000, is_day=True).weather_kind == "sunny"
    assert WeatherInfo(city="Formosa", temp_c=22, feelslike_c=22, condition_text="Despejado", condition_code=1000, is_day=False).weather_kind == "clear_night"
    assert WeatherInfo(city="Formosa", temp_c=24, feelslike_c=24, condition_text="Parcialmente nublado", condition_code=1003).weather_kind == "cloudy"
    assert WeatherInfo(city="Formosa", temp_c=20, feelslike_c=20, condition_text="Lluvia ligera", condition_code=1183).weather_kind == "rain"

    for kind in ("sunny", "clear_night", "cloudy", "rain"):
        backdrop_controls, step_fn, interval = _weather_backdrop(kind)
        assert len(backdrop_controls) > 0
        assert interval > 0
        for tick in range(4):
            step_fn(tick)


def test_market_creation_opens_list_form_with_selected_market(tmp_path, monkeypatch):
    db = _make_db(tmp_path, monkeypatch)
    try:
        market_service = MarketService(db)
        lists_service = ServiceLists(db)
        market_service.create_market(InsertMarket(name="Almacén Uno"))

        created_ids: list[int] = []
        page = MagicMock(spec=ft.Page)
        build_markets(page, market_service, on_market_created=created_ids.append)

        # Abrir formulario de nuevo mercado, ingresar nombre y guardar
        page.floating_action_button.on_click(None)
        sheet = page.show_dialog.call_args.args[0]
        form_col = sheet.content.content
        name_field = form_col.controls[1]
        name_field.value = "Super Nuevo"
        name_field.on_submit(None)

        assert len(created_ids) == 1
        new_market_id = created_ids[0]

        # Al navegar a Listas con initial_market_id, se abre el formulario con ese mercado marcado
        page.show_dialog.reset_mock()
        build_lists(
            page,
            lists_service,
            market_service,
            lambda: None,
            lambda l: None,
            initial_market_id=new_market_id,
        )
        list_sheet = page.show_dialog.call_args.args[0]
        assert isinstance(list_sheet, ft.BottomSheet)
        dropdown = list_sheet.content.content.controls[2]
        assert isinstance(dropdown, ft.Dropdown)
        assert dropdown.value == str(new_market_id)
    finally:
        db.close()
