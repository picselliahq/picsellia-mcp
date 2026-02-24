from __future__ import annotations

from mcp.server.fastmcp import Context

from picsellia_mcp.constants import DEFAULT_LIMIT, MAX_LIMIT
from picsellia_mcp.server import AppContext, mcp
from picsellia_mcp.utils.errors import sdk_error_to_tool_error
from picsellia_mcp.utils.formatting import format_list, format_single
from picsellia_mcp.utils.serializers import (
    serialize_annotation,
    serialize_annotation_with_shapes,
    serialize_asset,
)

TOOL_ANNOTATIONS = {
    "readOnlyHint": True,
    "destructiveHint": False,
    "openWorldHint": True,
}


def _get_client(ctx: Context) -> object:
    app_ctx: AppContext = ctx.request_context.lifespan_context
    return app_ctx.client


def _resolve_dataset_version(ctx: Context, dataset_name: str | None, dataset_id: str | None, version: str):
    client = _get_client(ctx)
    if dataset_id:
        dataset = client.get_dataset_by_id(dataset_id)
    elif dataset_name:
        dataset = client.get_dataset(name=dataset_name)
    else:
        raise ValueError("Either dataset_name or dataset_id must be provided")
    return dataset.get_version(version)


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_get_asset_annotation(
    ctx: Context,
    version: str,
    filename: str,
    dataset_name: str | None = None,
    dataset_id: str | None = None,
    response_format: str = "markdown",
) -> str:
    """Get the full annotation on a specific asset, including all shapes (bounding boxes, polygons, classifications, points, lines) with their labels.

    Requires the exact asset filename. If you don't know the filename, use
    picsellia_search_assets or picsellia_list_dataset_version_assets to find it first.

    Args:
        version: The dataset version tag (e.g. 'v1', 'train').
        filename: Exact filename of the asset (e.g. 'image_001.jpg').
        dataset_name: Name of the dataset (provide this or dataset_id).
        dataset_id: UUID of the dataset (provide this or dataset_name).
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        dv = _resolve_dataset_version(ctx, dataset_name, dataset_id, version)
        asset = dv.find_asset(filename=filename)
        annotation = asset.get_annotation()
        data = serialize_annotation_with_shapes(annotation)
        data["asset"] = serialize_asset(asset)
        return format_single(data, f"Annotation on {filename}", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_list_dataset_version_annotations(
    ctx: Context,
    version: str,
    dataset_name: str | None = None,
    dataset_id: str | None = None,
    status: str | None = None,
    limit: int = DEFAULT_LIMIT,
    offset: int = 0,
    response_format: str = "markdown",
) -> str:
    """List annotations in a dataset version with optional status filter.

    Returns annotation metadata (id, asset_id, status, duration) without loading shapes for performance.
    Use picsellia_get_asset_annotation to inspect shapes on a specific asset.

    Args:
        version: The dataset version tag.
        dataset_name: Name of the dataset (provide this or dataset_id).
        dataset_id: UUID of the dataset (provide this or dataset_name).
        status: Filter by annotation status: PENDING, ACCEPTED, REFUSED, or SKIPPED.
        limit: Maximum number of annotations to return (default 20, max 100).
        offset: Number of annotations to skip for pagination.
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        dv = _resolve_dataset_version(ctx, dataset_name, dataset_id, version)
        limit = min(limit, MAX_LIMIT)
        kwargs: dict = {"limit": limit, "offset": offset}
        if status:
            kwargs["status"] = status.upper()
        annotations = dv.list_annotations(**kwargs)
        items = [serialize_annotation(a) for a in annotations]
        title = f"Annotations in {dv.name}/{version}"
        if status:
            title += f" (status={status.upper()})"
        return format_list(items, title, response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_search_assets(
    ctx: Context,
    version: str,
    dataset_name: str | None = None,
    dataset_id: str | None = None,
    query: str | None = None,
    tags: list[str] | None = None,
    filenames: list[str] | None = None,
    limit: int = DEFAULT_LIMIT,
    offset: int = 0,
    response_format: str = "markdown",
) -> str:
    """Search and filter assets within a dataset version by query expression, tags, or filenames.

    Use this instead of picsellia_list_dataset_version_assets when you need to filter results.

    The query language supports expressions like:
    - annotations.rectangles.label.name = 'car'
    - annotations.nb_rectangles > 5
    - width > 1920 AND height > 1080
    Combine with AND/OR operators.

    Args:
        version: The dataset version tag.
        dataset_name: Name of the dataset (provide this or dataset_id).
        dataset_id: UUID of the dataset (provide this or dataset_name).
        query: Search query string using Picsellia query language.
        tags: Filter by asset tag names.
        filenames: Filter by specific filenames.
        limit: Maximum number of assets to return (default 20, max 100).
        offset: Number of assets to skip for pagination.
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        dv = _resolve_dataset_version(ctx, dataset_name, dataset_id, version)
        limit = min(limit, MAX_LIMIT)
        kwargs: dict = {"limit": limit, "offset": offset}
        if query:
            kwargs["q"] = query
        if tags:
            kwargs["tags"] = tags
        if filenames:
            kwargs["filenames"] = filenames
        assets = dv.list_assets(**kwargs)
        items = [serialize_asset(a) for a in assets]
        title = f"Assets in {dv.name}/{version}"
        if query:
            title += f" (query: {query})"
        return format_list(items, title, response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc
