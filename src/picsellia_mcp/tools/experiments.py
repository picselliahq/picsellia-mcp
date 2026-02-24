from __future__ import annotations

from mcp.server.fastmcp import Context

from picsellia_mcp.server import AppContext, mcp
from picsellia_mcp.utils.errors import sdk_error_to_tool_error
from picsellia_mcp.utils.formatting import format_single
from picsellia_mcp.utils.serializers import serialize_experiment


def _get_client(ctx: Context) -> object:
    app_ctx: AppContext = ctx.request_context.lifespan_context
    return app_ctx.client


def _resolve_project(ctx: Context, name: str | None = None, id: str | None = None):
    client = _get_client(ctx)
    if id:
        return client.get_project_by_id(id)
    if name:
        return client.get_project(project_name=name)
    raise ValueError("Either project_name or project_id must be provided")


@mcp.tool(
    annotations={
        "readOnlyHint": False,
        "destructiveHint": False,
        "openWorldHint": True,
    }
)
async def picsellia_create_experiment(
    ctx: Context,
    experiment_name: str,
    project_name: str | None = None,
    project_id: str | None = None,
    description: str | None = None,
    base_model_version_id: str | None = None,
    dataset_attachments: list[dict] | None = None,
    parameters: dict | None = None,
) -> str:
    """Create a new experiment in a project, optionally attaching dataset versions and a base model.

    An Experiment is a training run inside a Project. This tool creates the experiment and
    can attach everything it needs in one call.

    If base_model_version_id is provided, the base model's labelmap and files will be copied
    to the experiment. If parameters is provided, they are logged as the experiment's parameters.

    Args:
        experiment_name: Name for the new experiment.
        project_name: Name of the project (provide this or project_id).
        project_id: UUID of the project (provide this or project_name).
        description: Optional description of the experiment.
        base_model_version_id: Optional UUID of a model version to use as the base (pretrained) model.
        dataset_attachments: Optional list of dataset versions to attach. Each entry is a dict with:
            - "alias": the role name in the experiment (e.g. "train", "test", "eval").
            - "dataset_version_id": UUID of the dataset version to attach.
            Example: [{"alias": "train", "dataset_version_id": "abc-123"}, {"alias": "test", "dataset_version_id": "def-456"}]
        parameters: Optional dict of hyperparameters to log (e.g. {"batch_size": 4, "epochs": 100}).
    """
    try:
        client = _get_client(ctx)
        project = _resolve_project(ctx, name=project_name, id=project_id)

        kwargs: dict = {"name": experiment_name}
        if description:
            kwargs["description"] = description
        if base_model_version_id:
            mv = client.get_model_version_by_id(base_model_version_id)
            kwargs["base_model_version"] = mv
        if parameters:
            kwargs["parameters"] = parameters

        experiment = project.create_experiment(**kwargs)

        attached = []
        if dataset_attachments:
            for entry in dataset_attachments:
                alias = entry["alias"]
                dv_id = entry["dataset_version_id"]
                dv = client.get_dataset_version_by_id(dv_id)
                experiment.attach_dataset(alias, dv)
                attached.append({"alias": alias, "dataset_version_id": dv_id})

        data = serialize_experiment(experiment)
        data["description"] = description
        if attached:
            data["attached_datasets"] = attached
        return format_single(data, f"Created Experiment: {experiment_name}")
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(
    annotations={
        "readOnlyHint": False,
        "destructiveHint": False,
        "openWorldHint": True,
    }
)
async def picsellia_launch_experiment(
    ctx: Context,
    experiment_name: str,
    project_name: str | None = None,
    project_id: str | None = None,
    gpus: int = 1,
) -> str:
    """Launch an experiment as a remote training job on Picsellia's infrastructure.

    The experiment must already have a base model version and at least one attached dataset
    version before launching. The remote training environment must be configured on the platform.

    Returns the job status after launch.

    Args:
        experiment_name: Name of the experiment to launch.
        project_name: Name of the project (provide this or project_id).
        project_id: UUID of the project (provide this or project_name).
        gpus: Number of GPUs to allocate for training (default 1).
    """
    try:
        project = _resolve_project(ctx, name=project_name, id=project_id)
        experiment = project.get_experiment(experiment_name)
        job = experiment.launch(gpus=gpus)
        data = {
            "experiment": experiment_name,
            "job_status": str(job.status),
            "gpus": gpus,
        }
        return format_single(data, f"Launched Experiment: {experiment_name}")
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(
    annotations={
        "readOnlyHint": False,
        "destructiveHint": False,
        "openWorldHint": True,
    }
)
async def picsellia_attach_dataset_to_experiment(
    ctx: Context,
    experiment_name: str,
    alias: str,
    dataset_version_id: str,
    project_name: str | None = None,
    project_id: str | None = None,
) -> str:
    """Attach a dataset version to an existing experiment under a given alias.

    The alias is a role name describing how the dataset is used in the experiment
    (e.g. "train", "test", "eval"). Use picsellia_list_dataset_versions to find
    available dataset version IDs.

    Args:
        experiment_name: Name of the experiment.
        alias: Role name for this dataset in the experiment (e.g. "train", "test", "eval").
        dataset_version_id: UUID of the dataset version to attach.
        project_name: Name of the project (provide this or project_id).
        project_id: UUID of the project (provide this or project_name).
    """
    try:
        client = _get_client(ctx)
        project = _resolve_project(ctx, name=project_name, id=project_id)
        experiment = project.get_experiment(experiment_name)
        dv = client.get_dataset_version_by_id(dataset_version_id)
        experiment.attach_dataset(alias, dv)
        return format_single(
            {"experiment": experiment_name, "alias": alias, "dataset_version_id": dataset_version_id},
            f"Attached dataset '{alias}' to {experiment_name}",
        )
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(
    annotations={
        "readOnlyHint": False,
        "destructiveHint": True,
        "openWorldHint": True,
    }
)
async def picsellia_detach_dataset_from_experiment(
    ctx: Context,
    experiment_name: str,
    dataset_version_id: str,
    project_name: str | None = None,
    project_id: str | None = None,
) -> str:
    """Detach a dataset version from an experiment.

    Use picsellia_list_experiment_datasets to see currently attached dataset versions and their IDs.

    Args:
        experiment_name: Name of the experiment.
        dataset_version_id: UUID of the dataset version to detach.
        project_name: Name of the project (provide this or project_id).
        project_id: UUID of the project (provide this or project_name).
    """
    try:
        client = _get_client(ctx)
        project = _resolve_project(ctx, name=project_name, id=project_id)
        experiment = project.get_experiment(experiment_name)
        dv = client.get_dataset_version_by_id(dataset_version_id)
        experiment.detach_dataset(dv)
        return format_single(
            {"experiment": experiment_name, "dataset_version_id": dataset_version_id},
            f"Detached dataset from {experiment_name}",
        )
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc


