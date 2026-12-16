import re
from dataclasses import dataclass
from functools import lru_cache
from typing import Annotated, Any, Literal

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.concurrency import run_in_threadpool
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import Settings, get_settings

# auto_error=False lets us return our own 401 (with WWW-Authenticate) instead of FastAPI's 403.
bearer_scheme = HTTPBearer(auto_error=False)

UNAUTHORIZED = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Invalid or missing session token",
    headers={"WWW-Authenticate": "Bearer"},
)


@lru_cache
def get_jwks_client(jwks_url: str) -> jwt.PyJWKClient:
    """One JWKS client per URL. It caches Clerk's public keys, so most requests
    verify without a network call; a new `kid` (key rotation) triggers a refetch."""
    return jwt.PyJWKClient(jwks_url, cache_keys=True, lifespan=3600)


async def verify_clerk_token(token: str, settings: Settings) -> dict[str, Any]:
    """Verify a Clerk session JWT and return its claims. Raises 401 on any failure.

    Checks: RS256 signature against Clerk's JWKS, `exp`/`nbf` (with a small leeway for
    clock skew), `iss` when CLERK_ISSUER is set, and `azp` against the allowed origins.
    """
    if not settings.clerk_jwks_url:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Auth is not configured")

    jwks_client = get_jwks_client(settings.clerk_jwks_url)
    try:
        # Fetching keys can block on the network, so keep it off the event loop.
        signing_key = await run_in_threadpool(jwks_client.get_signing_key_from_jwt, token)
        claims: dict[str, Any] = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            issuer=settings.clerk_issuer,
            leeway=5,
            options={"require": ["exp", "sub"], "verify_iss": settings.clerk_issuer is not None},
        )
    except jwt.PyJWTError as exc:
        raise UNAUTHORIZED from exc

    # Clerk sets `azp` to the origin that requested the token. Rejecting unknown origins
    # stops a token minted for another site on the same Clerk instance from being replayed.
    azp = claims.get("azp")
    if azp is not None and settings.clerk_authorized_parties:
        if azp not in settings.clerk_authorized_parties and not _matches_origin_regex(
            azp, settings
        ):
            raise UNAUTHORIZED
    return claims


def _matches_origin_regex(origin: str, settings: Settings) -> bool:
    """Reuse the CORS regex so Vercel preview deployments can also sign in."""
    return bool(settings.cors_origin_regex and re.fullmatch(settings.cors_origin_regex, origin))


type Plan = Literal["free", "pro"]


@dataclass(frozen=True)
class CurrentUser:
    id: str
    plan: Plan


def user_plans(claims: dict[str, Any]) -> set[str]:
    """User-scoped plan slugs from Clerk Billing's `pla` claim, e.g. "u:pro" -> {"pro"}.

    The claim is a comma-separated list of `scope:slug` items; `u` is the user scope,
    `o` the organization scope and `uo`/`ou` both. Malformed items are ignored.
    """
    raw = claims.get("pla")
    if not isinstance(raw, str):
        return set()
    plans: set[str] = set()
    for item in raw.split(","):
        scope, sep, slug = item.strip().partition(":")
        if sep and slug and "u" in scope:
            plans.add(slug)
    return plans


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> CurrentUser:
    """FastAPI dependency: the caller's Clerk user id (`sub`) and billing plan, or 401.

    The plan comes from the verified token, so it can't drift from Clerk Billing. A new
    subscription shows up once the frontend fetches a fresh session token.
    """
    if credentials is None:
        raise UNAUTHORIZED
    claims = await verify_clerk_token(credentials.credentials, settings)
    plan: Plan = "pro" if settings.pro_plan_slug in user_plans(claims) else "free"
    return CurrentUser(id=str(claims["sub"]), plan=plan)


async def get_current_user_id(user: Annotated[CurrentUser, Depends(get_current_user)]) -> str:
    """FastAPI dependency: the Clerk user id (`sub`) of the caller, or 401."""
    return user.id


CurrentUserDep = Annotated[CurrentUser, Depends(get_current_user)]
CurrentUserId = Annotated[str, Depends(get_current_user_id)]
