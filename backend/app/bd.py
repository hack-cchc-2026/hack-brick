"""Acceso a PostgreSQL."""
from collections.abc import Iterator
from contextlib import contextmanager

from psycopg import Connection, sql
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from app import config


def _configurar(conexion: Connection) -> None:
    conexion.execute(sql.SQL("set search_path to {}").format(sql.Identifier(config.ESQUEMA_BD)))
    conexion.commit()


pool = ConnectionPool(
    config.URL_BD,
    min_size=2,
    max_size=5,  # El pooler de sesión admite 15 en total, y puede haber una copia local abierta.
    open=False,
    configure=_configurar,
    check=ConnectionPool.check_connection,
    kwargs={"row_factory": dict_row, "prepare_threshold": None},
)


@contextmanager
def transaccion() -> Iterator[Connection]:
    """Confirma al salir y revierte si hay una excepción."""
    with pool.connection() as conexion:
        yield conexion
