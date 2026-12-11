"""Command-line entry points for index building and MCP serving."""

import argparse
import logging
import sqlite3
import sys
from collections.abc import Sequence
from contextlib import redirect_stdout
from importlib import import_module

from sphinx.errors import SphinxError

from .db.indexer import build_index
from .extensions import Registry
from .log import configure_console_logging
from .mcp.server import create_server
from .mcp.transport import serve as serve_mcp


logger = logging.getLogger(__name__)


def _load_plugins(plugins: list[str]) -> Registry:
    registry = Registry()
    for spec in plugins:
        module_name, sep, function = spec.partition(":")
        if not sep or not module_name or not function:
            raise ValueError(
                f"Invalid plugin {spec!r}. Expected module:register_function."
            )
        try:
            logger.debug("Loading plugin %s", spec)
            register = getattr(import_module(module_name), function)
            register(registry)
        except Exception as exc:
            raise RuntimeError(f"Could not register plugin {spec!r}: {exc}") from exc
    return registry


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="docindex-mcp", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build", help="Build a SQLite index")
    build.add_argument("source_dir", help="Directory containing .rst sources")
    build.add_argument("--conf-dir", help="Use conf.py from a separate directory")
    build.add_argument(
        "--exclude", action="append", default=[], help="Exclude a Sphinx glob"
    )
    build.add_argument("--language", help="Override the Sphinx language")
    build.add_argument("--strict", action="store_true", help="Fail on Sphinx warnings")
    build.add_argument(
        "--base-url", help="Override Sphinx html_baseurl for published links"
    )
    build.add_argument("--url-style", choices=("html", "dirhtml"), default="html")

    serve = commands.add_parser("serve", help="Serve a built index over MCP")
    serve.add_argument(
        "--name", default="Documentation", help="Name shown to MCP clients"
    )
    serve.add_argument("--transport", choices=("stdio", "http"), default="stdio")
    serve.add_argument("--host", default="127.0.0.1", help="HTTP bind address")
    serve.add_argument("--port", type=int, default=8000, help="HTTP port")
    serve.add_argument(
        "--allowed-host", action="append", default=[], help="Additional HTTP Host"
    )
    serve.add_argument(
        "--allowed-origin", action="append", default=[], help="Allowed browser Origin"
    )

    for command in (build, serve):
        command.add_argument("--index", required=True, help="Path to the SQLite index")
        command.add_argument(
            "--log-level",
            choices=("DEBUG", "INFO", "WARNING", "ERROR"),
            default="INFO",
            type=str.upper,
            help="Minimum severity for console logs",
        )
        command.add_argument(
            "--color",
            choices=("auto", "always", "never"),
            default="auto",
            help="Color mode for console logs",
        )
        command.add_argument(
            "--plugin",
            action="append",
            default=[],
            metavar="MODULE:FUNCTION",
            help="Load a registration function from an importable Python module",
        )

    args = parser.parse_args(argv)
    configure_console_logging(args.log_level, args.color)
    try:
        if args.command == "build":
            build_index(
                args.source_dir,
                args.index,
                registry=_load_plugins(args.plugin),
                conf_dir=args.conf_dir,
                exclude=args.exclude,
                language=args.language,
                strict=args.strict,
                base_url=args.base_url,
                url_style=args.url_style,
            )
            return 0

        with redirect_stdout(sys.stderr):
            server = create_server(
                args.index, registry=_load_plugins(args.plugin), name=args.name
            )
        serve_mcp(
            server,
            transport=args.transport,
            host=args.host,
            port=args.port,
            allowed_hosts=args.allowed_host,
            allowed_origins=args.allowed_origin,
        )
    except (OSError, ValueError, RuntimeError, sqlite3.Error, SphinxError) as exc:
        logger.error("%s", exc, exc_info=args.log_level == "DEBUG")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
