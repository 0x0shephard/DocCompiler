from __future__ import annotations

import json
import os
from pathlib import Path

from .models import Chunk, CompiledDocument, DocumentBlock


class DocumentStore:
    def __init__(self, root: Path | None = None) -> None:
        configured = os.environ.get("DOCMCP_CACHE_DIR")
        self.root = root or (Path(configured) if configured else Path.home() / ".cache" / "doccompiler-mcp")
        self.root = self.root.expanduser().resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def save(self, document: CompiledDocument) -> None:
        destination = self.root / f"{document.doc_id}.json"
        temporary = destination.with_suffix(".tmp")
        temporary.write_text(json.dumps(document.to_dict(), ensure_ascii=False), encoding="utf-8")
        temporary.replace(destination)

    def load(self, doc_id: str) -> CompiledDocument:
        safe_id = Path(doc_id).name
        path = self.root / f"{safe_id}.json"
        if not path.is_file():
            raise KeyError(f"Unknown document: {doc_id}")
        raw = json.loads(path.read_text(encoding="utf-8"))
        return CompiledDocument(
            doc_id=raw["doc_id"], source_file=raw["source_file"], mime_type=raw["mime_type"],
            file_hash=raw["file_hash"], profile=raw["profile"], engine=raw["engine"],
            blocks=[DocumentBlock(**b) for b in raw["blocks"]],
            chunks=[Chunk(**c) for c in raw["chunks"]], markdown=raw["markdown"],
            report=raw["report"], created_at=raw["created_at"],
        )

    def delete(self, doc_id: str) -> bool:
        path = self.root / f"{Path(doc_id).name}.json"
        if path.exists():
            path.unlink()
            return True
        return False
