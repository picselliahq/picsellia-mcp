from __future__ import annotations

from mcp.server.fastmcp import Context

from picsellia_mcp.constants import DEFAULT_LIMIT, MAX_LIMIT
from picsellia_mcp.server import AppContext, mcp
from picsellia_mcp.utils.errors import sdk_error_to_tool_error
from picsellia_mcp.utils.formatting import format_list, format_single
from picsellia_mcp.utils.serializers import serialize_log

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
async def picsellia_list_experiment_logs(
    ctx: Context,
    experiment_name: str,
    project_name: str | None = None,
    project_id: str | None = None,
    limit: int = DEFAULT_LIMIT,
    offset: int = 0,
    response_format: str = "markdown",
) -> str:
    """List all logs recorded in an experiment.

    Returns each log's name, type (VALUE, LINE, TABLE, BAR, HEATMAP, etc.), and a preview of its data.

    Args:
        experiment_name: Name of the experiment.
        project_name: Name of the project (provide this or project_id).
        project_id: UUID of the project (provide this or project_name).
        limit: Maximum number of logs to return (default 20, max 100).
        offset: Number of logs to skip for pagination.
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        experiment = _resolve_experiment(ctx, experiment_name, project_name, project_id)
        limit = min(limit, MAX_LIMIT)
        logs = experiment.list_logs(limit=limit, offset=offset)
        items = [serialize_log(log) for log in logs]
        return format_list(items, f"Logs in {experiment_name}", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_get_experiment_log(
    ctx: Context,
    experiment_name: str,
    log_name: str,
    project_name: str | None = None,
    project_id: str | None = None,
    response_format: str = "markdown",
) -> str:
    """Get a specific log by its exact name from an experiment.

    Returns the full log data (parameters, metrics, tables, etc.).
    Use picsellia_list_experiment_logs to discover available log names.

    Args:
        experiment_name: Name of the experiment.
        log_name: Exact name of the log as stored in Picsellia (e.g. 'parameters', 'loss', 'mAP').
        project_name: Name of the project (provide this or project_id).
        project_id: UUID of the project (provide this or project_name).
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        experiment = _resolve_experiment(ctx, experiment_name, project_name, project_id)
        log = experiment.get_log(log_name)
        return format_single(serialize_log(log), f"Log: {log_name}", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_list_experiment_logs_by_type(
    ctx: Context,
    experiment_name: str,
    log_type: str,
    project_name: str | None = None,
    project_id: str | None = None,
    limit: int = DEFAULT_LIMIT,
    offset: int = 0,
    response_format: str = "markdown",
) -> str:
    """List logs of a specific type from an experiment.

    Log types and their typical contents:
    - LINE: metric curves over time (e.g. loss, mAP per epoch).
    - VALUE: single scalar values (e.g. final accuracy, learning rate).
    - TABLE: tabular data (e.g. per-class metrics, hyperparameters).
    - BAR: bar chart data.
    - HEATMAP: heatmap data (e.g. confusion matrices).
    - IMAGE: image thumbnails logged during training.
    - LABELMAP: label mapping data.
    - EVALUATION: evaluation result data.

    Use picsellia_list_experiment_logs first to discover which log types are present.

    Args:
        experiment_name: Name of the experiment.
        log_type: Type to filter by: VALUE, LINE, TABLE, BAR, HEATMAP, IMAGE, LABELMAP, or EVALUATION.
        project_name: Name of the project (provide this or project_id).
        project_id: UUID of the project (provide this or project_name).
        limit: Maximum number of logs to return (default 20, max 100).
        offset: Number of logs to skip for pagination.
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        experiment = _resolve_experiment(ctx, experiment_name, project_name, project_id)
        limit = min(limit, MAX_LIMIT)
        log_type_upper = log_type.upper()
        logs = experiment.list_logs(limit=limit, offset=offset)
        filtered = [log for log in logs if str(log.type).upper() == log_type_upper or str(log.type).name == log_type_upper]
        items = [serialize_log(log) for log in filtered]
        return format_list(items, f"{log_type_upper} logs in {experiment_name}", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_compare_experiment_logs(
    ctx: Context,
    experiment_names: list[str],
    log_name: str,
    project_name: str | None = None,
    project_id: str | None = None,
    response_format: str = "markdown",
) -> str:
    """Compare the same log (by exact name) across multiple experiments in a project.

    All experiments must belong to the same project. The log_name must exactly match
    the log's stored name in Picsellia (use picsellia_list_experiment_logs to discover
    available log names for an experiment).

    Args:
        experiment_names: List of experiment names to compare.
        log_name: Exact name of the log to compare (e.g. 'loss', 'accuracy', 'parameters').
        project_name: Name of the project (provide this or project_id).
        project_id: UUID of the project (provide this or project_name).
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        client = _get_client(ctx)
        if project_id:
            project = client.get_project_by_id(project_id)
        elif project_name:
            project = client.get_project(project_name=project_name)
        else:
            raise ValueError("Either project_name or project_id must be provided")

        results = []
        for exp_name in experiment_names:
            entry: dict = {"experiment": exp_name}
            try:
                experiment = project.get_experiment(exp_name)
                log = experiment.get_log(log_name)
                entry.update(serialize_log(log))
            except Exception as e:
                entry["error"] = str(e)
            results.append(entry)

        return format_list(results, f"Compare '{log_name}' across experiments", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc
