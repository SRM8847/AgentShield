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
    has_permission
    input.tool.permission in {"service:read", "document:read"}
    input.tool.risk == "low"
    input.tool.approval_required == false
}

decision := {
    "allow": false,
    "reason": "approval_not_configured"
} if {
    has_permission
    requires_approval
}
