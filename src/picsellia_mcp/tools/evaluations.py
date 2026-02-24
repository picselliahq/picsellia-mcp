from __future__ import annotations

from mcp.server.fastmcp import Context

from picsellia_mcp.constants import DEFAULT_LIMIT, MAX_LIMIT
from picsellia_mcp.server import AppContext, mcp
from picsellia_mcp.utils.errors import sdk_error_to_tool_error
from picsellia_mcp.utils.formatting import format_list, format_single
from picsellia_mcp.utils.serializers import serialize_artifact, serialize_evaluation

TOOL_ANNOTATIONS = {
    "readOnlyHint": True,
    "destructiveHint": False,
    "openWorldHint": True,
}


def _get_client(ctx: Context) -> object:
    app_ctx: AppContext = ctx.request_context.lifespan_context
    return app_ctx.client


def _resolve_experiment(ctx: Context, experiment_name: str, project_name: str | None = None, project_id: str | None = None):
    client = _get_client(ctx)
    if project_id:
        project = client.get_project_by_id(project_id)
    elif project_name:
        project = client.get_project(project_name=project_name)
    else:
        raise ValueError("Either project_name or project_id must be provided")
    return project.get_experiment(experiment_name)


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_list_evaluations(
    ctx: Context,
    experiment_name: str,
    project_name: str | None = None,
    project_id: str | None = None,
    query: str | None = None,
    limit: int = DEFAULT_LIMIT,
    offset: int = 0,
    response_format: str = "markdown",
) -> str:
    """List evaluations in an experiment. Returns evaluation metadata (id, asset_id, context_id) only.

    Each evaluation represents one asset where model predictions were compared against ground truth.
    This tool returns identifiers, not the actual prediction shapes. For per-image prediction
    details in a deployed model, use picsellia_get_predicted_asset_details instead.

    Args:
        experiment_name: Name of the experiment.
        project_name: Name of the project (provide this or project_id).
        project_id: UUID of the project (provide this or project_name).
        query: Optional query string to filter evaluations.
        limit: Maximum number of evaluations to return (default 20, max 100).
        offset: Number of evaluations to skip for pagination.
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        experiment = _resolve_experiment(ctx, experiment_name, project_name, project_id)
        limit = min(limit, MAX_LIMIT)
        kwargs: dict = {"limit": limit, "offset": offset}
        if query:
            kwargs["q"] = query
        evaluations = experiment.list_evaluations(**kwargs)
        items = [serialize_evaluation(e) for e in evaluations]
        return format_list(items, f"Evaluations in {experiment_name}", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_list_experiment_artifacts(
    ctx: Context,
    experiment_name: str,
    project_name: str | None = None,
    project_id: str | None = None,
    limit: int = DEFAULT_LIMIT,
    offset: int = 0,
    response_format: str = "markdown",
) -> str:
    """List artifacts (stored files like configs, checkpoints, outputs) in an experiment.

    Args:
        experiment_name: Name of the experiment.
        project_name: Name of the project (provide this or project_id).
        project_id: UUID of the project (provide this or project_name).
        limit: Maximum number of artifacts to return (default 20, max 100).
        offset: Number of artifacts to skip for pagination.
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        experiment = _resolve_experiment(ctx, experiment_name, project_name, project_id)
        limit = min(limit, MAX_LIMIT)
        artifacts = experiment.list_artifacts(limit=limit, offset=offset)
        items = [serialize_artifact(a) for a in artifacts]
        return format_list(items, f"Artifacts in {experiment_name}", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_get_experiment_artifact(
    ctx: Context,
    experiment_name: str,
    artifact_name: str,
    project_name: str | None = None,
    project_id: str | None = None,
    response_format: str = "markdown",
) -> str:
    """Get a specific artifact by name from an experiment.

    Args:
        experiment_name: Name of the experiment.
        artifact_name: Name of the artifact.
        project_name: Name of the project (provide this or project_id).
        project_id: UUID of the project (provide this or project_name).
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        experiment = _resolve_experiment(ctx, experiment_name, project_name, project_id)
        artifact = experiment.get_artifact(artifact_name)
        return format_single(serialize_artifact(artifact), f"Artifact: {artifact_name}", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc
