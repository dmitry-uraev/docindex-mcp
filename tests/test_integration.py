import asyncio
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from docindex_mcp.db.indexer import build_index
from docindex_mcp.extensions import Registry
from docindex_mcp.mcp.server import create_server

PLUGIN = '''
import json
import os

from sqlalchemy import ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from docindex_mcp.db.database import Database
from docindex_mcp.db.models import Document


class Base(DeclarativeBase):
    pass


class Station(Base):
    __tablename__ = "stations"

    name: Mapped[str] = mapped_column(primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey(Document.id))
    elevation: Mapped[int]


def build(context):
    context.session.add(Station(name="ridge", document_id=context.documents[0].id, elevation=460))
    context.records.put("ridge", {"elevation_m": 460})


def endpoints(registrar, records):
    @registrar.tool()
    def get_station(station_id: str) -> dict[str, int]:
        """Return station metadata by ID."""
        with Database(os.environ["STATION_INDEX"]).session() as session:
            station = session.get(Station, station_id)
            return {"elevation_m": station.elevation}

    @registrar.resource("catalog", mime_type="application/json")
    def catalog() -> str:
        return json.dumps(records.list_keys())

    @registrar.resource("station/{key}", mime_type="application/json")
    def station(key: str) -> str:
        return json.dumps(records.get(key))


def register(registry):
    registry.register(
        "stations", build=build, register_endpoints=endpoints, tables=(Station.__table__,)
    )
'''


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.docs = self.root / "docs"
        self.docs.mkdir()
        self.database = self.root / "index ?#.sqlite"
        self.write(
            "handbook.rst",
            "Weather Station\n===============\n\nCafé conditions.\n\n"
            "Rainfall\n--------\n\nCheck the gauge every morning.\n",
        )

    def write(self, name, text):
        (self.docs / name).write_text(text, encoding="utf-8")

    def test_cli_stdio_without_plugins(self):
        command = ["-m", "docindex_mcp.cli"]
        options = ["--index", str(self.database)]
        built = subprocess.run(
            [sys.executable, *command, "build", str(self.docs), *options],
            check=True,
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(built.stdout, "")
        self.assertIn("Parsed 1 reStructuredText documents", built.stderr)
        self.assertIn("Wrote index", built.stderr)

        async def verify():
            env = (
                {"PYTHONPATH": os.environ["PYTHONPATH"]}
                if "PYTHONPATH" in os.environ
                else None
            )
            params = StdioServerParameters(
                command=sys.executable, args=[*command, "serve", *options], env=env
            )
            async with stdio_client(params) as (reader, writer):
                async with ClientSession(reader, writer) as client:
                    await client.initialize()
                    self.assertEqual(
                        {tool.name for tool in (await client.list_tools()).tools},
                        {
                            "list_documents",
                            "get_document",
                            "get_section",
                            "search_docs",
                        },
                    )
                    results = await client.call_tool("search_docs", {"query": "gauge"})
                    self.assertFalse(results.is_error, results.content)
                    self.assertEqual(
                        results.structured_content["result"][0]["docname"], "handbook"
                    )

        asyncio.run(asyncio.wait_for(verify(), timeout=30))

    def test_cli_stdio_with_extension(self):
        (self.root / "station_index.py").write_text(PLUGIN, encoding="utf-8")
        module_paths = [str(self.root)]
        if os.environ.get("PYTHONPATH"):
            module_paths.append(os.environ["PYTHONPATH"])
        env = {
            "PYTHONPATH": os.pathsep.join(module_paths),
            "STATION_INDEX": str(self.database),
        }
        command = ["-m", "docindex_mcp.cli"]
        options = ["--index", str(self.database), "--plugin", "station_index:register"]
        subprocess.run(
            [sys.executable, *command, "build", str(self.docs), "--strict", *options],
            env={**os.environ, **env},
            check=True,
            capture_output=True,
            text=True,
            timeout=30,
        )

        async def verify():
            params = StdioServerParameters(
                command=sys.executable, args=[*command, "serve", *options], env=env
            )
            async with stdio_client(params) as (reader, writer):
                async with ClientSession(reader, writer) as client:
                    await client.initialize()
                    tools = {tool.name for tool in (await client.list_tools()).tools}
                    self.assertEqual(
                        tools,
                        {
                            "list_documents",
                            "get_document",
                            "get_section",
                            "search_docs",
                            "stations_get_station",
                        },
                    )

                    async def call(name, args):
                        result = await client.call_tool(name, args)
                        self.assertFalse(result.is_error, result.content)
                        return result.structured_content

                    listing = await call("list_documents", {})
                    self.assertEqual(listing["result"][0]["name"], "handbook")
                    results = await call("search_docs", {"query": "CAFÉ"})
                    self.assertEqual(results["result"][0]["docname"], "handbook")
                    outline = await call("get_document", {"docname": "handbook"})
                    self.assertEqual(
                        outline["result"]["sections"][1]["anchor"], "rainfall"
                    )
                    section = await call(
                        "get_section", {"docname": "handbook", "anchor": "rainfall"}
                    )
                    self.assertEqual(
                        section["result"]["text"], "Check the gauge every morning."
                    )
                    station = await call(
                        "stations_get_station", {"station_id": "ridge"}
                    )
                    self.assertEqual(station["elevation_m"], 460)
                    resource = await client.read_resource(
                        "docs://extensions/stations/catalog"
                    )
                    self.assertEqual(json.loads(resource.contents[0].text), ["ridge"])
                    resource = await client.read_resource(
                        "docs://extensions/stations/station/ridge"
                    )
                    self.assertEqual(
                        json.loads(resource.contents[0].text), {"elevation_m": 460}
                    )

        asyncio.run(asyncio.wait_for(verify(), timeout=30))

    def test_sphinx_configuration_includes_and_urls(self):
        conf = self.root / "conf"
        conf.mkdir()
        (conf / "conf.py").write_text(
            "root_doc = 'handbook'\nhtml_baseurl = 'https://guide.example/'\n"
            "exclude_patterns = ['hidden.rst']\n",
            encoding="utf-8",
        )
        self.write(
            "handbook.rst",
            "Field Handbook\n==============\n\n.. include:: fragment.inc\n\n"
            ".. only:: html\n\n   Read the display outdoors.\n",
        )
        self.write("fragment.inc", "Bring a notebook.\n")
        self.write("hidden.rst", "Hidden text.\n")
        self.write("draft.rst", ".. missing-directive::\n")
        build_index(
            self.docs,
            self.database,
            conf_dir=conf,
            exclude=["draft.rst"],
            strict=True,
            url_style="dirhtml",
        )
        with closing(sqlite3.connect(self.database)) as connection:
            self.assertEqual(
                connection.execute("SELECT docname FROM documents").fetchall(),
                [("handbook",)],
            )
            self.assertEqual(
                connection.execute(
                    "SELECT value FROM metadata WHERE key='url_style'"
                ).fetchone(),
                ("dirhtml",),
            )
            blocks = {row[0] for row in connection.execute("SELECT text FROM blocks")}
            self.assertIn("Bring a notebook.", blocks)
            self.assertIn("Read the display outdoors.", blocks)

    def test_failed_rebuild_keeps_previous_index(self):
        build_index(self.docs, self.database)
        original = self.database.read_bytes()

        def fails(context):
            context.records.put("ridge", {"elevation_m": 460})
            raise ValueError("incomplete source")

        registry = Registry()
        registry.register("stations", build=fails, register_endpoints=lambda *_: None)
        with self.assertRaisesRegex(RuntimeError, "incomplete source"):
            build_index(self.docs, self.database, registry=registry)
        self.assertEqual(self.database.read_bytes(), original)
        with self.assertRaisesRegex(ValueError, "absent from the index"):
            create_server(self.database, registry=registry)
        with self.assertRaisesRegex(ValueError, "already registered"):
            registry.register(
                "stations", build=fails, register_endpoints=lambda *_: None
            )

    def test_invalid_index_is_rejected(self):
        with closing(sqlite3.connect(self.database)) as connection:
            connection.execute("PRAGMA user_version = 999")
        with self.assertRaisesRegex(ValueError, "schema version"):
            create_server(self.database)
