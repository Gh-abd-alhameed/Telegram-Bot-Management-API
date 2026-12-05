"""Rate limiting for the API, built on ``slowapi`` (the ``limits`` library).

Two layers cooperate:

1. **The default limit** (``settings.RATE_LIMIT_DEFAULT``, 60 requests per
   minute) is enforced by ``SlowAPIMiddleware`` for every route that carries
   no explicit decoration. The middleware runs *before* the authentication
   dependencies, so its key is the caller's IP address.
2. **Explicit limits** (the ``LIMIT_*`` constants below) are attached with
   ``@limiter.limit(...)`` to the sensitive routes: authentication, AI
   generation, search, the Telegram webhook and the webhook-status lookups.
   The decorator runs *inside* the endpoint call, after the authentication
   dependencies have resolved, so its key is the authenticated principal
   (``admin:<id>`` / ``user:<id>``) when one exists, and the IP address
   otherwise.

A decorated route is **exempt from the default middleware limit** (slowapi
skips decorated routes there) and answers only to its own explicit limit.

Counters live in the storage selected by ``settings.RATE_LIMIT_STORAGE_URI``:
``memory://`` for one process, or ``redis`` (built from ``REDIS_URL`` /
``REDIS_PASSWORD`` through ``core.cache.build_redis_url``) to share one
counter set across several workers. A storage outage must not take the API
down, so the limiter falls back to in-memory counters and logs a warning.

This module follows the project rule in ``core/config.py``: it never loads
the environment file itself, so the entry points (``main.py``,
``tests/conftest.py``) must call ``load_dotenv()`` before the project
modules are imported.
"""

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from core.config import settings


# --- named limits (requests per minute) -------------------------------------
# Routes carrying one of these decorations answer to that limit only; the
# default middleware limit does not apply to them.
LIMIT_AUTH_LOGIN = "5/minute"      # POST /api/v1/{admin,user}/auth/login
LIMIT_AUTH_REFRESH = "10/minute"   # POST /api/v1/{admin,user}/auth/refresh
LIMIT_AUTH_LOGOUT = "30/minute"    # POST /api/v1/{admin,user}/auth/logout
LIMIT_AI_CHAT = "10/minute"        # POST /api/v1/ai/chat/completions
LIMIT_SEARCH = "30/minute"         # GET /api/v1/ai/search, /api/v1/search
LIMIT_WEBHOOK = "300/minute"       # POST /api/v1/webhook/telegram/{bot_id}
LIMIT_WEBHOOK_STATUS = "30/minute"  # GET .../telegram-bots/{id}/webhook-status
LIMIT_DASHBOARD = "60/minute"      # GET .../dashboard/summary
# Alias kept for the admin dashboard, which documents the same class of
# expensive aggregate reads as LIMIT_DASHBOARD.
LIMIT_HEAVY_READ = LIMIT_DASHBOARD

# The default limit, written once so the module and the configuration agree.
DEFAULT_LIMIT = settings.RATE_LIMIT_DEFAULT


def client_ip(request: Request) -> str:
    """Resolve the caller's IP address for the rate-limit counters.

    The first entry of ``X-Forwarded-For`` wins when the header is present:
    it is set by the reverse proxy in front of the application, so the real
    client address is inside it. ``X-Real-IP`` is the second candidate. The
    socket address (``get_remote_address``) is the last resort.

    Note: this header is only trustworthy when the reverse proxy overwrites
    it (uvicorn ``--proxy-headers`` or a real proxy). Direct clients could
    spoof it, which only matters for unauthenticated limits — every
    authenticated principal is counted under its own identity instead.
    """
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        # The first entry is the original client; the rest are the proxies
        # on the way in.
        first = forwarded.split(",")[0].strip()
        if first:
            return first
    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        candidate = real_ip.strip()
        if candidate:
            return candidate
    return get_remote_address(request)


def principal_or_ip_key(request: Request) -> str:
    """Return the caller's identity for the rate-limit counters.

    The authentication dependencies stamp ``request.state.principal_key``
    with ``admin:<id>`` / ``user:<id>``. The value is therefore present only
    on decorated routes (whose check runs after the dependencies) and is
    absent on the middleware path, which then falls back to the client IP.
    """
    key = getattr(request.state, "principal_key", None)
    if key:
        return key
    return client_ip(request)


def webhook_key(request: Request) -> str:
    """Key the Telegram webhook by bot id, not by the caller's address.

    Telegram delivers updates from its own servers, so an IP key would count
    every bot together. Each bot id counts separately.
    """
    bot_id = request.path_params.get("bot_id")
    if bot_id is not None:
        return f"bot:{bot_id}"
    return client_ip(request)


def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded) -> Response:
    """Answer 429 with the project contract ``{status, message, data}``.

    The message is English (project rule) and carries no internal detail:
    which limit was hit is visible only through the standard headers.
    """
    response = JSONResponse(
        {
            "status": 429,
            "message": "Rate limit exceeded. Please try again later.",
            "data": None,
        },
        status_code=429,
    )
    # ``view_rate_limit`` is always set before the exception is raised, and
    # a JSONResponse is a Starlette Response, so the injection is safe.
    response = request.app.state.limiter._inject_headers(
        response, request.state.view_rate_limit
    )
    return response


def _storage_uri() -> str:
    """Resolve the storage URI for the counters.

    ``memory://`` keeps the counters inside the process (development and the
    test suite). The literal string ``redis`` (any case) builds the URL from
    ``REDIS_URL`` / ``REDIS_PASSWORD`` through ``core.cache``; the password
    is embedded but never logged.
    """
    value = (settings.RATE_LIMIT_STORAGE_URI or "").strip().lower()
    if value == "redis":
        from core.cache import build_redis_url

        return build_redis_url()
    return "memory://"


limiter = Limiter(
    key_func=principal_or_ip_key,
    storage_uri=_storage_uri(),
    default_limits=[settings.RATE_LIMIT_DEFAULT],
    headers_enabled=True,
    strategy=settings.RATE_LIMIT_STRATEGY,
    in_memory_fallback_enabled=True,
)
# The ``enabled`` flag is applied after construction so the test suite can
# also toggle it on the singleton directly.
limiter.enabled = settings.RATE_LIMIT_ENABLED
