from __future__ import annotations

import argparse
import json
from pathlib import Path

from .service import DocumentService


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="docmcp", description="Compile documents into agent-ready Markdown")
    commands = parser.add_subparsers(dest="command", required=True)
    convert = commands.add_parser("convert", help="convert a local document")
    convert.add_argument("file")
    convert.add_argument("--profile", default="auto")
    convert.add_argument("--out", type=Path)
    convert.add_argument("--token-budget", type=int)
    inspect = commands.add_parser("inspect", help="inspect a local document")
    inspect.add_argument("file")
    serve = commands.add_parser("serve", help="run the MCP server")
    serve.add_argument("--transport", choices=["stdio", "streamable-http"], default="stdio")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    if args.command == "serve":
        from .server import run
        run(args.transport)
        return
    service = DocumentService()
    if args.command == "inspect":
        print(json.dumps(service.inspect(args.file), indent=2))
        return
    result = service.convert(args.file, profile=args.profile, output="markdown", token_budget=args.token_budget)
    markdown = result["markdown"]
    if args.out:
        args.out.write_text(markdown, encoding="utf-8")
        print(f"Wrote {args.out} ({result['doc_id']})")
    else:
        print(markdown)


if __name__ == "__main__":
    main()

