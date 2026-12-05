"""The single enforcement point of the row-protection policy.

Two boolean flags on the rows decide what the API may do:

``is_system`` (admins, roles, api_key_roles)
    Rows created by the startup seed only. Through the API they are
    frozen: no update, no delete, no permission link/unlink, from any
    account. The one exception is the system administrator account,
    which may update its own name and email (the password update path
    verifies the old password itself).

``is_protected`` (every table an administrator or end user interacts
with)
    Once true, the row can only be modified or deleted by a system
    account. Raising the flag (false -> true) is allowed for anybody
    with the route permission; lowering it again needs a system
    account.

Both flags are read from the target row itself, so the checks need no
extra queries.
"""

from typing import Any, Literal, Set

from fastapi import HTTPException, status
from pydantic import BaseModel

from models.reference import Admin

# The fields the system administrator account may update on itself.
# Everything else (username, is_active, department, scope, ...) is frozen.
ALLOWED_SELF_FIELDS = {"name", "email"}

Action = Literal["update", "delete", "link", "unlink"]


def _system_row_message() -> str:
    return (
        "System rows are immutable: they cannot be modified or deleted "
        "through the API."
    )


def _protected_row_message() -> str:
    return (
        "This row is protected: only a system account can modify or "
        "delete it."
    )


def fields_changed(target: Any, incoming: BaseModel | None) -> Set[str]:
    """Return the names of the fields ``incoming`` would actually change.

    Fields that are absent (None) from the payload are ignored, and the
    primary key is never compared. Used to decide whether a system
    account stays inside its self-service exception (name/email only).
    """
    if incoming is None:
        return set()
    changed: Set[str] = set()
    for name in incoming.model_fields:
        if name == "id":
            continue
        value = getattr(incoming, name)
        if value is None:
            continue
        if getattr(target, name, None) != value:
            changed.add(name)
    return changed


def ensure_mutable(
    target: Any,
    actor: Any,
    *,
    action: Action,
    incoming: BaseModel | None = None,
) -> None:
    """Raise 403 unless ``actor`` may perform ``action`` on ``target``.

    The caller invokes this right after the target row is fetched and
    before any mutation is attempted. ``incoming`` is the request schema
    for updates (used only for the system-account self-service
    exception).
    """
    # Rule 1: system rows are frozen for everybody.
    if getattr(target, "is_system", False):
        if action in ("link", "unlink", "delete"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=_system_row_message(),
            )
        if isinstance(target, Admin) and actor is not None and actor.id == target.id:
            # The only exception: the system account edits its own
            # name and email. Any other field - username, is_active,
            # department, scope, or the is_* flags - stays frozen.
            changed = fields_changed(target, incoming)
            if changed - ALLOWED_SELF_FIELDS:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=(
                        "A system administrator account can only update "
                        "its name and email."
                    ),
                )
            return
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=_system_row_message(),
        )

    # Rule 2: protected rows belong to the system account only. The
    # attribute lookup is defensive so the same helper also serves the
    # end-user panel, whose actors never carry is_system.
    if getattr(target, "is_protected", False) and not getattr(
        actor, "is_system", False
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=_protected_row_message(),
        )


def apply_protection_flag(target: Any, incoming: BaseModel | None) -> None:
    """Write the ``is_protected`` flag from an update payload, if given.

    Raising a row (false -> true) is allowed for any caller with the
    route permission. Lowering it (true -> false) is rejected for
    everybody but a system account - the freeze in ``ensure_mutable``
    already stops non-system callers from reaching this point for
    protected rows, so a plain copy is safe here.
    """
    value = getattr(incoming, "is_protected", None)
    if value is not None:
        target.is_protected = value
