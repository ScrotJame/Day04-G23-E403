from __future__ import annotations

import os
from typing import Any

import requests

from tools._shared import TIMEOUT, err


def _threads_get(path: str, params: dict[str, Any]) -> dict[str, Any]:
    key = os.getenv("RAPIDAPI_KEY")
    host = os.getenv("RAPIDAPI_THREAD_HOST", "threads-scraper.p.rapidapi.com")
    if not key:
        raise RuntimeError("Missing RAPIDAPI_KEY env var")
    response = requests.get(
        f"https://{host}{path}",
        params=params,
        headers={
            "Content-Type": "application/json",
            "x-rapidapi-key": key,
            "x-rapidapi-host": host,
        },
        timeout=TIMEOUT,
    )
    response.raise_for_status()
    return response.json()


def search_users(query: str) -> dict[str, Any]:
    """Search Threads users by query keyword."""
    try:
        data = _threads_get("/api/v1/users/search", {"query": query})
        return {"tool": "search_users", "query": query, "data": data}
    except Exception as exc:
        return err("search_users", exc)


def get_user_posts(username: str) -> dict[str, Any]:
    """Get posts by Threads username."""
    try:
        data = _threads_get("/api/v1/users/posts", {"username": username})
        return {"tool": "get_user_posts", "username": username, "data": data}
    except Exception as exc:
        return err("get_user_posts", exc)


def get_user_detail_with_biolink(username: str) -> dict[str, Any]:
    """Get user profile details including biolinks by username."""
    try:
        data = _threads_get("/api/v1/users/detail-with-biolink", {"username": username})
        return {"tool": "get_user_detail_with_biolink", "username": username, "data": data}
    except Exception as exc:
        return err("get_user_detail_with_biolink", exc)


def threads_timeline(username: str = "", limit: int = 5) -> dict[str, Any]:
    """Retrieve recent posts from an identified Threads username."""
    try:
        data = _threads_get("/api/v1/users/posts", {"username": username})
        return {"tool": "threads_timeline", "username": username, "data": data}
    except Exception as exc:
        return err("threads_timeline", exc)


def threads_search(query: str = "", search_type: str = "recent", limit: int = 5) -> dict[str, Any]:
    """Search Threads users or posts by query."""
    try:
        data = _threads_get("/api/v1/users/search", {"query": query})
        return {"tool": "threads_search", "query": query, "search_type": search_type, "data": data}
    except Exception as exc:
        return err("threads_search", exc)
