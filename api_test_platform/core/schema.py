"""
core/schema.py — JSON Schema validation helpers.

Usage:
    from core.schema import validate, load_schema

    # Inline schema
    validate(resp.json, {
        "type": "object",
        "required": ["id", "email"],
        "properties": {
            "id":    {"type": "integer"},
            "email": {"type": "string", "format": "email"},
        }
    })

    # File-based schema
    schema = load_schema("user")        # loads schemas/user.json
    validate(resp.json, schema)
"""

from __future__ import annotations

import json
import os
from typing import Any

import jsonschema
from jsonschema import ValidationError


SCHEMA_DIR = os.path.join(os.path.dirname(__file__), "..", "schemas")


def load_schema(name: str) -> dict:
    """Load a JSON schema from the schemas/ directory."""
    path = os.path.join(SCHEMA_DIR, f"{name}.json")
    if not os.path.exists(path):
        raise FileNotFoundError(f"Schema not found: {path}")
    with open(path) as f:
        return json.load(f)


def validate(data: Any, schema: dict) -> None:
    """
    Validate `data` against `schema`.
    Raises AssertionError with a human-readable message on failure.
    """
    try:
        jsonschema.validate(instance=data, schema=schema)
    except ValidationError as exc:
        raise AssertionError(
            f"Schema validation failed at '{exc.json_path}':\n"
            f"  {exc.message}\n"
            f"  Schema path: {list(exc.absolute_schema_path)}"
        ) from exc


def validate_from_file(data: Any, schema_name: str) -> None:
    """Validate against a schema loaded from schemas/<name>.json."""
    validate(data, load_schema(schema_name))
