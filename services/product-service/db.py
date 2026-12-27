"""PostgreSQL access through a small connection pool."""
import os

from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

_pool = None


def get_pool():
    """Create the pool on first use, with settings from the environment."""
    global _pool
    if _pool is None:
        _pool = ConnectionPool(
            kwargs={
                "host": os.environ.get("DB_HOST", "localhost"),
                "port": os.environ.get("DB_PORT", "5432"),
                "dbname": os.environ.get("DB_NAME", "shoplite"),
                "user": os.environ.get("DB_USER", "shoplite"),
                "password": os.environ.get("DB_PASSWORD", ""),
                "connect_timeout": 5,
                "row_factory": dict_row,
            },
            min_size=1,
            max_size=4,
            timeout=5,
            check=ConnectionPool.check_connection,
            open=True,
        )
    return _pool


def query(sql, params=()):
    """Run one statement in its own transaction and return any rows."""
    with get_pool().connection() as connection:
        cursor = connection.execute(sql, params)
        return cursor.fetchall() if cursor.description else []
