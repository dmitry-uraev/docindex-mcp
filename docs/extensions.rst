Extensions
==========

Extensions run during index construction and can register MCP tools and
resources. The index stores extension records as JSON values under unique
keys scoped to each extension. Extensions can also own tables in the same
SQLite database.

Register a builder and a tool
-----------------------------

Save the plugin as ``station_index.py`` next to the ``docs/`` directory.
The builder adds one station record to the index, and the MCP tool reads it.

.. code-block:: python

   from docindex_mcp.extensions import BuildContext, RecordsReader, Registry
   from docindex_mcp.mcp.server import Endpoints


   def build_stations(context: BuildContext) -> None:
       context.records.put("ridge", {"elevation_m": 460})


   def register_endpoints(endpoints: Endpoints, records: RecordsReader) -> None:
       @endpoints.tool()
       def get_station() -> dict[str, int]:
           """Return metadata for the Ridge station."""
           return records.get("ridge")


   def register(registry: Registry) -> None:
       registry.register(
           "stations",
           build=build_stations,
           register_endpoints=register_endpoints,
       )

Run both commands from the directory containing ``station_index.py``.
``PYTHONPATH=.`` makes the plugin importable.

.. code-block:: shell

   PYTHONPATH=. docindex-mcp build ./docs --index build/docs.sqlite \
       --plugin station_index:register
   PYTHONPATH=. docindex-mcp serve --index build/docs.sqlite \
       --plugin station_index:register

Call ``stations_get_station`` without arguments to get
``{"elevation_m": 460}``.

Tools and resources can use
synchronous or asynchronous handlers. Resource paths can use the MCP SDK's
URI template syntax. Use ``records.list_keys(after=last_key)`` when listing
large collections.

Add relational data
-------------------

Pass declarative models' ``__table__`` objects in
``Registry.register(..., tables=(...))``. The builder creates the
registered tables and the rST document tables. Extension models can share
``docindex_mcp.db.models.Base`` or use separate metadata. To reference a core
table across metadata, pass the column directly, for example
``ForeignKey(Document.id)``.

The builder receives persisted documents in ``context.documents`` and the
active SQLAlchemy session in ``context.session``. Add rows through that
session and leave transaction management to the index builder. At serve
time, open a read-only session with
``docindex_mcp.db.database.Database(index_path).session()``.

Integrate with a Python application
-----------------------------------

Create a registry and use it for both building and serving.

.. code-block:: python

   from docindex_mcp.db.indexer import build_index
   from docindex_mcp.extensions import Registry
   from docindex_mcp.mcp.server import create_server
   from docindex_mcp.mcp.transport import serve

   from station_index import register

   registry = Registry()
   register(registry)
   build_index("./docs", "./build/docs.sqlite", registry=registry)
   server = create_server("./build/docs.sqlite", registry=registry)
   serve(server, transport="http")

To provide your own set of tools, pass ``include_builtin_tools=False`` to
``create_server`` and add handlers to the returned MCP SDK server. Use
``endpoints.tool(namespaced=False)`` when a tool needs an existing public
name.
