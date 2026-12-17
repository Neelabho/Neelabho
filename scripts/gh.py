"""Tiny GitHub API client for the profile scripts (stdlib only)."""
import json
import os
import urllib.request

API = "https://api.github.com"
LOGIN = os.environ.get("PROFILE_LOGIN", "Neelabho")
REPO = os.environ.get("GITHUB_REPOSITORY", f"{LOGIN}/{LOGIN}")


def request(method: str, path: str, body: dict | None = None):
    url = path if path.startswith("http") else f"{API}{path}"
    req = urllib.request.Request(
        url,
        method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Accept": "application/vnd.github+json", "User-Agent": "profile-readme"},
    )
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw = resp.read()
    return json.loads(raw) if raw else None


def get(path: str):
    return request("GET", path)


def graphql(query: str, **variables) -> dict:
    out = request("POST", "/graphql", {"query": query, "variables": variables})
    if out.get("errors"):
        raise RuntimeError(out["errors"])
    return out["data"]
