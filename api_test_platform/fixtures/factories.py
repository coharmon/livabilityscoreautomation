"""
fixtures/factories.py — Data factories for generating test payloads.

Usage:
    from fixtures.factories import UserFactory, ProductFactory

    user = UserFactory.build()
    user = UserFactory.build(role="admin", email="custom@test.com")
"""

from __future__ import annotations

from faker import Faker

fake = Faker()


class UserFactory:
    @staticmethod
    def build(**overrides) -> dict:
        return {
            "name":     fake.name(),
            "email":    fake.unique.email(),
            "password": "TestPass123!",
            "role":     "user",
            **overrides,
        }

    @staticmethod
    def build_admin(**overrides) -> dict:
        return UserFactory.build(role="admin", **overrides)

    @staticmethod
    def build_many(count: int, **overrides) -> list[dict]:
        return [UserFactory.build(**overrides) for _ in range(count)]


class ProductFactory:
    @staticmethod
    def build(**overrides) -> dict:
        return {
            "name":        fake.word().capitalize() + " " + fake.word().capitalize(),
            "description": fake.sentence(),
            "price":       round(fake.pyfloat(min_value=1, max_value=999, right_digits=2), 2),
            "sku":         fake.bothify(text="SKU-????-####").upper(),
            "stock":       fake.random_int(min=0, max=500),
            **overrides,
        }

    @staticmethod
    def build_many(count: int, **overrides) -> list[dict]:
        return [ProductFactory.build(**overrides) for _ in range(count)]


class AddressFactory:
    @staticmethod
    def build(**overrides) -> dict:
        return {
            "street":  fake.street_address(),
            "city":    fake.city(),
            "state":   fake.state_abbr(),
            "zip":     fake.zipcode(),
            "country": "US",
            **overrides,
        }
