from __future__ import annotations

from mcp.server.fastmcp import Context

from picsellia_mcp.constants import DEFAULT_LIMIT, MAX_LIMIT
from picsellia_mcp.server import AppContext, mcp
from picsellia_mcp.utils.errors import sdk_error_to_tool_error
from picsellia_mcp.utils.formatting import format_list, format_single
from picsellia_mcp.utils.serializers import (
    serialize_dataset_version,
    serialize_experiment,
    serialize_log,
    serialize_model_version,
    serialize_project,
)

TOOL_ANNOTATIONS = {
    "readOnlyHint": True,
    "destructiveHint": False,
    "openWorldHint": True,
}


def _get_client(ctx: Context) -> object:
    app_ctx: AppContext = ctx.request_context.lifespan_context
    return app_ctx.client


def _resolve_project(ctx: Context, name: str | None = None, id: str | None = None):
    client = _get_client(ctx)
    if id:
        return client.get_project_by_id(id)
    if name:
        return client.get_project(project_name=name)
    raise ValueError("Either name or id must be provided")


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_list_projects(
    ctx: Context,
    limit: int = DEFAULT_LIMIT,
    offset: int = 0,
    response_format: str = "markdown",
) -> str:
    """List all projects in the organization.

    A Project groups related experiments (training runs). Each experiment can have attached
    dataset versions, a base model version, logged metrics, and evaluations.

    Args:
        limit: Maximum number of projects to return (default 20, max 100).
        offset: Number of projects to skip for pagination.
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        client = _get_client(ctx)
        limit = min(limit, MAX_LIMIT)
        projects = client.list_projects(limit=limit, offset=offset)
        items = [serialize_project(p) for p in projects]
        return format_list(items, "Projects", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(
    annotations={
        "readOnlyHint": False,
        "destructiveHint": False,
        "openWorldHint": True,
    }
)
async def picsellia_create_project(
    ctx: Context,
    name: str,
    description: str | None = None,
    response_format: str = "markdown",
) -> str:
    """Create a new project in the organization.

    A Project groups related experiments (training runs). After creation, use
    picsellia_create_experiment to add experiments to it.

    Args:
        name: Name for the new project.
        description: Optional description of the project.
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        client = _get_client(ctx)
        kwargs: dict = {"name": name}
        if description:
            kwargs["description"] = description
        project = client.create_project(**kwargs)
        data = serialize_project(project)
        data["description"] = description
        return format_single(data, f"Created Project: {name}", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_get_project(
    ctx: Context,
    name: str,
    response_format: str = "markdown",
) -> str:
    """Get a project by name.

    Args:
        name: The name of the project.
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        project = _resolve_project(ctx, name=name)
        return format_single(serialize_project(project), f"Project: {name}", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_get_project_by_id(
    ctx: Context,
    id: str,
    response_format: str = "markdown",
) -> str:
    """Get a project by its UUID.

    Args:
        id: The UUID of the project.
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        project = _resolve_project(ctx, id=id)
        return format_single(serialize_project(project), "Project", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_list_experiments(
    ctx: Context,
    project_name: str | None = None,
    project_id: str | None = None,
    limit: int = DEFAULT_LIMIT,
    offset: int = 0,
    response_format: str = "markdown",
) -> str:
    """List experiments in a project.

    Args:
        project_name: Name of the project (provide this or project_id).
        project_id: UUID of the project (provide this or project_name).
        limit: Maximum number of experiments to return.
        offset: Number of experiments to skip for pagination.
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        project = _resolve_project(ctx, name=project_name, id=project_id)
        limit = min(limit, MAX_LIMIT)
        experiments = project.list_experiments(limit=limit, offset=offset)
        items = [serialize_experiment(e) for e in experiments]
        return format_list(items, f"Experiments in {project.name}", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_get_experiment(
    ctx: Context,
    experiment_name: str,
    project_name: str | None = None,
    project_id: str | None = None,
    response_format: str = "markdown",
) -> str:
    """Get basic metadata (id, name, status) for an experiment by name.

    This is a lightweight lookup. For full details including attached datasets,
    base model, logs, and evaluation count, use picsellia_get_experiment_details instead.

    Args:
        experiment_name: Name of the experiment.
        project_name: Name of the project (provide this or project_id).
        project_id: UUID of the project (provide this or project_name).
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        project = _resolve_project(ctx, name=project_name, id=project_id)
        experiment = project.get_experiment(experiment_name)
        return format_single(
            serialize_experiment(experiment),
            f"Experiment: {experiment_name}",
            response_format,
        )
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_get_experiment_details(
    ctx: Context,
    experiment_name: str,
    project_name: str | None = None,
    project_id: str | None = None,
    response_format: str = "markdown",
) -> str:
    """Get a comprehensive view of an experiment including attached datasets, base model version, all logs with data, and evaluation count.

    Prefer this over picsellia_get_experiment when you need more than just id/name/status.

    Args:
        experiment_name: Name of the experiment.
        project_name: Name of the project (provide this or project_id).
        project_id: UUID of the project (provide this or project_name).
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        project = _resolve_project(ctx, name=project_name, id=project_id)
        experiment = project.get_experiment(experiment_name)

        details = serialize_experiment(experiment)

        # Attached datasets
        try:
            attached_dvs = experiment.list_attached_dataset_versions()
            details["attached_datasets"] = [serialize_dataset_version(dv) for dv in attached_dvs]
        except Exception:
            details["attached_datasets"] = []

        # Base model version
        try:
            base_mv = experiment.get_base_model_version()
            details["base_model_version"] = serialize_model_version(base_mv)
        except Exception:
            details["base_model_version"] = None

        # Logs
        try:
            logs = experiment.list_logs()
            details["logs"] = [serialize_log(log) for log in logs]
        except Exception:
            details["logs"] = []

        # Evaluations
        try:
            evals = experiment.list_evaluations()
            details["evaluations_count"] = len(list(evals))
        except Exception:
            details["evaluations_count"] = 0

        return format_single(details, f"Experiment Details: {experiment_name}", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_list_experiment_datasets(
    ctx: Context,
    experiment_name: str,
    project_name: str | None = None,
    project_id: str | None = None,
    response_format: str = "markdown",
) -> str:
    """List all dataset versions attached to an experiment, with their aliases (e.g. 'train', 'test', 'eval').

    Each experiment can have multiple dataset versions attached under named aliases.
    Returns each dataset version's id, name, version tag, type, and its alias in the experiment.

    Args:
        experiment_name: Name of the experiment.
        project_name: Name of the project (provide this or project_id).
        project_id: UUID of the project (provide this or project_name).
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        project = _resolve_project(ctx, name=project_name, id=project_id)
        experiment = project.get_experiment(experiment_name)
        attached = experiment.get_attached_dataset_versions()
        items = []
        for alias, dv in attached.items():
            entry = serialize_dataset_version(dv)
            entry["alias"] = alias
            items.append(entry)
        return format_list(items, f"Datasets in {experiment_name}", response_format)
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(annotations=TOOL_ANNOTATIONS)
async def picsellia_get_experiment_base_model(
    ctx: Context,
    experiment_name: str,
    project_name: str | None = None,
    project_id: str | None = None,
    response_format: str = "markdown",
) -> str:
    """Get the base model version (pretrained model) attached to an experiment.

    Returns the model version used as starting point for training, including its name, version,
    framework (PyTorch, TensorFlow, ONNX), and type.

    Args:
        experiment_name: Name of the experiment.
        project_name: Name of the project (provide this or project_id).
        project_id: UUID of the project (provide this or project_name).
        response_format: 'markdown' (default) or 'json'.
    """
    try:
        project = _resolve_project(ctx, name=project_name, id=project_id)
        experiment = project.get_experiment(experiment_name)
        mv = experiment.get_base_model_version()
        return format_single(
            serialize_model_version(mv),
            f"Base Model for {experiment_name}",
            response_format,
        )
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc
