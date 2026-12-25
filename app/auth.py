from dataclasses import dataclass
from pathlib import Path

import jwt

from fastapi import Depends, HTTPException
from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials,
)


KEY_DIR = Path.home() / ".config" / "agentshield"

ISSUER = "agentshield-local-issuer"
AUDIENCE = "agentshield-gateway"

DEMO_SUBJECTS = {
    "viewer": "viewer",
    "admin": "admin",
}

ROLE_PERMISSIONS = {
    "viewer": frozenset({
        "service:read"
    }),

    "admin": frozenset({
        "service:read",
        "service:restart"
    }),
}

bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class Principal:

    subject: str
    role: str
    permissions: frozenset[str]


def load_public_key():

    return (
        KEY_DIR / "jwt-public.pem"
    ).read_bytes()


def authentication_error():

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

    return Principal(
        subject=subject,
        role=role,
        permissions=ROLE_PERMISSIONS[role]
    )
