"""Build a SQLite documentation index and run registered builders."""

import logging
from os import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from typing import Iterable, Sequence

from sqlalchemy.orm import Session
from sqlalchemy.schema import sort_tables

from ..extensions import BuildContext, RecordsWriter, Registry
from ..rst.sphinx import read_documents
from .database import SCHEMA_VERSION, writable_engine
from .mapper import DocumentationMapper
from .models import Base, Block, Document, Link, Section

logger = logging.getLogger(__name__)


_CORE_TABLES: Sequence = (
    Document.__table__,
    Section.__table__,
    Block.__table__,
    Link.__table__,
)
_SYSTEM_TABLES = (
    "CREATE TABLE metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL)",
    "CREATE TABLE extensions (name TEXT PRIMARY KEY)",
    """CREATE TABLE extension_records (
        extension TEXT NOT NULL REFERENCES extensions(name),
        key TEXT NOT NULL,
        value TEXT NOT NULL,
        PRIMARY KEY (extension, key)
    )""",
)
_RESERVED_NAMES = {"metadata", "extensions", "extension_records"}


def build_index(
    source_dir: str | Path,
    index_path: str | Path,
    *,
    registry: Registry | None = None,
    conf_dir: str | Path | None = None,
    exclude: Iterable[str] = (),
    language: str | None = None,
    strict: bool = False,
    base_url: str | None = None,
    url_style: str = "html",
    resolve_references: bool = True,
    include_preamble: bool = True,
) -> None:
    """Build a new index and atomically replace the destination on success."""
    if url_style not in {"html", "dirhtml"}:
        raise ValueError("url_style must be html or dirhtml")
    source = Path(source_dir).resolve()
    target = Path(index_path).absolute()
    config = Path(conf_dir).resolve() if conf_dir is not None else None
    target.parent.mkdir(parents=True, exist_ok=True)
    started = perf_counter()
    logger.info("Building documentation index from %s", source)
    logger.debug("Index destination is %s", target)

    with TemporaryDirectory(prefix=".docindex-", dir=target.parent) as temp:
        work_dir = Path(temp)
        documents, configured_url = read_documents(
            source,
            work_dir,
            conf_dir=config,
            exclude=tuple(exclude),
            language=language,
            strict=strict,
            resolve_references=resolve_references,
            include_preamble=include_preamble,
        )
        logger.info("Parsed %d reStructuredText documents", len(documents))
        database = work_dir / "index.sqlite"
        extensions = (
            tuple(registry._extensions.values()) if registry is not None else ()
        )
        tables = [
            *_CORE_TABLES,
            *(table for extension in extensions for table in extension.tables),
        ]
        names = {table.name for table in tables}
        if len(names) != len(tables) or names & _RESERVED_NAMES:
            raise ValueError(
                "Extension table names must be unique and distinct from core tables"
            )

        with (
            writable_engine(database) as engine,
            Session(engine) as session,
            session.begin(),
        ):
            connection = session.connection()
            Base.metadata.create_all(connection, tables=_CORE_TABLES)
            for table in sort_tables(tables[len(_CORE_TABLES) :]):
                table.create(connection)
            for statement in _SYSTEM_TABLES:
                connection.exec_driver_sql(statement)
            connection.exec_driver_sql(f"PRAGMA user_version = {SCHEMA_VERSION}")
            published_url = configured_url if base_url is None else base_url
            connection.exec_driver_sql(
                "INSERT INTO metadata VALUES (?, ?)",
                [("base_url", published_url), ("url_style", url_style)],
            )
            models = tuple(DocumentationMapper().map_documents(documents))
            session.add_all(models)
            session.flush()
            for extension in extensions:
                logger.info("Running index builder %s", extension.name)
                connection.exec_driver_sql(
                    "INSERT INTO extensions VALUES (?)", (extension.name,)
                )
                try:
                    extension.build(
                        BuildContext(
                            source,
                            RecordsWriter(connection, extension.name),
                            session,
                            models,
                        )
                    )
                    session.flush()
                except Exception as exc:
                    raise RuntimeError(
                        f"Builder {extension.name!r} failed: {exc}"
                    ) from exc
        replace(database, target)
    logger.info("Wrote index %s in %.2f s", target, perf_counter() - started)
