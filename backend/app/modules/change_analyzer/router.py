"""HTTP routes for the read-only Change Analyzer schema snapshot module."""

import os

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from ...core.bc import ERROR_RESPONSES, bc_error, read_bc
from .service import (
    SNAPSHOT_SOURCES,
    SchemaSnapshotResponse,
    SnapshotEndpoint,
    SnapshotSource,
    SnapshotSourceFilter,
    build_snapshot_response,
    read_snapshot_endpoints,
)

router = APIRouter(prefix="/api/v1/change-analyzer", tags=["Change Analyzer"])

_SNAPSHOT_QUERY_SCHEMA = {
    "parameters": [
        {
            "name": "source",
            "in": "query",
            "required": False,
            "schema": {
                "type": "string",
                "enum": list(SNAPSHOT_SOURCES),
                "default": "all",
            },
        }
    ]
}


def _parse_source(request: Request) -> SnapshotSourceFilter | None:
    params = request.query_params
    if set(params) - {"source"} or len(params.multi_items()) != len(params):
        return None
    source = params.get("source", "all")
    if source not in SNAPSHOT_SOURCES:
        return None
    return source


@router.get(
    "/snapshot",
    response_model=SchemaSnapshotResponse,
    responses=ERROR_RESPONSES,
    openapi_extra=_SNAPSHOT_QUERY_SCHEMA,
)
async def get_schema_snapshot(
    request: Request,
) -> SchemaSnapshotResponse | JSONResponse:
    """Capture a read-only $metadata schema snapshot from Business Central Sandbox."""
    source = _parse_source(request)
    if source is None:
        return bc_error(
            422,
            "INVALID_QUERY",
            "Parameter source hanya menerima all, standard, custom, atau automation.",
        )

    include_standard = source in ("all", "standard")
    include_automation = source in ("all", "automation")
    include_custom = source in ("all", "custom")
    custom_route = os.getenv("BC_CUSTOM_API_ROUTE", "").strip() or None
    fetch_custom = include_custom and custom_route is not None

    requested_sources: list[SnapshotSource] = []
    if include_standard:
        requested_sources.append("standard")
    if include_automation:
        requested_sources.append("automation")
    if include_custom:
        requested_sources.append("custom")

    endpoints: list[SnapshotEndpoint] = []
    if include_standard or include_automation or fetch_custom:
        label = (
            "snapshot metadata custom API"
            if source == "custom"
            else "snapshot skema API"
        )
        result = await read_bc(
            lambda client: read_snapshot_endpoints(
                client,
                include_standard=include_standard,
                include_automation=include_automation,
                include_custom=fetch_custom,
            ),
            label,
            custom_api_route=custom_route if fetch_custom else None,
        )
        if isinstance(result, JSONResponse):
            return result
        endpoints = result

    return build_snapshot_response(
        sources=requested_sources,
        endpoints=endpoints,
        custom_api_route=custom_route if include_custom else None,
    )
