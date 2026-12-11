"""Expose a documentation index as MCP tools and extension endpoints."""

import logging
from collections.abc import Callable
from pathlib import Path
from typing import Annotated, Any, TypeVar
from urllib.parse import quote

from mcp.server import MCPServer
from pydantic import Field
from sqlalchemy import select, text
from sqlalchemy.orm import selectinload

from ..db.database import Database, read_index
from ..db.models import Document, Section
from ..extensions import RecordsReader, Registry
from .presentation import page_path


logger = logging.getLogger(__name__)


Handler = TypeVar("Handler", bound=Callable[..., Any])
PageSize = Annotated[int, Field(ge=1, le=100)]


class Endpoints:
    """Register tools and resources in an extension's MCP namespace."""

    def __init__(
        self, server: MCPServer, extension: str, tools: set[str], resources: set[str]
    ):
        self._server = server
        self._extension = extension
        self._tools = tools
        self._resources = resources

    def tool(
        self, name: str | None = None, *, namespaced: bool = True
    ) -> Callable[[Handler], Handler]:
        """Register a typed tool as `<extension>_<name>`."""

        def register(handler: Handler) -> Handler:
            tool_name = name or handler.__name__
            if namespaced:
                tool_name = f"{self._extension}_{tool_name}"
            if tool_name in self._tools:
                raise ValueError(f"Tool already registered: {tool_name}")
            self._server.tool(name=tool_name)(handler)
            self._tools.add(tool_name)
            return handler

        return register

    def resource(
        self, path: str, *, mime_type: str = "text/plain"
    ) -> Callable[[Handler], Handler]:
        """Register a resource below `docs://extensions/<extension>/`."""

        def register(handler: Handler) -> Handler:
            uri = f"docs://extensions/{self._extension}/{path.lstrip('/')}"
            if uri in self._resources:
                raise ValueError(f"Resource already registered: {uri}")
            self._server.resource(uri, mime_type=mime_type)(handler)
            self._resources.add(uri)
            return handler

        return register


def create_server(
    index_path: str | Path,
    *,
    registry: Registry | None = None,
    name: str = "Documentation",
    description: str | None = None,
    instructions: str | None = None,
    include_builtin_tools: bool = True,
) -> MCPServer:
    """Create a read-only MCP server for a built index."""
    path = Path(index_path).resolve()
    logger.debug("Opening MCP index %s", path)
    with read_index(path) as connection:
        extensions = {
            row["name"] for row in connection.execute("SELECT name FROM extensions")
        }

    server = MCPServer(
        name=name,
        description=description,
        instructions=instructions
        or (
            "Use list_documents to browse or search_docs to find relevant sections. "
            "Call get_document to view a page's outline and get_section to read its text."
        ),
    )
    tools: set[str] = set()
    resources: set[str] = set()
    if include_builtin_tools:
        tools.update(_register_builtin_tools(server, Database(path)))
    if registry is not None:
        for extension in registry._extensions.values():
            if extension.name not in extensions:
                raise ValueError(
                    f"Extension {extension.name!r} is absent from the index. Rebuild it."
                )
            if extension.register_endpoints is not None:
                logger.debug("Registering MCP endpoints for %s", extension.name)
                try:
                    extension.register_endpoints(
                        Endpoints(server, extension.name, tools, resources),
                        RecordsReader(path, extension.name),
                    )
                except Exception as exc:
                    raise RuntimeError(
                        f"Endpoint registration for {extension.name!r} failed: {exc}"
                    ) from exc
    return server


