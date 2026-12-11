"""Read-only queries against the core documentation tables."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Block, Document, Section


class DocumentationRepository:
    """Read-only access to documentation database."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def list_documents(self) -> list[Document]:
        stmt = select(Document).order_by(Document.docname)
        return list(self.session.scalars(stmt))

    def get_document(self, docname: str) -> Document | None:
        stmt = select(Document).where(Document.docname == docname)
        return self.session.scalar(stmt)

    def get_section(self, section_id: int) -> Section | None:
        return self.session.get(Section, section_id)

    def search(self, query: str, limit: int = 5) -> list[Block]:
        stmt = (
            select(Block)
            .where(Block.text.ilike(f"%{query}%"))
            .order_by(Block.id)
            .limit(limit)
        )
        return list(self.session.scalars(stmt))
