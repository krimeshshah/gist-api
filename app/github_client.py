"""HTTP boundary for GitHub's public Gists API."""
import httpx

from app.config import GITHUB_API_BASE_URL, GITHUB_TIMEOUT_SECONDS, GITHUB_TOKEN


class GitHubNotFound(Exception):
    """GitHub could not find the requested user."""


class GitHubRateLimited(Exception):
    """GitHub rejected the request because of its rate limit."""


class GitHubUnavailable(Exception):
    """GitHub could not be reached or returned an upstream error."""


class GitHubClient:
    def __init__(self, base_url=None, token=None, timeout=None):
        self.base_url = (base_url or GITHUB_API_BASE_URL).rstrip("/")
        self.token = GITHUB_TOKEN if token is None else token
        self.timeout = GITHUB_TIMEOUT_SECONDS if timeout is None else timeout

    def list_public_gists(self, username: str):
        url = f"{self.base_url}/users/{username}/gists"
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"

        try:
            response = httpx.get(url, headers=headers, timeout=self.timeout)
        except httpx.TimeoutException as exc:
            raise GitHubUnavailable("GitHub request timed out") from exc
        except httpx.RequestError as exc:
            raise GitHubUnavailable("Could not connect to GitHub") from exc

        if response.status_code == 404:
            raise GitHubNotFound("GitHub user was not found")
        if response.status_code == 403 and response.headers.get("X-RateLimit-Remaining") == "0":
            raise GitHubRateLimited("GitHub API rate limit exceeded")
        if response.status_code >= 500:
            raise GitHubUnavailable("GitHub is temporarily unavailable")
        if response.status_code >= 400:
            raise GitHubUnavailable(f"GitHub returned HTTP {response.status_code}")

        try:
            data = response.json()
        except ValueError as exc:
            raise GitHubUnavailable("GitHub returned an invalid response") from exc

        if not isinstance(data, list):
            raise GitHubUnavailable("GitHub returned an unexpected response")
        return data
