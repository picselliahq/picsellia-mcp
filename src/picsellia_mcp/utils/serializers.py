from __future__ import annotations

from typing import Any


def serialize_dataset(dataset: Any) -> dict:
    return {
        "id": str(dataset.id),
        "name": dataset.name,
    }


def serialize_dataset_version(dv: Any) -> dict:
    return {
        "id": str(dv.id),
        "name": dv.name,
        "version": dv.version,
        "type": str(dv.type),
        "origin_id": str(dv.origin_id),
    }


def serialize_asset(asset: Any) -> dict:
    return {
        "id": str(asset.id),
        "filename": asset.filename,
        "type": str(asset.type),
        "width": asset.width,
        "height": asset.height,
    }


def serialize_label(label: Any) -> dict:
    return {
        "id": str(label.id),
        "name": label.name,
    }


def serialize_project(project: Any) -> dict:
    return {
        "id": str(project.id),
        "name": project.name,
    }


def serialize_experiment(experiment: Any) -> dict:
    return {
        "id": str(experiment.id),
        "name": experiment.name,
        "status": str(experiment.status),
    }


def serialize_log(log: Any) -> dict:
    return {
        "id": str(log.id),
        "name": log.name,
        "type": str(log.type),
        "data": log.data,
    }


def serialize_model(model: Any) -> dict:
    return {
        "id": str(model.id),
        "name": model.name,
    }


def serialize_model_version(mv: Any) -> dict:
    return {
        "id": str(mv.id),
        "name": mv.name,
        "version": mv.version,
        "type": str(mv.type),
        "framework": str(mv.framework),
        "origin_name": mv.origin_name,
        "origin_id": str(mv.origin_id),
    }


def serialize_model_file(mf: Any) -> dict:
    return {
        "id": str(mf.id),
        "name": mf.name,
        "filename": mf.filename,
        "object_name": mf.object_name,
    }


def serialize_datalake(datalake: Any) -> dict:
    return {
        "id": str(datalake.id),
        "name": datalake.name,
    }


def serialize_data(data: Any) -> dict:
    return {
        "id": str(data.id),
        "filename": data.filename,
        "type": str(data.type),
        "width": data.width,
        "height": data.height,
    }


def serialize_tag(tag: Any) -> dict:
    return {
        "id": str(tag.id),
        "name": tag.name,
    }


def serialize_deployment(deployment: Any) -> dict:
    return {
        "id": str(deployment.id),
        "name": deployment.name,
        "type": str(deployment.type),
    }


def serialize_rectangle(rect: Any) -> dict:
    return {
        "id": str(rect.id),
        "label": rect.label.name if rect.label else None,
        "x": rect.x,
        "y": rect.y,
        "w": rect.w,
        "h": rect.h,
        "text": rect.text,
    }


def serialize_polygon(poly: Any) -> dict:
    return {
        "id": str(poly.id),
        "label": poly.label.name if poly.label else None,
        "coords": poly.coords,
        "text": poly.text,
    }


def serialize_classification(cls: Any) -> dict:
    return {
        "id": str(cls.id),
        "label": cls.label.name if cls.label else None,
        "text": cls.text,
    }


def serialize_point(point: Any) -> dict:
    return {
        "id": str(point.id),
        "label": point.label.name if point.label else None,
        "coords": point.coords,
        "text": point.text,
    }


def serialize_line(line: Any) -> dict:
    return {
        "id": str(line.id),
        "label": line.label.name if line.label else None,
        "coords": line.coords,
        "text": line.text,
    }


def serialize_annotation(annotation: Any) -> dict:
    return {
        "id": str(annotation.id),
        "asset_id": str(annotation.asset_id),
        "status": str(annotation.status),
        "duration": annotation.duration,
    }


def serialize_annotation_with_shapes(annotation: Any) -> dict:
    data = serialize_annotation(annotation)
    data["rectangles"] = [serialize_rectangle(r) for r in annotation.list_rectangles()]
    data["polygons"] = [serialize_polygon(p) for p in annotation.list_polygons()]
    data["classifications"] = [serialize_classification(c) for c in annotation.list_classifications()]
    data["points"] = [serialize_point(p) for p in annotation.list_points()]
    data["lines"] = [serialize_line(l) for l in annotation.list_lines()]
    return data


def serialize_evaluation(evaluation: Any) -> dict:
    return {
        "id": str(evaluation.id),
        "asset_id": str(evaluation.asset_id),
        "context_id": str(evaluation.context_id),
    }


def serialize_artifact(artifact: Any) -> dict:
    return {
        "id": str(artifact.id),
        "name": artifact.name,
        "filename": artifact.filename,
        "object_name": artifact.object_name,
        "large": artifact.large,
    }


def serialize_predicted_asset(pa: Any) -> dict:
    return {
        "id": str(pa.id),
        "filename": pa.filename,
        "width": pa.width,
        "height": pa.height,
        "deployment_id": str(pa.deployment_id),
        "data_id": str(pa.data_id),
        "oracle_prediction_id": str(pa.oracle_prediction_id) if pa.oracle_prediction_id else None,
    }
