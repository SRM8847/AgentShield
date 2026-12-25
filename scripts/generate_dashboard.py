import json

from pathlib import Path


DATASOURCE = {
    "type": "prometheus",
    "uid": "agentshield-prometheus"
}

panels = []


def add_panel(
    title,
    query,
    x,
    y,
    width,
    height,
    panel_type="timeseries",
    unit="none",
    legend="",
    description="",
    thresholds=None
):

    config = {
        "id": len(panels) + 1,
        "title": title,
        "description": description,
        "type": panel_type,
        "datasource": DATASOURCE,
        "gridPos": {
            "x": x,
            "y": y,
            "w": width,
            "h": height
        },
        "targets": [
            {
                "refId": "A",
                "expr": query,
                "datasource": DATASOURCE,
                "legendFormat": legend,
                "instant": panel_type == "stat",
                "range": panel_type != "stat"
            }
        ],
        "fieldConfig": {
            "defaults": {
                "unit": unit
            },
            "overrides": []
        },
        "options": {}
    }

    if panel_type == "stat":

        config["options"] = {
            "reduceOptions": {
                "calcs": ["lastNotNull"],
                "fields": "",
                "values": False
            },
            "colorMode": "value",
            "graphMode": "none",
            "justifyMode": "auto"
        }

        if thresholds is not None:

            config["fieldConfig"]["defaults"]["thresholds"] = {
                "mode": "absolute",
                "steps": thresholds
            }

            config["fieldConfig"]["defaults"]["color"] = {
                "mode": "thresholds"
            }

    else:

        config["options"] = {
            "legend": {
                "displayMode": "list",
                "placement": "bottom",
                "showLegend": True
            }
        }

    panels.append(config)


# Top summary panels

add_panel(
    "Gateway Availability",
    'min(up{job="agentshield"}) or vector(0)',
    0, 0, 6, 4,
    panel_type="stat",
    thresholds=[
        {"color": "red", "value": None},
        {"color": "green", "value": 1}
    ],
    description="1 indicates an available scrape target."
)

panels[-1]["fieldConfig"]["defaults"]["mappings"] = [
    {
        "type": "value",
        "options": {
            "0": {
                "text": "DOWN",
                "color": "red"
            },
            "1": {
                "text": "UP",
                "color": "green"
            }
        }
    }
]

add_panel(
    "HTTP Requests",
    'sum(agentshield_http_requests_total) or vector(0)',
    6, 0, 6, 4,
    panel_type="stat",
    description="Counter total since gateway process start."
)

add_panel(
    "Security Denial Events",
    'sum(agentshield_security_events_total{outcome="denied"}) '
    'or vector(0)',
    12, 0, 6, 4,
    panel_type="stat",
    description="Denied security events since gateway start."
)

add_panel(
    "Approvals Consumed",
    'sum(agentshield_approval_events_total{action="approval_consume",'
    'outcome="consumed"}) or vector(0)',
    18, 0, 6, 4,
    panel_type="stat",
    description="Consumed approvals since gateway start."
)


# Operational metrics

add_panel(
    "Request Throughput",
    'sum by(route) (rate(agentshield_http_requests_total[5m]))',
    0, 4, 12, 8,
    unit="reqps",
    legend="{{route}}"
)

add_panel(
    "P95 Request Latency",
    '1000 * histogram_quantile(0.95, '
    'sum by(le, route) '
    '(rate(agentshield_http_request_duration_seconds_bucket[5m])))',
    12, 4, 12, 8,
    unit="ms",
    legend="{{route}}"
)

add_panel(
    "HTTP Response Status",
    'sum by(status_code) '
    '(rate(agentshield_http_requests_total[5m]))',
    0, 12, 12, 8,
    unit="reqps",
    legend="HTTP {{status_code}}"
)

add_panel(
    "Security Denials by Reason",
    'sum by(reason) '
    '(increase(agentshield_security_events_total'
    '{outcome="denied"}[5m]))',
    12, 12, 12, 8,
    legend="{{reason}}"
)

add_panel(
    "Human Approval Activity",
    'sum by(action, outcome) '
    '(increase(agentshield_approval_events_total[5m]))',
    0, 20, 12, 8,
    legend="{{action}} - {{outcome}}"
)

add_panel(
    "Tool Execution Outcomes",
    'sum by(tool, outcome) '
    '(increase(agentshield_tool_outcomes_total[5m]))',
    12, 20, 12, 8,
    legend="{{tool}} - {{outcome}}"
)

add_panel(
    "Firing Security and Operational Alerts",
    'count(ALERTS{alertstate="firing",'
    'alertname=~"AgentShield.*"}) or vector(0)',
    0, 28, 12, 4,
    panel_type="stat",
    thresholds=[
        {"color": "green", "value": None},
        {"color": "red", "value": 1}
    ]
)

add_panel(
    "HTTP 5xx Responses in Last 5 Minutes",
    'sum(increase(agentshield_http_requests_total'
    '{status_code=~"5.."}[5m])) or vector(0)',
    12, 28, 12, 4,
    panel_type="stat",
    thresholds=[
        {"color": "green", "value": None},
        {"color": "orange", "value": 1},
        {"color": "red", "value": 3}
    ]
)

dashboard = {
    "id": None,
    "uid": "agentshield-security",
    "title": "AgentShield Security Operations",
    "description": "AI security gateway operational and security metrics.",
    "tags": [
        "agentshield",
        "ai-security",
        "devsecops"
    ],
    "timezone": "browser",
    "schemaVersion": 39,
    "version": 1,
    "editable": False,
    "refresh": "15s",
    "time": {
        "from": "now-30m",
        "to": "now"
    },
    "panels": panels,
    "templating": {
        "list": []
    }
}

path = Path(
    "monitoring/grafana/dashboards/agentshield.json"
)

path.parent.mkdir(
    parents=True,
    exist_ok=True
)

path.write_text(
    json.dumps(dashboard, indent=2) + "\n"
)

print(f"Generated {len(panels)} dashboard panels.")
