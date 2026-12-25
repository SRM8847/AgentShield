from datetime import datetime
from uuid import UUID


def validate_pending_approval(result):

    if not isinstance(result, dict):
        return None

    if result.get("status") != "approval_required":
        return None

    approval = result.get("approval")

    if not isinstance(approval, dict):
        return None

    if approval.get("status") != "pending":
        return None

    approval_id = approval.get("approval_id")
    expires_at = approval.get("expires_at")

    if not isinstance(approval_id, str):
        return None

    if not isinstance(expires_at, str):
        return None

    try:

        parsed_id = UUID(approval_id)

        if parsed_id.version != 4:
            return None

        expiry = datetime.fromisoformat(expires_at)

        if expiry.tzinfo is None:
            return None

    except (ValueError, TypeError):

        return None

    return {
        "status": "approval_required",
        "approval": {
            "approval_id": str(parsed_id),
            "status": "pending",
            "expires_at": expiry.isoformat()
        }
    }
