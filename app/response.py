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
