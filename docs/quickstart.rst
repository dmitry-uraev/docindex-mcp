Quick start
===========

Installation
------------

Install from PyPI with Python 3.11 or later.

.. code-block:: shell

   pip install docindex-mcp-server

Build an index
--------------

Point the builder at a directory of plain ``.rst`` files or a Sphinx source
directory. Replace ``./docs`` with your documentation's source directory.

.. code-block:: shell

   docindex-mcp build ./docs --index ./build/docs.sqlite

If your Sphinx project uses extensions, install them in the environment
that runs the build. See :doc:`configuration` for configuration directories,
exclusions, and published links.

Connect a local client
----------------------

Configure your MCP client to run the following command. Use an absolute
path to the index if the client starts in a different working directory.

.. code-block:: shell

   docindex-mcp serve --index ./build/docs.sqlite

The command uses stdio. Ask your client to find a phrase from your
documentation. It can use the returned document name and section anchor
to retrieve the relevant text. See :doc:`tools` for all tool arguments.

To try a ready-made index or connect over HTTP, follow :doc:`demo`.
