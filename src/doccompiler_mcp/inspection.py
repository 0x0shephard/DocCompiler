from __future__ import annotations

import hashlib
import mimetypes
import re
import zipfile
from pathlib import Path

from .models import Inspection


SUPPORTED = {".pdf", ".docx", ".pptx", ".html", ".htm", ".csv", ".md", ".txt"}


def resolve_local_uri(file_uri: str) -> Path:
    if file_uri.startswith("file://"):
        from urllib.parse import unquote, urlparse
        path = Path(unquote(urlparse(file_uri).path))
    elif "://" in file_uri:
        raise ValueError("MVP local mode accepts paths and file:// URIs only")
    else:
        path = Path(file_uri).expanduser()
    path = path.resolve()
    if not path.is_file():
        raise FileNotFoundError(f"Document not found: {path}")
    if path.suffix.lower() not in SUPPORTED:
        raise ValueError(f"Unsupported file type: {path.suffix or 'unknown'}")
    return path


def inspect_path(path: Path) -> Inspection:
    data = path.read_bytes()
    mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    suffix = path.suffix.lower()
    page_count: int | None = None
    warnings: list[str] = []
    if suffix == ".pptx":
        with zipfile.ZipFile(path) as archive:
            page_count = sum(bool(re.fullmatch(r"ppt/slides/slide\d+\.xml", n)) for n in archive.namelist())
    elif suffix == ".pdf":
        # Cheap and dependency-free estimate; conversion adapter obtains authoritative pages.
        page_count = len(re.findall(rb"/Type\s*/Page\b", data)) or None
        if b"/Font" not in data:
            warnings.append("PDF may be scanned; OCR is not included in the local MVP")
    profile = "slides" if suffix == ".pptx" else "layout" if suffix == ".pdf" else "fast"
    engine = "pypdf" if suffix == ".pdf" else "markitdown"
    return Inspection(
        file_uri=str(path), filename=path.name, mime_type=mime, size_bytes=len(data),
        file_hash=hashlib.sha256(data).hexdigest(), page_count=page_count,
        is_scanned=suffix == ".pdf" and b"/Font" not in data,
        has_tables=suffix in {".csv", ".xlsx"} or b"<w:tbl" in data,
        has_figures=b"/Image" in data or b"ppt/media/" in data,
        has_formulas=b"<m:oMath" in data, recommended_profile=profile,
        recommended_engine=engine, warnings=warnings,
    )

