"""Map parsed documentation to its relational graph."""

from .models import Block, Document, Link, Section
from ..rst.parser import BlockDTO, DocumentDTO, LinkDTO, SectionDTO


class DocumentationMapper:
    """Map parser DTOs to SQLAlchemy models."""

    def map_documents(
        self,
        documents: list[DocumentDTO],
    ) -> list[Document]:
        """Convert parsed documents to database models."""
        return [self._map_document(document) for document in documents]

    def _map_document(
        self,
        dto: DocumentDTO,
    ) -> Document:
        document = Document(
            docname=dto.docname,
            source_path=dto.source_path,
            title=dto.title,
        )

        for section in dto.sections:
            self._map_section(
                section,
                document=document,
            )

        for link in dto.links:
            document.links.append(self._map_link(link, document=document))

        return document

    def _map_section(
        self,
        dto: SectionDTO,
        document: Document,
        parent: Section | None = None,
    ) -> Section:
        section = Section(
            title=dto.title,
            level=dto.level,
            position=dto.position,
            start_line=dto.start_line,
            ids=dto.ids,
        )

        document.sections.append(section)

        if parent is not None:
            parent.children.append(section)

        for block in dto.blocks:
            section.blocks.append(self._map_block(block, document=document))

        for child in dto.children:
            self._map_section(
                child,
                document=document,
                parent=section,
            )

        return section

    def _map_block(
        self,
        dto: BlockDTO,
        document: Document,
    ) -> Block:
        block = Block(
            type=dto.type,
            position=dto.position,
            text=dto.text,
            start_line=dto.start_line,
            metadata_=dto.metadata or None,
        )

        for link in dto.links:
            block.links.append(self._map_link(link, document=document))

        return block

    @staticmethod
    def _map_link(
        dto: LinkDTO,
        document: Document,
    ) -> Link:
        return Link(
            document=document,
            target=dto.target,
            text=dto.text,
            type=dto.type,
        )
