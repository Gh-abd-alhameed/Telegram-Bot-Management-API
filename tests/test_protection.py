"""Unit tests for the central row-protection policy.

The policy lives in ``services/protection`` and is called explicitly by the
routes right after the target row is fetched. These tests exercise the helper
itself, without HTTP and without a database.
"""

from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from pydantic import BaseModel

from models.reference import Admin
from services.protection import (
    ALLOWED_SELF_FIELDS,
    apply_protection_flag,
    ensure_mutable,
    fields_changed,
)


def _admin(**overrides):
    values = {
        "id": 1,
        "name": "Administrator",
        "username": "admin",
        "email": "admin@example.com",
        "is_system": True,
        "is_protected": True,
        "is_active": True,
        "is_headquarter": True,
        "department_id": None,
        "scope_id": None,
    }
    values.update(overrides)
    return Admin(**values)


def _actor(is_system=False, actor_id=2):
    return SimpleNamespace(id=actor_id, is_system=is_system)


def _incoming(**fields):
    """A minimal update payload shaped like the real edit schemas."""

    class _Incoming(BaseModel):
        id: int | None = None
        name: str | None = None
        email: str | None = None
        is_protected: bool | None = None
        is_active: bool | None = None

    return _Incoming(**fields)


class TestSystemRowsAreFrozen:
    """``is_system`` rows cannot be changed by anybody through the API."""

    @pytest.mark.parametrize("action", ["update", "delete", "link", "unlink"])
    def test_any_actor_is_refused(self, action):
        target = SimpleNamespace(is_system=True, is_protected=False)
        for actor in (_actor(is_system=False), _actor(is_system=True)):
            with pytest.raises(HTTPException) as excinfo:
                ensure_mutable(target, actor, action=action)
            assert excinfo.value.status_code == 403

    def test_system_admin_may_only_update_its_own_name_and_email(self):
        target = _admin()
        actor = _actor(is_system=True, actor_id=target.id)

        # Only the allow-listed fields change -> allowed.
        ensure_mutable(
            target,
            actor,
            action="update",
            incoming=_incoming(name="New Name", email="new@example.com"),
        )

        assert ALLOWED_SELF_FIELDS == {"name", "email"}

    def test_system_admin_cannot_update_another_field_on_itself(self):
        target = _admin()
        actor = _actor(is_system=True, actor_id=target.id)

        with pytest.raises(HTTPException) as excinfo:
            ensure_mutable(
                target,
                actor,
                action="update",
                incoming=_incoming(name="New Name", is_active=False),
            )
        assert excinfo.value.status_code == 403

    def test_system_admin_cannot_be_edited_by_another_system_actor(self):
        target = _admin(id=1)
        other = _actor(is_system=True, actor_id=99)

        with pytest.raises(HTTPException) as excinfo:
            ensure_mutable(
                target,
                other,
                action="update",
                incoming=_incoming(name="Hijacked"),
            )
        assert excinfo.value.status_code == 403

    def test_system_admin_cannot_delete_itself(self):
        target = _admin()
        actor = _actor(is_system=True, actor_id=target.id)

        with pytest.raises(HTTPException) as excinfo:
            ensure_mutable(target, actor, action="delete")
        assert excinfo.value.status_code == 403


class TestProtectedRows:
    """``is_protected`` rows answer to a system account only."""

    @pytest.mark.parametrize("action", ["update", "delete", "link", "unlink"])
    def test_regular_actor_is_refused(self, action):
        target = SimpleNamespace(is_system=False, is_protected=True)

        with pytest.raises(HTTPException) as excinfo:
            ensure_mutable(target, _actor(is_system=False), action=action)
        assert excinfo.value.status_code == 403

    @pytest.mark.parametrize("action", ["update", "delete", "link", "unlink"])
    def test_system_actor_is_allowed(self, action):
        target = SimpleNamespace(is_system=False, is_protected=True)
        ensure_mutable(target, _actor(is_system=True), action=action)

    def test_unprotected_row_stays_editable(self):
        target = SimpleNamespace(is_system=False, is_protected=False)
        ensure_mutable(target, _actor(is_system=False), action="update")

    def test_actor_without_the_attribute_is_treated_as_regular(self):
        """The end-user panel actor has no ``is_system`` column."""
        target = SimpleNamespace(is_system=False, is_protected=True)

        with pytest.raises(HTTPException):
            ensure_mutable(target, SimpleNamespace(id=7), action="delete")


class TestFieldsChanged:
    def test_absent_and_id_fields_are_ignored(self):
        target = SimpleNamespace(id=1, name="Old", email="old@example.com")
        incoming = _incoming(id=1, name=None, email=None)

        assert fields_changed(target, incoming) == set()

    def test_equal_values_are_not_changes(self):
        target = SimpleNamespace(id=1, name="Same", email="same@example.com")
        incoming = _incoming(name="Same", email="same@example.com")

        assert fields_changed(target, incoming) == set()

    def test_different_values_are_reported(self):
        target = SimpleNamespace(id=1, name="Old", email="old@example.com")
        incoming = _incoming(name="New", email="old@example.com")

        assert fields_changed(target, incoming) == {"name"}

    def test_missing_incoming_reports_nothing(self):
        assert fields_changed(SimpleNamespace(id=1), None) == set()


class TestApplyProtectionFlag:
    def test_true_raises_the_flag(self):
        target = SimpleNamespace(is_protected=False)
        apply_protection_flag(target, _incoming(is_protected=True))
        assert target.is_protected is True

    def test_none_keeps_the_current_value(self):
        target = SimpleNamespace(is_protected=True)
        apply_protection_flag(target, _incoming(is_protected=None))
        assert target.is_protected is True

    def test_false_lowers_the_flag(self):
        """The caller (``ensure_mutable``) already authorised this."""
        target = SimpleNamespace(is_protected=True)
        apply_protection_flag(target, _incoming(is_protected=False))
        assert target.is_protected is False
