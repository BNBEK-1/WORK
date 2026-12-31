"""Command line interface."""

from __future__ import annotations

import argparse
import sys
from contextlib import closing
from pathlib import Path

from citenotes.index import NotesIndexError, build_index, open_index
from citenotes.search import MIN_COVERAGE, best_line, search
from citenotes.web import HOST, make_server


def _positive(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be 1 or more")
    return number


def _port(value: str) -> int:
    number = int(value)
    if not 0 <= number <= 65535:
        raise argparse.ArgumentTypeError("must be between 0 and 65535")
    return number


def _share(value: str) -> float:
    number = float(value)
    if not 0 <= number <= 1:
        raise argparse.ArgumentTypeError("must be between 0 and 1")
    return number


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="citenotes", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    index = commands.add_parser("index", help="create or update the index of a folder")
    index.add_argument("folder", type=Path)

    find = commands.add_parser("search", help="search an indexed folder")
    find.add_argument("folder", type=Path)
    find.add_argument("query", help='words to find; put a "phrase" in double quotes')
    find.add_argument("-n", "--limit", type=_positive, default=5)
    find.add_argument(
        "--min-coverage",
        type=_share,
        default=MIN_COVERAGE,
        help="share of the query a passage must contain, from 0 to 1 (default: %(default)s)",
    )
    find.add_argument("--full", action="store_true", help="print whole passages")

    serve = commands.add_parser("serve", help="update the index and start a local search page")
    serve.add_argument("folder", type=Path)
    serve.add_argument("--port", type=_port, default=8000, help="default: %(default)s")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Exit codes: 0 found or indexed, 1 not in the notes, 2 error."""
    args = _parser().parse_args(argv)
    if not args.folder.is_dir():
        print(f"Not a folder: {args.folder}", file=sys.stderr)
        return 2

    if args.command == "index":
        report = build_index(args.folder)
        print(
            f"{report.added} added, {report.updated} updated, "
            f"{report.removed} removed, {report.unchanged} unchanged"
        )
        return 0
    if args.command == "serve":
        return _serve(args.folder, args.port)

    try:
        with closing(open_index(args.folder)) as db:
            results = search(db, args.query, args.limit, args.min_coverage)
    except NotesIndexError as error:
        print(error, file=sys.stderr)
        return 2

    if not results:
        print("Not in your notes.")
        return 1
    for number, result in enumerate(results, 1):
        line, text = best_line(result, args.query)
        heading = f"  [{result.heading}]" if result.heading else ""
        print(f"{number}. {result.path}:{line}{heading}")
        body = result.text if args.full else text
        print("\n".join(f"   {row}" for row in body.splitlines()))
        print(
            f"   lines {result.start_line}-{result.end_line}, "
            f"score {result.score:.2f}, covers {result.coverage:.0%} of the query\n"
        )
    return 0


def _serve(folder: Path, port: int) -> int:
    build_index(folder)
    try:
        server = make_server(folder, port)
    except OSError as error:
        print(f"Can't use port {port}: {error.strerror}. Try --port 8001.", file=sys.stderr)
        return 2
    with server:
        print(f"Open http://{HOST}:{server.server_address[1]} (press Ctrl+C to stop)", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print()
    return 0
