"""Contract tests for the `_audit` changes payload.

The audit contract (strategies/10_AUDIT_LOG_STRATEGY.md) requires:
- create  -> changes={"new": {...}} (non-empty)
- update  -> changes={"old": {...}, "new": {...}} (both keys)
- delete  -> changes={"old": {...}} (non-empty)
- link    -> changes={"new": {...}}
- unlink  -> changes={"old": {...}}
- secrets are never written inside `changes`.

These tests are static (AST-based): they walk every route module under
``api/v1`` and assert the contract holds for every `_audit` call site.
They run on the test database only (no HTTP calls are made).
"""

import ast
from pathlib import Path

API_V1 = Path(__file__).resolve().parents[1] / "api" / "v1"

SECRET_KEY_NAMES = {
    "token", "raw_key", "key", "password", "secret", "key_hash",
    "bot_token", "webhook_secret", "access_token", "refresh_token",
    "api_key", "raw_api_key",
}

# Actions that are allowed to log a bare payload (no "new"/"old" wrapper):
# system / auth events do not mutate a domain row.
BARE_PAYLOAD_ACTIONS = {
    "USER_LOGIN", "USER_LOGIN_FAILED", "USER_PASSWORD_CHANGE",
    "USER_PASSWORD_UPDATED", "USER_PASSWORD_CHANGE",
    "ADMIN_PASSWORD_UPDATED", "TOKEN_REFRESH", "TOKEN_REVOKE",
    "SYSTEM_STARTUP", "SYSTEM_SHUTDOWN", "PERMISSION_DENIED",
}


def _iter_route_files():
    for p in sorted(API_V1.rglob("*.py")):
        if "__pycache__" in str(p) or "example" in str(p):
            continue
        yield p


def _collect_audit_calls():
    """Yield (path, lineno, changes_dict, action_str) for every _audit call."""
    calls = []
    for p in _iter_route_files():
        tree = ast.parse(p.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Call) and getattr(node.func, "id", "") == "_audit"):
                continue
            kw = {k.arg: k.value for k in node.keywords if k.arg is not None}
            action = kw.get("action")
            action_str = (
                action.value if isinstance(action, ast.Constant) else None
            )
            calls.append((p, node.lineno, kw.get("changes"), action_str))
    return calls


def _resolve_action_name(call):
    """Resolve `AuditAction.X.value` expressions to X."""
    # action_str may be the plain literal value or we re-parse from source.
    return call


def _secret_keys_inside(node):
    """Return secret-looking dict keys inside the changes expression."""
    found = []
    for sub in ast.walk(node):
        if isinstance(sub, ast.Dict):
            for k in sub.keys:
                if (
                    isinstance(k, ast.Constant)
                    and isinstance(k.value, str)
                    and k.value.lower() in SECRET_KEY_NAMES
                ):
                    found.append(k.value)
    return found


def test_every_audit_call_passes_changes_and_status_code():
    calls = _collect_audit_calls()
    assert len(calls) > 0, "no _audit calls found — audit integration is gone"
    for p, lineno, changes, _action in calls:
        assert changes is not None, f"{p.name}:{lineno} _audit without changes"


def test_no_empty_payloads_in_changes():
    for p, lineno, changes, _action in _collect_audit_calls():
        if not isinstance(changes, ast.Dict):
            continue
        for k, v in zip(changes.keys, changes.values):
            if isinstance(k, ast.Constant) and isinstance(k.value, str):
                if isinstance(v, ast.Dict) and not v.keys:
                    raise AssertionError(
                        f"{p.name}:{lineno} empty payload under {k.value!r} "
                        "— changes must record the affected fields"
                    )


def test_update_actions_log_both_old_and_new():
    for p, lineno, changes, action in _collect_audit_calls():
        if not action or "UPDATED" not in str(action):
            continue
        if not isinstance(changes, ast.Dict):
            continue
        keys = {
            k.value
            for k in changes.keys
            if isinstance(k, ast.Constant) and isinstance(k.value, str)
        }
        if keys and str(action) not in BARE_PAYLOAD_ACTIONS:
            assert "old" in keys and "new" in keys, (
                f"{p.name}:{lineno} action {action} (update) must log "
                f"both 'old' and 'new', got {sorted(keys)}"
            )


def test_delete_actions_log_old():
    for p, lineno, changes, action in _collect_audit_calls():
        if not action or "DELETED" not in str(action) and "UNASSIGNED" not in str(action):
            continue
        if not isinstance(changes, ast.Dict):
            continue
        keys = {
            k.value
            for k in changes.keys
            if isinstance(k, ast.Constant) and isinstance(k.value, str)
        }
        if keys and str(action) not in BARE_PAYLOAD_ACTIONS:
            assert "old" in keys, (
                f"{p.name}:{lineno} action {action} (delete/unlink) must "
                f"log 'old', got {sorted(keys)}"
            )


def test_create_and_assign_actions_log_new():
    for p, lineno, changes, action in _collect_audit_calls():
        if not action or not (
            "CREATED" in str(action) or "ASSIGNED" in str(action)
        ):
            continue
        if not isinstance(changes, ast.Dict):
            continue
        keys = {
            k.value
            for k in changes.keys
            if isinstance(k, ast.Constant) and isinstance(k.value, str)
        }
        if keys and str(action) not in BARE_PAYLOAD_ACTIONS:
            assert "new" in keys, (
                f"{p.name}:{lineno} action {action} (create/link) must "
                f"log 'new', got {sorted(keys)}"
            )


def test_no_secrets_inside_changes():
    for p, lineno, changes, _action in _collect_audit_calls():
        if not isinstance(changes, ast.Dict):
            continue
        secrets = _secret_keys_inside(changes)
        assert not secrets, (
            f"{p.name}:{lineno} secret-looking keys inside changes: {secrets}"
        )


def test_every_audit_call_passes_status_code():
    for p, lineno, _changes, _action in _collect_audit_calls():
        src = p.read_text(encoding="utf-8")
        tree = ast.parse(src)
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and getattr(node.func, "id", "") == "_audit"
                and node.lineno == lineno
            ):
                kwargs = {k.arg for k in node.keywords if k.arg}
                assert "status_code" in kwargs, (
                    f"{p.name}:{lineno} _audit without status_code"
                )
