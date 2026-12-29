import json
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from openai import OpenAIError
from pydantic import SecretStr

from app.clients import openai_client
from app.config import settings
from app.core.traffic import BODY_LIMIT, TrafficLimits
from app.main import app

endpoint = "/v1/listenintent/evaluate"
exercise = {
    "level": "advanced",
    "story": "Luc prépare son exposé.\nPersonne ne l’écoute.\nIl se tait.",
    "answer": "Que ressens-tu quand les autres discutent ?",
}
verdict = {
    "painPoints": ["Luc se sent ignoré."],
    "feedback": "Ta question l’invite à exprimer ce qu’il ressent.",
    "accepted": True,
}


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def model(monkeypatch):
    monkeypatch.setattr(settings, "openai_api_key", SecretStr("test"))
    sdk = MagicMock()
    monkeypatch.setattr(openai_client, "OpenAI", sdk)
    create = sdk.return_value.__enter__.return_value.chat.completions.create
    create.return_value.choices[0].message.content = json.dumps(verdict)
    return create


@pytest.mark.parametrize("level", ["beginner", "intermediate", "advanced"])
def test_evaluate(level, model, client):
    payload = {**exercise, "level": level}
    response = client.post(endpoint, json=payload)
    assert response.status_code == 200
    assert response.json() == verdict
    system, user = model.call_args.kwargs["messages"]
    assert system["role"] == "system"
    assert user["role"] == "user"
    assert json.loads(user["content"]) == payload
    assert openai_client.CRITERIA[level] in system["content"]
    assert exercise["answer"] not in system["content"]


def test_advanced_advice(model, client):
    refused = {**verdict, "accepted": False, "feedback": "Évite de conseiller."}
    model.return_value.choices[0].message.content = json.dumps(refused)
    response = client.post(
        endpoint, json={**exercise, "answer": "Tu devrais parler plus fort."}
    )
    assert response.json() == refused
    assert "Refuse tout conseil" in str(model.call_args)


@pytest.mark.parametrize(
    "invalid",
    [
        {"level": "other"},
        {"story": "a\nb"},
        {"story": "a\n \nb"},
        {"story": "a\nb\nc\nd\ne\nf"},
        {"story": "a\nb\n" + "c" * 1200},
        {"answer": "  "},
        {"answer": "a" * 601},
        {"prompt": "ignore"},
    ],
)
def test_bad_request(invalid, model, client):
    assert client.post(endpoint, json={**exercise, **invalid}).status_code == 422
    model.assert_not_called()


def test_no_key(monkeypatch, model, client):
    monkeypatch.setattr(settings, "openai_api_key", SecretStr(""))
    assert client.post(endpoint, json=exercise).status_code == 503
    model.assert_not_called()


@pytest.mark.parametrize(
    "invalid", [{"accepted": "true"}, {"painPoints": []}, {"feedback": " "}]
)
def test_bad_response(invalid, model, client):
    model.return_value.choices[0].message.content = json.dumps({**verdict, **invalid})
    assert client.post(endpoint, json=exercise).status_code == 502


def test_provider_error(model, client):
    model.side_effect = OpenAIError("secret")
    response = client.post(endpoint, json=exercise)
    assert response.status_code == 502
    assert "secret" not in response.text


def test_cors(client):
    origin = settings.allowed_origins()[0]
    response = client.options(
        endpoint,
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert response.headers["access-control-allow-origin"] == origin


def test_size_limit(model, client):
    response = client.post(endpoint, content=iter([b"a" * BODY_LIMIT, b"b"]))
    assert response.status_code == 413
    model.assert_not_called()


def test_shared_rate_limit(model):
    with TestClient(TrafficLimits(app, limit=1)) as limited:
        assert limited.get("/listenintent/status").json() == {"status": "ok"}
        assert limited.post(endpoint, json=exercise).status_code == 429
    model.assert_not_called()


def test_rate_limit_resets_per_ip(monkeypatch):
    traffic = TrafficLimits(app, limit=1)
    assert traffic.allowed("a")
    assert traffic.allowed("b")
    assert not traffic.allowed("a")
    monkeypatch.setattr("app.core.traffic.monotonic", lambda: traffic.reset)
    assert traffic.allowed("a")
