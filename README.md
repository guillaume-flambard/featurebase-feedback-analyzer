# featurebase-feedback-analyzer

**Read a Featurebase feedback board like a product team would: cluster requests by theme, rank them by real demand, hand a founder an actionable report.**

Built as a proof-of-work application: it analyzes **Featurebase's own public feedback board** (feedback.featurebase.app) — 20 requests, 219 upvotes — and produces the prioritization a product owner needs before deciding what to build next.

[![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)](https://www.python.org)
[![Tests](https://img.shields.io/badge/8%20tests-green)](#tests)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

## Why this exists

Product feedback boards are noise until someone turns them into decisions. The default is a wall of requests sorted by votes, which overweights loud-but-narrow asks and hides the themes behind the individual posts. This tool does the analysis step a product engineer should bring to the job: cluster the requests, score them with a transparent demand model, and output a report a founder can act on.

The data is **real** — it reads Featurebase's own public board on every run. No fixture, no fake sample.

## What it does

1. **Fetch** the public board (Next.js SSR — reads the embedded `__NEXT_DATA__` payload for rich post records, and the rendered DOM for the true vote counts).
2. **Cluster** requests into themes (Integrations, Notifications, AI/automation, Widgets, Analytics, UX, Workflow) with keyword signals on title + content.
3. **Score** each request with an explainable demand model: `upvotes + min(comments, 10) + recency bonus`.
4. **Report** — a Markdown file: ranked priority table + theme breakdown + long-tail signal.

## Quickstart

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m fb_analyzer
# → data/report.md (human) · data/feedback.json (machine)
```

Analyze any public Featurebase board:

```bash
.venv/bin/python -m fb_analyzer --board https://feedback.featurebase.app/ --out data
```

## Sample output (from Featurebase's own board)

```
- 20 requests · 219 upvotes total · 7 themes detected

## Priorities (demand score)
| # | Score | Upvotes | Request                              | Status     |
|---|-------|---------|---------------------------------------|------------|
| 1 | 48    | 48      | Featurebase notifications to Slack    |            |
| 2 | 22    | 21      | Heap integration                      | [In Review]|
| 3 | 17    | 16      | Grain integration                     | [In Review]|
...
## Themes (by total demand)
### Integrations — 100 votes across 17 posts
- Top: Heap integration (21), Grain integration (16), Google Meet integration (15)
```

Run it yourself — the numbers change as the board does.

## How the scoring works (no magic)

| Signal | Weight | Why |
|--------|--------|-----|
| Upvotes | 1× | The board's own demand signal |
| Comments | ≤10 | Engaged discussion beats passive votes |
| Recency ≤14d | +3 | New posts still growing, fair look |
| Recency ≤45d | +1 | Mild recency, no over-weighting |

Every number in a score traces to a field on the post. A founder can sanity-check any row.

## Structure

```
fb_analyzer/
  fetch_board.py   # board → posts (SSR JSON + DOM vote counts)
  cluster.py       # keyword theme clustering
  prioritize.py    # transparent demand scoring
  report.py        # Markdown report + JSON export
  __main__.py      # CLI
tests/
  test_analyzer.py # 8 tests: scoring, clustering, model
data/              # generated report.md + feedback.json
```

## Tests

```bash
.venv/bin/python -m pytest tests/ -q   # 8 passed
```

## License

MIT
