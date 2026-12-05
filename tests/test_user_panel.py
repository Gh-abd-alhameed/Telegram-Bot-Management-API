"""The end-user panel.

The panel is a separate surface from the dashboard: it is mounted under
``/api/v1/user`` and every route resolves a *user*, never an admin. The
tests below cover the three rules that define it:

* a user only ever sees and changes their own rows;
* the owner of a row and the placement of a document are decided by the
  server, not by the client;
* a credential that leaves the server - the Telegram bot token - never
  travels back to a client.
"""

import pytest
import pytest_asyncio
from sqlalchemy import select

from helper.utils import get_password_hash
from models.reference import (
    AiTrainingDatasets as table_dataset,
    ApiKey as table_api_key,
    Role,
    TelegramBot as table_telegram_bot,
    User,
    user_roles,
)
from services.auth_service import create_principal_token

USER_DATASETS = "/api/v1/user/datasets/"
USER_API_KEYS = "/api/v1/user/api-keys/"
USER_API_KEY_ROLES = "/api/v1/user/api-key-roles/"
USER_BOTS = "/api/v1/user/telegram-bots/"
USER_PERMISSIONS = "/api/v1/user/permissions/"
USER_ROLES = "/api/v1/user/roles/"
ME_URL = "/api/v1/user/me/"

# bcrypt is deliberately slow, so the hash is computed once and reused.
_OTHER_PASSWORD_HASH = get_password_hash("User@12345")


def _headers_for(user: User) -> dict:
    """A bearer header for an end user."""
    token = create_principal_token(
        principal_type="user",
        principal_id=user.id,
        username=user.username,
    )
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def other_user(db_session, seeded):
    """A second end user with the same role.

    The ownership rules are only meaningful when somebody else owns a row.
    """
    other = User(
        name="Other User",
        username="otheruser",
        email="otheruser@example.com",
        password=_OTHER_PASSWORD_HASH,
        department_id=seeded["department"].id,
        scope_id=seeded["scope"].id,
        is_active=True,
    )
    db_session.add(other)
    await db_session.flush()
    await db_session.execute(
        user_roles.insert().values(
            user_id=other.id, role_id=seeded["user_role"].id
        )
    )
    await db_session.commit()
    return other


@pytest_asyncio.fixture
async def restricted_user(db_session, seeded):
    """An end user whose role grants no permission at all."""
    role = Role(
        role_key="NO_USER_PERMISSIONS",
        role_name="No User Permissions",
        applies_to="user",
    )
    db_session.add(role)
    await db_session.flush()

    user = User(
        name="Restricted User",
        username="restricteduser",
        email="restricted@example.com",
        password=_OTHER_PASSWORD_HASH,
        department_id=seeded["department"].id,
        scope_id=seeded["scope"].id,
        is_active=True,
    )
    db_session.add(user)
    await db_session.flush()
    await db_session.execute(
        user_roles.insert().values(user_id=user.id, role_id=role.id)
    )
    await db_session.commit()
    return user


# ------------------------------------------------------------- datasets ----
def _dataset_body(**overrides) -> dict:
    body = {
        "data_source_type": "news",
        "source": "a daily newspaper",
        "source_url_or_path": "/uploads/paper.pdf",
        "title": "A title",
        "content": "Some content for the training set.",
        "doc_type": "text file",
    }
    body.update(overrides)
    return body


async def _create_dataset(client, headers, **overrides):
    return await client.post(
        USER_DATASETS, json=_dataset_body(**overrides), headers=headers
    )


async def test_a_created_dataset_belongs_to_the_authenticated_user(
    client, user_headers, seeded
):
    response = await _create_dataset(client, user_headers)
    assert response.status_code == 200, response.text
    dataset = response.json()["data"]

    assert dataset["user_id"] == seeded["regular"].id
    assert dataset["admin_id"] is None
    assert dataset["user"]["username"] == "regularuser"


async def test_the_placement_comes_from_the_profile_of_the_account(
    client, user_headers, seeded
):
    """The client cannot write a document into another department."""
    response = await _create_dataset(
        client,
        user_headers,
        scope_id=seeded["other_scope"].id,
        department_ids=[999],
        scope_ids=[999],
    )
    assert response.status_code == 200, response.text
    dataset = response.json()["data"]

    assert dataset["scope_id"] == seeded["scope"].id
    assert dataset["department_id"] == seeded["department"].id
    assert dataset["department_ids"] == [seeded["department"].id]
    assert dataset["scope_ids"] == [seeded["scope"].id]


