"""Serializers for the relational rST document model."""

from typing import Any
from urllib.parse import quote

from ..db.models import Block, Document, Section


class DocumentUrls:
    """Resolve published documentation objects to their HTML URLs."""

    def __init__(
        self,
        base_url: str = "",
        version: str = "",
        language: str = "",
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.version = version.strip("/")
        self.language = language.strip("/")

    def document_url(self, docname: str) -> str:
        path = "/".join(
            part for part in (self.version, self.language, f"{docname}.html") if part
        )
        return f"{self.base_url}/{path}" if self.base_url else f"/{path}"

    def section_url(self, docname: str, ids: list[str]) -> str:
        url = self.document_url(docname)
        if not ids:
            return url
        return f"{url}#{quote(ids[0], safe='-._~')}"


def document_to_dict(
    document: Document,
    url_resolver: DocumentUrls | None = None,
) -> dict[str, Any]:
    result = {
        "docname": document.docname,
        "title": document.title,
    }
    if url_resolver is not None:
        result["url"] = url_resolver.document_url(document.docname)
    return result


def block_to_dict(block: Block) -> dict[str, Any]:
    return {
        "type": block.type,
        "position": block.position,
        "text": block.text,
    }


def search_block_to_dict(block: Block) -> dict[str, Any]:
    return {
        "section_id": block.section_id,
        "type": block.type,
        "position": block.position,
        "text": block.text,
    }


def section_to_dict(
    section: Section,
    url_resolver: DocumentUrls | None = None,
) -> dict[str, Any]:
    result = {
        "id": section.id,
        "parent_id": section.parent_id,
        "title": section.title,
        "level": section.level,
        "position": section.position,
    }
    if url_resolver is not None:
        result["url"] = url_resolver.section_url(
            section.document.docname,
            section.ids,
        )
    return result


def page_path(name: str, url_style: str) -> str:
    if url_style == "dirhtml":
        if name == "index":
            return ""
        if name.endswith("/index"):
            name = name[:-6]
        return quote(name, safe="/") + "/"
    return quote(name, safe="/") + ".html"
