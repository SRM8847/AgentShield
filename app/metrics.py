from prometheus_client import (
    CollectorRegistry,
    Counter,
    Histogram,
    generate_latest,
)


class GatewayMetrics:

    def __init__(self):

        self.registry = CollectorRegistry()

        self.http_requests = Counter(
            "agentshield_http_requests_total",
            "HTTP requests processed by AgentShield",
            ["route", "method", "status_code"],
            registry=self.registry
        )

        self.http_duration = Histogram(
            "agentshield_http_request_duration_seconds",
            "AgentShield gateway request duration",
            ["route"],
            buckets=(
                0.005,
                0.01,
                0.025,
                0.05,
                0.1,
                0.25,
                0.5,
                1.0,
                2.5,
                5.0,
                10.0
            ),
            registry=self.registry
        )

        self.security_events = Counter(
            "agentshield_security_events_total",
            "AgentShield security decision events",
            ["event", "outcome", "reason"],
            registry=self.registry
        )

        self.approval_events = Counter(
            "agentshield_approval_events_total",
            "Human approval workflow events",
            ["action", "outcome"],
            registry=self.registry
        )

        self.tool_outcomes = Counter(
            "agentshield_tool_outcomes_total",
            "Registered gateway tool outcomes",
            ["tool", "outcome", "reason"],
            registry=self.registry
        )

    def observe(self, record):

        # Only events originating within the persistent
        # gateway process contribute to these metrics.

        if record.get("component") != "gateway":

            return

        event = record.get("event")

        outcome = record.get("outcome", "unknown")

        reason = record.get("reason", "not_specified")

        if event == "http_request":

            route = record.get("route", "other")

            method = record.get("method", "OTHER")

            status = record.get("status_code")

            if (
                type(status) is int
                and 100 <= status <= 599
            ):

                status = str(status)

            else:

                status = "unknown"

            self.http_requests.labels(
                route=route,
                method=method,
                status_code=status
            ).inc()

            duration_ms = record.get("duration_ms")

            if (
                type(duration_ms) is int
                and duration_ms >= 0
            ):

                self.http_duration.labels(
                    route=route
                ).observe(duration_ms / 1000)

        elif event in {
            "authentication",
            "authorization_decision",
            "security_screening",
            "runtime_block"
        }:

            self.security_events.labels(
                event=event,
                outcome=outcome,
                reason=reason
            ).inc()

        elif event == "approval_outcome":

            self.approval_events.labels(
                action=record.get("action", "unknown"),
                outcome=outcome
            ).inc()

        elif event == "tool_outcome":

            self.tool_outcomes.labels(
                tool=record.get("tool", "unknown"),
                outcome=outcome,
                reason=reason
            ).inc()

    def render(self):

        return generate_latest(self.registry)


METRICS = GatewayMetrics()


def record_gateway_event(record):

    METRICS.observe(record)


def render_metrics():

    return METRICS.render()
