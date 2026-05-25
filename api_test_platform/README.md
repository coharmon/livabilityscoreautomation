# API Test Platform

Production-grade Python API testing framework built on httpx, pytest, and jsonschema. Fluent assertions, schema validation, auth helpers, data factories, and HTML reports.

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Configure environment
cp .env.example .env
# Edit .env: set STAGING_API_URL, TEST_USER_EMAIL, TEST_USER_PASSWORD, API_KEY

# 3. Run tests
pytest                           # Full suite
pytest -m smoke                  # Smoke only (fast)
pytest -m "not integration"      # Skip external calls
pytest --env=prod                # Hit production
pytest -n 4                      # Parallel (4 workers)
pytest -k "test_create_user"     # Single test
pytest --verbose-http            # Log every request
```

## Project Structure

```
api_test_platform/
├── conftest.py               # api, authed_api, admin_api fixtures
├── pytest.ini                # pytest config + markers
├── requirements.txt
├── .env.example              → copy to .env
│
├── core/
│   ├── api_client.py         # APIClient + APIResponse (fluent assertions)
│   ├── schema.py             # JSON Schema validation helpers
│   └── auth.py               # Token/Basic/OAuth2 helpers
│
├── fixtures/
│   └── factories.py          # UserFactory, ProductFactory, AddressFactory
│
├── schemas/
│   └── user.json             # JSON Schemas for contract tests
│
└── tests/
    ├── test_auth.py          # Login, refresh, logout, /me
    └── test_users.py         # CRUD, pagination, schema, auth boundaries
```

## Writing Tests

### Basic test with fluent assertions

```python
def test_get_user(authed_api):
    (authed_api
     .get("/users/1")
     .assert_ok()
     .assert_has_key("id", "email", "name")
     .assert_field("id", 1)
     .assert_faster_than(500)          # < 500ms
     .assert_content_type())
```

### Schema validation

```python
from core.schema import validate, validate_from_file

def test_schema(authed_api):
    resp = authed_api.get("/users/1").assert_ok()
    validate_from_file(resp.json, "user")        # loads schemas/user.json
```

### Parameterized negative cases

```python
@pytest.mark.parametrize("payload,status", [
    ({},                    422),
    ({"email": "bad"},      422),
    ({"email": "a@b.com"},  201),
])
def test_validation(authed_api, payload, status):
    authed_api.post("/users", payload).assert_status(status)
```

### Using factories

```python
from fixtures.factories import UserFactory

def test_create_user(authed_api):
    payload = UserFactory.build(role="admin")
    authed_api.post("/users", payload).assert_status(201)
```

### Mocking / client-level auth swap

```python
def test_forbidden_action(api):
    api.set_bearer_token("bad-token")
    api.delete("/admin/nuke").assert_status(403)
    api.clear_auth()
```

## APIResponse Assertion Reference

| Method                         | Description                          |
|--------------------------------|--------------------------------------|
| `.assert_ok()`                 | 2xx status                           |
| `.assert_status(201)`          | Exact status code                    |
| `.assert_status_in(200, 204)`  | One of several codes                 |
| `.assert_has_key("id", "name")`| Keys present in JSON body            |
| `.assert_field("role", "admin")`| Field equals expected value         |
| `.assert_field_type("id", int)`| Field is correct type                |
| `.assert_list_not_empty("data")`| Array field is non-empty            |
| `.assert_faster_than(500)`     | Response time < N ms                 |
| `.assert_content_type()`       | application/json                     |
| `.assert_header("X-Request-Id")`| Header present                      |

## Test Markers

| Marker        | Usage                                     |
|---------------|-------------------------------------------|
| `smoke`       | `-m smoke` — fast contract checks         |
| `regression`  | Full suite                                |
| `auth`        | Auth & authorization tests                |
| `crud`        | Create/Read/Update/Delete flows           |
| `contract`    | Schema / response contract tests          |
| `perf`        | Response time assertions                  |
| `integration` | Tests hitting real external services      |
