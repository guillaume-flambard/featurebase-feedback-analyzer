"""Fetch Featurebase public feedback boards.

The board is a Next.js SPA; the first page of posts is server-rendered and the
full post records (title, content, upvotes, status, category, author) are
embedded in the __NEXT_DATA__ fallback. We parse that JSON blob — no DOM
scraping, no fragile selectors — and fall back to the rendered HTML anchors for
any post not present in the JSON.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any

import requests

BOARD_URL = "https://feedback.featurebase.app/"
USER_AGENT = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"}

_NEXT_DATA_RE = re.compile(
    r'<script id="__NEXT_DATA__" type="application/json"[^>]*>(.*?)</script>',
    re.DOTALL,
)


@dataclass
class FeedbackPost:
    """One feature request / feedback post on a Featurebase board."""

    title: str
    content: str
    upvotes: int
    slug: str
    author: str = ""
    status: str = ""
    category: str = ""
    date: str = ""
    comments: int = 0
    url: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "content": self.content,
            "upvotes": self.upvotes,
            "slug": self.slug,
            "author": self.author,
            "status": self.status,
            "category": self.category,
            "date": self.date,
            "comments": self.comments,
            "url": self.url,
        }


def _parse_next_data(html: str) -> dict[str, Any] | None:
    m = _NEXT_DATA_RE.search(html)
    if not m:
        return None
    try:
        return json.loads(m.group(1))
    except json.JSONDecodeError:
        return None


def _posts_from_next_data(next_data: dict[str, Any]) -> list[FeedbackPost]:
    """Posts embedded in the __NEXT_DATA__ fallback (the cleanest source)."""
    posts: list[FeedbackPost] = []
    fallback = next_data.get("props", {}).get("pageProps", {}).get("fallback", {})
    if not isinstance(fallback, dict):
        return posts
    for key, value in fallback.items():
        if "submission" not in key or not isinstance(value, list) or not value:
            continue
        results = value[0].get("results", []) if isinstance(value[0], dict) else []
        for raw in results:
            if not isinstance(raw, dict):
                continue
            slug = raw.get("slug", "")
            title = raw.get("title", "")
            if not slug or not title:
                continue
            content = re.sub(r"<[^>]+>", " ", raw.get("content", "") or "")
            content = re.sub(r"\s+", " ", content).strip()
            status = ""
            ps = raw.get("postStatus")
            if isinstance(ps, dict):
                status = ps.get("label") or ps.get("name") or ""
            category = ""
            pc = raw.get("postCategory")
            if isinstance(pc, dict):
                category = pc.get("name") or pc.get("label") or ""
            user = raw.get("user") or {}
            author = user.get("name", "") if isinstance(user, dict) else ""
            posts.append(
                FeedbackPost(
                    title=title,
                    content=content[:1000],
                    upvotes=int(raw.get("upvotes", 0) or 0),
                    slug=slug,
                    author=author,
                    status=status,
                    category=category,
                    date=(raw.get("date") or "")[:10],
                    comments=int(raw.get("commentCount", 0) or 0),
                    url=f"https://feedback.featurebase.app/p/{slug}",
                )
            )
    return posts


def _posts_from_html(html: str) -> list[FeedbackPost]:
    """Parse the rendered page: walk it linearly, assigning each upvote count
    to the most recent post link seen. This matches the DOM order and yields the
    real vote counts for every post on the page (the SSR JSON only carries a
    subset)."""
    events: list[tuple[int, str, object]] = []
    for m in re.finditer(r'href="(/p/([^"]+))"', html):
        events.append((m.start(), "post", m.group(2)))
    for m in re.finditer(r'aria-label="(\d+) upvotes?\. Click', html):
        events.append((m.start(), "vote", int(m.group(1))))
    events.sort(key=lambda e: e[0])

    votes: dict[str, int] = {}
    cur: str | None = None
    for _, typ, val in events:
        if typ == "post":
            cur = val  # type: ignore[assignment]
        elif typ == "vote" and cur:
            votes[cur] = int(val)  # type: ignore[arg-type]

    posts = []
    seen = set()
    for m in re.finditer(r'href="(/p/([^"]+))"[^>]*aria-label="View post ([^"]+)"', html):
        url_path, slug, title = m.group(1), m.group(2), m.group(3)
        if slug in seen:
            continue
        seen.add(slug)
        posts.append(
            FeedbackPost(
                title=title.strip(),
                content="",
                upvotes=votes.get(slug, 0),
                slug=slug,
                url=f"https://feedback.featurebase.app{url_path}",
            )
        )
    return posts


def fetch_board(url: str = BOARD_URL) -> list[FeedbackPost]:
    """Fetch a Featurebase public feedback board and return its posts.

    Posts come from the embedded __NEXT_DATA__ (rich records); the rendered
    HTML anchors fill in any post the JSON did not include, so upvotes=0 there
    simply means "not in the SSR payload".
    """
    resp = requests.get(url, headers=USER_AGENT, timeout=30)
    resp.raise_for_status()
    html = resp.text

    by_slug: dict[str, FeedbackPost] = {}
    next_data = _parse_next_data(html)
    json_posts: dict[str, FeedbackPost] = {}
    if next_data:
        for p in _posts_from_next_data(next_data):
            json_posts[p.slug] = p
            by_slug[p.slug] = p
    # HTML gives the true vote count for posts the SSR JSON did not carry.
    for p in _posts_from_html(html):
        existing = json_posts.get(p.slug)
        if existing:
            if existing.upvotes == 0:
                existing.upvotes = p.upvotes
        else:
            by_slug.setdefault(p.slug, p)

    return sorted(by_slug.values(), key=lambda p: p.upvotes, reverse=True)
