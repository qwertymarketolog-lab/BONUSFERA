import os

os.environ.setdefault("JWT_SECRET", "ci-only-secret-never-used-outside-tests-123456")
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg://bonusfera:bonusfera_demo_only@127.0.0.1:5432/bonusfera",
)

import pytest
from pydantic import ValidationError
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import (
    Settings, app, Base, db_session, User, UserRole, PuzzleCampaign,
    PuzzleProgress, PuzzleRewardGrant, token_for,
)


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


@pytest.fixture
def puzzle_api():
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(test_engine)
    TestSession = sessionmaker(test_engine, autoflush=False, autocommit=False)

    with TestSession() as db:
        buyer_one = User(email="buyer-one@example.test", full_name="Покупатель 1", password_hash="x", role=UserRole.buyer)
        buyer_two = User(email="buyer-two@example.test", full_name="Покупатель 2", password_hash="x", role=UserRole.buyer)
        business_user = User(email="business@example.test", full_name="Бизнес", password_hash="x", role=UserRole.business)
        db.add_all([buyer_one, buyer_two, business_user])
        db.flush()
        campaign = PuzzleCampaign(
            slug="demo-city-puzzle",
            title="Тестовый пазл",
            description="Тест",
            reward_type="points",
            reward_value=150,
            required_businesses='["demo-grocery", "demo-pharmacy", "demo-services"]',
            is_active=True,
            demo_only=True,
        )
        db.add(campaign)
        db.commit()
        buyer_one_id, buyer_two_id, business_id = buyer_one.id, buyer_two.id, business_user.id

    def override_db():
        with TestSession() as db:
            yield db

    app.dependency_overrides[db_session] = override_db
    client = TestClient(app)
    try:
        yield {
            "client": client,
            "buyer_one_token": token_for(buyer_one_id),
            "buyer_two_token": token_for(buyer_two_id),
            "business_token": token_for(business_id),
            "session": TestSession,
        }
    finally:
        app.dependency_overrides.pop(db_session, None)
        Base.metadata.drop_all(test_engine)
        test_engine.dispose()


def test_puzzle_progress_is_saved_and_isolated_between_buyers(puzzle_api):
    client = puzzle_api["client"]
    buyer_one = {"Authorization": "Bearer " + puzzle_api["buyer_one_token"]}
    buyer_two = {"Authorization": "Bearer " + puzzle_api["buyer_two_token"]}

    first = client.post(
        "/api/v1/puzzles/demo-city-puzzle/steps/demo-grocery/demo-complete",
        headers=buyer_one,
    )
    assert first.status_code == 200
    assert first.json()["completed_businesses"] == ["demo-grocery"]

    persisted = client.get("/api/v1/puzzles/progress", headers=buyer_one)
    assert persisted.status_code == 200
    assert persisted.json()[0]["completed_businesses"] == ["demo-grocery"]

    other_user = client.get("/api/v1/puzzles/progress", headers=buyer_two)
    assert other_user.status_code == 200
    assert other_user.json()[0]["completed_businesses"] == []


def test_puzzle_duplicate_step_is_idempotent_and_reward_granted_once(puzzle_api):
    client = puzzle_api["client"]
    headers = {"Authorization": "Bearer " + puzzle_api["buyer_one_token"]}
    endpoint = "/api/v1/puzzles/demo-city-puzzle/steps/{}/demo-complete"

    for stage in ("demo-grocery", "demo-grocery", "demo-pharmacy", "demo-pharmacy"):
        response = client.post(endpoint.format(stage), headers=headers)
        assert response.status_code == 200
        assert response.json()["reward"] is None

    final = client.post(endpoint.format("demo-services"), headers=headers)
    assert final.status_code == 200
    assert final.json()["is_completed"] is True
    assert final.json()["reward"] == {"type": "points", "value": 150, "demo_only": True}

    repeated = client.post(endpoint.format("demo-services"), headers=headers)
    assert repeated.status_code == 200
    assert repeated.json()["reward"]["value"] == 150

    with puzzle_api["session"]() as db:
        assert db.scalar(select(func.count(PuzzleProgress.id))) == 3
        assert db.scalar(select(func.count(PuzzleRewardGrant.id))) == 1


def test_only_buyer_can_complete_puzzle_and_unknown_stage_is_rejected(puzzle_api):
    client = puzzle_api["client"]
    business_headers = {"Authorization": "Bearer " + puzzle_api["business_token"]}
    buyer_headers = {"Authorization": "Bearer " + puzzle_api["buyer_one_token"]}

    forbidden = client.post(
        "/api/v1/puzzles/demo-city-puzzle/steps/demo-grocery/demo-complete",
        headers=business_headers,
    )
    assert forbidden.status_code == 403

    invalid = client.post(
        "/api/v1/puzzles/demo-city-puzzle/steps/not-in-campaign/demo-complete",
        headers=buyer_headers,
    )
    assert invalid.status_code == 400
