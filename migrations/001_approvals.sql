CREATE TABLE IF NOT EXISTS approvals (

    approval_id UUID PRIMARY KEY,

    requester TEXT NOT NULL,

    tool_name TEXT NOT NULL,

    arguments JSONB NOT NULL,

    status TEXT NOT NULL DEFAULT 'pending',

    created_at TIMESTAMPTZ NOT NULL
        DEFAULT clock_timestamp(),

    expires_at TIMESTAMPTZ NOT NULL,

    decided_by TEXT,

    decided_at TIMESTAMPTZ,

    consumed_at TIMESTAMPTZ,

    CHECK (
        tool_name = 'simulate_service_restart'
    ),

    CHECK (
        jsonb_typeof(arguments) = 'object'
    ),

    CHECK (
        status IN (
            'pending',
            'approved',
            'denied',
            'consumed'
        )
    ),

    CHECK (
        expires_at > created_at
    ),

    CHECK (
        decided_by IS NULL
        OR decided_by <> requester
    ),

    CHECK (
        (
            status = 'pending'
            AND decided_by IS NULL
            AND decided_at IS NULL
            AND consumed_at IS NULL
        )

        OR

        (
            status IN ('approved', 'denied')
            AND decided_by IS NOT NULL
            AND decided_at IS NOT NULL
            AND consumed_at IS NULL
        )

        OR

        (
            status = 'consumed'
            AND decided_by IS NOT NULL
            AND decided_at IS NOT NULL
            AND consumed_at IS NOT NULL
        )
    )
);
