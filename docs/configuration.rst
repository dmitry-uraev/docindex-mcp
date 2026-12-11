Configuration
=============

Source selection
----------------

The build command takes a source directory and a required ``--index`` path.
The output directory is created as needed. A successful build replaces the
previous index after all registered builders finish.

.. list-table::
   :header-rows: 1
   :widths: 22 78

   * - Build option
     - Effect
   * - ``--conf-dir PATH``
     - Use a ``conf.py`` from another directory. The source directory's
       configuration is used by default when present.
   * - ``--exclude PATTERN``
     - Add a Sphinx exclusion pattern. Repeat the option to omit multiple
       directories or groups of include-only files.
   * - ``--language LANGUAGE``
     - Override the Sphinx language. A build uses one language.
   * - ``--strict``
     - Treat Sphinx warnings as errors.
   * - ``--base-url URL``
     - Set the published website URL used in MCP results. Defaults to
       Sphinx's ``html_baseurl`` when configured.
   * - ``--url-style {html,dirhtml}``
     - Match the published site's page paths. Defaults to ``html``.

Sphinx configuration files and Python extensions can execute code during
indexing. Install the extensions required by the source project and use
source trees you trust.

Serving an index
----------------

The serve command requires ``--index`` and uses stdio by default. Set
``--name`` to change the name shown to MCP clients. For Streamable HTTP,
set ``--transport http``. The default bind address is ``127.0.0.1`` and
the default port is ``8000``. Use ``--host`` and ``--port`` to override them.

Repeat ``--allowed-host`` to allow additional HTTP Host headers and
``--allowed-origin`` to allow browser origins. See :doc:`demo` for an HTTP
example and deployment details.

Both commands accept repeatable ``--plugin MODULE:FUNCTION`` arguments.
Use the same plugin registration at build time and when serving its data.
See :doc:`extensions`.

Console logs
------------

Both commands support ``--log-level`` with ``DEBUG``, ``INFO``,
``WARNING``, and ``ERROR``. The default is ``INFO``. Use ``--color``
with ``auto``, ``always``, or ``never``. Automatic mode colors level
labels on a terminal and respects the ``NO_COLOR`` environment variable.

Diagnostics go to stderr. In stdio mode, stdout carries MCP messages.
Applications that import the Python API can configure the
``docindex_mcp`` logger through Python's standard logging module.