def _register_builtin_tools(server: MCPServer, database: Database) -> set[str]:
    @server.tool()
    def list_documents(after: str = "", limit: PageSize = 50) -> list[dict[str, Any]]:
        """List pages in name order. Pass the last name as after for the next page."""
        with database.session() as session:
            documents = session.scalars(
                select(Document)
                .where(Document.docname > after)
                .order_by(Document.docname)
                .limit(limit)
            )
            settings = _url_settings(session)
            return [
                {
                    "name": doc.docname,
                    "title": doc.title or doc.docname,
                    "url": _document_url(settings, doc.docname),
                }
                for doc in documents
            ]

    @server.tool()
    def get_document(docname: str) -> dict[str, Any] | None:
        """Return page metadata and its ordered section outline."""
        with database.session() as session:
            document = session.scalar(
                select(Document).where(Document.docname == docname)
            )
            if document is None:
                return None

            def outline(section: Section):
                yield _section_summary(section)
                for child in sorted(section.children, key=lambda item: item.position):
                    yield from outline(child)

            roots = sorted(
                (section for section in document.sections if section.parent_id is None),
                key=lambda item: item.position,
            )
            return {
                "name": docname,
                "title": document.title or docname,
                "url": _document_url(_url_settings(session), docname),
                "sections": [item for root in roots for item in outline(root)],
            }

    @server.tool()
    def get_section(docname: str, anchor: str = "") -> dict[str, Any] | None:
        """Read a section by page name and anchor. Use an empty anchor for page-level text."""
        with database.session() as session:
            section = session.scalar(
                select(Section)
                .join(Document)
                .where(
                    Document.docname == docname,
                    text("COALESCE(json_extract(sections.ids, '$[0]'), '') = :anchor"),
                )
                .params(anchor=anchor)
            )
            if section is None:
                return None
            return {
                **_section_summary(section),
                "text": _section_text(section),
                "url": _document_url(_url_settings(session), docname, anchor),
            }

    @server.tool()
    def search_docs(query: str, limit: PageSize = 10) -> list[dict[str, Any]]:
        """Find sections containing a case-insensitive phrase in the page name, title or text."""
        term = query.strip().casefold()
        if not term:
            raise ValueError("Search query must not be empty")
        with database.session() as session:
            rows = session.execute(
                select(Section, Document.docname)
                .join(Document)
                .options(selectinload(Section.blocks))
                .order_by(Document.docname, Section.id)
            )
            settings = _url_settings(session)
            results = []
            for section, docname in rows:
                content = _section_text(section)
                rank = f"{docname}\n{section.title}\n{content}".casefold().find(term)
                if rank >= 0:
                    anchor = _anchor(section)
                    results.append(
                        (
                            rank,
                            {
                                "docname": docname,
                                "anchor": anchor,
                                "title": section.title,
                                "excerpt": _excerpt(content, term),
                                "url": _document_url(settings, docname, anchor),
                            },
                        )
                    )
            results.sort(key=lambda item: item[0])
            return [item for _, item in results[:limit]]

    return {
        list_documents.__name__,
        get_document.__name__,
        get_section.__name__,
        search_docs.__name__,
    }


def _anchor(section: Section) -> str:
    return section.ids[0] if section.ids else ""


def _section_text(section: Section) -> str:
    return "\n\n".join(
        block.text.strip()
        for block in sorted(section.blocks, key=lambda item: item.position)
        if block.text
        and block.text.strip()
        and block.type not in {"comment", "system_message"}
    )


def _section_summary(section: Section) -> dict[str, Any]:
    return {
        "anchor": _anchor(section),
        "parent": _anchor(section.parent) if section.parent is not None else None,
        "title": section.title,
        "level": section.level,
    }


def _url_settings(session) -> dict[str, str]:
    return dict(session.execute(text("SELECT key, value FROM metadata")).tuples().all())


def _document_url(settings: dict[str, str], docname: str, anchor: str = "") -> str:
    return _url(settings["base_url"], page_path(docname, settings["url_style"]), anchor)


def _url(base: str, path: str, anchor: str = "") -> str:
    page = f"{base.rstrip('/')}/{path}" if base else path or "./"
    return f"{page}#{quote(anchor, safe='')}" if anchor else page


def _excerpt(text: str, term: str) -> str:
    start = max(0, text.casefold().find(term) - 60)
    end = start + 280
    excerpt = text[start:end]
    return ("…" if start else "") + excerpt + ("…" if end < len(text) else "")
