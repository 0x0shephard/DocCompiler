# DocCompiler MCP

DocCompiler MCP turns local PDFs, DOCX files, PowerPoint decks, HTML, CSV, Markdown, and text into clean, token-efficient context for AI agents. Markdown is the artifact; context is the product.

This repository implements the local-first MVP from the technical plan:

- FastMCP tools and document resources
- automatic file inspection and parser selection
- normalized, provenance-bearing document blocks
- cleanup, heading-aware chunking, and token budgeting
- BM25-style search and query-focused context
- conversion quality and prompt-injection reports
- content-hash caching
- a small command-line interface

## Install

Python 3.11 or newer is required.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[parsers,tokens,dev]'
```

The base package is intentionally small. `parsers` adds MarkItDown and PDF support; without it, DOCX, PPTX, HTML, CSV, Markdown, and text still work through dependency-free adapters.

## CLI

```bash
docmcp inspect ./paper.pdf
docmcp convert ./report.docx --out report.md
docmcp serve --transport stdio
docmcp serve --transport streamable-http
```

Compiled artifacts are cached under `~/.cache/doccompiler-mcp`. Set `DOCMCP_CACHE_DIR` to change the location.

## MCP client setup

For a stdio client, add a server entry like this after installing the package:

```json
{
  "mcpServers": {
    "doccompiler": {
      "command": "/absolute/path/to/.venv/bin/docmcp",
      "args": ["serve", "--transport", "stdio"],
      "env": {
        "DOCMCP_CACHE_DIR": "/absolute/path/to/a/private/cache"
      }
    }
  }
}
```

Available tools:

- `inspect_document`
- `convert_document`
- `get_markdown`
- `get_context`
- `get_chunks`
- `search_document`
- `get_conversion_report`
- `delete_document`

The intended agent flow is `convert_document`, then `get_context` with a query and token budget. By default, returned context is clearly fenced as untrusted document text and includes block/page or slide citations.

## Parser behavior

The router prefers PyPDF for PDFs and MarkItDown for other formats when those packages are installed. It falls back to built-in OOXML/HTML/CSV/text readers. The `builtin` profile forces the dependency-free reader, which is useful for deterministic tests.

OCR, Docling, Marker/MinerU, cloud uploads, queues, Postgres, object storage, and the dashboard remain follow-on work. The adapter boundary is already present so those engines can be added without changing MCP tool contracts.

## Develop

```bash
pytest
python -m compileall -q src
```

The cache stores normalized JSON only. Original documents are read locally and are never copied into the cache.

