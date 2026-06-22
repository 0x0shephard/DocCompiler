import pytest

from doccompiler_mcp.chunker import chunk_blocks
from doccompiler_mcp.models import DocumentBlock


def test_chunks_preserve_provenance() -> None:
    blocks = [
        DocumentBlock(f"block_{i}", i, "paragraph", f"Paragraph {i} " + "detail " * 60, ["Section"], i + 1, i + 1)
        for i in range(4)
    ]
    chunks = chunk_blocks(blocks, max_tokens=100, overlap=20)

    assert len(chunks) >= 2
    assert chunks[0].block_ids
    assert chunks[0].page_start == 1
    assert all(chunk.token_count > 0 for chunk in chunks)


def test_invalid_chunk_settings() -> None:
    with pytest.raises(ValueError):
        chunk_blocks([], max_tokens=20)
    with pytest.raises(ValueError):
        chunk_blocks([], overlap=700)

