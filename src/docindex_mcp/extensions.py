"""Registration and JSON record storage for documentation extensions."""

import json
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

from sqlalchemy import Table
from sqlalchemy.engine import Connection
from sqlalchemy.orm import Session

from .db.database import read_index
from .db.models import Document

if TYPE_CHECKING:
    from .mcp.server import Endpoints


class RecordsWriter:
    """Write records in the current extension's namespace."""

    def __init__(self, connection: Connection, extension: str):
        self._connection = connection
        self._extension = extension

    def put(self, key: str, value: Any) -> None:
        """Store a JSON value under a unique key. Duplicate keys fail the build."""
        if not key:
            raise ValueError("A record key must not be empty")
        self._connection.exec_driver_sql(
            "INSERT INTO extension_records (extension, key, value) VALUES (?, ?, ?)",
            (
                self._extension,
                key,
                json.dumps(value, ensure_ascii=False, allow_nan=False),
            ),
        )


class RecordsReader:
    """Read records from the current extension's namespace."""

    def __init__(self, index_path: Path, extension: str):
        self._index_path = index_path
        self._extension = extension

    def get(self, key: str) -> Any:
        """Return a JSON value, raising KeyError if the key is absent."""
        with read_index(self._index_path) as connection:
            row = connection.execute(
                "SELECT value FROM extension_records WHERE extension = ? AND key = ?",
                (self._extension, key),
            ).fetchone()
        if row is None:
            raise KeyError(key)
        return json.loads(row[0])

    def list_keys(self, *, after: str | None = None, limit: int = 50) -> list[str]:
        """List up to 1000 keys in order, starting after an optional cursor."""
        if not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        with read_index(self._index_path) as connection:
            rows = connection.execute(
                """SELECT key FROM extension_records
                   WHERE extension = ? AND key > ? ORDER BY key LIMIT ?""",
                (self._extension, after or "", limit),
            ).fetchall()
        return [key for (key,) in rows]


@dataclass(frozen=True)
class BuildContext:
    source_dir: Path
    records: RecordsWriter
    session: Session
    documents: tuple[Document, ...]


@dataclass(frozen=True)
class _Extension:
    name: str
    build: Callable[[BuildContext], None]
    register_endpoints: Callable[["Endpoints", RecordsReader], None] | None
    tables: tuple[Table, ...]


class Registry:
    """Pair a builder with the MCP tools and resources that read its records."""

    def __init__(self):
        self._extensions: dict[str, _Extension] = {}

    def register(
        self,
        name: str,
        *,
        build: Callable[[BuildContext], None],
        register_endpoints: Callable[["Endpoints", RecordsReader], None] | None = None,
        tables: tuple[Table, ...] = (),
    ) -> None:
        if re.fullmatch(r"[a-z][a-z0-9-]{0,31}", name) is None:
            raise ValueError(f"Invalid extension name: {name!r}")
        if name in self._extensions:
            raise ValueError(f"Extension already registered: {name}")
        self._extensions[name] = _Extension(name, build, register_endpoints, tables)
