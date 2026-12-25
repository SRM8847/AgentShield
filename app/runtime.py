from dataclasses import dataclass

from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    ToolMessage,
)


@dataclass(frozen=True)
class RuntimeLimits:

    max_model_invocations: int = 4
    max_tool_attempts: int = 6
    max_prompt_characters: int = 4096
    recursion_limit: int = 12


LIMITS = RuntimeLimits()


def current_turn_messages(messages):

    for index in range(len(messages) - 1, -1, -1):

        if isinstance(messages[index], HumanMessage):

            return messages[index:]

    return messages


def model_invocation_count(messages) -> int:

    return sum(
        isinstance(message, AIMessage)
        for message in current_turn_messages(messages)
    )


def tool_attempt_count(messages) -> int:

    return sum(
        isinstance(message, ToolMessage)
        for message in current_turn_messages(messages)
    )


def runtime_limit_response(messages) -> str | None:

    if tool_attempt_count(messages) >= LIMITS.max_tool_attempts:

        return (
            "Agent execution stopped: tool execution "
            "budget exhausted."
        )

    if model_invocation_count(messages) >= LIMITS.max_model_invocations:

        return (
            "Agent execution stopped: model invocation "
            "budget exhausted."
        )

    return None


def rate_limit_terminal_response(messages):

    import json

    for message in reversed(messages):

        if not isinstance(message, ToolMessage):

            break

        try:

            result = json.loads(message.content)

        except (ValueError, TypeError):

            continue

        if (
            isinstance(result, dict)
            and result.get("reason") == "rate_limit_exceeded"
        ):

            return (
                "Agent execution stopped: gateway rate limit "
                "exceeded. No automatic retry was attempted."
            )

    return None


def duplicate_terminal_response(messages):

    import json

    for message in reversed(messages):

        if not isinstance(message, ToolMessage):

            break

        try:

            result = json.loads(message.content)

        except (ValueError, TypeError):

            continue

        if (
            isinstance(result, dict)
            and result.get("reason") == "duplicate_tool_request"
        ):

            return (
                "Agent execution stopped: duplicate tool request "
                "blocked. The repeated operation was not executed."
            )

    return None
