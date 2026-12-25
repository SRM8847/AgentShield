package agentshield.approval_test

import rego.v1
import data.agentshield.authz.decision

approval_input(action, role, subject, requester) := {
    "action": action,
    "subject": {
        "id": subject,
        "role": role
    },
    "tool": {
        "name": "simulate_service_restart",
        "permission": "service:restart",
        "risk": "high",
        "approval_required": true
    },
    "approval": {
        "requester": requester
    }
}

test_admin_can_request_approval if {
    result := decision with input as
        approval_input("approval_request", "admin", "admin", "admin")

    result.allow == true
}

test_viewer_cannot_request_approval if {
    result := decision with input as
        approval_input("approval_request", "viewer", "viewer", "viewer")

    result.allow == false
}

test_approver_cannot_request_restart if {
    result := decision with input as
        approval_input("approval_request", "approver", "approver", "approver")

    result.allow == false
}

test_admin_can_review_own_request if {
    result := decision with input as
        approval_input("approval_review", "admin", "admin", "admin")

    result.allow == true
}

test_admin_cannot_review_other_request if {
    result := decision with input as
        approval_input("approval_review", "admin", "admin", "other-admin")

    result.allow == false
}

test_approver_can_review_request if {
    result := decision with input as
        approval_input("approval_review", "approver", "approver", "admin")

    result.allow == true
}

test_independent_approver_can_decide if {
    result := decision with input as
        approval_input("approval_decide", "approver", "approver", "admin")

    result.allow == true
}

test_admin_cannot_approve if {
    result := decision with input as
        approval_input("approval_decide", "admin", "admin", "other-admin")

    result.allow == false
}

test_self_approval_denied if {
    result := decision with input as
        approval_input("approval_decide", "approver", "approver", "approver")

    result.allow == false
}

test_viewer_cannot_approve if {
    result := decision with input as
        approval_input("approval_decide", "viewer", "viewer", "admin")

    result.allow == false
}

test_original_admin_authorized_for_execution if {
    result := decision with input as
        approval_input("approval_execute", "admin", "admin", "admin")

    result.allow == true
}

test_different_requester_execution_denied if {
    result := decision with input as
        approval_input("approval_execute", "admin", "admin", "other-admin")

    result.allow == false
}

test_approver_cannot_execute if {
    result := decision with input as
        approval_input("approval_execute", "approver", "approver", "admin")

    result.allow == false
}

test_unknown_action_denied if {
    result := decision with input as
        approval_input("bypass", "admin", "admin", "admin")

    result.allow == false
}

test_missing_requester_denied if {
    result := decision with input as
        approval_input("approval_execute", "admin", "admin", "")

    result.allow == false
}

test_approver_cannot_execute_normal_tool if {
    request := {
        "subject": {
            "id": "approver",
            "role": "approver"
        },
        "tool": {
            "name": "get_service_status",
            "permission": "service:read",
            "risk": "low",
            "approval_required": false
        }
    }

    result := decision with input as request

    result.allow == false
}

test_unregistered_approval_operation_denied if {
    base := approval_input(
        "approval_request", "admin", "admin", "admin"
    )

    request := object.union(base, {
        "tool": object.union(base.tool, {
            "name": "unknown_tool"
        })
    })

    result := decision with input as request

    result.allow == false
}


test_agent_admin_can_request_for_human_admin if {
    result := decision with input as
        approval_input(
            "approval_request",
            "admin",
            "agent-admin",
            "admin"
        )

    result.allow == true
}

test_agent_admin_cannot_create_self_owned_approval if {
    result := decision with input as
        approval_input(
            "approval_request",
            "admin",
            "agent-admin",
            "agent-admin"
        )

    result.allow == false
}

test_agent_admin_cannot_execute_approval if {
    result := decision with input as
        approval_input(
            "approval_execute",
            "admin",
            "agent-admin",
            "admin"
        )

    result.allow == false
}

test_agent_admin_cannot_execute_self_owned_approval if {
    result := decision with input as
        approval_input(
            "approval_execute",
            "admin",
            "agent-admin",
            "agent-admin"
        )

    result.allow == false
}

test_agent_admin_cannot_review_approval if {
    result := decision with input as
        approval_input(
            "approval_review",
            "admin",
            "agent-admin",
            "admin"
        )

    result.allow == false
}

test_agent_viewer_cannot_request_approval if {
    result := decision with input as
        approval_input(
            "approval_request",
            "viewer",
            "agent-viewer",
            "admin"
        )

    result.allow == false
}
