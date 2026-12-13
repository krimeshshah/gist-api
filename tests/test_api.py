from fastapi.testclient import TestClient

from app.main import app
from app.github_client import GitHubNotFound, GitHubRateLimited, GitHubUnavailable

client = TestClient(app)

def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_returns_public_gists(monkeypatch):
    expected = [{"id": "123", "description": "Example gist"}]

    def fake_list_public_gists(username):
        assert username == "octocat"
        return expected

    monkeypatch.setattr("app.main.github_client.list_public_gists", fake_list_public_gists)

    response = client.get("/octocat")

    assert response.status_code == 200
    assert response.json() == expected


def test_returns_empty_list_when_user_has_no_gists(monkeypatch):
    monkeypatch.setattr("app.main.github_client.list_public_gists", lambda username: [])

    response = client.get("/octocat")

    assert response.status_code == 200
    assert response.json() == []


def test_maps_unknown_user_to_404(monkeypatch):
    def not_found(username):
        raise GitHubNotFound()

    monkeypatch.setattr("app.main.github_client.list_public_gists", not_found)

    response = client.get("/unknown-user")

    assert response.status_code == 404
    assert response.json()["detail"] == "GitHub user not found"


def test_maps_rate_limit_to_429(monkeypatch):
    def rate_limited(username):
        raise GitHubRateLimited()

    monkeypatch.setattr("app.main.github_client.list_public_gists", rate_limited)

    response = client.get("/octocat")

    assert response.status_code == 429


def test_maps_upstream_failure_to_502(monkeypatch):
    def unavailable(username):
        raise GitHubUnavailable()

    monkeypatch.setattr("app.main.github_client.list_public_gists", unavailable)

    response = client.get("/octocat")

    assert response.status_code == 502


def test_rejects_invalid_username():
    response = client.get("/bad%20username")

    assert response.status_code == 400
