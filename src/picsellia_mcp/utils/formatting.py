from __future__ import annotations

import json
from typing import Any

from picsellia_mcp.constants import CHARACTER_LIMIT


def _truncate(text: str) -> str:
    if len(text) <= CHARACTER_LIMIT:
        return text
    return text[:CHARACTER_LIMIT] + "\n\n... (truncated)"


def _dict_to_markdown(d: dict, level: int = 0) -> str:
    lines: list[str] = []
    indent = "  " * level
    for key, value in d.items():
        if isinstance(value, dict):
            lines.append(f"{indent}- **{key}**:")
            lines.append(_dict_to_markdown(value, level + 1))
        elif isinstance(value, list):
            lines.append(f"{indent}- **{key}**: {len(value)} items")
        else:
            lines.append(f"{indent}- **{key}**: {value}")
    return "\n".join(lines)


def format_single(entity: dict, title: str, response_format: str = "markdown") -> str:
    if response_format == "json":
        return _truncate(json.dumps(entity, indent=2, default=str))
    lines = [f"## {title}", "", _dict_to_markdown(entity)]
    return _truncate("\n".join(lines))


def format_list(
    entities: list[dict],
    title: str,
    response_format: str = "markdown",
    total: int | None = None,
) -> str:
    if response_format == "json":
        payload: dict[str, Any] = {"items": entities, "count": len(entities)}
        if total is not None:
            payload["total"] = total
        return _truncate(json.dumps(payload, indent=2, default=str))

    count_str = f" ({len(entities)}"
    if total is not None and total != len(entities):
        count_str += f" of {total}"
    count_str += ")"

    lines = [f"## {title}{count_str}", ""]
    for i, entity in enumerate(entities, 1):
        name = entity.get("name") or entity.get("filename") or entity.get("id", "?")
        lines.append(f"### {i}. {name}")
        lines.append(_dict_to_markdown(entity))
        lines.append("")
    return _truncate("\n".join(lines))
