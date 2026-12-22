"""Shared TMDB helpers."""

import os
from typing import List

from utils.cache_decorator import cache_api_call
from utils.http_session import _session


@cache_api_call(ttl=3600)
def fetch_similar_titles(kind: str, tmdb_id: int, limit: int = 3) -> List[str]:
    """Real similar titles from TMDB. Call with keyword args only (cache key)."""
    api_key = os.getenv('TMDB_API_KEY')
    if not api_key or not tmdb_id:
        return []
    try:
        resp = _session.get(
            f"https://api.themoviedb.org/3/{kind}/{tmdb_id}/similar",
            params={'api_key': api_key, 'language': 'en-US', 'page': 1},
            timeout=3,
        )
        if resp.status_code != 200:
            return []
        key = 'title' if kind == 'movie' else 'name'
        return [r[key] for r in resp.json().get('results', []) if r.get(key)][:limit]
    except Exception:
        return []
