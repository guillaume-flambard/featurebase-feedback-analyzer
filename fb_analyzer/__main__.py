"""CLI: analyze a Featurebase public feedback board.

Usage:
    python -m fb_analyzer [--board URL] [--out DIR]

Writes report.md (human) and feedback.json (machine) to --out (default: data/).
"""

from __future__ import annotations

import argparse
import os
import sys

from fb_analyzer.fetch_board import fetch_board
from fb_analyzer.report import export_json, render_report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--board", default="https://feedback.featurebase.app/",
                    help="Public Featurebase board URL to analyze")
    ap.add_argument("--out", default="data", help="Output directory")
    args = ap.parse_args(argv)

    print(f"Fetching board: {args.board}")
    posts = fetch_board(args.board)
    if not posts:
        print("No posts found.", file=sys.stderr)
        return 1

    os.makedirs(args.out, exist_ok=True)
    report_path = os.path.join(args.out, "report.md")
    json_path = os.path.join(args.out, "feedback.json")
    with open(report_path, "w") as f:
        f.write(render_report(posts))
    with open(json_path, "w") as f:
        f.write(export_json(posts))

    total = sum(p.upvotes for p in posts)
    print(f"Analyzed {len(posts)} posts ({total} upvotes).")
    print(f"Report: {report_path}")
    print(f"Data:   {json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
