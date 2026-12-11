"""Relational model for indexed reStructuredText documentation."""

from __future__ import annotations

from typing import Any

from sqlalchemy import JSON, ForeignKey, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(primary_key=True)
    docname: Mapped[str] = mapped_column(unique=True, index=True)
    source_path: Mapped[str]
    title: Mapped[str | None]

    sections: Mapped[list[Section]] = relationship(
        back_populates="document",
        cascade="all, delete-orphan",
    )

    links: Mapped[list[Link]] = relationship(
        back_populates="document",
        cascade="all, delete-orphan",
    )

    def __repr__(self):
        """String representation of the Document model for debugging purposes."""
        return f"<Doc(name='{self.docname}', path='{self.source_path}')>"


class Section(Base):
    __tablename__ = "sections"

    id: Mapped[int] = mapped_column(primary_key=True)

    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id"),
        index=True,
    )

    parent_id: Mapped[int | None] = mapped_column(ForeignKey("sections.id"), index=True)

    title: Mapped[str]
    level: Mapped[int]
    position: Mapped[int]
    start_line: Mapped[int | None]
    ids: Mapped[list[str]] = mapped_column(JSON, default=list)

    document: Mapped[Document] = relationship(back_populates="sections")

    parent: Mapped[Section | None] = relationship(
        remote_side=[id],
        back_populates="children",
    )

    children: Mapped[list[Section]] = relationship(
        back_populates="parent",
        cascade="all, delete-orphan",
    )

    blocks: Mapped[list[Block]] = relationship(
        back_populates="section", cascade="all, delete-orphan"
    )

    def __repr__(self):
        """String representation of the Section model for debugging purposes."""
        return f"<Section(title='{self.title}', level='{self.level}')>"


class Block(Base):
    __tablename__ = "blocks"

    id: Mapped[int] = mapped_column(primary_key=True)

    section_id: Mapped[int] = mapped_column(
        ForeignKey("sections.id"),
        index=True,
    )

    type: Mapped[str] = mapped_column(index=True)
    position: Mapped[int]
    text: Mapped[str | None] = mapped_column(Text)
    start_line: Mapped[int | None]

    metadata_: Mapped[dict[str, Any] | None] = mapped_column(
        "metadata",
        JSON,
    )

    section: Mapped[Section] = relationship(
        back_populates="blocks",
    )

    links: Mapped[list[Link]] = relationship(
        back_populates="block",
        cascade="all, delete-orphan",
    )

    def __repr__(self):
        """String representation of the Block model for debugging purposes."""
        return f"<Block(type='{self.type}', position='{self.position}')>"


class Link(Base):
    __tablename__ = "links"

    id: Mapped[int] = mapped_column(primary_key=True)

    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id"),
        index=True,
    )

    block_id: Mapped[int | None] = mapped_column(ForeignKey("blocks.id"), index=True)

    target: Mapped[str]
    text: Mapped[str | None]
    type: Mapped[str | None]

    document: Mapped[Document] = relationship(
        back_populates="links",
    )

    block: Mapped[Block | None] = relationship(
        back_populates="links",
    )

    def __repr__(self):
        """String representation of the Link model for debugging purposes."""
        return f"<Link(target='{self.target}', type='{self.type}')>"
