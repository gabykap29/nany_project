import sqlite3
from decimal import Decimal

from database.db import Database
from schemas.items import ItemInsert, ItemUpdate


def _to_price(value: str | None) -> float:
    if value is None or not str(value).strip():
        return 0.0
    return float(Decimal(str(value).strip()))


class ItemService:
    def __init__(self, db: Database) -> None:
        self.db = db

    def get_items(self, list_id: int) -> list[sqlite3.Row] | None:
        """Retorna cada ítem activo de su lista correspondiente."""
        return self.db.query(
            """
            SELECT i.id,
                   i.list_id,
                   i.name,
                   i.ammount,
                   i.state,
                   i.approximate_price,
                   i.approximate_price AS aproximate_price,
                   i.actual_price,
                   i.descriptions AS description
            FROM items AS i
            WHERE i.list_id = ?
              AND i.state = 1
            ORDER BY i.id DESC
            """,
            (list_id,),
        )

    def insert_item(self, schema: ItemInsert) -> int | None:
        aproximate_price = _to_price(schema.aproximate_price)
        actual_price = _to_price(schema.actual_price)
        description = schema.description.strip() if schema.description else None
        return self.db.execute(
            """
            INSERT INTO items (
                list_id,
                name,
                ammount,
                state,
                approximate_price,
                actual_price,
                descriptions
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                schema.list_id,
                schema.name.strip(),
                schema.ammount,
                int(schema.state),
                aproximate_price,
                actual_price,
                description,
            ),
        )

    def update_item(self, schema: ItemUpdate) -> int | None:
        aproximate_price = _to_price(schema.aproximate_price)
        actual_price = _to_price(schema.actual_price)
        description = schema.description.strip() if schema.description else None
        return self.db.execute(
            """
            UPDATE items
            SET name = ?,
                ammount = ?,
                approximate_price = ?,
                actual_price = ?,
                descriptions = ?
            WHERE id = ?
            """,
            (
                schema.name.strip(),
                schema.ammount,
                aproximate_price,
                actual_price,
                description,
                schema.id,
            ),
        )

    def update_price_actual(self, actual_price: str | None, item_id: int) -> int | None:
        actual = _to_price(actual_price)
        return self.db.execute(
            """
            UPDATE items
            SET actual_price = ?
            WHERE id = ?
            """,
            (actual, item_id),
        )

    def update_aproximate_price(self, aproximate_price: str, item_id: int) -> int | None:
        price = _to_price(aproximate_price)
        return self.db.execute(
            """
            UPDATE items
            SET approximate_price = ?
            WHERE id = ?
            """,
            (price, item_id),
        )

    def update_ammount(self, ammount: int, item_id: int) -> int | None:
        return self.db.execute(
            """
            UPDATE items
            SET ammount = ?
            WHERE id = ?
            """,
            (ammount, item_id),
        )

    def delete_item(self, item_id: int) -> int | None:
        return self.db.execute(
            """
            UPDATE items
            SET state = 0
            WHERE id = ?
            """,
            (item_id,),
        )

    def restart_item(self, item_id: int) -> int | None:
        return self.db.execute(
            """
            UPDATE items
            SET state = 1
            WHERE id = ?
            """,
            (item_id,),
        )


    def restart_item(self, item_id: int) -> int | None:
        return self.db.execute(
            """
            UPDATE items
            SET state = 1
            WHERE id = ?
            """,
            (item_id,),
        )