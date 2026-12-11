"""Run a configured MCP server over stdio or Streamable HTTP."""

import logging
from collections.abc import Iterable
from typing import Literal

from mcp.server import MCPServer
from mcp.server.transport_security import TransportSecuritySettings


logger = logging.getLogger(__name__)


def serve(
    server: MCPServer,
    *,
    transport: Literal["stdio", "http"] = "stdio",
    host: str = "127.0.0.1",
    port: int = 8000,
    allowed_hosts: Iterable[str] = (),
    allowed_origins: Iterable[str] = (),
    stateless_http: bool = True,
) -> None:
    """Run an MCP server over stdio or Streamable HTTP with a health route."""
    if transport == "stdio":
        logger.info("Serving MCP over stdio")
        server.run()
        return
    if transport != "http":
        raise ValueError(f"Unknown transport: {transport}")

    import uvicorn
    from starlette.responses import JSONResponse

    app = server.streamable_http_app(
        host=host,
        stateless_http=stateless_http,
        json_response=stateless_http,
        transport_security=TransportSecuritySettings(
            allowed_hosts=[
                "localhost",
                "localhost:*",
                "127.0.0.1",
                "127.0.0.1:*",
                *allowed_hosts,
            ],
            allowed_origins=list(allowed_origins),
        ),
    )

    async def health(_request):
        return JSONResponse({"status": "ok"})

    app.add_route("/health", health)
    logger.info("Serving Streamable HTTP at http://%s:%d/mcp", host, port)
    uvicorn.run(app, host=host, port=port)