async def test_a_dataset_of_the_user_panel_is_verified_for_training(
    client, user_headers
):
    """The panel accepts material that the account itself submits."""
    response = await _create_dataset(
        client, user_headers, is_verified_for_training=False
    )
    assert response.status_code == 200, response.text

    assert response.json()["data"]["is_verified_for_training"] is True


async def test_the_quality_score_is_taken_from_the_client(
    client, user_headers
):
    response = await _create_dataset(client, user_headers, quality_score=4)
    assert response.status_code == 200, response.text

    assert response.json()["data"]["quality_score"] == 4


async def test_the_listing_shows_only_the_own_datasets(
    client, user_headers, other_user, seeded, db_session
):
    mine = await _create_dataset(client, user_headers)
    assert mine.status_code == 200, mine.text

    theirs = table_dataset(
        data_source_type="news",
        source="their source",
        source_url_or_path="/uploads/theirs.pdf",
        title="Theirs",
        content="Content of somebody else.",
        doc_type="text file",
        user_id=other_user.id,
        scope_id=seeded["scope"].id,
        department_id=seeded["department"].id,
        department_ids=[seeded["department"].id],
        scope_ids=[seeded["scope"].id],
    )
    db_session.add(theirs)
    await db_session.commit()

    response = await client.get(USER_DATASETS, headers=user_headers)
    assert response.status_code == 200, response.text
    payload = response.json()["data"]

    assert payload["total_count"] == 1
    assert [item["id"] for item in payload["items"]] == [
        mine.json()["data"]["id"]
    ]


async def test_the_dataset_of_another_user_is_not_found(
    client, user_headers, other_user, seeded, db_session
):
    theirs = table_dataset(
        data_source_type="news",
        source="their source",
        source_url_or_path="/uploads/theirs.pdf",
        title="Theirs",
        content="Content of somebody else.",
        doc_type="text file",
        user_id=other_user.id,
        scope_id=seeded["scope"].id,
        department_id=seeded["department"].id,
        department_ids=[seeded["department"].id],
        scope_ids=[seeded["scope"].id],
    )
    db_session.add(theirs)
    await db_session.commit()
    their_id = theirs.id

    response = await client.get(
        f"{USER_DATASETS}{their_id}", headers=user_headers
    )
    assert response.status_code == 404


async def test_the_dataset_of_another_user_cannot_be_edited(
    client, user_headers, other_user, seeded, db_session
):
    theirs = table_dataset(
        data_source_type="news",
        source="their source",
        source_url_or_path="/uploads/theirs.pdf",
        title="Theirs",
        content="Content of somebody else.",
        doc_type="text file",
        user_id=other_user.id,
        scope_id=seeded["scope"].id,
        department_id=seeded["department"].id,
        department_ids=[seeded["department"].id],
        scope_ids=[seeded["scope"].id],
    )
    db_session.add(theirs)
    await db_session.commit()
    their_id = theirs.id

    response = await client.put(
        USER_DATASETS,
        json=_dataset_body(id=their_id, title="Stolen title"),
        headers=user_headers,
    )
    assert response.status_code == 404

    stored = (
        await db_session.execute(
            select(table_dataset.title).where(table_dataset.id == their_id)
        )
    ).scalar_one()
    assert stored == "Theirs"


async def test_the_dataset_of_another_user_cannot_be_deleted(
    client, user_headers, other_user, seeded, db_session
):
    theirs = table_dataset(
        data_source_type="news",
        source="their source",
        source_url_or_path="/uploads/theirs.pdf",
        title="Theirs",
        content="Content of somebody else.",
        doc_type="text file",
        user_id=other_user.id,
        scope_id=seeded["scope"].id,
        department_id=seeded["department"].id,
        department_ids=[seeded["department"].id],
        scope_ids=[seeded["scope"].id],
    )
    db_session.add(theirs)
    await db_session.commit()
    their_id = theirs.id

    response = await client.delete(
        f"{USER_DATASETS}{their_id}", headers=user_headers
    )
    assert response.status_code == 404

    still_there = (
        await db_session.execute(
            select(table_dataset.id).where(table_dataset.id == their_id)
        )
    ).scalar_one_or_none()
    assert still_there == their_id


