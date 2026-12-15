import os

os.environ.setdefault("JWT_SECRET", "ci-only-secret-never-used-outside-tests-123456")
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg://bonusfera:bonusfera_demo_only@127.0.0.1:5432/bonusfera",
)

import pytest
from pydantic import ValidationError
from fastapi.testclient import TestClient

from app.main import Settings, app


def test_demo_api_health_is_explicitly_marked():
    response = TestClient(app).get("/health")
    assert response.status_code == 200
    assert response.json()["режим"] == "демонстрационный"


def test_public_registration_is_not_exposed():
    paths = {route.path for route in app.routes}
    assert "/api/v1/auth/register" not in paths
    assert "/api/v1/auth/login" in paths


def test_jwt_secret_must_be_long_and_non_placeholder():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, jwt_secret="short-secret")
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            jwt_secret="replace-this-local-demo-secret-before-running",
        )


def test_valid_test_secret_is_accepted():
    configured = Settings(_env_file=None, jwt_secret="x" * 40)
    assert configured.jwt_secret == "x" * 40

def test_catalog_and_puzzle_endpoints_are_public_demo_routes():
    paths = {route.path for route in app.routes}
    assert "/api/v1/catalog" in paths
    assert "/api/v1/categories" in paths
    assert "/api/v1/offers" in paths
    assert "/api/v1/puzzles" in paths
    assert "/api/v1/business/me" in paths

def test_puzzle_progress_routes_require_authentication():
    client = TestClient(app)
    assert client.get("/api/v1/puzzles/progress").status_code in (401, 403)
    assert client.post(
        "/api/v1/puzzles/demo-city-puzzle/steps/demo-grocery/demo-complete"
    ).status_code in (401, 403)


def test_puzzle_progress_and_demo_completion_routes_exist():
    paths = {route.path for route in app.routes}
    assert "/api/v1/puzzles/progress" in paths
    assert "/api/v1/puzzles/{campaign_slug}/steps/{business_slug}/demo-complete" in paths
