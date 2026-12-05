import hashlib
import hmac
from passlib.context import CryptContext

from core.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def get_password_hash(password: str) -> str:
    """Hash a human chosen password.

    Passwords have a low entropy, so a slow salted algorithm (bcrypt) is
    required to make an offline attack impractical.
    """
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its bcrypt hash.

    A corrupted or non-bcrypt hash fails closed (False) instead of raising,
    so a broken record answers "wrong credentials" rather than a server
    error.
    """
    try:
        return pwd_context.verify(plain_password, hashed_password)
    except (ValueError, TypeError):
        return False


def hash_token(raw_token: str) -> str:
    """Return the SHA-256 digest of an opaque token.

    Refresh tokens are cryptographically random values
    (`secrets.token_urlsafe(32)`), not human chosen secrets, so a fast
    deterministic digest is appropriate. Only the digest is stored, so a
    leaked database row cannot be replayed as a token.
    """
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def hash_api_key(raw_api_key: str) -> str:
    """Return the SHA-256 digest of an API key.

    API keys are cryptographically random 256-bit values
    (`secrets.token_urlsafe(32)`), not human chosen secrets, so a fast
    deterministic digest is appropriate. The digest is also what makes the
    stored value directly searchable through the unique index on
    `api_keys.key_hash`, instead of verifying every stored hash in turn.
    """
    return hash_token(raw_api_key)


def verify_api_key(raw_api_key: str, key_hash: str) -> bool:
    """Compare a raw API key with its stored digest in constant time."""
    return hmac.compare_digest(hash_api_key(raw_api_key), key_hash)


def mask_secret(value: str | None) -> str | None:
    """Return a non-reversible preview of a secret.

    Secrets (provider API keys, bot tokens, webhook secret tokens) must not be
    echoed by the API. The preview lets an administrator confirm that a value
    is configured without disclosing enough of it to use it.
    """
    if value is None:
        return None
    if not value:
        return value
    if len(value) <= 8:
        return "*" * len(value)
    return f"{value[:4]}...{value[-4:]}"


# The public path of the Telegram webhook. The bot is identified by its
# database id, never by its token: the token grants full control over the
# bot and must not travel in a URL.
TELEGRAM_WEBHOOK_PATH = "/api/v1/webhook/telegram"


def build_telegram_webhook_url(bot_id: int) -> str:
    """Build the public URL that Telegram posts updates to for a bot.

    The URL is fully derived from the deployment base URL and the bot id,
    so it is never accepted from a client and never needs to be updated
    by hand.
    """
    return f"{settings.PUBLIC_BASE_URL}{TELEGRAM_WEBHOOK_PATH}/{bot_id}"

