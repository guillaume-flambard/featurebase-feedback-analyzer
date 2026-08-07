"""Prioritization matrix.

Simple, transparent scoring so a product team can decide what to build next.
Score = upvotes + engagement signal (comments), with a small recency bonus for
recently-created posts (their vote count is still growing). Higher is better.

No LLM, no magic: every number in the score is explainable to a founder.
"""

from __future__ import annotations

import re
from datetime import date

from fb_analyzer.fetch_board import FeedbackPost


def _age_days(date_str: str) -> int | None:
    if not date_str:
        return None
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", date_str)
    if not m:
        return None
    try:
        y, mo, d = (int(v) for v in m.groups())
        return (date.today() - date(y, mo, d)).days
    except ValueError:
        return None


def score_post(post: FeedbackPost) -> int:
    """Weighted demand score: votes dominate, comments add a little, recency
    gives growing posts a fair look without dominating established ones."""
    s = post.upvotes
    s += min(post.comments, 10)  # engagement, capped
    days = _age_days(post.date)
    if days is not None:
        if days <= 14:
            s += 3
        elif days <= 45:
            s += 1
    return s


def prioritize(posts: list[FeedbackPost]) -> list[dict]:
    """Rank posts by score; each row is directly actionable."""
    rows = []
    for p in posts:
        rows.append({
            **p.as_dict(),
            "score": score_post(p),
        })
    rows.sort(key=lambda r: r["score"], reverse=True)
    for i, row in enumerate(rows, 1):
        row["rank"] = i
    return rows
