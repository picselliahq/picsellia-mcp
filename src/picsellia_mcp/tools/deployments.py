from __future__ import annotations

from mcp.server.fastmcp import Context

from picsellia_mcp.constants import DEFAULT_LIMIT, MAX_LIMIT
from picsellia_mcp.server import AppContext, mcp
from picsellia_mcp.utils.errors import sdk_error_to_tool_error
from picsellia_mcp.utils.formatting import format_list, format_single
from picsellia.types.enums import ServiceMetrics
from picsellia_mcp.utils.serializers import (
    serialize_deployment,
    serialize_model_version,
    serialize_predicted_asset,
)

TOOL_ANNOTATIONS = {
    "readOnlyHint": True,
    "destructiveHint": False,
    "openWorldHint": True,
}


def _get_client(ctx: Context) -> object:
    app_ctx: AppContext = ctx.request_context.lifespan_context
    return app_ctx.client


def _resolve_deployment(ctx: Context, name: str | None = None, id: str | None = None):
    client = _get_client(ctx)
    if id:
        return client.get_deployment_by_id(id)
    if name:
        return client.get_deployment(name=name)
    raise ValueError("Either name or id must be provided")


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_list_deployments(
    ctx: Context,
    limit: int = DEFAULT_LIMIT,
    offset: int = 0,
    response_format: str = "markdown",
) -> str:
    """List all deployments in the organization.

    Args:
        limit: Maximum number of deployments to return (default 20, max 100).
        offset: Number of deployments to skip for pagination.
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        client = _get_client(ctx)
        limit = min(limit, MAX_LIMIT)
        deployments = client.list_deployments(limit=limit, offset=offset)
        items = [serialize_deployment(d) for d in deployments]
        return format_list(items, "Deployments", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_get_deployment(
    ctx: Context,
    name: str,
    response_format: str = "markdown",
) -> str:
    """Get a deployment by name.

    Args:
        name: The name of the deployment.
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        deployment = _resolve_deployment(ctx, name=name)
        return format_single(serialize_deployment(deployment), f"Deployment: {name}", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_get_deployment_by_id(
    ctx: Context,
    id: str,
    response_format: str = "markdown",
) -> str:
    """Get a deployment by its UUID.

    Args:
        id: The UUID of the deployment.
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        deployment = _resolve_deployment(ctx, id=id)
        return format_single(serialize_deployment(deployment), "Deployment", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_get_deployment_model(
    ctx: Context,
    deployment_name: str | None = None,
    deployment_id: str | None = None,
    response_format: str = "markdown",
) -> str:
    """Get the champion (primary/active) model version serving predictions in a deployment.

    The champion model is the main model handling live inference requests.
    For the shadow model running in parallel for A/B comparison, use picsellia_get_shadow_model.

    Args:
        deployment_name: Name of the deployment (provide this or deployment_id).
        deployment_id: UUID of the deployment (provide this or deployment_name).
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        deployment = _resolve_deployment(ctx, name=deployment_name, id=deployment_id)
        mv = deployment.get_model_version()
        return format_single(
            serialize_model_version(mv),
            f"Deployed Model in {deployment.name}",
            response_format,
        )
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


_SERVICE_METRICS_MAP = {m.name: m for m in ServiceMetrics}


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_get_deployment_stats(
    ctx: Context,
    service: str,
    deployment_name: str | None = None,
    deployment_id: str | None = None,
    since: int | None = None,
    from_timestamp: float | None = None,
    to_timestamp: float | None = None,
    tags: list[str] | None = None,
    response_format: str = "markdown",
) -> str:
    """Get monitoring statistics for a deployment.

    Available service metrics:
    - PREDICTIONS_OUTLYING_SCORE: outlier detection scores for predictions.
    - PREDICTIONS_DATA: raw prediction data (latency, dimensions, labels).
    - REVIEWS_OBJECT_DETECTION_STATS: AP/AR at multiple IoU thresholds from reviewed predictions.
    - REVIEWS_CLASSIFICATION_STATS: precision/recall/F1 per label from reviews.
    - REVIEWS_LABEL_DISTRIBUTION_STATS: label distribution from reviews.
    - AGGREGATED_LABEL_DISTRIBUTION: training vs production label distribution comparison.
    - AGGREGATED_OBJECT_DETECTION_STATS: aggregated AP/AR metrics.
    - AGGREGATED_PREDICTIONS_DATA: aggregated prediction data (dimensions, latency distributions).
    - AGGREGATED_DRIFTING_PREDICTIONS: KS drift test results detecting data distribution shift.

    Args:
        service: The metric service name (e.g. 'PREDICTIONS_DATA', 'AGGREGATED_LABEL_DISTRIBUTION').
        deployment_name: Name of the deployment (provide this or deployment_id).
        deployment_id: UUID of the deployment (provide this or deployment_name).
        since: Number of seconds in the past to retrieve stats from (e.g. 3600 for last hour). Mutually exclusive with from_timestamp/to_timestamp.
        from_timestamp: Start of time window as Unix epoch float. Use together with to_timestamp. Mutually exclusive with since.
        to_timestamp: End of time window as Unix epoch float. Use together with from_timestamp. Mutually exclusive with since.
        tags: Filter by prediction tag names.
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        deployment = _resolve_deployment(ctx, name=deployment_name, id=deployment_id)
        service_upper = service.upper()
        if service_upper not in _SERVICE_METRICS_MAP:
            valid = ", ".join(_SERVICE_METRICS_MAP.keys())
            raise ValueError(f"Unknown service '{service}'. Valid values: {valid}")
        metric = _SERVICE_METRICS_MAP[service_upper]
        kwargs: dict = {"service": metric}
        if since is not None:
            kwargs["since"] = since
        if from_timestamp is not None:
            kwargs["from_timestamp"] = from_timestamp
        if to_timestamp is not None:
            kwargs["to_timestamp"] = to_timestamp
        if tags is not None:
            kwargs["tags"] = tags
        stats = deployment.get_stats(**kwargs)
        return format_single(stats, f"Stats ({service_upper}) for {deployment.name}", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_list_predicted_assets(
    ctx: Context,
    deployment_name: str | None = None,
    deployment_id: str | None = None,
    query: str | None = None,
    limit: int = DEFAULT_LIMIT,
    offset: int = 0,
    response_format: str = "markdown",
) -> str:
    """List predicted assets (images that went through inference) in a deployment.

    Args:
        deployment_name: Name of the deployment (provide this or deployment_id).
        deployment_id: UUID of the deployment (provide this or deployment_name).
        query: Optional filter expression (e.g. 'filename = "image.jpg"'). Leave empty to retrieve all predicted assets.
        limit: Maximum number of predicted assets to return (default 20, max 100).
        offset: Number of predicted assets to skip for pagination.
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        deployment = _resolve_deployment(ctx, name=deployment_name, id=deployment_id)
        limit = min(limit, MAX_LIMIT)
        kwargs: dict = {"limit": limit, "offset": offset}
        if query:
            kwargs["q"] = query
        predicted_assets = deployment.list_predicted_assets(**kwargs)
        items = [serialize_predicted_asset(pa) for pa in predicted_assets]
        return format_list(items, f"Predicted Assets in {deployment.name}", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_get_predicted_asset_details(
    ctx: Context,
    predicted_asset_id: str,
    deployment_name: str | None = None,
    deployment_id: str | None = None,
    response_format: str = "markdown",
) -> str:
    """Get champion prediction, shadow prediction, and human review for a predicted asset.

    Returns the full prediction data including detected classes, bounding boxes, confidence scores,
    and any human review corrections.

    Args:
        predicted_asset_id: UUID of the predicted asset.
        deployment_name: Name of the deployment (provide this or deployment_id).
        deployment_id: UUID of the deployment (provide this or deployment_name).
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        deployment = _resolve_deployment(ctx, name=deployment_name, id=deployment_id)
        pa = deployment.find_predicted_asset(id=predicted_asset_id)
        data = serialize_predicted_asset(pa)
        data["champion_prediction"] = pa.get_champion_prediction()
        try:
            data["shadow_prediction"] = pa.get_shadow_prediction()
        except Exception:
            data["shadow_prediction"] = None
        try:
            data["review"] = pa.get_review()
        except Exception:
            data["review"] = None
        return format_single(data, f"Predicted Asset: {pa.filename}", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_get_deployment_info(
    ctx: Context,
    deployment_name: str | None = None,
    deployment_id: str | None = None,
    response_format: str = "markdown",
) -> str:
    """Get service information for a deployment (status, configuration, endpoint details).

    Args:
        deployment_name: Name of the deployment (provide this or deployment_id).
        deployment_id: UUID of the deployment (provide this or deployment_name).
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        deployment = _resolve_deployment(ctx, name=deployment_name, id=deployment_id)
        info = deployment.retrieve_information()
        return format_single(info, f"Deployment Info: {deployment.name}", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_get_shadow_model(
    ctx: Context,
    deployment_name: str | None = None,
    deployment_id: str | None = None,
    response_format: str = "markdown",
) -> str:
    """Get the shadow model version currently running alongside the champion in a deployment.

    Args:
        deployment_name: Name of the deployment (provide this or deployment_id).
        deployment_id: UUID of the deployment (provide this or deployment_name).
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        deployment = _resolve_deployment(ctx, name=deployment_name, id=deployment_id)
        mv = deployment.get_shadow_model()
        return format_single(
            serialize_model_version(mv),
            f"Shadow Model in {deployment.name}",
            response_format,
        )
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc
