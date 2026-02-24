from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass

from mcp.server.fastmcp import FastMCP
from picsellia import Client

from picsellia_mcp.config import settings


@dataclass
class AppContext:
    client: Client


@asynccontextmanager
async def app_lifespan(server: FastMCP) -> AsyncIterator[AppContext]:
    client = Client(
        api_token=settings.picsellia_api_token,
        organization_name=settings.picsellia_organization_name,
        host=settings.picsellia_host,
    )
    yield AppContext(client=client)


mcp = FastMCP(
    "picsellia-mcp",
    lifespan=app_lifespan,
)

# Import tools so they register with the mcp instance
import picsellia_mcp.tools  # noqa: F401, E402


def main() -> None:
    transport = settings.mcp_transport
    if transport == "streamable-http":
        mcp.run(transport="streamable-http")
    else:
        mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
