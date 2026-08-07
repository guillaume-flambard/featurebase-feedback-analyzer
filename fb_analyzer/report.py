"""Render the analysis as a readable Markdown report and JSON export."""

from __future__ import annotations

import json

from fb_analyzer.cluster import cluster
from fb_analyzer.fetch_board import FeedbackPost
from fb_analyzer.prioritize import prioritize


def _status_tag(status: str) -> str:
    if not status:
        return ""
    return f"`[{status}]`"


def render_report(posts: list[FeedbackPost]) -> str:
    ranked = prioritize(posts)
    themes = cluster(posts)
    total_votes = sum(p.upvotes for p in posts)

    lines = [
        "# Feedback board analysis",
        "",
        f"- {len(posts)} requests · {total_votes} upvotes total",
        f"- {len(themes)} themes detected",
        "",
        "## Priorities (demand score)",
        "",
        "| # | Score | Upvotes | Request | Status |",
        "|---|-------|---------|---------|--------|",
    ]
    for row in ranked[:15]:
        title = row["title"].replace("|", "/")[:52]
        lines.append(
            f"| {row['rank']} | {row['score']} | {row['upvotes']} | "
            f"{title} | {_status_tag(row['status'])} |"
        )

    lines += ["", "## Themes (by total demand)", ""]
    for t in themes:
        top = ", ".join(f"{p.title} ({p.upvotes})" for p in t["top"][:3])
        lines += [
            f"### {t['theme']} — {t['total_upvotes']} votes across {t['posts']} posts",
            "",
            f"- Top: {top}",
            "",
        ]

    lines += ["## Long-tail signal", ""]
    orphan = [p for p in posts if p.upvotes == 1]
    if orphan:
        lines.append(
            f"- {len(orphan)} requests have a single upvote — the ",
            "  board's early-stage demand.",
        )
    lines.append("")
    return "\n".join(lines)


def export_json(posts: list[FeedbackPost]) -> str:
    return json.dumps([p.as_dict() for p in posts], indent=2, ensure_ascii=False)
