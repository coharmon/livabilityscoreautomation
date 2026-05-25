"""
tests/test_users.py — Example CRUD + auth tests against a /users endpoint.

Demonstrates:
  • Happy-path CRUD flow
  • Auth / 401 / 403 boundary tests
  • Schema validation
  • Response time assertions
  • Parameterized edge cases
  • Request chaining (create → read → update → delete)
"""

import pytest
from faker import Faker

from core.api_client import APIClient
from core.schema import validate

fake = Faker()

# ──────────────────────────────────────────────
# Schemas (inline — or move to schemas/user.json)
# ──────────────────────────────────────────────

USER_SCHEMA = {
    "type": "object",
    "required": ["id", "email", "name"],
    "properties": {
        "id":    {"type": ["integer", "string"]},
        "email": {"type": "string"},
        "name":  {"type": "string"},
    },
    "additionalProperties": True,
}

USER_LIST_SCHEMA = {
    "type": "object",
    "properties": {
        "data":  {"type": "array", "items": USER_SCHEMA},
        "total": {"type": "integer"},
        "page":  {"type": "integer"},
    },
}


# ──────────────────────────────────────────────
# Fixtures
# ──────────────────────────────────────────────

@pytest.fixture
def new_user_payload():
    return {
        "name":     fake.name(),
        "email":    fake.unique.email(),
        "password": "TestPass123!",
        "role":     "user",
    }


@pytest.fixture
def created_user(authed_api: APIClient, new_user_payload: dict):
    """Create a user before the test; delete it after (regardless of outcome)."""
    resp = authed_api.post("/users", new_user_payload).assert_status(201)
    user = resp.json
    yield user
    # Teardown — best-effort
    authed_api.delete(f"/users/{user['id']}")


# ──────────────────────────────────────────────
# Smoke / contract
# ──────────────────────────────────────────────

@pytest.mark.smoke
@pytest.mark.contract
def test_list_users_returns_valid_schema(authed_api: APIClient):
    resp = authed_api.get("/users").assert_ok()
    validate(resp.json, USER_LIST_SCHEMA)


@pytest.mark.smoke
def test_list_users_responds_fast(authed_api: APIClient):
    authed_api.get("/users").assert_faster_than(1000)


@pytest.mark.smoke
def test_list_users_has_json_content_type(authed_api: APIClient):
    authed_api.get("/users").assert_content_type("application/json")


# ──────────────────────────────────────────────
# CRUD happy path
# ──────────────────────────────────────────────

@pytest.mark.crud
def test_create_user(authed_api: APIClient, new_user_payload: dict):
    resp = (
        authed_api
        .post("/users", new_user_payload)
        .assert_status(201)
        .assert_has_key("id", "email", "name")
        .assert_field("email", new_user_payload["email"])
        .assert_content_type()
    )
    validate(resp.json, USER_SCHEMA)

    # Cleanup
    authed_api.delete(f"/users/{resp.json['id']}")


@pytest.mark.crud
def test_read_user(authed_api: APIClient, created_user: dict):
    resp = (
        authed_api
        .get(f"/users/{created_user['id']}")
        .assert_ok()
        .assert_field("id",    created_user["id"])
        .assert_field("email", created_user["email"])
    )
    validate(resp.json, USER_SCHEMA)


@pytest.mark.crud
def test_update_user(authed_api: APIClient, created_user: dict):
    new_name = fake.name()
    (
        authed_api
        .patch(f"/users/{created_user['id']}", {"name": new_name})
        .assert_ok()
        .assert_field("name", new_name)
    )


@pytest.mark.crud
def test_delete_user(authed_api: APIClient, new_user_payload: dict):
    user_id = authed_api.post("/users", new_user_payload).assert_status(201).json["id"]
    authed_api.delete(f"/users/{user_id}").assert_status_in(200, 204)
    # Verify gone
    authed_api.get(f"/users/{user_id}").assert_status(404)


@pytest.mark.crud
def test_full_crud_chain(authed_api: APIClient):
    """End-to-end: create → read → update → delete."""
    payload = {"name": fake.name(), "email": fake.unique.email(), "password": "Pass123!"}

    # CREATE
    user = authed_api.post("/users", payload).assert_status(201).json
    uid  = user["id"]

    # READ
    authed_api.get(f"/users/{uid}").assert_ok().assert_field("id", uid)

    # UPDATE
    new_name = "Updated Name"
    authed_api.patch(f"/users/{uid}", {"name": new_name}).assert_ok()
    authed_api.get(f"/users/{uid}").assert_ok().assert_field("name", new_name)

    # DELETE
    authed_api.delete(f"/users/{uid}").assert_status_in(200, 204)
    authed_api.get(f"/users/{uid}").assert_status(404)


# ──────────────────────────────────────────────
# Auth / security
# ──────────────────────────────────────────────

@pytest.mark.auth
def test_unauthenticated_request_returns_401(api: APIClient):
    api.clear_auth()
    api.get("/users").assert_status(401)


@pytest.mark.auth
def test_invalid_token_returns_401(api: APIClient):
    api.set_bearer_token("this.is.not.a.valid.token")
    api.get("/users").assert_status(401)
    api.clear_auth()


@pytest.mark.auth
def test_non_existent_user_returns_404(authed_api: APIClient):
    authed_api.get("/users/999999999").assert_status(404)


# ──────────────────────────────────────────────
# Validation / edge cases
# ──────────────────────────────────────────────

@pytest.mark.regression
@pytest.mark.parametrize("payload,expected_status", [
    ({},                                              422),   # empty body
    ({"name": "No Email"},                            422),   # missing email
    ({"name": "x", "email": "not-an-email"},          422),   # bad email format
    ({"name": "x", "email": "x@x.com", "password": ""}  , 422),  # empty password
])
def test_create_user_validation(authed_api: APIClient, payload: dict, expected_status: int):
    authed_api.post("/users", payload).assert_status(expected_status)


# ──────────────────────────────────────────────
# Pagination
# ──────────────────────────────────────────────

@pytest.mark.regression
def test_pagination_params_accepted(authed_api: APIClient):
    resp = authed_api.get("/users", params={"page": 1, "limit": 5}).assert_ok()
    if resp.json and isinstance(resp.json.get("data"), list):
        assert len(resp.json["data"]) <= 5


@pytest.mark.regression
def test_page_2_differs_from_page_1(authed_api: APIClient):
    page1_ids = [u["id"] for u in authed_api.get("/users", params={"page": 1, "limit": 5}).assert_ok().json.get("data", [])]
    page2_ids = [u["id"] for u in authed_api.get("/users", params={"page": 2, "limit": 5}).assert_ok().json.get("data", [])]
    if page1_ids and page2_ids:
        assert set(page1_ids).isdisjoint(set(page2_ids)), "Page 1 and Page 2 share the same IDs"
