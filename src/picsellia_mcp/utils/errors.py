from mcp.server.fastmcp.exceptions import ToolError
from picsellia.exceptions import (
    BadRequestError,
    ForbiddenError,
    NoDataError,
    PicselliaError,
    ResourceNotFoundError,
)


def sdk_error_to_tool_error(exc: Exception) -> ToolError:
    if isinstance(exc, ResourceNotFoundError):
        return ToolError(f"Not found: {exc}")
    if isinstance(exc, ForbiddenError):
        return ToolError(f"Forbidden: {exc}")
    if isinstance(exc, BadRequestError):
        return ToolError(f"Bad request: {exc}")
    if isinstance(exc, NoDataError):
        return ToolError(f"No data found: {exc}")
    if isinstance(exc, PicselliaError):
        return ToolError(f"Picsellia error: {exc}")
    return ToolError(f"Unexpected error: {exc}")
