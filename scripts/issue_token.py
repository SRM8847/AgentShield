import argparse
import time
import uuid

import jwt

from app.auth import (
    KEY_DIR,
    ISSUER,
    AUDIENCE,
    DEMO_SUBJECTS,
)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "subject",
        choices=sorted(DEMO_SUBJECTS)
    )

    args = parser.parse_args()

    now = int(time.time())

    private_key = (
        KEY_DIR / "jwt-private.pem"
    ).read_bytes()

    claims = {
        "sub": args.subject,
        "iss": ISSUER,
        "aud": AUDIENCE,
        "iat": now,
        "nbf": now,
        "exp": now + 900,
        "jti": str(uuid.uuid4()),
    }

    token = jwt.encode(
        claims,
        private_key,
        algorithm="RS256"
    )

    print(token)


if __name__ == "__main__":
    main()
