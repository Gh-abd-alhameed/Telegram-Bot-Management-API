"""The canonical catalog of permission codes.

Every protected route declares its required code through
``require_permission(permission_code=...)``. This module is the single
source of truth for the full set of those codes.

Why it exists:
    The list of codes must exist in the database (``permissions`` table),
    otherwise the route answers 403. Keeping the catalog in code - and not
    only in a test fixture - lets the database seed and the tests import
    the same list, so the routes and the database cannot drift apart.

Usage:
    from core.permissions import ALL_PERMISSION_CODES, build_permission

    for code in ALL_PERMISSION_CODES:
        session.add(Permission(**build_permission(code)))
"""

from typing import Dict, List

_ACRONYMS = {"ai": "AI", "api": "API", "id": "ID", "jwt": "JWT", "rbac": "RBAC"}


def permission_display_name(code: str) -> str:
    """Derive a human readable display name from a permission code.

    ``ai_server_update`` becomes "AI Server Update" and
    ``api_key_role_delete`` becomes "API Key Role Delete" - the acronym
    words keep their capitalisation instead of "Ai Server Update".
    """
    return " ".join(
        _ACRONYMS.get(part, part.capitalize()) for part in code.split("_")
    )


# Every permission code required by a route, grouped by resource.
# The order follows the resource order of the API.
#
# The ``permissions`` table is read-only through the API: rows come from
# this catalog only (the startup seed). The historical create/delete
# endpoints for permissions were removed, together with the
# permission_create / permission_delete codes.
ALL_PERMISSION_CODES: List[str] = [
    # --- users -------------------------------------------------------------
    "user_view",
    "user_create",
    "user_update",
    "user_password_update",
    "user_delete",
    "user_role_assign",
    "user_role_delete",
    # --- admin accounts ----------------------------------------------------
    "admin_account_view",
    "admin_account_create",
    "admin_account_update",
    "admin_account_password_update",
    "admin_account_delete",
    "admin_role_assign",
    "admin_role_delete",
    # --- roles -------------------------------------------------------------
    "role_view",
    "role_create",
    "role_delete",
    "role_permission_assign",
    "role_permission_delete",
    # --- permissions -------------------------------------------------------
    # The permissions table is managed by the seed only; there is no
    # permission_create / permission_delete route any more.
    "permission_view",
    # --- scopes ------------------------------------------------------------
    "scope_view",
    "scope_create",
    "scope_update",
    "scope_delete",
    # --- departments -------------------------------------------------------
    "department_view",
    "department_create",
    "department_update",
    "department_delete",
    # --- categories --------------------------------------------------------
    "category_view",
    "category_create",
    "category_update",
    "category_delete",
    # --- api keys ----------------------------------------------------------
    "api_key_view",
    "api_key_create",
    "api_key_delete",
    "api_key_role_assign",
    "api_key_role_view",
    "api_key_role_create",
    "api_key_role_update",
    "api_key_role_delete",
    "api_key_role_permission_assign",
    "api_key_role_permission_delete",
    # --- datasets ----------------------------------------------------------
    "dataset_view",
    "dataset_create",
    "dataset_update",
    "dataset_delete",
    "dataset_category_assign",
    "dataset_category_delete",
    # --- ai servers --------------------------------------------------------
    "ai_server_view",
    "ai_server_create",
    "ai_server_update",
    "ai_server_delete",
    # --- ai models ---------------------------------------------------------
    "ai_model_view",
    "ai_model_create",
    "ai_model_update",
    "ai_model_delete",
    # --- ai chat -----------------------------------------------------------
    # Shared by the dashboard and the end-user panel: it guards the chat
    # completion routes in ``api/v1/ai.py``.
    "ai_chat_access",
    # --- telegram ----------------------------------------------------------
    "telegram_bot_view",
    "telegram_bot_create",
    "telegram_bot_update",
    "telegram_bot_delete",
    "telegram_chat_view",
    "telegram_chat_update",
    "telegram_chat_delete",
    # --- dashboard ---------------------------------------------------------
    "dashboard_view",
    # --- audit log ---------------------------------------------------------
    "audit_log_view",
]

# The same codes grouped by their resource family. Useful when a role is
# granted a whole family of permissions.
PERMISSION_GROUPS: Dict[str, List[str]] = {
    "user": [c for c in ALL_PERMISSION_CODES if c.startswith("user_")],
    "admin_account": [
        c for c in ALL_PERMISSION_CODES if c.startswith("admin_account_")
    ],
    "admin_role": [c for c in ALL_PERMISSION_CODES if c.startswith("admin_role_")],
    "role": [c for c in ALL_PERMISSION_CODES if c.startswith("role_")],
    "permission": [c for c in ALL_PERMISSION_CODES if c.startswith("permission_")],
    "scope": [c for c in ALL_PERMISSION_CODES if c.startswith("scope_")],
    "department": [c for c in ALL_PERMISSION_CODES if c.startswith("department_")],
    "category": [c for c in ALL_PERMISSION_CODES if c.startswith("category_")],
    "api_key": [c for c in ALL_PERMISSION_CODES if c.startswith("api_key_")],
    "dataset": [c for c in ALL_PERMISSION_CODES if c.startswith("dataset_")],
    "ai_server": [c for c in ALL_PERMISSION_CODES if c.startswith("ai_server_")],
    "ai_model": [c for c in ALL_PERMISSION_CODES if c.startswith("ai_model_")],
    "telegram": [c for c in ALL_PERMISSION_CODES if c.startswith("telegram_")],
    "dashboard": [c for c in ALL_PERMISSION_CODES if c.startswith("dashboard_")],
    "audit_log": [c for c in ALL_PERMISSION_CODES if c.startswith("audit_log_")],
}

# The resource stem of each code. The stem is the first segment of the
# code, except for the multi-word resources, where the longest matching
# prefix wins (`api_key_role_assign` -> `api_key`, `telegram_chat_view`
# -> `telegram_chat`).
PERMISSION_STEMS: List[str] = [
    "admin_account",
    "admin_role",
    "user",
    "role",
    "permission",
    "scope",
    "department",
    "category",
    "api_key",
    "dataset",
    "ai_server",
    "ai_model",
    "telegram_bot",
    "telegram_chat",
    "dashboard",
]


def permission_stem(code: str) -> str:
    """Return the resource stem of a permission code."""
    for stem in sorted(PERMISSION_STEMS, key=len, reverse=True):
        if code.startswith(f"{stem}_"):
            return stem
    return code


def build_permission(code: str) -> Dict[str, str]:
    """Return the column values for a ``permissions`` row.

    The naming matches what the reference data expects: the resource stem
    becomes the group, and a human readable display name is derived from
    the code (see :func:`permission_display_name`).
    """
    return {
        "group_name": permission_stem(code),
        "display_name": permission_display_name(code),
        "backend_code": code,
    }