async def test_the_owner_can_edit_and_delete_their_own_dataset(
    client, user_headers
):
    created = await _create_dataset(client, user_headers)
    assert created.status_code == 200, created.text
    dataset_id = created.json()["data"]["id"]

    edited = await client.put(
        USER_DATASETS,
        json=_dataset_body(id=dataset_id, title="A better title"),
        headers=user_headers,
    )
    assert edited.status_code == 200, edited.text
    assert edited.json()["data"]["title"] == "A better title"

    deleted = await client.delete(
        f"{USER_DATASETS}{dataset_id}", headers=user_headers
    )
    assert deleted.status_code == 200, deleted.text


async def test_a_category_can_be_linked_to_an_own_dataset(
    client, user_headers, seeded
):
    created = await _create_dataset(client, user_headers)
    dataset_id = created.json()["data"]["id"]

    linked = await client.post(
        f"{USER_DATASETS}{dataset_id}/category/{seeded['category'].id}",
        headers=user_headers,
    )
    assert linked.status_code == 200, linked.text

    unlinked = await client.delete(
        f"{USER_DATASETS}{dataset_id}/category/{seeded['category'].id}",
        headers=user_headers,
    )
    assert unlinked.status_code == 200, unlinked.text


# ------------------------------------------------------------ api keys -----
async def test_a_created_key_cannot_name_its_owner(
    client, user_headers, other_user, seeded
):
    """The body cannot name the owner of the key: the field is forbidden."""
    response = await client.post(
        USER_API_KEYS,
        json={"name": "My Key", "expiry": "1m", "user_id": other_user.id},
        headers=user_headers,
    )
    assert response.status_code == 422, response.text
    assert response.json()["detail"][0]["type"] == "extra_forbidden"


async def test_a_created_key_belongs_to_the_authenticated_user(
    client, user_headers, seeded
):
    response = await client.post(
        USER_API_KEYS,
        json={"name": "My Key", "expiry": "1m"},
        headers=user_headers,
    )
    assert response.status_code == 200, response.text
    created = response.json()["data"]

    assert created["user_id"] == seeded["regular"].id
    assert created["key"]


async def test_a_created_key_carries_the_chosen_expiry(
    client, user_headers
):
    response = await client.post(
        USER_API_KEYS,
        json={"name": "Monthly Key", "expiry": "1m"},
        headers=user_headers,
    )
    assert response.status_code == 200, response.text

    assert response.json()["data"]["expires_at"] is not None


async def test_a_key_without_an_expiry_never_expires(client, user_headers):
    response = await client.post(
        USER_API_KEYS,
        json={"name": "Forever Key", "expiry": "never"},
        headers=user_headers,
    )
    assert response.status_code == 200, response.text

    assert response.json()["data"]["expires_at"] is None


async def test_the_expiry_is_required(client, user_headers):
    response = await client.post(
        USER_API_KEYS, json={"name": "No Expiry"}, headers=user_headers
    )
    assert response.status_code == 422


async def test_the_listing_shows_only_the_own_keys(
    client, user_headers, other_user, db_session
):
    mine = await client.post(
        USER_API_KEYS,
        json={"name": "My Key", "expiry": "1m"},
        headers=user_headers,
    )
    assert mine.status_code == 200, mine.text

    theirs = table_api_key(
        user_id=other_user.id,
        name="Their Key",
        key_hash="0" * 64,
    )
    db_session.add(theirs)
    await db_session.commit()

    response = await client.get(USER_API_KEYS, headers=user_headers)
    assert response.status_code == 200, response.text
    payload = response.json()["data"]

    assert payload["total_count"] == 1
    assert payload["items"][0]["name"] == "My Key"


async def test_the_key_of_another_user_is_not_found(
    client, user_headers, other_user, db_session
):
    theirs = table_api_key(
        user_id=other_user.id, name="Their Key", key_hash="0" * 64
    )
    db_session.add(theirs)
    await db_session.commit()
    their_id = theirs.id

    response = await client.get(
        f"{USER_API_KEYS}{their_id}", headers=user_headers
    )
    assert response.status_code == 404


