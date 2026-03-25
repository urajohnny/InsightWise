"""Comprehensive tests for the Items API."""

from unittest.mock import AsyncMock, patch

import pytest
from tests.conftest import AUTH_HEADER


# ── Helpers ──────────────────────────────────────────────────────────────────

GEO_PATCH = "app.services.geo_service.fetch_coordinates"

def _mock_fetch(*_args, **_kwargs):
    """Return deterministic coords for any postcode."""
    return (34.0901, -118.4065)  # Beverly Hills-ish

def _mock_fetch_ny(*_args, **_kwargs):
    return (40.7484, -73.9967)   # NY 10001

def _geo_mocks():
    """Return two context-manager patches for geo calls."""
    return (
        patch(GEO_PATCH, new_callable=AsyncMock, side_effect=_mock_fetch),
        patch("app.services.geo_service.get_ny_coordinates", new_callable=AsyncMock, return_value=(40.7484, -73.9967)),
    )


# ── Authentication ───────────────────────────────────────────────────────────


class TestAuth:
    def test_missing_token_is_rejected(self, client):
        resp = client.get("/items")
        assert resp.status_code == 403  # HTTPBearer returns 403 when header is absent

    def test_valid_token_is_accepted(self, client):
        resp = client.get("/items", headers=AUTH_HEADER)
        assert resp.status_code == 200


# ── POST /items ──────────────────────────────────────────────────────────────


class TestCreateItem:
    def test_create_success(self, client, sample_item_payload):
        with _geo_mocks()[0], _geo_mocks()[1]:
            resp = client.post("/items", json=sample_item_payload, headers=AUTH_HEADER)
        assert resp.status_code == 201
        body = resp.json()
        assert body["name"] == "Alice"
        assert body["postcode"] == "90210"
        assert body["latitude"] is not None
        assert body["directionFromNewYork"] in ("NE", "NW", "SE", "SW")
        assert isinstance(body["users"], list)

    def test_response_uses_camel_case(self, client, sample_item_payload):
        with _geo_mocks()[0], _geo_mocks()[1]:
            resp = client.post("/items", json=sample_item_payload, headers=AUTH_HEADER)
        body = resp.json()
        assert "startDate" in body
        assert "directionFromNewYork" in body
        assert "createdAt" in body

    def test_name_not_in_users_rejected(self, client, sample_item_payload):
        sample_item_payload["name"] = "Charlie"
        resp = client.post("/items", json=sample_item_payload, headers=AUTH_HEADER)
        assert resp.status_code == 422

    def test_invalid_postcode_rejected(self, client, sample_item_payload):
        sample_item_payload["postcode"] = "ABCDE"
        resp = client.post("/items", json=sample_item_payload, headers=AUTH_HEADER)
        assert resp.status_code == 422

    def test_name_too_long_rejected(self, client, sample_item_payload):
        sample_item_payload["name"] = "A" * 51
        sample_item_payload["users"] = ["A" * 51]
        resp = client.post("/items", json=sample_item_payload, headers=AUTH_HEADER)
        assert resp.status_code == 422

    def test_user_name_too_long_rejected(self, client, sample_item_payload):
        sample_item_payload["users"] = ["Alice", "B" * 50]
        resp = client.post("/items", json=sample_item_payload, headers=AUTH_HEADER)
        assert resp.status_code == 422

    def test_start_date_too_soon_rejected(self, client, sample_item_payload):
        sample_item_payload["startDate"] = "2026-03-26"  # less than 1 week from today
        resp = client.post("/items", json=sample_item_payload, headers=AUTH_HEADER)
        assert resp.status_code == 422

    def test_missing_required_fields(self, client):
        resp = client.post("/items", json={}, headers=AUTH_HEADER)
        assert resp.status_code == 422


# ── GET /items ───────────────────────────────────────────────────────────────


class TestListItems:
    def test_list_empty(self, client):
        resp = client.get("/items", headers=AUTH_HEADER)
        assert resp.status_code == 200
        assert resp.json() == []

    def test_list_after_create(self, client, sample_item_payload):
        with _geo_mocks()[0], _geo_mocks()[1]:
            client.post("/items", json=sample_item_payload, headers=AUTH_HEADER)
        resp = client.get("/items", headers=AUTH_HEADER)
        assert resp.status_code == 200
        assert len(resp.json()) == 1


# ── GET /items/{id} ──────────────────────────────────────────────────────────


class TestGetItem:
    def test_get_existing(self, client, sample_item_payload):
        with _geo_mocks()[0], _geo_mocks()[1]:
            create_resp = client.post("/items", json=sample_item_payload, headers=AUTH_HEADER)
        item_id = create_resp.json()["id"]
        resp = client.get(f"/items/{item_id}", headers=AUTH_HEADER)
        assert resp.status_code == 200
        assert resp.json()["id"] == item_id

    def test_get_nonexistent(self, client):
        resp = client.get("/items/9999", headers=AUTH_HEADER)
        assert resp.status_code == 404


