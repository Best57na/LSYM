from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """App settings, read from environment variables (and backend/.env in development).

    Field names map to env vars case-insensitively: `mongodb_uri` <- MONGODB_URI.
    Pydantic validates and converts types at startup, so a bad value fails fast.
    """

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"

    # SecretStr hides the value in logs and reprs; call .get_secret_value() to use it.
    mongodb_uri: SecretStr
    mongodb_db_name: str = "lsym"
    mongodb_timeout_ms: int = 3000

    # Parsed from a JSON array in the env var, e.g. CORS_ORIGINS=["http://localhost:3000"]
    cors_origins: list[str] = ["http://localhost:3000"]
    # Optional regex for origins that change per deploy, such as Vercel preview URLs:
    # CORS_ORIGIN_REGEX=https://lsym-frontend(-[a-z0-9-]+)?\.vercel\.app
    cors_origin_regex: str | None = None

    # Clerk: the JWKS URL is https://<your-frontend-api>/.well-known/jwks.json
    # (Clerk Dashboard > API keys > Show JWT public key > JWKS URL).
    clerk_jwks_url: str | None = None
    # Optional: the token issuer, i.e. https://<your-frontend-api>. Checked when set.
    clerk_issuer: str | None = None
    # Origins allowed in the token's `azp` claim. CORS_ORIGIN_REGEX matches are allowed too.
    clerk_authorized_parties: list[str] = ["http://localhost:3000"]

    # Claude API, used to read slips. The model is configurable so it can be changed
    # without a code release.
    anthropic_api_key: SecretStr | None = None
    anthropic_model: str = "claude-opus-5-5"
    # Vercel Functions accept request bodies up to 4.5 MB; the frontend shrinks photos first.
    slip_max_bytes: int = 4_000_000

    # Billing (Clerk Billing). The slug of the paid plan, as set in the Clerk dashboard;
    # it reaches us in the session token's `pla` claim.
    pro_plan_slug: str = "pro"
    # Slip scans per Bangkok calendar month on the free plan. Pro has no limit.
    free_scan_limit: int = Field(default=30, ge=1)


@lru_cache
def get_settings() -> Settings:
    """Build Settings once and reuse it (lru_cache memoizes the return value)."""
    return Settings()  # pyright: ignore[reportCallIssue]  # values come from env, not args
