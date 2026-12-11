docindex-mcp
============

Give MCP clients access to your reStructuredText documentation. The index
stores pages, sections, links, and text in SQLite. Clients can search for a
phrase, inspect a page outline, and retrieve the section that answers their
question.

.. image:: images/docindex-flow.png
   :alt: docindex-mcp builds a SQLite index from rST files and serves MCP tools to agents.

The same package runs over stdio for a local client or Streamable HTTP for
a shared service. Python extensions can index additional data and expose
their own tools and resources alongside the documentation.

.. toctree::
   :maxdepth: 2

   quickstart
   configuration
   tools
   extensions
   demo
