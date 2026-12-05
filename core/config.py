import os


class Settings:
    """Centralized application settings loaded from environment variables.

    The module is read-only on purpose: it never loads the environment file
    itself. The entry points (`main.py`, `alembic/env.py`, `tests/conftest.py`)
    load `.env` before the project modules are imported, so the settings are
    always read from an already prepared environment.
    """

    SECRET_KEY: str = os.getenv("SECRET_KEY", "change-me-in-production")
    ALGORITHM: str = os.getenv("ALGORITHM", "HS256")
    # The lifetime of an access token, in days. The project issues tokens
    # that stay valid for a month; a client that needs a shorter session
    # rotates its refresh token instead of logging in again.
    ACCESS_TOKEN_EXPIRE_DAYS: int = int(
        os.getenv("ACCESS_TOKEN_EXPIRE_DAYS", "30")
    )
    # The lifetime of a refresh token, in days. Every use rotates it, so a
    # stolen refresh token is usable at most once.
    REFRESH_TOKEN_EXPIRE_DAYS: int = int(
        os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "30")
    )
    # The externally reachable base URL of this deployment. It is used to
    # build the Telegram webhook URL, which must be reachable by Telegram
    # itself and not only by the internal network.
    PUBLIC_BASE_URL: str = os.getenv(
        "PUBLIC_BASE_URL", "http://localhost:5000"
    ).rstrip("/")

    # --- startup seed -------------------------------------------------------
    # On every startup the app seeds the permission catalog, the SUPER_ADMIN
    # role and one system administrator account. The seed is idempotent and
    # never overwrites an existing system account's password. Set
    # SEED_ON_STARTUP=false to disable it (e.g. for migrations-only runs).
    SEED_ON_STARTUP: bool = os.getenv("SEED_ON_STARTUP", "true").strip().lower() in {
        "1", "true", "yes", "on",
    }
    SEED_ADMIN_USERNAME: str = os.getenv("SEED_ADMIN_USERNAME", "admin")
    SEED_ADMIN_EMAIL: str = os.getenv("SEED_ADMIN_EMAIL", "admin@example.com")
    SEED_ADMIN_PASSWORD: str = os.getenv("SEED_ADMIN_PASSWORD", "Admin@123")
    SEED_ADMIN_NAME: str = os.getenv("SEED_ADMIN_NAME", "Administrator")

    # --- rate limiting ------------------------------------------------------
    # The default limit is applied by the slowapi middleware to every route
    # that has no explicit limit. Turning the flag off disables every limit
    # (the test suite sets it to "false" before importing the app).
    RATE_LIMIT_ENABLED: bool = os.getenv(
        "RATE_LIMIT_ENABLED", "true"
    ).strip().lower() in {"1", "true", "yes", "on"}
    # The default limit for routes without an explicit decoration.
    RATE_LIMIT_DEFAULT: str = os.getenv("RATE_LIMIT_DEFAULT", "60/minute")
    # Where the counters live. ``memory://`` keeps them in the process (one
    # worker); the string ``redis`` builds the connection URL from
    # ``REDIS_URL`` / ``REDIS_PASSWORD`` through ``core.cache`` so several
    # workers share one counter set. Never log the resolved URL.
    RATE_LIMIT_STORAGE_URI: str = os.getenv("RATE_LIMIT_STORAGE_URI", "memory://")
    # ``moving-window`` counts requests over a rolling window; ``fixed-window``
    # resets the counter at window boundaries.
    RATE_LIMIT_STRATEGY: str = os.getenv("RATE_LIMIT_STRATEGY", "moving-window")


settings = Settings()
