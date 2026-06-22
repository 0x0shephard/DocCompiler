from __future__ import annotations

import re
from collections import Counter

from .models import DocumentBlock


def clean_blocks(blocks: list[DocumentBlock]) -> list[DocumentBlock]:
    """Normalize text and remove obvious repeated headers/footers and page labels."""
    normalized: list[DocumentBlock] = []
    for block in blocks:
        text = block.content.replace("\u00ad", "")
        text = re.sub(r"(?<=\w)-\n(?=\w)", "", text)
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text).strip()
        if not text or re.fullmatch(r"(?:page\s+)?\d+(?:\s+of\s+\d+)?", text, re.I):
            continue
        block.content = text
        normalized.append(block)

    page_frequency = Counter(
        b.content.casefold() for b in normalized
        if b.page_start is not None and len(b.content) <= 100 and "\n" not in b.content
    )
    pages = len({b.page_start for b in normalized if b.page_start is not None})
    repeated = {text for text, count in page_frequency.items() if pages >= 3 and count >= max(3, pages // 2)}
    return [b for b in normalized if b.content.casefold() not in repeated]


def detect_prompt_injection(text: str) -> list[str]:
    patterns = {
        "instruction override language": r"ignore (?:all |any )?(?:previous|prior|system) instructions",
        "role impersonation language": r"(?:system|assistant)\s*(?:message|prompt)\s*:",
        "credential exfiltration language": r"(?:reveal|print|send).{0,30}(?:api key|password|secret|system prompt)",
    }
    return [label for label, pattern in patterns.items() if re.search(pattern, text, re.I | re.S)]

