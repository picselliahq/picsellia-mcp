from __future__ import annotations

from mcp.server.fastmcp import Context

from picsellia_mcp.constants import DEFAULT_LIMIT, MAX_LIMIT
from picsellia_mcp.server import AppContext, mcp
from picsellia_mcp.utils.errors import sdk_error_to_tool_error
from picsellia_mcp.utils.formatting import format_list, format_single
from picsellia_mcp.utils.serializers import (
    serialize_model,
    serialize_model_file,
    serialize_model_version,
)

TOOL_ANNOTATIONS = {
    "readOnlyHint": True,
    "destructiveHint": False,
    "openWorldHint": True,
}


def _get_client(ctx: Context) -> object:
    app_ctx: AppContext = ctx.request_context.lifespan_context
    return app_ctx.client


def _resolve_model(ctx: Context, name: str | None = None, id: str | None = None):
    client = _get_client(ctx)
    if id:
        return client.get_model_by_id(id)
    if name:
        return client.get_model(name=name)
    raise ValueError("Either name or id must be provided")


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_list_models(
    ctx: Context,
    limit: int = DEFAULT_LIMIT,
    offset: int = 0,
    response_format: str = "markdown",
) -> str:
    """List all models in the organization.

    In Picsellia, a Model is a named container that holds one or more Model Versions.
    Each Model Version stores model files (weights, configs), framework info (PyTorch,
    TensorFlow, ONNX), and type (object detection, classification, segmentation, etc.).
    Use picsellia_list_model_versions to discover available versions for a given model.

    Args:
        limit: Maximum number of models to return (default 20, max 100).
        offset: Number of models to skip for pagination.
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        client = _get_client(ctx)
        limit = min(limit, MAX_LIMIT)
        models = client.list_models(limit=limit, offset=offset)
        items = [serialize_model(m) for m in models]
        return format_list(items, "Models", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_get_model(
    ctx: Context,
    name: str,
    response_format: str = "markdown",
) -> str:
    """Get a model by name.

    Args:
        name: The name of the model.
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        model = _resolve_model(ctx, name=name)
        return format_single(serialize_model(model), f"Model: {name}", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_get_model_by_id(
    ctx: Context,
    id: str,
    response_format: str = "markdown",
) -> str:
    """Get a model by its UUID.

    Args:
        id: The UUID of the model.
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        model = _resolve_model(ctx, id=id)
        return format_single(serialize_model(model), "Model", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_list_model_versions(
    ctx: Context,
    model_name: str | None = None,
    model_id: str | None = None,
    limit: int = DEFAULT_LIMIT,
    offset: int = 0,
    response_format: str = "markdown",
) -> str:
    """List all versions of a model.

    Args:
        model_name: Name of the model (provide this or model_id).
        model_id: UUID of the model (provide this or model_name).
        limit: Maximum number of versions to return.
        offset: Number of versions to skip for pagination.
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        model = _resolve_model(ctx, name=model_name, id=model_id)
        limit = min(limit, MAX_LIMIT)
        versions = model.list_versions(limit=limit, offset=offset)
        items = [serialize_model_version(v) for v in versions]
        return format_list(items, f"Versions of {model.name}", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_get_model_version(
    ctx: Context,
    version: str,
    model_name: str | None = None,
    model_id: str | None = None,
    response_format: str = "markdown",
) -> str:
    """Get a specific version of a model. Returns id, name, version, type, framework, and origin info.

    Args:
        version: The version name (string tag, e.g. 'v1', 'latest'). Call picsellia_list_model_versions to see available names.
        model_name: Name of the model (provide this or model_id).
        model_id: UUID of the model (provide this or model_name).
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        model = _resolve_model(ctx, name=model_name, id=model_id)
        mv = model.get_version(version)
        return format_single(serialize_model_version(mv), f"Model Version: {version}", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_list_model_version_files(
    ctx: Context,
    version: str,
    model_name: str | None = None,
    model_id: str | None = None,
    response_format: str = "markdown",
) -> str:
    """List files (weights, configs, checkpoints) stored in a model version.

    Args:
        version: The version name (string tag, e.g. 'v1', 'latest').
        model_name: Name of the model (provide this or model_id).
        model_id: UUID of the model (provide this or model_name).
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        model = _resolve_model(ctx, name=model_name, id=model_id)
        mv = model.get_version(version)
        files = mv.list_files()
        items = [serialize_model_file(f) for f in files]
        return format_list(items, f"Files in {model.name}/{version}", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc
