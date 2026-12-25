import math
import time

from collections import deque
from dataclasses import dataclass
from threading import Lock

from fastapi import Depends, HTTPException, Request

from app.auth import Principal, require_principal
from app.audit import audit_event


@dataclass(frozen=True)
class RateRule:

    limit: int
    window_seconds: float = 60.0

    def __post_init__(self):

        if self.limit <= 0 or self.window_seconds <= 0:

            raise ValueError("Invalid rate limit configuration.")


DEFAULT_RULES = {
    "global": RateRule(60),
    "tools": RateRule(40),
    "catalog": RateRule(30),
    "approval_create": RateRule(10),
    "approval_review": RateRule(30),
    "approval_action": RateRule(20)
}


class SlidingWindowLimiter:

    def __init__(self, rules=None, clock=None):

        self.rules = dict(
            DEFAULT_RULES if rules is None else rules
        )

        self.clock = clock or time.monotonic

        self.events = {}

        self.lock = Lock()

    def check(self, subject: str, bucket: str):

        if bucket not in self.rules or bucket == "global":

            raise ValueError("Unknown rate limit bucket.")

        with self.lock:

            now = self.clock()

            queues = []

            retry_after = 0

            for category in ("global", bucket):

                rule = self.rules[category]

                key = (subject, category)

                events = self.events.setdefault(
                    key,
                    deque()
                )

                cutoff = now - rule.window_seconds

                while events and events[0] <= cutoff:

                    events.popleft()

                if len(events) >= rule.limit:

                    wait = (
                        events[0]
                        + rule.window_seconds
                        - now
                    )

                    retry_after = max(
                        retry_after,
                        math.ceil(wait),
                        1
                    )

                queues.append(events)

            if retry_after:

                return retry_after

            # Record the request in both windows only
            # after both limits have been checked.

            for events in queues:

                events.append(now)

            return None


limiter = SlidingWindowLimiter()


def rate_limited(bucket: str):

    def dependency(
        request: Request,
        principal: Principal = Depends(require_principal)
    ):

        request.state.audit_subject = principal.subject

        request.state.audit_role = principal.role

        retry_after = limiter.check(
            principal.subject,
            bucket
        )

        if retry_after is not None:

            audit_event(
                "gateway",
                "runtime_block",
                subject=principal.subject,
                role=principal.role,
                outcome="denied",
                reason="rate_limit_exceeded",
                status_code=429
            )


            raise HTTPException(
                status_code=429,
                detail="rate_limit_exceeded",
                headers={
                    "Retry-After": str(retry_after)
                }
            )

        return principal

    return dependency
