from __future__ import annotations

from typing import Any
from urllib.parse import quote

import requests

from tools._shared import TIMEOUT, err


def get_wiki_summary(topic: str = "", lang: str = "en") -> dict[str, Any]:
    try:
        if not topic:
            raise RuntimeError("Missing required topic")
        url = f"https://{lang}.wikipedia.org/api/rest_v1/page/summary/{quote(topic)}"
        response = requests.get(
            url,
            headers={"User-Agent": "AI20k-Day04-Research-Agent/1.0 (educational lab)"},
            timeout=TIMEOUT,
        )
        response.raise_for_status()
        data = response.json()
        page_url = (data.get("content_urls") or {}).get("desktop", {}).get("page") or url
        return {
            "tool": "get_wiki_summary",
            "topic": topic,
            "lang": lang,
            "items": [{
                "title": data.get("title") or topic,
                "url": page_url,
                "source": f"{lang}.wikipedia.org",
                "summary": data.get("extract") or "",
            }],
        }
    except Exception as exc:
        return err("get_wiki_summary", exc)
