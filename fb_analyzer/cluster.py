"""Theme clustering for feedback posts.

Groups feature requests into themes by keyword signals on the title + content.
Each post can belong to several themes (an integration request for notifications
touches both). Themes are sorted by total upvotes so the board's real demand
surface shows up at a glance.
"""

from __future__ import annotations

from collections import defaultdict

from fb_analyzer.fetch_board import FeedbackPost

# (theme, [keywords]) — keyword matching is case-insensitive substring on title.
THEMES: list[tuple[str, list[str]]] = [
    ("Integrations", [
        "integration", "integrate", "connect", "sync", "native", "hook",
        "webhook", "api", "connector", "embed", "slack", "linear", "hubspot",
        "notion", "jira", "zendesk", "salesforce", "segment", "heap", "grain",
        "metabase", "firebase", "gemini", "meet", "read.ai", "power bi",
        "dynamics", "power automate", "wordpress", "relay.app", "nutshell",
        "activecampaign", "claap", "umami", "google",
    ]),
    ("Notifications", [
        "notification", "slack dm", "alert", "reminder", "mention", "digest",
        "push", "email notif", "subscribe", "activity feed",
    ]),
    ("AI / automation", [
        "ai", "llm", "agent", "automate", "auto", "smart", "assistant",
        "classify", "summar", "insight", "generate", "copilot",
    ]),
    ("Widgets / embed surfaces", [
        "widget", "widgets", "embed", "in-app", "in app", "banner", "survey",
        "popup", "messenger", "updates tab", "standalone", "appearance",
        "white label", "custom css",
    ]),
    ("Analytics / reporting", [
        "analytics", "report", "dashboard", "metrics", "tracking", "usage",
        "behavior", "trend", "chart", "bi", "attribution",
    ]),
    ("UX / product polish", [
        "ux", "ui", "usability", "experience", "polish", "responsive", "mobile",
        "dark mode", "accessibility", "onboarding", "workflow", "navigate",
    ]),
    ("Workflow / process", [
        "workflow", "workflows", "process", "triage", "approval", "routing",
        "assign", "task", "status", "roadmap", "priority", "automation flow",
    ]),
]


def _text(post: FeedbackPost) -> str:
    return f"{post.title} {post.content}".lower()


def cluster(posts: list[FeedbackPost]) -> list[dict]:
    """Return themes sorted by total upvotes, each with its posts."""
    buckets: dict[str, list[FeedbackPost]] = defaultdict(list)
    for post in posts:
        low = _text(post)
        for theme, kws in THEMES:
            if any(k in low for k in kws):
                buckets[theme].append(post)

    themes = []
    for theme, members in buckets.items():
        total = sum(p.upvotes for p in members)
        members.sort(key=lambda p: p.upvotes, reverse=True)
        themes.append({
            "theme": theme,
            "posts": len(members),
            "total_upvotes": total,
            "top": members,
        })
    themes.sort(key=lambda t: t["total_upvotes"], reverse=True)
    return themes
