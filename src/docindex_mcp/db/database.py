"""SQLite access for core models and relational extensions."""

import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.engine import URL
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool


SCHEMA_VERSION = 2


class Database:
    """Open read-only ORM sessions against a built index."""

    def __init__(self, path: str | Path):
        self.path = Path(path).resolve()
        self.engine = create_engine(
            URL.create(
                "sqlite+pysqlite",
                database=self.path.as_uri(),
                query={"mode": "ro", "uri": "true"},
            ),
            poolclass=NullPool,
        )

    def session(self) -> Session:
        return Session(self.engine)


@contextmanager
def writable_engine(path: Path):
    engine = create_engine(URL.create("sqlite+pysqlite", database=str(path)))

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _record):
        connection.execute("PRAGMA foreign_keys = ON")

    try:
        yield engine
    finally:
        engine.dispose()


@contextmanager
def read_index(index_path: Path):
    """Open one read-only SQLite snapshot."""
    uri = index_path.resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as connection:
        connection.row_factory = sqlite3.Row
        version = connection.execute("PRAGMA user_version").fetchone()[0]
        if version != SCHEMA_VERSION:
            raise ValueError(
                f"Unsupported index schema version {version}. Rebuild the index."
            )
        yield connection
