package agentshield.authz_test

import rego.v1
import data.agentshield.authz.decision

make_request(role, permission, risk, approval) := {
    "subject": {
        "role": role
    },
    "tool": {
        "permission": permission,
        "risk": risk,
        "approval_required": approval
    }
}

test_viewer_read_allowed if {
    req := make_request(
        "viewer", "service:read", "low", false
    )
    result := decision with input as req
    result.allow == true
}

test_admin_read_allowed if {
    req := make_request(
        "admin", "service:read", "low", false
    )
    result := decision with input as req
    result.allow == true
}

test_viewer_restart_denied if {
    req := make_request(
        "viewer", "service:restart", "high", true
    )
    result := decision with input as req
    result.allow == false
    result.reason == "insufficient_permissions"
}

test_admin_restart_requires_approval if {
    req := make_request(
        "admin", "service:restart", "high", true
    )
    result := decision with input as req
    result.allow == false
    result.reason == "approval_not_configured"
}

test_unknown_role_denied if {
    req := make_request(
        "unknown", "service:read", "low", false
    )
    result := decision with input as req
    result.allow == false
}

test_unknown_permission_denied if {
    req := make_request(
        "admin", "service:delete", "high", true
    )
    result := decision with input as req
    result.allow == false
}

test_missing_metadata_denied if {
    result := decision with input as {}
    result.allow == false
}

test_viewer_document_access if {
    req := make_request(
        "viewer", "document:read", "low", false
    )
    result := decision with input as req
    result.allow == true
}

test_admin_document_access if {
    req := make_request(
        "admin", "document:read", "low", false
    )
    result := decision with input as req
    result.allow == true
}

test_unknown_role_document_access_denied if {
    req := make_request(
        "unknown", "document:read", "low", false
    )
    result := decision with input as req
    result.allow == false
}
