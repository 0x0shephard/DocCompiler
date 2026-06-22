from __future__ import annotations

from .models import DocumentBlock
from .tokens import TokenCounter


def block_markdown(block: DocumentBlock, citations: bool = False) -> str:
    text = block.content
    if block.type == "title":
        text = f"# {text.lstrip('# ').strip()}"
    elif block.type == "heading":
        level = min(6, max(2, len(block.heading_path) + 1))
        text = f"{'#' * level} {text.lstrip('# ').strip()}"
    elif block.type == "quote":
        text = "\n".join(f"> {line}" for line in text.splitlines())
    elif block.type == "code" and not text.startswith("```"):
        text = f"```\n{text}\n```"
    if citations:
        location = f"slide {block.slide}" if block.slide else (
            f"page {block.page_start}" if block.page_start else "location unknown"
        )
        text = f"{text}\n\n*[Source: {location}; block {block.id}]*"
    return text


def compile_markdown(
    blocks: list[DocumentBlock], mode: str = "full", token_budget: int | None = None,
    counter: TokenCounter | None = None,
) -> str:
    counter = counter or TokenCounter()
    selected = blocks
    if mode == "outline":
        selected = [b for b in blocks if b.type in {"title", "heading", "slide"}]
    elif mode == "tables_only":
        selected = [b for b in blocks if b.type == "table"]
    elif mode == "figures_only":
        selected = [b for b in blocks if b.type in {"figure", "caption"}]
    elif mode == "compressed":
        selected = [b for b in blocks if b.type not in {"metadata", "footnote", "speaker_notes"}]

    output: list[str] = []
    used = 0
    for block in selected:
        rendered = block_markdown(block)
        cost = counter.count(rendered + "\n\n")
        if token_budget is not None and used + cost > token_budget:
            remaining = token_budget - used
            if remaining > 24 and block.type not in {"table", "code"}:
                output.append(counter.truncate(rendered, remaining))
            break
        output.append(rendered)
        used += cost
    return "\n\n".join(output).strip()

