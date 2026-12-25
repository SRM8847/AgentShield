package agentshield.authz

import rego.v1

default decision := {
    "allow": false,
    "reason": "insufficient_permissions"
}

role_permissions := {
    "viewer": [
        "service:read",
        "document:read"
    ],

    "admin": [
        "service:read",
        "service:restart",
        "document:read"
    ]
}

action := object.get(input, "action", "tool_request")

has_permission if {
    input.tool.permission in role_permissions[input.subject.role]
}

requires_approval if {
    input.tool.approval_required == true
}

requires_approval if {
    input.tool.risk != "low"
}

decision := {
    "allow": true,
    "reason": "authorized"
} if {
    action == "tool_request"
    has_permission
    input.tool.permission in {"service:read", "document:read"}
    input.tool.risk == "low"
    input.tool.approval_required == false
}

decision := {
    "allow": false,
    "reason": "approval_not_configured"
} if {
    action == "tool_request"
    has_permission
    requires_approval
}

# Only registered simulated restart operations
# participate in the approval workflow.

approval_operation if {
    input.tool.name == "simulate_service_restart"
    input.tool.permission == "service:restart"
    input.tool.approval_required == true
    is_string(input.tool.risk)
    input.tool.risk != "low"
}

valid_requester if {
    is_string(input.approval.requester)
    input.approval.requester != ""
}

# An administrator may request approval for
# their own authorized operation.

decision := {
    "allow": true,
    "reason": "authorized"
} if {
    action == "approval_request"
    approval_operation
    valid_requester
    input.subject.role == "admin"
    has_permission
    approval_requester_allowed
}

# Requesters may review their own requests.

decision := {
    "allow": true,
    "reason": "authorized"
} if {
    action == "approval_review"
    approval_operation
    valid_requester
    input.subject.role == "admin"
    has_permission
    input.subject.id == "admin"
    input.subject.id == input.approval.requester
}

# Independent approvers may review requests.

decision := {
    "allow": true,
    "reason": "authorized"
} if {
    action == "approval_review"
    approval_operation
    valid_requester
    input.subject.role == "approver"
    input.subject.id == "approver"
    input.subject.id != input.approval.requester
}

# Approval decisions require a separate identity.

decision := {
    "allow": true,
    "reason": "authorized"
} if {
    action == "approval_decide"
    approval_operation
    valid_requester
    input.subject.role == "approver"
    input.subject.id == "approver"
    input.subject.id != input.approval.requester
}

# Execution still requires current authorization.
# Approval validity and atomic consumption are
# enforced independently by the gateway and database.

decision := {
    "allow": true,
    "reason": "authorized"
} if {
    action == "approval_execute"
    approval_operation
    valid_requester
    input.subject.role == "admin"
    has_permission
    input.subject.id == "admin"
    input.subject.id == input.approval.requester
}


# Explicit local development delegation.
# The agent can request an operation for the human
# administrator but cannot become its human executor.

approval_requester_allowed if {
    input.subject.id == "admin"
    input.approval.requester == "admin"
}

approval_requester_allowed if {
    input.subject.id == "agent-admin"
    input.approval.requester == "admin"
}
