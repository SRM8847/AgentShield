import json

from langchain_core.messages import AIMessage, ToolMessage


class AgentResponseError(RuntimeError):
    """Raised when an agent fails to produce a final response."""


def require_final_text(messages) -> str:

    if not messages:
        raise AgentResponseError(
            "Agent returned an empty message history."
        )

    last_message = messages[-1]

    if not isinstance(last_message, AIMessage):
        raise AgentResponseError(
            "Agent did not complete its response."
        )

    if last_message.tool_calls:
        raise AgentResponseError(
            "Agent finished with unresolved tool calls."
        )

    if last_message.invalid_tool_calls:
        raise AgentResponseError(
            "Agent returned invalid tool calls."
        )

    content = last_message.content

    if isinstance(content, str):
        text = content.strip()

    elif isinstance(content, list):

        parts = []

        for block in content:

            if isinstance(block, str):
                parts.append(block)

            elif (
                isinstance(block, dict)
                and block.get("type") == "text"
                and isinstance(block.get("text"), str)
            ):
                parts.append(block["text"])

        text = " ".join(parts).strip()

    else:
        text = ""

    if not text:
        raise AgentResponseError(
            "Agent returned an empty final response."
        )

    return text


def invalid_tool_attempts(messages) -> int:

    count = 0

    for message in messages:

        if not isinstance(message, ToolMessage):
            continue

        try:
            result = json.loads(message.content)

        except (ValueError, TypeError):
            continue

        if (
            isinstance(result, dict)
            and result.get("status") == "denied"
            and result.get("reason") == "invalid_arguments"
        ):
            count += 1

    return count


def approval_terminal_response(messages) -> str | None:

    from app.approval_protocol import validate_pending_approval

    # Inspect only the latest batch of tool responses.
    # Do not interpret model-generated text as approval.

    for message in reversed(messages):

        if not isinstance(message, ToolMessage):
            break

        if message.name != "simulate_service_restart":
            continue

        try:

            result = json.loads(message.content)

        except (ValueError, TypeError):

            return (
                "Approval request could not be confirmed. "
                "No restart was executed by this agent."
            )

        if (
            isinstance(result, dict)
            and result.get("reason") in (
                "approval_boundary_reached",
                "tool_budget_exceeded",
                "rate_limit_boundary_reached",
                "duplicate_boundary_reached",
                "duplicate_tool_request"
            )
        ):
            continue

        if (
            isinstance(result, dict)
            and result.get("reason") == "rate_limit_exceeded"
        ):

            return (
                "Approval request blocked by gateway rate limiting. "
                "No automatic retry was attempted."
            )

        approval = validate_pending_approval(result)

        if approval is not None:

            record = approval["approval"]

            return (
                "Human approval is required.\n"
                f"Approval ID: {record['approval_id']}\n"
                f"Expires at: {record['expires_at']}\n"
                "Status: pending.\n"
                "An independent approver must review this request. "
                "No service restart has been executed."
            )

        if (
            isinstance(result, dict)
            and result.get("reason") == "insufficient_permissions"
        ):

            return (
                "Approval request denied: insufficient permissions. "
                "No service restart has been executed."
            )

        return (
            "Approval request could not be confirmed. "
            "No service restart was executed by this agent. "
            "Verify the request before attempting it again."
        )

    return None
