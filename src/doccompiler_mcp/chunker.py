from __future__ import annotations

from .compiler import block_markdown
from .models import Chunk, DocumentBlock
from .tokens import TokenCounter


def chunk_blocks(blocks: list[DocumentBlock], max_tokens: int = 700, overlap: int = 80) -> list[Chunk]:
    if max_tokens < 64:
        raise ValueError("max_tokens must be at least 64")
    if overlap < 0 or overlap >= max_tokens:
        raise ValueError("overlap must be non-negative and smaller than max_tokens")
    counter = TokenCounter()
    groups: list[list[DocumentBlock]] = []
    current: list[DocumentBlock] = []
    current_tokens = 0
    for block in blocks:
        cost = counter.count(block_markdown(block))
        if current and current_tokens + cost > max_tokens:
            groups.append(current)
            carry: list[DocumentBlock] = []
            carry_tokens = 0
            for previous in reversed(current):
                previous_cost = counter.count(block_markdown(previous))
                if previous.type == "table" or carry_tokens + previous_cost > overlap:
                    break
                carry.insert(0, previous)
                carry_tokens += previous_cost
            current = carry
            current_tokens = carry_tokens
        current.append(block)
        current_tokens += cost
    if current:
        groups.append(current)

    chunks: list[Chunk] = []
    for index, group in enumerate(groups):
        content = "\n\n".join(block_markdown(b) for b in group)
        pages = [b.page_start for b in group if b.page_start is not None]
        chunks.append(Chunk(
            id=f"chunk_{index}", index=index, content_md=content,
            block_ids=[b.id for b in group], heading_path=group[-1].heading_path,
            page_start=min(pages) if pages else None, page_end=max(pages) if pages else None,
            token_count=counter.count(content),
        ))
    return chunks

