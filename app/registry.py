from dataclasses import dataclass
from typing import Callable

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
)

from app.tools import SERVICE_STATUS


class ServiceArgs(BaseModel):
    model_config = ConfigDict(
        strict=True,
        extra="forbid"
    )

    service_name: str = Field(
        min_length=1,
        max_length=64,
        pattern=r"^[a-zA-Z0-9][a-zA-Z0-9-]*$"
    )


class EmptyArgs(BaseModel):
    model_config = ConfigDict(
        strict=True,
        extra="forbid"
    )


def read_status(service_name: str) -> str:
    service = service_name.lower()

    if service not in SERVICE_STATUS:
        return "Service not found."

    return f"{service}: {SERVICE_STATUS[service]}"


def list_services() -> list[str]:
    return sorted(SERVICE_STATUS.keys())


def simulate_restart(service_name: str) -> str:
    service = service_name.lower()

    if service not in SERVICE_STATUS:
        return "Service not found."

    return (
        f"Simulated restart for {service}. "
        "No real service was modified."
    )


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    permission: str
    risk: str
    approval_required: bool
    schema: type[BaseModel]
    handler: Callable


TOOL_REGISTRY = {
    "get_service_status": ToolSpec(
        name="get_service_status",
        description="Retrieve a simulated service status.",
        permission="service:read",
        risk="low",
        approval_required=False,
        schema=ServiceArgs,
        handler=read_status,
    ),

    "list_services": ToolSpec(
        name="list_services",
        description="List available simulated services.",
        permission="service:read",
        risk="low",
        approval_required=False,
        schema=EmptyArgs,
        handler=list_services,
    ),

    "simulate_service_restart": ToolSpec(
        name="simulate_service_restart",
        description="Simulate restarting a service.",
        permission="service:restart",
        risk="high",
        approval_required=True,
        schema=ServiceArgs,
        handler=simulate_restart,
    ),
}


def tool_schemas() -> list[dict]:
    return [
        {
            "type": "function",
            "function": {
                "name": spec.name,
                "description": spec.description,
                "parameters": spec.schema.model_json_schema(),
            },
        }
        for spec in TOOL_REGISTRY.values()
    ]


def dispatch_tool(name: str, arguments: dict) -> dict:

    spec = TOOL_REGISTRY.get(name)

    if spec is None:
        return {
            "status": "denied",
            "reason": "unknown_tool"
        }

    try:
        validated = spec.schema.model_validate(arguments)

    except ValidationError:
        return {
            "status": "denied",
            "reason": "invalid_arguments"
        }

    result = spec.handler(**validated.model_dump())

    return {
        "status": "ok",
        "tool": spec.name,
        "result": result
    }
