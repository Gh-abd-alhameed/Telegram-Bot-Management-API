"""Unit tests for the service and helper layer."""

import pytest
from sqlalchemy import select

import db.chroma
from helper.utils import (
    get_password_hash,
    hash_api_key,
    mask_secret,
    verify_api_key,
    verify_password,
)
from models.reference import ApiKey
from services.api_key_authorization import find_active_api_key
from services.auth_service import create_principal_token
from services.unified_authorization import read_user_id
from services.vector_service import ChromaService


# ------------------------------------------------------------- helpers ----
def test_mask_secret_hides_the_middle_of_a_value():
    masked = mask_secret("sk-1234567890abcdef")
    assert masked == "sk-1...cdef"
    assert "1234567890" not in masked


def test_mask_secret_handles_short_and_empty_values():
    assert mask_secret(None) is None
    assert mask_secret("") == ""
    assert mask_secret("12345678") == "********"


def test_password_hash_roundtrip():
    hashed = get_password_hash("Strong@123")
    assert hashed != "Strong@123"
    assert hashed.startswith("$2")
    assert verify_password("Strong@123", hashed)
    assert not verify_password("strong@123", hashed)


def test_verify_password_against_a_non_bcrypt_hash():
    assert verify_password("anything", "not-a-bcrypt-hash") is False


# ----------------------------------------------------------- api keys -----
def test_hash_api_key_is_deterministic():
    """A deterministic digest is what makes the stored value searchable."""
    assert hash_api_key("abc") == hash_api_key("abc")
    assert hash_api_key("abc") != hash_api_key("abd")


def test_hash_api_key_produces_a_sha256_hex_digest():
    digest = hash_api_key("some-key")
    assert len(digest) == 64
    assert int(digest, 16) >= 0  # valid hexadecimal
    assert digest != "some-key"  # the key itself is never the stored value


def test_verify_api_key():
    digest = hash_api_key("some-key")
    assert verify_api_key("some-key", digest)
    assert not verify_api_key("other-key", digest)


def test_stored_digest_is_not_usable_as_a_credential():
    """Pass-the-hash must not work: the digest of the digest differs."""
    digest = hash_api_key("some-key")
    assert not verify_api_key(digest, digest)


# ------------------------------------------------------- token service ----
def test_read_user_id_rejects_a_malformed_token():
    with pytest.raises(Exception) as exc_info:
        read_user_id("not-a-jwt")
    assert getattr(exc_info.value, "status_code", None) == 401


def test_read_user_id_returns_the_claim():
    token = create_principal_token(
        principal_type="user", principal_id=42, username="someone"
    )
    assert read_user_id(token) == 42


def test_read_user_id_rejects_an_admin_token():
    """An admin token must never authenticate against the user API."""
    token = create_principal_token(
        principal_type="admin", principal_id=42, username="someone"
    )
    with pytest.raises(Exception) as exc_info:
        read_user_id(token)
    assert getattr(exc_info.value, "status_code", None) == 401


# -------------------------------------------------------- vector service ----
def test_vector_service_reports_an_uninitialized_collection():
    original = db.chroma.knowledge_collection
    db.chroma.knowledge_collection = None
    try:
        with pytest.raises(RuntimeError) as exc_info:
            ChromaService._get_collection()
        assert "not initialized" in str(exc_info.value)
    finally:
        db.chroma.knowledge_collection = original


def test_vector_service_uses_the_live_collection(chroma_client):
    """The service must not hold a stale reference to the collection."""
    assert ChromaService._get_collection() is db.chroma.knowledge_collection
    assert ChromaService._get_collection() is chroma_client


def test_vector_service_upserts_and_deletes(chroma_client):
    ChromaService.upsert_documents(
        documents=["hello world"],
        metadatas=[{"source": "unit-test"}],
        ids=["vector-1"],
    )
    assert chroma_client.count() == 1

    stored = ChromaService.get_by_ids(["vector-1"])
    assert stored["ids"] == ["vector-1"]
    assert stored["documents"] == ["hello world"]
    assert stored["metadatas"][0]["source"] == "unit-test"

    ChromaService.delete_by_ids(["vector-1"])
    assert chroma_client.count() == 0


# ----------------------------------------------------- api key service ----
async def test_find_active_api_key_rejects_an_empty_key(db_session):
    with pytest.raises(Exception) as exc_info:
        await find_active_api_key(raw_api_key="", db=db_session)
    assert getattr(exc_info.value, "status_code", None) == 401


async def test_find_active_api_key_ignores_unrelated_keys(
    db_session, seeded
):
    """A key that does not match must not be accepted."""
    db_session.add(
        ApiKey(
            user_id=seeded["admin"].id,
            name="Unrelated",
            key_hash=hash_api_key("a-completely-different-key"),
            is_active=True,
        )
    )
    await db_session.commit()

    with pytest.raises(Exception) as exc_info:
        await find_active_api_key(raw_api_key="whatever", db=db_session)
    assert getattr(exc_info.value, "status_code", None) == 401


async def test_find_active_api_key_finds_the_matching_key(db_session, seeded):
    raw_key = "raw-key-for-unit-test"
    db_session.add(
        ApiKey(
            user_id=seeded["admin"].id,
            name="Unit",
            key_hash=hash_api_key(raw_key),
            is_active=True,
        )
    )
    await db_session.commit()

    found = await find_active_api_key(raw_api_key=raw_key, db=db_session)
    assert found.name == "Unit"


async def test_find_active_api_key_rejects_the_stored_digest(
    db_session, seeded
):
    """The stored digest is a lookup value, never a credential."""
    raw_key = "raw-key-for-unit-test"
    db_session.add(
        ApiKey(
            user_id=seeded["admin"].id,
            name="Unit",
            key_hash=hash_api_key(raw_key),
            is_active=True,
        )
    )
    await db_session.commit()

    with pytest.raises(Exception) as exc_info:
        await find_active_api_key(
            raw_api_key=hash_api_key(raw_key), db=db_session
        )
    assert getattr(exc_info.value, "status_code", None) == 401


# ------------------------------------------------------------- routing ----
def test_oauth2_token_url_points_at_a_registered_route():
    """The OpenAPI "Authorize" button must post to a real login endpoint."""
    from services.authorization import oauth2_scheme
    from main import app

    token_url = oauth2_scheme.model.flows.password.tokenUrl
    paths = set(app.openapi()["paths"])
    assert token_url in paths, f"{token_url} is not a registered route"


def test_both_login_endpoints_are_registered():
    """Each panel owns its login route; neither is shared."""
    from main import app

    paths = set(app.openapi()["paths"])
    assert "/api/v1/admin/auth/login" in paths
    assert "/api/v1/user/auth/login" in paths
