from __future__ import annotations

from mcp.server.fastmcp import Context

from picsellia_mcp.constants import DEFAULT_LIMIT, MAX_LIMIT
from picsellia_mcp.server import AppContext, mcp
from picsellia_mcp.utils.errors import sdk_error_to_tool_error
from picsellia_mcp.utils.formatting import format_list, format_single
from picsellia_mcp.utils.serializers import (
    serialize_data,
    serialize_datalake,
    serialize_tag,
)

TOOL_ANNOTATIONS = {
    "readOnlyHint": True,
    "destructiveHint": False,
    "openWorldHint": True,
}


def _get_client(ctx: Context) -> object:
    app_ctx: AppContext = ctx.request_context.lifespan_context
    return app_ctx.client


def _resolve_datalake(ctx: Context, name: str | None = None):
    client = _get_client(ctx)
    if name:
        return client.get_datalake(name=name)
    return client.get_datalake()


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_list_datalakes(
    ctx: Context,
    response_format: str = "markdown",
) -> str:
    """List all datalakes in the organization.

    A Datalake is Picsellia's raw data storage layer. It holds unstructured data items
    (images/files) before they are organized into labeled Dataset Versions. Use datalake
    tools to browse raw uploaded data. Use dataset tools for versioned, labeled data
    ready for training.

    Args:
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        client = _get_client(ctx)
        datalakes = client.list_datalakes()
        items = [serialize_datalake(d) for d in datalakes]
        return format_list(items, "Datalakes", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_get_datalake(
    ctx: Context,
    name: str | None = None,
    response_format: str = "markdown",
) -> str:
    """Get a datalake by name, or the default datalake if no name is provided.

    A Datalake holds raw, unlabeled data (images/files). Each organization has a default
    datalake. Data from a datalake can be added to Dataset Versions for labeling and training.

    Args:
        name: The name of the datalake (optional, returns default if omitted).
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        datalake = _resolve_datalake(ctx, name=name)
        title = f"Datalake: {name}" if name else "Default Datalake"
        return format_single(serialize_datalake(datalake), title, response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_list_datalake_data(
    ctx: Context,
    datalake_name: str | None = None,
    tags: list[str] | None = None,
    limit: int = DEFAULT_LIMIT,
    offset: int = 0,
    response_format: str = "markdown",
) -> str:
    """List data items in a datalake with optional tag filter.

    Args:
        datalake_name: Name of the datalake (optional, uses default if omitted).
        tags: Filter by these tag names.
        limit: Maximum number of data items to return.
        offset: Number of data items to skip for pagination.
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        datalake = _resolve_datalake(ctx, name=datalake_name)
        limit = min(limit, MAX_LIMIT)
        data_items = datalake.list_data(limit=limit, offset=offset, tags=tags)
        items = [serialize_data(d) for d in data_items]
        return format_list(items, f"Data in {datalake.name}", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_list_datalake_tags(
    ctx: Context,
    datalake_name: str | None = None,
    response_format: str = "markdown",
) -> str:
    """List all data tags in a datalake.

    Args:
        datalake_name: Name of the datalake (optional, uses default if omitted).
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        datalake = _resolve_datalake(ctx, name=datalake_name)
        tags = datalake.list_data_tags()
        items = [serialize_tag(t) for t in tags]
        return format_list(items, f"Tags in {datalake.name}", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc
