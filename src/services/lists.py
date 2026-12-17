import sqlite3

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from database.db import Database
from schemas.lists import InsertLists, RenameList


def _now_ar() -> datetime:
    try:
        return datetime.now(ZoneInfo("America/Argentina/Buenos_Aires"))
    except ZoneInfoNotFoundError:
        return datetime.now(timezone(timedelta(hours=-3)))


class ServiceLists:
    def __init__(self, db: Database) -> None:
        self.db = db

    def get_lists(self, ) -> list[sqlite3.Row] | None:
        """ Obtener todas las listas creadas con market"""
        return self.db.query(
            """
            SELECT l.id,
                   l.market_id,
                   m.name AS market_name,
                   l.name,
                   l.created_at,
                   l.updated_at,
                   COUNT(i.id) AS total_items
            FROM lists AS l
            JOIN markets AS m
                   ON l.market_id = m.id
            LEFT JOIN items AS i
                   ON i.list_id = l.id
                  AND i.state = 1
            WHERE l.state = 1
              AND m.state = 1
            GROUP BY l.id
            ORDER BY l.id
            """
        )

    def get_dashboard_lists(self) -> list[sqlite3.Row] | None:
        """Obtiene las listas activas con sus totales de ítems, estimado y gastado."""
        return self.db.query(
            """
            SELECT l.id,
                   l.market_id,
                   m.name AS market_name,
                   l.name,
                   l.created_at,
                   l.updated_at,
                   COUNT(i.id) AS total_items,
                   COALESCE(SUM(CASE WHEN i.actual_price > 0 THEN 1 ELSE 0 END), 0) AS done_items,
                   COALESCE(SUM(i.ammount * i.approximate_price), 0) AS estimated_total,
                   COALESCE(SUM(i.ammount * i.actual_price), 0) AS spent_total
            FROM lists AS l
            JOIN markets AS m
                   ON l.market_id = m.id
                  AND m.state = 1
            LEFT JOIN items AS i
                   ON i.list_id = l.id
                  AND i.state = 1
            WHERE l.state = 1
            GROUP BY l.id
            ORDER BY COALESCE(l.updated_at, l.created_at) DESC, l.id DESC
            """
        )

    def get_week_totals(self) -> tuple[float, float]:
        """Retorna (gastado, estimado) de las listas activas en los últimos 7 días."""
        rows = self.db.query(
            """
            SELECT COALESCE(SUM(i.ammount * i.actual_price), 0) AS spent_total,
                   COALESCE(SUM(i.ammount * i.approximate_price), 0) AS estimated_total
            FROM lists AS l
            JOIN markets AS m
                   ON l.market_id = m.id
                  AND m.state = 1
            JOIN items AS i
                   ON i.list_id = l.id
                  AND i.state = 1
            WHERE l.state = 1
              AND date(COALESCE(l.updated_at, l.created_at)) >= date('now', 'localtime', '-6 days')
            """
        )
        if not rows:
            return 0.0, 0.0
        return float(rows[0]["spent_total"] or 0), float(rows[0]["estimated_total"] or 0)
    def retrieve_deleted_lists(self, ) -> list[sqlite3.Row] | None:
        """ Retorna las listas eliminadas"""
        return self.db.query(
            """
            SELECT l.id, l.name
            FROM lists as l
            WHERE state = 0
            """
        )
    def insert_list(self, schema: InsertLists) -> int | None:
        """ Crear una lista nueva """
        return self.db.execute(
            """
            INSERT INTO lists (name, market_id) VALUES (?, ?)
            """,
            (schema.name.strip(), schema.market_id)
        )

    def rename_list(self, schema: RenameList) -> int | None:
        """ Editar el nombre de una lista. """
        now = _now_ar()
        return self.db.execute(
            """
            UPDATE lists
            SET name = ?, updated_at = ?
            WHERE id = ?
            """,
            (schema.name.strip(), now.strftime("%Y-%m-%d %H:%M:%S"), schema.id)
        )

    def delete_list(self, id: int) -> int | None:
        """ Eliminar una lista completa. """
        now = _now_ar()
        return self.db.execute(
            """
            UPDATE lists
            SET state = 0, updated_at = ?
            WHERE lists.id = ?
            """,
            (now.strftime("%Y-%m-%d %H:%M:%S"), id,)
        )
    def restart_list(self, id: int) -> int | None:
        """ Restaurar una lista eliminada. """
        now = _now_ar()
        return self.db.execute(
            """
            UPDATE lists
            SET state = 1, updated_at = ?
            WHERE lists.id = ?
            """,
            (now.strftime("%Y-%m-%d %H:%M:%S"), id)
        )
