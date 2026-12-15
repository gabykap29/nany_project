import sqlite3

from datetime import datetime
from zoneinfo import ZoneInfo
from database.db import Database
from schemas.lists import InsertLists, RenameList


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
            GROUP BY l.id
            ORDER BY l.id
            """
        )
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
        now = datetime.now(ZoneInfo("America/Argentina/Buenos_Aires"))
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
        now = datetime.now(ZoneInfo("America/Argentina/Buenos_Aires"))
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
        now = datetime.now(ZoneInfo("America/Argentina/Buenos_Aires"))
        return self.db.execute(
            """
            UPDATE lists
            SET state = 1, updated_at = ?
            WHERE lists.id = ?
            """,
            (now.strftime("%Y-%m-%d %H:%M:%S"), id)
        )
