"""Sphinx documentation parser."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from docutils import nodes
from sphinx import addnodes
from sphinx.application import Sphinx


@dataclass(slots=True)
class LinkDTO:
    target: str
    text: str | None
    type: str | None


@dataclass(slots=True)
class BlockDTO:
    type: str
    position: int
    text: str | None
    start_line: int | None
    metadata: dict[str, Any] = field(default_factory=dict)
    links: list[LinkDTO] = field(default_factory=list)


@dataclass(slots=True)
class SectionDTO:
    title: str
    level: int
    position: int
    start_line: int | None
    ids: list[str] = field(default_factory=list)
    children: list[SectionDTO] = field(default_factory=list)
    blocks: list[BlockDTO] = field(default_factory=list)


@dataclass(slots=True)
class DocumentDTO:
    docname: str
    source_path: str
    title: str | None
    sections: list[SectionDTO] = field(default_factory=list)
    links: list[LinkDTO] = field(default_factory=list)


class SphinxParser:
    """Extract the document graph from parsed Sphinx doctrees."""

    def parse(
        self,
        app: Sphinx,
        docnames: list[str],
        *,
        resolve_references: bool,
        include_preamble: bool,
    ) -> list[DocumentDTO]:
        titles = {}
        for docname in docnames:
            title = app.env.get_doctree(docname).next_node(nodes.title)
            titles[docname] = title.astext() if title else None

        documents = []
        for docname in docnames:
            tree = app.env.get_doctree(docname)
            if resolve_references:
                app.env.apply_post_transforms(tree, docname)
            documents.append(
                self._parse_document(
                    app, docname, tree, titles, include_preamble=include_preamble
                )
            )
        return documents

    def _parse_document(
        self,
        app: Sphinx,
        docname: str,
        doctree: nodes.document,
        titles: dict[str, str | None],
        *,
        include_preamble: bool,
    ) -> DocumentDTO:
        sections: list[SectionDTO] = []
        links: list[LinkDTO] = []

        for child in doctree.children:
            if isinstance(child, nodes.section):
                sections.append(
                    self._parse_section(
                        child,
                        level=1,
                        position=len(sections),
                        titles=titles,
                    )
                )
            elif isinstance(child, nodes.reference):
                link = self._parse_reference(child)
                if link is not None:
                    links.append(link)
            elif isinstance(child, addnodes.pending_xref):
                link = self._parse_pending_xref(child)
                if link:
                    links.append(link)

        if include_preamble or not sections:
            section = nodes.section()
            section.extend(
                child
                for child in doctree.children
                if not isinstance(child, nodes.section)
            )
            root = self._parse_section(section, level=0, position=0, titles=titles)
            if not sections or any(
                block.text and block.type not in {"comment", "system_message"}
                for block in root.blocks
            ):
                root.title = titles.get(docname) or docname
                root.children = sections
                sections = [root]

        return DocumentDTO(
            docname=docname,
            source_path=str(app.env.doc2path(docname)),
            title=titles.get(docname),
            sections=sections,
            links=links,
        )

    def _parse_section(
        self,
        node: nodes.section,
        level: int,
        position: int,
        titles: dict[str, str | None],
    ) -> SectionDTO:
        title_node = node.next_node(nodes.title)
        title = title_node.astext() if title_node else ""

        sections: list[SectionDTO] = []
        blocks: list[BlockDTO] = []

        for child in node.children:
            if isinstance(child, nodes.title):
                continue

            if isinstance(child, nodes.section):
                sections.append(
                    self._parse_section(
                        child,
                        level + 1,
                        len(sections),
                        titles,
                    )
                )
                continue

            # Sphinx glossary.
            if isinstance(child, addnodes.glossary):
                definition_list = child.next_node(nodes.definition_list)

                if definition_list is None:
                    continue

                for item in definition_list.children:
                    if not isinstance(item, nodes.definition_list_item):
                        continue

                    term = item.next_node(nodes.term)
                    definition = item.next_node(nodes.definition)

                    if term is None:
                        continue

                    text = term.astext()

                    if definition is not None:
                        text += "\n\n" + definition.astext()

                    blocks.append(
                        BlockDTO(
                            type="definition",
                            position=len(blocks),
                            text=text,
                            start_line=term.line,
                            metadata={
                                "term": term.astext(),
                            },
                            links=self._collect_links(item),
                        )
                    )

                continue

            # Definition list.
            if isinstance(child, nodes.definition_list):
                for item in child.children:
                    if not isinstance(item, nodes.definition_list_item):
                        continue

                    term = item.next_node(nodes.term)
                    definition = item.next_node(nodes.definition)

                    if term is None:
                        continue

                    text = term.astext()

                    if definition is not None:
                        text += "\n\n" + definition.astext()

                    blocks.append(
                        BlockDTO(
                            type="definition",
                            position=len(blocks),
                            text=text,
                            start_line=term.line,
                            metadata={
                                "term": term.astext(),
                            },
                            links=self._collect_links(item),
                        )
                    )

                continue

            # Sphinx toctree.
            if isinstance(child, addnodes.toctree):
                entries: list[dict[str, str | None]] = []
                toctree_entries: list[tuple[str | None, str]] = child.get("entries", [])

                for entry_title, docname in toctree_entries:
                    entries.append(
                        {
                            "docname": docname,
                            "title": (
                                entry_title
                                if entry_title is not None
                                else titles.get(docname)
                            ),
                        }
                    )

                blocks.append(
                    BlockDTO(
                        type="toctree",
                        position=len(blocks),
                        text=None,
                        start_line=child.line,
                        metadata={
                            "entries": entries,
                        },
                    )
                )

                continue

            # toctree-wrapper is a technical Sphinx container.
            if isinstance(child, nodes.Element) and "toctree-wrapper" in child.get(
                "classes", []
            ):
                for nested in child.children:
                    if not isinstance(nested, addnodes.toctree):
                        continue

                    entries = []

                    for entry_title, docname in nested.get(
                        "entries",
                        [],
                    ):
                        entries.append(
                            {
                                "docname": docname,
                                "title": (
                                    entry_title
                                    if entry_title is not None
                                    else titles.get(docname)
                                ),
                            }
                        )

                    blocks.append(
                        BlockDTO(
                            type="toctree",
                            position=len(blocks),
                            text=None,
                            start_line=nested.line,
                            metadata={
                                "entries": entries,
                            },
                        )
                    )

                continue

            # Technical nodes that should not become blocks.
            if isinstance(
                child,
                (
                    nodes.substitution_definition,
                    nodes.target,
                ),
            ):
                continue

            if not isinstance(child, nodes.Element):
                continue

            blocks.append(
                BlockDTO(
                    type=child.__class__.__name__,
                    position=len(blocks),
                    text=child.astext().strip() or None,
                    start_line=child.line,
                    metadata={
                        "node_type": child.__class__.__name__,
                    },
                    links=self._collect_links(child),
                )
            )

        return SectionDTO(
            title=title,
            level=level,
            position=position,
            start_line=node.line,
            ids=list(node.get("ids", [])),
            children=sections,
            blocks=blocks,
        )

    @staticmethod
    def _collect_links(node: nodes.Node) -> list[LinkDTO]:
        links: list[LinkDTO] = []

        if not isinstance(node, nodes.Element):
            return links

        for reference in node.findall(nodes.reference):
            link = SphinxParser._parse_reference(reference)

            if link is not None:
                links.append(link)

        for pending_reference in node.findall(addnodes.pending_xref):
            link = SphinxParser._parse_pending_xref(pending_reference)

            if link is not None:
                links.append(link)

        return links

    @staticmethod
    def _parse_reference(node: nodes.reference) -> LinkDTO | None:
        if isinstance(node, addnodes.download_reference):
            target = node.get("reftarget") or node.get("refuri")
            if not target:
                return None

            return LinkDTO(
                target=target,
                text=node.astext() or None,
                type="download",
            )

        target = node.get("refuri") or node.get("refid")

        if not target:
            return None

        return LinkDTO(
            target=target,
            text=node.astext() or None,
            type="ref" if node.get("refid") else "external",
        )

    @staticmethod
    def _parse_pending_xref(
        node: addnodes.pending_xref,
    ) -> LinkDTO | None:
        target = node.get("reftarget")
        refdoc = node.get("refdoc")

        if not target:
            return None

        if refdoc:
            target = f"{refdoc}#{target}"

        return LinkDTO(
            target=target,
            text=node.astext() or None,
            type="ref",
        )