async def test_the_key_of_another_user_cannot_be_deleted(
    client, user_headers, other_user, db_session
):
    theirs = table_api_key(
        user_id=other_user.id, name="Their Key", key_hash="0" * 64
    )
    db_session.add(theirs)
    await db_session.commit()
    their_id = theirs.id

    response = await client.delete(
        f"{USER_API_KEYS}{their_id}", headers=user_headers
    )
    assert response.status_code == 404

    still_there = (
        await db_session.execute(
            select(table_api_key.id).where(table_api_key.id == their_id)
        )
    ).scalar_one_or_none()
    assert still_there == their_id


async def test_a_role_can_be_linked_to_an_own_key(
    client, user_headers, seeded
):
    created = await client.post(
        USER_API_KEYS,
        json={"name": "My Key", "expiry": "1m"},
        headers=user_headers,
    )
    key_id = created.json()["data"]["id"]

    linked = await client.post(
        f"{USER_API_KEYS}assign-role",
        json={
            "api_key_id": key_id,
            "api_key_role_id": seeded["api_key_role"].id,
        },
        headers=user_headers,
    )
    assert linked.status_code == 200, linked.text

    fetched = await client.get(
        f"{USER_API_KEYS}{key_id}", headers=user_headers
    )
    assert fetched.status_code == 200, fetched.text
    roles = fetched.json()["data"]["roles"]
    assert [role["role_key"] for role in roles] == ["SERVICE"]


async def test_a_role_cannot_be_linked_to_the_key_of_another_user(
    client, user_headers, other_user, seeded, db_session
):
    theirs = table_api_key(
        user_id=other_user.id, name="Their Key", key_hash="0" * 64
    )
    db_session.add(theirs)
    await db_session.commit()
    their_id = theirs.id

    response = await client.post(
        f"{USER_API_KEYS}assign-role",
        json={
            "api_key_id": their_id,
            "api_key_role_id": seeded["api_key_role"].id,
        },
        headers=user_headers,
    )
    assert response.status_code == 404


async def test_the_api_key_roles_can_be_listed(client, user_headers, seeded):
    response = await client.get(USER_API_KEY_ROLES, headers=user_headers)
    assert response.status_code == 200, response.text
    payload = response.json()["data"]

    assert payload["total_count"] >= 1
    assert any(
        role["role_key"] == "SERVICE" for role in payload["items"]
    )


# -------------------------------------------------------- telegram bots ----
async def _create_bot(client, headers, **overrides):
    payload = {"name": "My Bot", "bot_token": "123456:ABC-DEF"}
    payload.update(overrides)
    return await client.post(USER_BOTS, json=payload, headers=headers)


async def test_a_created_bot_belongs_to_the_authenticated_user(
    client, user_headers, seeded
):
    response = await _create_bot(client, user_headers)
    assert response.status_code == 200, response.text
    bot = response.json()["data"]

    assert bot["bot_type"] == "user"
    assert bot["user_id"] == seeded["regular"].id


async def test_the_bot_type_cannot_be_chosen_by_the_client(
    client, user_headers
):
    response = await _create_bot(client, user_headers, bot_type="system")
    assert response.status_code == 422


async def test_the_bot_token_never_travels_back_to_the_client(
    client, user_headers
):
    created = await _create_bot(client, user_headers)
    assert created.status_code == 200, created.text
    bot = created.json()["data"]

    assert "bot_token" not in bot
    assert "123456:ABC-DEF" not in created.text

    listed = await client.get(USER_BOTS, headers=user_headers)
    assert listed.status_code == 200, listed.text
    assert "bot_token" not in listed.json()["data"]["items"][0]
    assert "123456:ABC-DEF" not in listed.text


async def test_the_bot_of_another_user_is_not_found(
    client, user_headers, other_user, db_session
):
    theirs = table_telegram_bot(
        name="Their Bot",
        bot_token="999999:THEIRS",
        bot_type="user",
        user_id=other_user.id,
    )
    db_session.add(theirs)
    await db_session.commit()
    their_id = theirs.id

    response = await client.get(
        f"{USER_BOTS}{their_id}", headers=user_headers
    )
    assert response.status_code == 404


async def test_the_owner_can_rename_their_own_bot(client, user_headers):
    created = await _create_bot(client, user_headers)
    assert created.status_code == 200, created.text
    bot_id = created.json()["data"]["id"]

    renamed = await client.patch(
        USER_BOTS,
        json={"id": bot_id, "name": "A better name"},
        headers=user_headers,
    )
    assert renamed.status_code == 200, renamed.text
    assert renamed.json()["data"]["name"] == "A better name"