# ── PATCH /items/{id} ───────────────────────────────────────────────────────


class TestUpdateItem:
    def test_update_title(self, client, sample_item_payload):
        with _geo_mocks()[0], _geo_mocks()[1]:
            create_resp = client.post("/items", json=sample_item_payload, headers=AUTH_HEADER)
        item_id = create_resp.json()["id"]
        resp = client.patch(
            f"/items/{item_id}",
            json={"title": "Updated title"},
            headers=AUTH_HEADER,
        )
        assert resp.status_code == 200
        assert resp.json()["title"] == "Updated title"

    def test_update_nonexistent(self, client):
        resp = client.patch("/items/9999", json={"title": "x"}, headers=AUTH_HEADER)
        assert resp.status_code == 404

    def test_cannot_update_readonly_fields(self, client, sample_item_payload):
        """Read-only fields like latitude should not change via PATCH."""
        with _geo_mocks()[0], _geo_mocks()[1]:
            create_resp = client.post("/items", json=sample_item_payload, headers=AUTH_HEADER)
        item_id = create_resp.json()["id"]
        resp = client.patch(
            f"/items/{item_id}",
            json={"latitude": 0.0},
            headers=AUTH_HEADER,
        )
        # latitude is not in ItemUpdate schema so it is silently ignored
        assert resp.status_code == 200
        assert resp.json()["latitude"] != 0.0


# ── DELETE /items/{id} ───────────────────────────────────────────────────────


class TestDeleteItem:
    def test_delete_existing(self, client, sample_item_payload):
        with _geo_mocks()[0], _geo_mocks()[1]:
            create_resp = client.post("/items", json=sample_item_payload, headers=AUTH_HEADER)
        item_id = create_resp.json()["id"]
        resp = client.delete(f"/items/{item_id}", headers=AUTH_HEADER)
        assert resp.status_code == 204

        # confirm it's gone
        resp = client.get(f"/items/{item_id}", headers=AUTH_HEADER)
        assert resp.status_code == 404

    def test_delete_nonexistent(self, client):
        resp = client.delete("/items/9999", headers=AUTH_HEADER)
        assert resp.status_code == 404


# ── Event system ─────────────────────────────────────────────────────────────


class TestEvents:
    def test_item_created_event_fires(self, client, sample_item_payload):
        from app.core.events import event_emitter

        received = []
        event_emitter.on("item_created", lambda **kw: received.append(kw))

        with _geo_mocks()[0], _geo_mocks()[1]:
            resp = client.post("/items", json=sample_item_payload, headers=AUTH_HEADER)

        assert resp.status_code == 201
        assert any(evt.get("item_id") for evt in received)

    def test_item_deleted_event_fires(self, client, sample_item_payload):
        from app.core.events import event_emitter

        received = []
        event_emitter.on("item_deleted", lambda **kw: received.append(kw))

        with _geo_mocks()[0], _geo_mocks()[1]:
            create_resp = client.post("/items", json=sample_item_payload, headers=AUTH_HEADER)
        item_id = create_resp.json()["id"]
        client.delete(f"/items/{item_id}", headers=AUTH_HEADER)

        assert any(evt.get("item_id") == item_id for evt in received)


# ── Validator utilities ──────────────────────────────────────────────────────


class TestValidators:
    def test_valid_postcode(self):
        from app.utils.validators import is_valid_us_postcode

        assert is_valid_us_postcode("90210")
        assert is_valid_us_postcode("90210-1234")
        assert not is_valid_us_postcode("ABCDE")
        assert not is_valid_us_postcode("1234")

    def test_valid_length(self):
        from app.utils.validators import is_valid_length

        assert is_valid_length("hello", 50)
        assert not is_valid_length("x" * 50, 50)

    def test_start_date_validation(self):
        from datetime import date, timedelta

        from app.utils.validators import is_start_date_valid

        today = date(2026, 3, 25)
        assert is_start_date_valid(today + timedelta(days=7), today)
        assert not is_start_date_valid(today + timedelta(days=6), today)


# ── Geo service unit tests ──────────────────────────────────────────────────


class TestGeoService:
    def test_calculate_direction(self):
        from app.services.geo_service import calculate_direction

        ny_lat, ny_lng = 40.7484, -73.9967
        assert calculate_direction(41.0, -73.0, ny_lat, ny_lng) == "NE"
        assert calculate_direction(41.0, -74.0, ny_lat, ny_lng) == "NW"
        assert calculate_direction(34.0, -73.0, ny_lat, ny_lng) == "SE"
        assert calculate_direction(34.0, -74.0, ny_lat, ny_lng) == "SW"
