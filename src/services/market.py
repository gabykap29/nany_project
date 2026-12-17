import sqlite3
from database.db import Database
from schemas.market import InsertMarket, UpdateMarket
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def _now_ar() -> datetime:
    try:
        return datetime.now(ZoneInfo("America/Argentina/Buenos_Aires"))
    except ZoneInfoNotFoundError:
        return datetime.now(timezone(timedelta(hours=-3)))

class MarketService:
    def __init__(self, db: Database) -> None:
        self.db = db

    def get_markets(self,) -> list[sqlite3.Row] | None:
        """ Obtener todos los markets creados. """
        return self.db.query("""
            SELECT m.id,
                   m.name,
                   m.created_at,
                   COUNT(l.id) AS list_total
            FROM markets AS m
            LEFT JOIN lists AS l
                   ON l.market_id = m.id
                   AND l.state = 1
            GROUP BY m.id, m.name, m.created_at
            ORDER BY m.id
            """)
    def retrieve_deleted_markets(self,) -> list[sqlite3.Row] | None:
        return self.db.query(
            """
            SELECT m.id, m.name
            FROM markets as m
            WHERE m.state = 0
            """
        )

    def create_market(self, schema: InsertMarket) -> int | None:
        """ Crear un nuevo market"""
        return self.db.execute(
            """
            INSERT INTO markets (name) VALUES(?)
            """,
            (schema.name.strip(),)
        )
    def edit_market(self, schema: UpdateMarket) -> int | None:
       """ Editar un market existente"""
       return self.db.execute(
           """
           UPDATE markets
           SET name = ?
           WHERE id = ?
           """,
           (schema.name.strip(),
            schema.id,
           )
       )

    def delete_market(self, id: int) -> int | None:
        """ Borrar un market existente """
        now = _now_ar()
        return self.db.execute(
            """
            UPDATE markets
            SET state = 0, updated_at = ?
            WHERE markets.id = ?
            """,
            (now, id,)
        )
    def restart_market(self, id: int) -> int | None:
        """ Restaurar un market eliminado """
        now = _now_ar()
        return self.db.execute(
            """
            UPDATE markets
            SET state = 1, updated_at
            WHERE markets.id = ?
            """,
            (now, id,)
        )
