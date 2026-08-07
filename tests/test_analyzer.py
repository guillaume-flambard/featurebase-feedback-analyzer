import pytest

from fb_analyzer.cluster import cluster
from fb_analyzer.fetch_board import FeedbackPost
from fb_analyzer.prioritize import prioritize, score_post


def _post(title="X", upvotes=5, comments=0, date="2026-08-01", content=""):
    return FeedbackPost(
        title=title, content=content, upvotes=upvotes, slug="x",
        date=date, comments=comments,
    )


class TestScoring:
    def test_votes_dominate(self):
        a, b = _post(upvotes=10), _post(upvotes=3)
        assert prioritize([a, b])[0]["title"] == a.title

    def test_comments_add_small_engagement(self):
        a, b = _post(upvotes=5, comments=8), _post(upvotes=7)
        assert score_post(a) > score_post(b)

    def test_recent_posts_get_small_recency_bonus(self):
        recent = _post(upvotes=5, date="2026-08-06")
        old = _post(upvotes=5, date="2026-01-01")
        assert score_post(recent) > score_post(old)

    def test_score_never_negative(self):
        assert score_post(_post(upvotes=0, comments=0)) >= 0


class TestClustering:
    def test_integration_request_lands_in_integrations(self):
        p = _post(title="Slack integration please", content="connect to slack")
        themes = cluster([p])
        assert any(t["theme"] == "Integrations" for t in themes)

    def test_themes_sorted_by_demand(self):
        p1 = _post(title="Slack integration", upvotes=20, content="connect slack")
        p2 = _post(title="Dark mode", upvotes=2, content="ui dark mode")
        themes = cluster([p1, p2])
        assert themes[0]["total_upvotes"] >= themes[1]["total_upvotes"]

    def test_post_can_belong_to_multiple_themes(self):
        p = _post(title="Slack notification", upvotes=5,
                  content="alert me in slack")
        themes = cluster([p])
        names = {t["theme"] for t in themes}
        assert {"Integrations", "Notifications"} <= names


class TestBoardModel:
    def test_as_dict_roundtrip(self):
        p = _post(title="T", upvotes=3)
        d = p.as_dict()
        assert d["title"] == "T"
        assert d["upvotes"] == 3
        assert "url" in d
