"""Sign test JWTs with a throwaway RSA key and serve its public key as a fake JWKS."""

import time
from dataclasses import dataclass
from typing import Any

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa

PRIVATE_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
PUBLIC_KEY = PRIVATE_KEY.public_key()
ISSUER = "https://clerk.example.test"


def make_token(sub: str = "user_123", **overrides: Any) -> str:
    now = int(time.time())
    claims: dict[str, Any] = {
        "sub": sub,
        "iss": ISSUER,
        "azp": "http://localhost:3000",
        "iat": now,
        "nbf": now,
        "exp": now + 60,
    }
    claims.update(overrides)
    return jwt.encode(claims, PRIVATE_KEY, algorithm="RS256", headers={"kid": "test"})


@dataclass
class _SigningKey:
    key: Any


class FakeJwksClient:
    def get_signing_key_from_jwt(self, token: str) -> _SigningKey:
        return _SigningKey(PUBLIC_KEY)
