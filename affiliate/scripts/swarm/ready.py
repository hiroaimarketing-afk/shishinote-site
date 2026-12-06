#!/usr/bin/env python3
"""着手可能な Issue を優先度順 (P0 > P1 > P2) に抽出して表示するスクリプト."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.swarm import (  # noqa: E402
    INDEX_PATH,
    PRIORITY_ORDER,
    configure_stdio,
    format_issues_table,
    get_ready_issues,
    load_index,
    normalize_area_label,
    unresolved_blockers,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="issues/index.json から着手可能な Issue を P0 > P1 > P2 順に表示します。"
    )
    parser.add_argument(
        "--format",
        choices=("table", "json"),
        default="table",
        help="出力形式 (table または json)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="--format json の短縮指定",
    )
    parser.add_argument(
        "--area",
        default=None,
        help="担当エリアで絞り込み (例: area:core または core)",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="ブロック中・作業中・完了済みを含む全 Issue を表示",
    )
    parser.add_argument(
        "--index",
        type=Path,
        default=INDEX_PATH,
        help="index.json パス（テスト用オーバーライド）",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    configure_stdio()
    args = build_parser().parse_args(argv)
    output_format = "json" if args.json else args.format

    index_data = load_index(args.index)
    all_issues = index_data.get("issues", [])
    by_id = {int(item["id"]): item for item in all_issues}

    if args.all:
        area_filter = normalize_area_label(args.area) if args.area else None
        selected = [
            item
            for item in all_issues
            if not area_filter or area_filter in item.get("labels", [])
        ]
        selected.sort(
            key=lambda x: (PRIORITY_ORDER.get(str(x.get("priority", "P2")), 99), int(x["id"]))
        )
    else:
        selected = get_ready_issues(index_data, area=args.area)

    if output_format == "json":
        enriched = []
        for item in selected:
            copy_item = dict(item)
            copy_item["unresolved_blockers"] = unresolved_blockers(item, by_id)
            enriched.append(copy_item)
        print(
            json.dumps(
                {
                    "mode": "all" if args.all else "ready",
                    "count": len(enriched),
                    "issues": enriched,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        mode_label = "ALL ISSUES" if args.all else "READY ISSUES (open / unclaimed / unblocked)"
        print(f"=== {mode_label} ({len(selected)}) ===")
        print(format_issues_table(selected, by_id))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