# ------------------------------------------------- permissions and roles ---
async def test_the_permissions_can_be_listed(client, user_headers):
    response = await client.get(USER_PERMISSIONS, headers=user_headers)
    assert response.status_code == 200, response.text
    payload = response.json()["data"]

    assert payload["total_count"] > 0
    assert payload["limit"] == 10
    # The catalog starts with the codes of the user accounts, so they are
    # on the first page.
    assert any(
        item["backend_code"] == "user_view" for item in payload["items"]
    )


async def test_the_permissions_are_paged(client, user_headers):
    first = await client.get(
        f"{USER_PERMISSIONS}?page=1", headers=user_headers
    )
    second = await client.get(
        f"{USER_PERMISSIONS}?page=2", headers=user_headers
    )
    assert first.status_code == 200, first.text
    assert second.status_code == 200, second.text

    first_codes = [item["backend_code"] for item in first.json()["data"]["items"]]
    second_codes = [
        item["backend_code"] for item in second.json()["data"]["items"]
    ]

    assert first_codes
    assert second_codes
    assert not set(first_codes) & set(second_codes)


async def test_a_single_permission_can_be_read_by_its_code(
    client, user_headers
):
    response = await client.get(
        f"{USER_PERMISSIONS}code/dataset_view", headers=user_headers
    )
    assert response.status_code == 200, response.text
    assert response.json()["data"]["backend_code"] == "dataset_view"


async def test_the_roles_can_be_listed(client, user_headers, seeded):
    response = await client.get(USER_ROLES, headers=user_headers)
    assert response.status_code == 200, response.text
    payload = response.json()["data"]

    assert payload["total_count"] >= 1
    assert any(
        role["role_key"] == "REGULAR" for role in payload["items"]
    )


# -------------------------------------------------------------- account ----
async def test_the_profile_can_be_edited(client, user_headers):
    response = await client.patch(
        ME_URL,
        json={"name": "A New Name", "email": "new@example.com"},
        headers=user_headers,
    )
    assert response.status_code == 200, response.text
    user = response.json()["data"]["user"]

    assert user["name"] == "A New Name"
    assert user["email"] == "new@example.com"


async def test_the_email_of_another_account_cannot_be_taken(
    client, user_headers, other_user
):
    response = await client.patch(
        ME_URL,
        json={"email": other_user.email},
        headers=user_headers,
    )
    assert response.status_code == 400


async def test_a_password_change_needs_the_old_password(
    client, user_headers
):
    response = await client.patch(
        f"{ME_URL}password",
        json={
            "old_password": "Wrong@12345",
            "new_password": "New@12345",
            "confirm_password": "New@12345",
        },
        headers=user_headers,
    )
    assert response.status_code == 400


async def test_the_new_password_must_match_the_confirmation(
    client, user_headers
):
    response = await client.patch(
        f"{ME_URL}password",
        json={
            "old_password": "User@12345",
            "new_password": "New@12345",
            "confirm_password": "Other@12345",
        },
        headers=user_headers,
    )
    assert response.status_code == 422


async def test_the_password_can_be_changed(client, user_headers):
    response = await client.patch(
        f"{ME_URL}password",
        json={
            "old_password": "User@12345",
            "new_password": "New@12345",
            "confirm_password": "New@12345",
        },
        headers=user_headers,
    )
    assert response.status_code == 200, response.text

    # The new password is the one that works from now on.
    login = await client.post(
        "/api/v1/user/auth/login",
        json={"username": "regularuser", "password": "New@12345"},
    )
    assert login.status_code == 200, login.text

    old = await client.post(
        "/api/v1/user/auth/login",
        json={"username": "regularuser", "password": "User@12345"},
    )
    assert old.status_code == 401


# --------------------------------------------------------- authorization ---
async def test_an_admin_token_is_refused_on_a_user_route(
    client, admin_headers
):
    response = await client.get(USER_DATASETS, headers=admin_headers)
    assert response.status_code == 401


async def test_a_user_without_the_permission_is_refused(
    client, restricted_user
):
    response = await client.get(
        USER_DATASETS, headers=_headers_for(restricted_user)
    )
    assert response.status_code == 403


async def test_a_missing_token_is_refused(client):
    response = await client.get(USER_DATASETS)
    assert response.status_code == 401
