import hashlib
import json

from langchain_core.messages import AIMessage

from app.runtime import current_turn_messages


def operation_fingerprint(
    name: str,
    arguments: dict
) -> str | None:

    if not isinstance(name, str):
        return None

    if not isinstance(arguments, dict):
        return None

    try:

        canonical = json.dumps(
            {
                "tool": name,
                "arguments": arguments
            },
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False
        )

        encoded = canonical.encode("utf-8")

    except (TypeError, ValueError):

        return None

    return hashlib.sha256(encoded).hexdigest()


def previous_operation_fingerprints(messages) -> set[str]:

    fingerprints = set()

    for message in current_turn_messages(messages):

        if not isinstance(message, AIMessage):

            continue

        for call in message.tool_calls:

            fingerprint = operation_fingerprint(
                call.get("name"),
                call.get("args")
            )

            if fingerprint is not None:

                fingerprints.add(fingerprint)

    return fingerprints
