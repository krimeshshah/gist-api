"""HTTP API exposing public GitHub Gists for a username."""
import logging
import re

from fastapi import FastAPI, HTTPException

from app.github_client import (
    GitHubClient,
    GitHubNotFound,
    GitHubRateLimited,
    GitHubUnavailable,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(title="GitHub Gists API", version="1.0.0")
github_client = GitHubClient()


@app.get("/health", include_in_schema=False)
def health():
    return {"status": "ok"}


@app.get("/{username}", include_in_schema=True)
def list_gists(username: str):
    """Return a user's public Gists."""
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?", username):
        raise HTTPException(status_code=400, detail="Invalid GitHub username")

    logger.info("Fetching public Gists for GitHub user '%s'", username)
    try:
        return github_client.list_public_gists(username)
    except GitHubNotFound as exc:
        raise HTTPException(status_code=404, detail="GitHub user not found") from exc
    except GitHubRateLimited as exc:
        raise HTTPException(status_code=429, detail="GitHub API rate limit exceeded") from exc
    except GitHubUnavailable as exc:
        logger.warning("GitHub request failed for user '%s': %s", username, exc)
        raise HTTPException(status_code=502, detail="GitHub API request failed") from exc
