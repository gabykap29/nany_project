import os
import sqlite3
from sqlite3.dbapi2 import sqlite_version
import threading

from core.config import BASE_PATH
from database.schemas import SCHEMA

class Database:
    def __init__(self) -> None:
        self._conn = sqlite3.connect(BASE_PATH, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._lock = threading.Lock()
        self.create_tables()

    def create_tables(self) -> bool:
        """ Crear las tablas para la base de datos"""
        try:
            self._conn.executescript(SCHEMA)
            return True
        except Exception as e:
            raise e

    def execute(self, sql: str, params: tuple = ()) -> int | None:
        try:
            with self._lock, self._conn:
                return self._conn.execute(sql, params).lastrowid
        except Exception as e:
            raise e

    def query(self, sql: str, params: tuple = ()) -> list[sqlite3.Row] | None:
        try:
            with self._lock:
                return self._conn.execute(sql, params).fetchall()
        except Exception as e:
            raise e

    def close(self) -> None:
       self._conn.close()
