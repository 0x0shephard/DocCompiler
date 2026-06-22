from __future__ import annotations

import csv
import html
import re
import zipfile
from abc import ABC, abstractmethod
from pathlib import Path

from .models import DocumentBlock, Inspection


class ParserError(RuntimeError):
    pass


class ParserAdapter(ABC):
    name: str

    @abstractmethod
    def available(self) -> bool: ...

    @abstractmethod
    def convert(self, path: Path, inspection: Inspection) -> list[DocumentBlock]: ...


def _blocks_from_markdown(text: str) -> list[DocumentBlock]:
    blocks: list[DocumentBlock] = []
    headings: list[str] = []
    for raw in re.split(r"\n\s*\n", text.strip()):
        raw = raw.strip()
        if not raw:
            continue
        match = re.match(r"^(#{1,6})\s+(.+)", raw)
        kind = "paragraph"
        if match:
            level, title = len(match.group(1)), match.group(2).strip()
            headings = headings[: level - 1] + [title]
            kind = "title" if level == 1 and not blocks else "heading"
        elif raw.startswith("|") and "|" in raw[1:]:
            kind = "table"
        elif raw.startswith("```"):
            kind = "code"
        elif raw.startswith(("- ", "* ", "1. ")):
            kind = "list"
        blocks.append(DocumentBlock(
            id=f"block_{len(blocks)}", index=len(blocks), type=kind,
            content=raw, heading_path=list(headings),
        ))
    return blocks


class MarkItDownAdapter(ParserAdapter):
    name = "markitdown"

    def available(self) -> bool:
        try:
            import markitdown  # noqa: F401
            return True
        except ImportError:
            return False

    def convert(self, path: Path, inspection: Inspection) -> list[DocumentBlock]:
        try:
            from markitdown import MarkItDown
            result = MarkItDown().convert(str(path))
            return _blocks_from_markdown(result.text_content)
        except ImportError as exc:
            raise ParserError("MarkItDown is not installed; install doccompiler-mcp[parsers]") from exc


class BuiltinAdapter(ParserAdapter):
    """Dependency-free parser for text, HTML, CSV, DOCX and PPTX."""

    name = "builtin"

    def available(self) -> bool:
        return True

    def convert(self, path: Path, inspection: Inspection) -> list[DocumentBlock]:
        suffix = path.suffix.lower()
        if suffix in {".md", ".txt"}:
            return _blocks_from_markdown(path.read_text(encoding="utf-8", errors="replace"))
        if suffix in {".html", ".htm"}:
            source = path.read_text(encoding="utf-8", errors="replace")
            source = re.sub(r"<(script|style)\b[^>]*>.*?</\1>", "", source, flags=re.I | re.S)
            source = re.sub(r"<h([1-6])\b[^>]*>(.*?)</h\1>", lambda m: f"\n\n{'#' * int(m.group(1))} {m.group(2)}\n\n", source, flags=re.I | re.S)
            source = re.sub(r"<(br|/p|/li|/tr)>\s*", "\n", source, flags=re.I)
            return _blocks_from_markdown(html.unescape(re.sub(r"<[^>]+>", "", source)))
        if suffix == ".csv":
            with path.open(newline="", encoding="utf-8-sig") as handle:
                rows = list(csv.reader(handle))
            if not rows:
                return []
            width = max(len(row) for row in rows)
            padded = [row + [""] * (width - len(row)) for row in rows]
            lines = ["| " + " | ".join(row) + " |" for row in padded]
            lines.insert(1, "| " + " | ".join(["---"] * width) + " |")
            return [DocumentBlock("block_0", 0, "table", "\n".join(lines))]
        if suffix == ".docx":
            return self._office_xml(path, "word/document.xml", None)
        if suffix == ".pptx":
            with zipfile.ZipFile(path) as archive:
                names = sorted(
                    (n for n in archive.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)),
                    key=lambda n: int(re.search(r"\d+", Path(n).stem).group()),
                )
                blocks: list[DocumentBlock] = []
                for slide_no, name in enumerate(names, 1):
                    text = self._xml_text(archive.read(name).decode("utf-8", "replace"))
                    if text:
                        blocks.append(DocumentBlock(
                            f"block_{len(blocks)}", len(blocks), "slide", text,
                            heading_path=[text.splitlines()[0]], slide=slide_no,
                        ))
                return blocks
        raise ParserError(f"No built-in parser for {suffix or inspection.mime_type}")

    def _office_xml(self, path: Path, member: str, page: int | None) -> list[DocumentBlock]:
        with zipfile.ZipFile(path) as archive:
            text = self._xml_text(archive.read(member).decode("utf-8", "replace"))
        return _blocks_from_markdown(text)

    @staticmethod
    def _xml_text(source: str) -> str:
        source = re.sub(r"</(?:w:p|a:p)>", "\n\n", source)
        source = re.sub(r"</(?:w:tr|a:tr)>", "\n", source)
        values = re.findall(r"<(?:w:t|a:t)(?:\s[^>]*)?>(.*?)</(?:w:t|a:t)>", source, re.S)
        # Preserve paragraph delimiters by parsing the already annotated stream.
        marked = re.sub(r"<(?:w:t|a:t)(?:\s[^>]*)?>(.*?)</(?:w:t|a:t)>", lambda m: html.unescape(m.group(1)), source, flags=re.S)
        marked = re.sub(r"<[^>]+>", "", marked)
        return html.unescape(marked).strip() if values else ""


class PdfAdapter(ParserAdapter):
    name = "pypdf"

    def available(self) -> bool:
        try:
            import pypdf  # noqa: F401
            return True
        except ImportError:
            return False

    def convert(self, path: Path, inspection: Inspection) -> list[DocumentBlock]:
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise ParserError("PDF support requires doccompiler-mcp[parsers]") from exc
        blocks: list[DocumentBlock] = []
        for page_no, page in enumerate(PdfReader(str(path)).pages, 1):
            text = (page.extract_text() or "").strip()
            for parsed in _blocks_from_markdown(text):
                parsed.id = f"block_{len(blocks)}"
                parsed.index = len(blocks)
                parsed.page_start = parsed.page_end = page_no
                blocks.append(parsed)
        return blocks


def choose_adapter(path: Path, profile: str, inspection: Inspection) -> ParserAdapter:
    if path.suffix.lower() == ".pdf":
        pdf = PdfAdapter()
        if pdf.available():
            return pdf
    fast = MarkItDownAdapter()
    if profile != "builtin" and fast.available():
        return fast
    return BuiltinAdapter()

