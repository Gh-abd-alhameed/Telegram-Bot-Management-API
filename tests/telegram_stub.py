"""A stand-in for the Telegram Bot API.

The test suite must never reach the internet. Registering a bot always
talks to Telegram, so every test runs against this stub instead.

The stub records the calls the application made and lets a test decide
what Telegram answers (a rejected token, an unreachable API, a failing
webhook registration, ...).
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List

from services import telegram_service


@dataclass
class TelegramStub:
    """Records the Telegram calls and answers with canned responses."""

    # What Telegram reports about the bot behind the token.
    identity: Dict[str, Any] = field(
        default_factory=lambda: {
            "id": 8600280832,
            "username": "token_bot_test",
            "first_name": "Token Bot Test",
            "is_bot": True,
        }
    )
    # The calls the application made: (method, *arguments).
    calls: List[Any] = field(default_factory=list)
    # The webhook registration the stub believes Telegram holds.
    webhook_info: Dict[str, Any] = field(default_factory=dict)

    # Failure switches.
    unauthorized: bool = False
    unreachable: bool = False
    webhook_fails: bool = False
    webhook_info_fails: bool = False
    delete_fails: bool = False

    # --- The Telegram Bot API surface used by the application ---
    async def get_bot_identity(self, token: str) -> telegram_service.TelegramBotIdentity:
        self.calls.append(("getMe", token))
        if self.unreachable:
            raise telegram_service.TelegramUnavailableError(
                "The Telegram API could not be reached."
            )
        if self.unauthorized:
            raise telegram_service.TelegramAuthError(
                "Telegram rejected the bot token."
            )
        return telegram_service.TelegramBotIdentity(
            id=int(self.identity.get("id") or 0),
            username=str(self.identity.get("username") or ""),
            first_name=str(self.identity.get("first_name") or ""),
            is_bot=bool(self.identity.get("is_bot", False)),
        )

    async def set_webhook(self, token: str, url: str, secret_token: str) -> None:
        self.calls.append(("setWebhook", url, secret_token))
        if self.webhook_fails:
            raise telegram_service.TelegramError("Telegram refused the request.")
        self.webhook_info = {
            "url": url,
            "pending_update_count": 0,
            "last_error_message": None,
            "last_error_date": None,
            "allowed_updates": ["message"],
            "has_custom_certificate": False,
        }

    async def delete_webhook(self, token: str) -> None:
        self.calls.append(("deleteWebhook",))
        if self.delete_fails:
            raise telegram_service.TelegramError("Telegram refused the request.")
        self.webhook_info = {}

    async def get_webhook_info(self, token: str) -> Dict[str, Any]:
        self.calls.append(("getWebhookInfo",))
        if self.unauthorized:
            raise telegram_service.TelegramAuthError(
                "Telegram rejected the bot token."
            )
        if self.webhook_info_fails:
            raise telegram_service.TelegramError("Telegram refused the request.")
        return dict(self.webhook_info)

    # --- Assertions helpers ---
    def called(self, method: str) -> bool:
        """Whether a Telegram method was called."""
        return any(call[0] == method for call in self.calls)

    def calls_of(self, method: str) -> List[Any]:
        """Every recorded call of a Telegram method."""
        return [call for call in self.calls if call[0] == method]


def install_telegram_stub(monkeypatch) -> TelegramStub:
    """Replace the Telegram client with the stub and return it."""
    stub = TelegramStub()
    monkeypatch.setattr(telegram_service, "get_bot_identity", stub.get_bot_identity)
    monkeypatch.setattr(telegram_service, "set_webhook", stub.set_webhook)
    monkeypatch.setattr(telegram_service, "delete_webhook", stub.delete_webhook)
    monkeypatch.setattr(telegram_service, "get_webhook_info", stub.get_webhook_info)
    return stub
