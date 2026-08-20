"""Integration tests for the Lab 6 FastAPI app, exercised against the real
datasets via FastAPI's TestClient (which drives the real lifespan startup).
"""

from __future__ import annotations

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from src.api.app import app
from src.common.config import DEFAULT_SETTINGS_PATH, load_settings


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="module")
def real_account_ids() -> set[str]:
    settings = load_settings(DEFAULT_SETTINGS_PATH)
    accounts = pd.read_csv(settings.data.accounts, usecols=["account_id"])
    return set(accounts["account_id"])


def test_health_check_returns_ok(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_default_params_return_a_full_page_with_reasons_and_masked_ids(
    client: TestClient, real_account_ids: set[str]
) -> None:
    response = client.get("/high-risk-transactions")
    assert response.status_code == 200
    body = response.json()

    settings = load_settings(DEFAULT_SETTINGS_PATH)
    assert body["limit"] == settings.api.default_page_size
    assert body["offset"] == 0
    assert len(body["items"]) == min(settings.api.default_page_size, body["total_count"])
    assert body["total_count"] > 0

    for item in body["items"]:
        assert len(item["reasons"]) > 0
        assert item["masked_account_id"] not in real_account_ids
        assert item["masked_account_id"].endswith(item["masked_account_id"][-4:])
        assert set(item["masked_account_id"][:-4]) <= {"X"}


def test_limit_query_param_caps_item_count(client: TestClient) -> None:
    response = client.get("/high-risk-transactions", params={"limit": 5})
    assert response.status_code == 200
    assert len(response.json()["items"]) == 5


def test_limit_zero_is_rejected_with_422(client: TestClient) -> None:
    response = client.get("/high-risk-transactions", params={"limit": 0})
    assert response.status_code == 422


def test_limit_above_max_page_size_is_rejected_with_422(client: TestClient) -> None:
    settings = load_settings(DEFAULT_SETTINGS_PATH)
    response = client.get(
        "/high-risk-transactions", params={"limit": settings.api.max_page_size + 1}
    )
    assert response.status_code == 422


def test_offset_beyond_total_returns_empty_page_with_correct_total(client: TestClient) -> None:
    response = client.get("/high-risk-transactions", params={"offset": 1_000_000})
    assert response.status_code == 200
    body = response.json()
    assert body["items"] == []
    assert body["total_count"] > 0


def test_min_risk_score_filters_every_item_at_or_above_threshold(client: TestClient) -> None:
    response = client.get(
        "/high-risk-transactions", params={"min_risk_score": 95, "limit": 500}
    )
    assert response.status_code == 200
    body = response.json()
    assert all(item["risk_score"] >= 95 for item in body["items"])
