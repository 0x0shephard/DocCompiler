from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal

BlockType = Literal[
    "title", "heading", "paragraph", "list", "table", "figure", "caption",
    "formula", "code", "quote", "footnote", "slide", "speaker_notes", "metadata",
]


@dataclass(slots=True)
class DocumentBlock:
    id: str
    index: int
    type: BlockType
    content: str
    heading_path: list[str] = field(default_factory=list)
    page_start: int | None = None
    page_end: int | None = None
    slide: int | None = None
    bbox: list[float] | None = None
    confidence: float = 1.0
    token_count: int = 0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class Chunk:
    id: str
    index: int
    content_md: str
    block_ids: list[str]
    heading_path: list[str]
    page_start: int | None
    page_end: int | None
    token_count: int

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class Inspection:
    file_uri: str
    filename: str
    mime_type: str
    size_bytes: int
    file_hash: str
    page_count: int | None
    is_scanned: bool
    has_tables: bool
    has_figures: bool
    has_formulas: bool
    recommended_profile: str
    recommended_engine: str
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class CompiledDocument:
    doc_id: str
    source_file: str
    mime_type: str
    file_hash: str
    profile: str
    engine: str
    blocks: list[DocumentBlock]
    chunks: list[Chunk]
    markdown: str
    report: dict[str, Any]
    created_at: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "doc_id": self.doc_id,
            "source_file": self.source_file,
            "mime_type": self.mime_type,
            "file_hash": self.file_hash,
            "profile": self.profile,
            "engine": self.engine,
            "blocks": [b.to_dict() for b in self.blocks],
            "chunks": [c.to_dict() for c in self.chunks],
            "markdown": self.markdown,
            "report": self.report,
            "created_at": self.created_at,
        }

