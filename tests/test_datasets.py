"""Datasets API: CRUD, pagination, category linking and vector-store sync."""

import pytest
from sqlalchemy import select

from models.reference import AiTrainingDatasets


def _payload(seeded, **overrides):
    payload = {
        "data_source_type": "news",
        "source": "Reuters",
        "source_url_or_path": "https://example.com/article",
        "title": "Sample article",
        "content": "The body of the article.",
        "doc_type": "text file",
        "scope_id": seeded["scope"].id,
        "department_id": seeded["department"].id,
        "department_ids": [seeded["department"].id],
        "scope_ids": [seeded["scope"].id],
    }
    payload.update(overrides)
    return payload


async def _create_dataset(client, admin_headers, seeded, **overrides):
    response = await client.post(
        "/api/v1/admin/ai-datasets/",
        json=_payload(seeded, **overrides),
        headers=admin_headers,
    )
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def test_create_dataset(client, admin_headers, seeded, db_session):
    dataset = await _create_dataset(client, admin_headers, seeded)
    assert dataset["title"] == "Sample article"
    assert dataset["admin_id"] == seeded["admin"].id
    assert dataset["user_id"] is None
    assert dataset["categories"] == []

    stored = (
        await db_session.execute(
            select(AiTrainingDatasets).where(AiTrainingDatasets.id == dataset["id"])
        )
    ).scalar_one()
    # The dashboard route owns the row: the user column stays empty.
    assert stored.admin_id == seeded["admin"].id
    assert stored.user_id is None


async def test_dataset_response_never_exposes_the_internal_vector_id(
    client, admin_headers, seeded
):
    """`chroma_vector_id` is an internal field and must not reach the client."""
    dataset = await _create_dataset(client, admin_headers, seeded)
    assert "chroma_vector_id" not in dataset

    detail = await client.get(
        f"/api/v1/admin/ai-datasets/{dataset['id']}", headers=admin_headers
    )
    assert detail.status_code == 200
    assert "chroma_vector_id" not in detail.text

    listing = await client.get("/api/v1/admin/ai-datasets/", headers=admin_headers)
    assert listing.status_code == 200
    assert "chroma_vector_id" not in listing.text


async def test_create_dataset_does_not_touch_the_vector_store(
    client, admin_headers, seeded, chroma_client
):
    """The vector integration is paused: the write path must not index."""
    await _create_dataset(client, admin_headers, seeded)
    assert chroma_client.count() == 0


async def test_list_datasets_pagination(client, admin_headers, seeded):
    for index in range(12):
        await _create_dataset(
            client,
            admin_headers,
            seeded,
            title=f"Article {index}",
            source_url_or_path=f"https://example.com/{index}",
        )

    page1 = await client.get("/api/v1/admin/ai-datasets/?page=1", headers=admin_headers)
    assert page1.status_code == 200
    data = page1.json()["data"]
    assert data["total_count"] == 12
    assert data["limit"] == 10
    assert data["total_pages"] == 2
    assert len(data["items"]) == 10

    page2 = await client.get("/api/v1/admin/ai-datasets/?page=2", headers=admin_headers)
    assert len(page2.json()["data"]["items"]) == 2


async def test_get_unknown_dataset_returns_404(client, admin_headers, seeded):
    response = await client.get(
        "/api/v1/admin/ai-datasets/9999", headers=admin_headers
    )
    assert response.status_code == 404


async def test_update_dataset(client, admin_headers, seeded):
    dataset = await _create_dataset(client, admin_headers, seeded)

    payload = _payload(seeded, title="Updated title")
    payload["id"] = dataset["id"]
    response = await client.put(
        "/api/v1/admin/ai-datasets/", json=payload, headers=admin_headers
    )
    assert response.status_code == 200, response.text
    assert response.json()["data"]["title"] == "Updated title"


async def test_update_unknown_dataset_returns_404(client, admin_headers, seeded):
    payload = _payload(seeded)
    payload["id"] = 9999
    response = await client.put(
        "/api/v1/admin/ai-datasets/", json=payload, headers=admin_headers
    )
    assert response.status_code == 404


async def test_delete_dataset_does_not_touch_the_vector_store(
    client, admin_headers, seeded, chroma_client
):
    dataset = await _create_dataset(client, admin_headers, seeded)
    assert chroma_client.count() == 0

    response = await client.delete(
        f"/api/v1/admin/ai-datasets/{dataset['id']}", headers=admin_headers
    )
    assert response.status_code == 200, response.text
    assert chroma_client.count() == 0


async def test_delete_unknown_dataset_returns_404(client, admin_headers, seeded):
    response = await client.delete(
        "/api/v1/admin/ai-datasets/9999", headers=admin_headers
    )
    assert response.status_code == 404


async def test_assign_and_unassign_category(client, admin_headers, seeded):
    dataset = await _create_dataset(client, admin_headers, seeded)
    category = seeded["category"]

    assigned = await client.post(
        f"/api/v1/admin/ai-datasets/{dataset['id']}/category/{category.id}",
        headers=admin_headers,
    )
    assert assigned.status_code == 200, assigned.text
    assert assigned.json()["data"] == category.id

    detail = await client.get(
        f"/api/v1/admin/ai-datasets/{dataset['id']}", headers=admin_headers
    )
    assert [c["id"] for c in detail.json()["data"]["categories"]] == [category.id]

    unassigned = await client.delete(
        f"/api/v1/admin/ai-datasets/{dataset['id']}/category/{category.id}",
        headers=admin_headers,
    )
    assert unassigned.status_code == 200, unassigned.text

    detail = await client.get(
        f"/api/v1/admin/ai-datasets/{dataset['id']}", headers=admin_headers
    )
    assert detail.json()["data"]["categories"] == []


async def test_assign_same_category_twice_returns_400(client, admin_headers, seeded):
    dataset = await _create_dataset(client, admin_headers, seeded)
    category = seeded["category"]
    url = f"/api/v1/admin/ai-datasets/{dataset['id']}/category/{category.id}"

    first = await client.post(url, headers=admin_headers)
    assert first.status_code == 200

    second = await client.post(url, headers=admin_headers)
    assert second.status_code == 400
    assert "already linked" in second.json()["detail"]


async def test_unassign_category_that_is_not_linked_returns_404(
    client, admin_headers, seeded
):
    dataset = await _create_dataset(client, admin_headers, seeded)
    response = await client.delete(
        f"/api/v1/admin/ai-datasets/{dataset['id']}/category/{seeded['category'].id}",
        headers=admin_headers,
    )
    assert response.status_code == 404


async def test_assign_category_to_unknown_dataset_returns_404(
    client, admin_headers, seeded
):
    response = await client.post(
        f"/api/v1/admin/ai-datasets/9999/category/{seeded['category'].id}",
        headers=admin_headers,
    )
    assert response.status_code == 404


async def test_assign_unknown_category_returns_404(client, admin_headers, seeded):
    dataset = await _create_dataset(client, admin_headers, seeded)
    response = await client.post(
        f"/api/v1/admin/ai-datasets/{dataset['id']}/category/9999",
        headers=admin_headers,
    )
    assert response.status_code == 404