@mcp.tool(
    annotations={
        "readOnlyHint": False,
        "destructiveHint": False,
        "openWorldHint": True,
    }
)
async def picsellia_set_experiment_base_model(
    ctx: Context,
    experiment_name: str,
    model_version_id: str,
    project_name: str | None = None,
    project_id: str | None = None,
    attach_parameters: bool | None = None,
) -> str:
    """Set or replace the base model version on an existing experiment.

    The base model is the pretrained model used as a starting point for training.
    Setting it will copy the model's labelmap and files to the experiment.

    Args:
        experiment_name: Name of the experiment.
        model_version_id: UUID of the model version to set as base.
        project_name: Name of the project (provide this or project_id).
        project_id: UUID of the project (provide this or project_name).
        attach_parameters: If True, copy the model version's parameters to the experiment.
            If False, do not copy parameters. If omitted, copies only if experiment has no parameters yet.
    """
    try:
        client = _get_client(ctx)
        project = _resolve_project(ctx, name=project_name, id=project_id)
        experiment = project.get_experiment(experiment_name)
        mv = client.get_model_version_by_id(model_version_id)
        experiment.set_base_model_version(mv, attach_parameters=attach_parameters)
        return format_single(
            {"experiment": experiment_name, "model_version_id": model_version_id},
            f"Set base model on {experiment_name}",
        )
    except Exception as exc:
        raise sdk_error_to_tool_error(exc) from exc
