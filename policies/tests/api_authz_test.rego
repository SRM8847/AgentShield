package agentshield.api_test

import rego.v1
import data.system.authz.allow

test_health_allowed if {
    allow with input as {
        "method": "GET",
        "path": ["health"]
    }
}

test_decision_endpoint_allowed if {
    allow with input as {
        "method": "POST",
        "path": [
            "v1",
            "data",
            "agentshield",
            "authz",
            "decision"
        ]
    }
}

test_policy_management_denied if {
    not allow with input as {
        "method": "PUT",
        "path": ["v1", "policies", "authorization"]
    }
}
