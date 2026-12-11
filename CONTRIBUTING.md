# Contributing

Use Python 3.11 or newer and [uv](https://docs.astral.sh/uv/) to work on
a repository checkout.

```sh
uv sync --extra dev --extra docs
uv run --no-sync python -m unittest discover -s tests -v
uv run --no-sync ruff check src tests docs/conf.py
uv run --no-sync ruff format --check src tests docs/conf.py
```

## Find the code

| Area | Files |
| --- | --- |
| Parse Sphinx and plain rST sources | [rst/](src/docindex_mcp/rst/) |
| Build and query the SQLite index | [db/](src/docindex_mcp/db/) |
| Expose tools and resources over MCP | [mcp/](src/docindex_mcp/mcp/) |
| Register extension builders and handlers | [extensions.py](src/docindex_mcp/extensions.py) |
| Parse CLI options and configure logging | [cli.py](src/docindex_mcp/cli.py), [log.py](src/docindex_mcp/log.py) |
| End-to-end CLI and MCP checks | [tests](tests/) |

The CLI configures its package logger with a console handler on stderr.
Library modules use standard Python loggers. Use lazy message formatting
such as `logger.debug("Loading plugin %s", name)`.

## Build the documentation

```sh
uv run --no-sync sphinx-build -W -b html docs build/html
uv run --no-sync docindex-mcp build docs --index build/html/downloads/docindex-demo.sqlite --strict
```

The [quality workflow](.github/workflows/quality.yml) tests the package.
The [documentation workflow](.github/workflows/docs.yml) builds the Sphinx
site and its demo index. After enabling **GitHub Actions** as the Pages
source in repository settings, it deploys the site on the main branch.

## Build the demo container

From the repository root, build and run the example image.

```sh
docker build -f examples/mcp-demo/Dockerfile -t docindex-mcp-demo .
docker run --rm -p 127.0.0.1:8000:8000 docindex-mcp-demo
```

Set `--build-arg DOCINDEX_DOCS_URL=https://docs.example.com` during the
build to use published page URLs in the demo's MCP results.
