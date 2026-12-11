# docindex-mcp

[![Documentation build](https://github.com/dmitry-uraev/docindex-mcp/actions/workflows/docs.yml/badge.svg?branch=main)](https://dmitry-uraev.github.io/docindex-mcp/)
[![Build and tests](https://github.com/dmitry-uraev/docindex-mcp/actions/workflows/quality.yml/badge.svg?branch=main)](https://github.com/dmitry-uraev/docindex-mcp/actions/workflows/quality.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue?logo=python&logoColor=white)](https://www.python.org/downloads/)
[![PyPI](https://img.shields.io/pypi/v/docindex-mcp-server)](https://pypi.org/project/docindex-mcp-server/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/dmitry-uraev/docindex-mcp/blob/main/LICENSE)

![docindex-mcp builds a SQLite index from rST files and serves MCP tools to agents](https://raw.githubusercontent.com/dmitry-uraev/docindex-mcp/main/docs/images/docindex-flow.png)

Turn reStructuredText documentation into a searchable MCP server. Build a
SQLite index from plain rST files or a Sphinx project, then let MCP clients
search the text, browse page outlines, and read sections.

- Lightweight, yet efficient: no embedding models required.
- Includes predefined tools for documentation navigation and search.
- Run locally over stdio or serve an index over Streamable HTTP.
- Supports custom data and MCP tools through Python extensions.
- Build once and serve the same index wherever it is needed.

## Installation

```sh
pip install docindex-mcp-server
```

## Quick start

Replace `./docs` with the path to your documentation sources.

```sh
docindex-mcp build ./docs --index ./build/docs.sqlite
docindex-mcp serve --index ./build/docs.sqlite
```

Configure your MCP client to run the serve command over stdio. For an HTTP
endpoint, start the server with `--transport http`.

## Documentation

- [Quick start](https://dmitry-uraev.github.io/docindex-mcp/quickstart.html)
- [Configuration and logging](https://dmitry-uraev.github.io/docindex-mcp/configuration.html)
- [MCP tools](https://dmitry-uraev.github.io/docindex-mcp/tools.html)
- [Writing extensions](https://dmitry-uraev.github.io/docindex-mcp/extensions.html)
- [HTTP demo](https://dmitry-uraev.github.io/docindex-mcp/demo.html)
- [Contributing](https://github.com/dmitry-uraev/docindex-mcp/blob/main/CONTRIBUTING.md)

## License

Licensed under the [MIT License](https://github.com/dmitry-uraev/docindex-mcp/blob/main/LICENSE).
