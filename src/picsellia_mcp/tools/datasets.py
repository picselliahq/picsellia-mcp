from __future__ import annotations

from mcp.server.fastmcp import Context

from picsellia_mcp.constants import DEFAULT_LIMIT, MAX_LIMIT
from picsellia_mcp.server import AppContext, mcp
from picsellia_mcp.utils.errors import sdk_error_to_tool_error
from picsellia_mcp.utils.formatting import format_list, format_single
from picsellia_mcp.utils.serializers import (
    serialize_asset,
    serialize_dataset,
    serialize_dataset_version,
    serialize_label,
)

TOOL_ANNOTATIONS = {
    "readOnlyHint": True,
    "destructiveHint": False,
    "openWorldHint": True,
}


def _get_client(ctx: Context) -> object:
    app_ctx: AppContext = ctx.request_context.lifespan_context
    return app_ctx.client


def _resolve_dataset(ctx: Context, name: str | None = None, id: str | None = None):
    client = _get_client(ctx)
    if id:
        return client.get_dataset_by_id(id)
    if name:
        return client.get_dataset(name=name)
    raise ValueError("Either name or id must be provided")


def _resolve_dataset_version(ctx: Context, dataset_name: str | None, dataset_id: str | None, version: str):
    dataset = _resolve_dataset(ctx, name=dataset_name, id=dataset_id)
    return dataset.get_version(version)


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_list_datasets(
    ctx: Context,
    limit: int = DEFAULT_LIMIT,
    offset: int = 0,
    response_format: str = "markdown",
) -> str:
    """List all datasets in the organization.

    In Picsellia, a Dataset is a named container that holds one or more Dataset Versions
    (e.g. 'v1', 'train', 'test'). Assets, labels, annotations, and statistics live on
    a Dataset Version, not the Dataset itself. Use picsellia_list_dataset_versions to
    discover available versions, then use version-specific tools to inspect contents.

    Args:
        limit: Maximum number of datasets to return (default 20, max 100).
        offset: Number of datasets to skip for pagination.
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        client = _get_client(ctx)
        limit = min(limit, MAX_LIMIT)
        datasets = client.list_datasets(limit=limit, offset=offset)
        items = [serialize_dataset(d) for d in datasets]
        return format_list(items, "Datasets", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_get_dataset(
    ctx: Context,
    name: str,
    response_format: str = "markdown",
) -> str:
    """Get a dataset by name. Returns the dataset's id and name.

    A Dataset is a container for versioned snapshots (Dataset Versions). To inspect
    assets, labels, or annotations, first get the dataset, then use
    picsellia_list_dataset_versions to find version tags, then use version-specific tools.

    Args:
        name: The name of the dataset.
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        dataset = _resolve_dataset(ctx, name=name)
        return format_single(serialize_dataset(dataset), f"Dataset: {name}", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_get_dataset_by_id(
    ctx: Context,
    id: str,
    response_format: str = "markdown",
) -> str:
    """Get a dataset by its UUID.

    Args:
        id: The UUID of the dataset.
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        dataset = _resolve_dataset(ctx, id=id)
        return format_single(serialize_dataset(dataset), "Dataset", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_list_dataset_versions(
    ctx: Context,
    dataset_name: str | None = None,
    dataset_id: str | None = None,
    limit: int = DEFAULT_LIMIT,
    offset: int = 0,
    response_format: str = "markdown",
) -> str:
    """List all versions of a dataset.

    Args:
        dataset_name: Name of the dataset (provide this or dataset_id).
        dataset_id: UUID of the dataset (provide this or dataset_name).
        limit: Maximum number of versions to return.
        offset: Number of versions to skip for pagination.
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        dataset = _resolve_dataset(ctx, name=dataset_name, id=dataset_id)
        limit = min(limit, MAX_LIMIT)
        versions = dataset.list_versions(limit=limit, offset=offset)
        items = [serialize_dataset_version(v) for v in versions]
        return format_list(items, f"Versions of {dataset.name}", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_get_dataset_version(
    ctx: Context,
    version: str,
    dataset_name: str | None = None,
    dataset_id: str | None = None,
    response_format: str = "markdown",
) -> str:
    """Get a specific version of a dataset.

    Args:
        version: The version tag (e.g. 'v1', 'train').
        dataset_name: Name of the dataset (provide this or dataset_id).
        dataset_id: UUID of the dataset (provide this or dataset_name).
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        dv = _resolve_dataset_version(ctx, dataset_name, dataset_id, version)
        return format_single(serialize_dataset_version(dv), f"Dataset Version: {version}", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_list_dataset_version_assets(
    ctx: Context,
    version: str,
    dataset_name: str | None = None,
    dataset_id: str | None = None,
    limit: int = DEFAULT_LIMIT,
    offset: int = 0,
    response_format: str = "markdown",
) -> str:
    """List all assets (images/files) in a dataset version with pagination.

    Returns each asset's id, filename, type, width, and height.
    For filtered searches by annotation content, tags, or filenames, use picsellia_search_assets instead.

    Args:
        version: The version tag (e.g. 'v1', 'train').
        dataset_name: Name of the dataset (provide this or dataset_id).
        dataset_id: UUID of the dataset (provide this or dataset_name).
        limit: Maximum number of assets to return.
        offset: Number of assets to skip for pagination.
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        dv = _resolve_dataset_version(ctx, dataset_name, dataset_id, version)
        limit = min(limit, MAX_LIMIT)
        assets = dv.list_assets(limit=limit, offset=offset)
        items = [serialize_asset(a) for a in assets]
        return format_list(items, f"Assets in {dv.name}/{version}", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_list_dataset_version_labels(
    ctx: Context,
    version: str,
    dataset_name: str | None = None,
    dataset_id: str | None = None,
    response_format: str = "markdown",
) -> str:
    """List all labels in a dataset version.

    Args:
        version: The version tag.
        dataset_name: Name of the dataset (provide this or dataset_id).
        dataset_id: UUID of the dataset (provide this or dataset_name).
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        dv = _resolve_dataset_version(ctx, dataset_name, dataset_id, version)
        labels = dv.list_labels()
        items = [serialize_label(l) for l in labels]
        return format_list(items, f"Labels in {dv.name}/{version}", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_get_dataset_version_stats(
    ctx: Context,
    version: str,
    dataset_name: str | None = None,
    dataset_id: str | None = None,
    response_format: str = "markdown",
) -> str:
    """Get statistics (label distribution, asset/annotation counts) for a dataset version.

    Args:
        version: The version tag.
        dataset_name: Name of the dataset (provide this or dataset_id).
        dataset_id: UUID of the dataset (provide this or dataset_name).
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        dv = _resolve_dataset_version(ctx, dataset_name, dataset_id, version)
        stats = dv.retrieve_stats()
        data = {
            "label_repartition": stats.label_repartition,
            "nb_objects": stats.nb_objects,
            "nb_annotations": stats.nb_annotations,
        }
        return format_single(data, f"Stats for {dv.name}/{version}", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc
