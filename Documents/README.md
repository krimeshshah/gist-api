# GitHub Gists API

A small HTTP service that returns the public Gists for a GitHub user.

## Requirements

- Python 3.10+
- Docker (only if running the container)

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8080
```

Call the API:

```bash
curl http://localhost:8080/health
curl http://localhost:8080/octocat
```

The endpoint returns the JSON list from GitHub's `GET /users/{username}/gists`
endpoint. An account with no public Gists receives an empty JSON array.

## Run tests

```bash
python -m pytest -v
```

The tests mock the GitHub client boundary, so they are deterministic and do not
require network access or a GitHub token.

## Run with Docker

Build the image:

```bash
docker build -t github-gists-api .
```

Run the container:

```bash
docker run --rm -p 8080:8080 github-gists-api
```

Then call `http://localhost:8080/octocat`.

## Configuration

| Variable | Required | Default | Description |
|---|---|---|---|
| `GITHUB_TOKEN` | No | unset | Optional token for higher GitHub API rate limits |
| `GITHUB_TIMEOUT_SECONDS` | No | `5` | Timeout for the upstream GitHub request |
| `GITHUB_API_BASE_URL` | No | `https://api.github.com` | GitHub API base URL (useful for testing) |

Do not commit real tokens or `.env` files.

## HTTP behaviour

| Situation | Response |
|---|---|
| Successful request | `200` with a JSON array of Gists |
| Invalid username syntax | `400` |
| GitHub user not found | `404` |
| GitHub rate limit exhausted | `429` |
| GitHub timeout, connection error, or upstream error | `502` |

## Design notes

The API layer is intentionally small. `github_client.py` contains the external
GitHub HTTP boundary, making it straightforward to mock in tests. There is no
database, cache, queue, or other supporting infrastructure because it is not
needed for this exercise.
