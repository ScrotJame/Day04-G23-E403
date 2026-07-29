from __future__ import annotations

import os
from typing import Any

import requests

from tools._shared import TIMEOUT, err


def _instagram_get(path: str, params: dict[str, Any]) -> dict[str, Any]:
    key = os.getenv("RAPIDAPI_KEY")
    host = os.getenv("RAPIDAPI_IG_HOST", "instagram-statistics-api.p.rapidapi.com")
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


def get_profile_by_url(url: str) -> dict[str, Any]:
    """Get Instagram profile by URL."""
    try:
        data = _instagram_get("/community", {"url": url})
        return {"tool": "get_profile_by_url", "url": url, "data": data}
    except Exception as exc:
        return err("get_profile_by_url", exc)


def get_profile_by_id(cid: str) -> dict[str, Any]:
    """Get Instagram profile by CID."""
    try:
        data = _instagram_get("/community", {"cid": cid})
        return {"tool": "get_profile_by_id", "cid": cid, "data": data}
    except Exception as exc:
        return err("get_profile_by_id", exc)


def get_feed(
    cid: str,
    from_date: str = "",
    to_date: str = "",
    post_type: str = "posts",
    sort: str = "date",
) -> dict[str, Any]:
    """Get user posts feed by CID and date range (DD.MM.YYYY)."""
    try:
        params: dict[str, Any] = {"cid": cid, "type": post_type, "sort": sort}
        if from_date:
            params["from"] = from_date
        if to_date:
            params["to"] = to_date
        data = _instagram_get("/posts", params)
        return {"tool": "get_feed", "cid": cid, "data": data}
    except Exception as exc:
        return err("get_feed", exc)


def get_retrospective(cid: str, from_date: str = "", to_date: str = "") -> dict[str, Any]:
    """Get retrospective statistics by CID."""
    try:
        params: dict[str, Any] = {"cid": cid}
        if from_date:
            params["from"] = from_date
        if to_date:
            params["to"] = to_date
        data = _instagram_get("/statistics/retrospective", params)
        return {"tool": "get_retrospective", "cid": cid, "data": data}
    except Exception as exc:
        return err("get_retrospective", exc)


def get_activity(cid: str) -> dict[str, Any]:
    """Get activity statistics by CID."""
    try:
        data = _instagram_get("/statistics/activity", {"cid": cid})
        return {"tool": "get_activity", "cid": cid, "data": data}
    except Exception as exc:
        return err("get_activity", exc)


def search_instagram(
    page: int = 1,
    per_page: int = 10,
    sort: str = "-score",
    locations: str = "united-states",
    social_types: str = "INST,FB",
    track_total: bool = True,
) -> dict[str, Any]:
    """Search profiles/locations."""
    try:
        params = {
            "page": page,
            "perPage": per_page,
            "sort": sort,
            "locations": locations,
            "socialTypes": social_types,
            "trackTotal": str(track_total).lower(),
        }
        data = _instagram_get("/search", params)
        return {"tool": "search_instagram", "data": data}
    except Exception as exc:
        return err("search_instagram", exc)


def get_tags(tag_type: str = "location", limit: int = 100) -> dict[str, Any]:
    """Get rating tags."""
    try:
        data = _instagram_get("/rating/tags", {"type": tag_type, "limit": limit})
        return {"tool": "get_tags", "data": data}
    except Exception as exc:
        return err("get_tags", exc)


def get_post_by_url(post_url: str) -> dict[str, Any]:
    """Get single post details by URL."""
    try:
        data = _instagram_get("/posts/one", {"postUrl": post_url})
        return {"tool": "get_post_by_url", "postUrl": post_url, "data": data}
    except Exception as exc:
        return err("get_post_by_url", exc)
