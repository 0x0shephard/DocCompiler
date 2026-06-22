from __future__ import annotations

from typing import Literal

from fastmcp import FastMCP

from .service import DocumentService

mcp = FastMCP("DocCompiler MCP")
service = DocumentService()


@mcp.tool()
def inspect_document(file_uri: str) -> dict:
    """Inspect a local document and recommend a conversion strategy."""
    return service.inspect(file_uri)


@mcp.tool()
def convert_document(
    file_uri: str,
    profile: Literal["auto", "fast", "layout", "scientific", "scanned", "slides", "builtin"] = "auto",
    output: Literal["markdown", "json", "chunks", "all"] = "all",
    token_budget: int | None = None,
    force: bool = False,
) -> dict:
    """Convert a local document to normalized blocks, Markdown, and RAG chunks."""
    return service.convert(file_uri, profile, output, token_budget, force)


@mcp.tool()
def get_markdown(
    doc_id: str,
    mode: Literal["full", "compressed", "outline", "tables_only", "figures_only"] = "full",
    token_budget: int | None = None,
) -> dict:
    """Return a selected Markdown build, optionally constrained to a token budget."""
    return service.get_markdown(doc_id, mode, token_budget)


@mcp.tool()
def get_context(doc_id: str, query: str, token_budget: int = 3000, include_citations: bool = True, safe_context: bool = True) -> dict:
    """Return the most relevant cited blocks for a query within a token budget."""
    return service.get_context(doc_id, query, token_budget, include_citations, safe_context)


@mcp.tool()
def get_chunks(doc_id: str, max_tokens: int = 700, overlap: int = 80) -> dict:
    """Return heading-aware, provenance-preserving chunks."""
    return service.get_chunks(doc_id, max_tokens, overlap)


@mcp.tool()
def search_document(doc_id: str, query: str, limit: int = 5) -> dict:
    """Keyword-search normalized document blocks with BM25 ranking."""
    return service.search(doc_id, query, limit)


@mcp.tool()
def get_conversion_report(doc_id: str) -> dict:
    """Return conversion quality, token, duplication, and safety signals."""
    return service.get_report(doc_id)


@mcp.tool()
def delete_document(doc_id: str) -> dict:
    """Delete a compiled document from the local cache."""
    return service.delete(doc_id)


@mcp.resource("resource://documents/{doc_id}/markdown")
def markdown_resource(doc_id: str) -> str:
    return service.get_markdown(doc_id)["markdown"]


@mcp.resource("resource://documents/{doc_id}/report")
def report_resource(doc_id: str) -> str:
    import json
    return json.dumps(service.get_report(doc_id), ensure_ascii=False)


def run(transport: str = "stdio") -> None:
    mcp.run(transport=transport)


if __name__ == "__main__":
    run()

