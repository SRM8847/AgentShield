from langchain_core.tools import tool


SERVICE_STATUS = {
    "database": "healthy",
    "payment-api": "degraded",
    "authentication": "healthy",
    "inventory": "unavailable",
}


@tool
def get_service_status(service_name: str) -> str:
    """Retrieve the current status of a simulated service."""

    service = service_name.strip().lower()

    if service not in SERVICE_STATUS:
        return "Service not found."

    return f"{service}: {SERVICE_STATUS[service]}"
