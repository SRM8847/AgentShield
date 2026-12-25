from dataclasses import dataclass
from pathlib import Path

import jwt

from app.audit import audit_event
from app.config import SETTINGS

from fastapi import Depends, HTTPException
from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials,
)


KEY_DIR = SETTINGS.config_dir

ISSUER = "agentshield-local-issuer"
AUDIENCE = "agentshield-gateway"

DEMO_SUBJECTS = {
    "viewer": "viewer",
    "admin": "admin",
    "approver": "approver",
    "agent-viewer": "viewer",
    "agent-admin": "admin",
}


AGENT_SUBJECTS = {
    "agent-viewer",
    "agent-admin"
}

APPROVAL_REQUESTERS = {
    "admin": "admin",
    "agent-admin": "admin"
}


bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class Principal:

    subject: str
    role: str


def load_public_key():

    return (
        KEY_DIR / "jwt-public.pem"
    ).read_bytes()


def authentication_error():

    audit_event(
        "gateway",
        "authentication",
        outcome="denied",
        reason="unauthenticated"
    )


    return HTTPException(
        status_code=401,
        detail="Invalid or missing credentials",
        headers={
            "WWW-Authenticate": "Bearer"
        },
    )


def require_principal(
    credentials: HTTPAuthorizationCredentials | None
    = Depends(bearer)
) -> Principal:

    if credentials is None:
        raise authentication_error()

    try:
        public_key = load_public_key()

    except OSError:

        audit_event(
            "gateway",
            "authentication",
            outcome="error",
            reason="authentication_unavailable"
        )


        raise HTTPException(
            status_code=503,
            detail="Authentication unavailable"
        )

    try:
        claims = jwt.decode(
            credentials.credentials,
            public_key,
            algorithms=["RS256"],
            issuer=ISSUER,
            audience=AUDIENCE,
            options={
                "require": [
                    "sub", "iss", "aud",
                    "exp", "iat", "nbf"
                ]
            }
        )

    except jwt.InvalidTokenError:
        raise authentication_error()

    subject = claims["sub"]

    role = DEMO_SUBJECTS.get(subject)

    if role is None:
        raise authentication_error()

    audit_event(
        "gateway",
        "authentication",
        subject=subject,
        role=role,
        outcome="ok"
    )

    return Principal(
        subject=subject,
        role=role
    )
