MCP demo
========

The demo serves an index of this handbook through the same MCP tools
available for any rST project.

Run on your computer
--------------------

:doc:`Install docindex-mcp <quickstart>` and
`download the demo index <downloads/docindex-demo.sqlite>`__. Run the
following command in the directory where you saved the file.

.. code-block:: shell

   docindex-mcp serve --index ./docindex-demo.sqlite --transport http

Connect an MCP client to ``http://127.0.0.1:8000/mcp`` and ask it to find
out how plugins are registered. The server has a liveness route at
``http://127.0.0.1:8000/health``.

Host a shared demo
------------------

Run the Streamable HTTP server on a host that can keep a Python process
running. The project also provides a
`demo Dockerfile <https://github.com/dmitry-uraev/docindex-mcp/blob/main/examples/mcp-demo/Dockerfile>`__
that builds the handbook index into a container image. Point MCP clients
at the HTTPS URL for the service's ``/mcp`` route.

When running behind a reverse proxy, pass the public hostname with
``--allowed-host`` and use HTTPS at the proxy. Use public documentation for
an anonymous demo. For restricted documentation, require authentication
at the proxy.
