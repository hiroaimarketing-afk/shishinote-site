#!/usr/bin/env python3
"""新規 Issue を自動採番して issues/ に作成・index.json へ登録するスクリプト."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.swarm import (  # noqa: E402
    INDEX_PATH,
    ISSUES_DIR,
    LOCK_PATH,
    VALID_PRIORITIES,
    configure_stdio,
    file_lock,
    load_index,
    normalize_area_label,
    parse_issue_id,
    save_index,
    utc_now_iso,
)


def _make_slug(title: str, explicit_slug: str | None) -> str:
    source = explicit_slug or title
    ascii_only = re.sub(r"[^a-zA-Z0-9]+", "_", source).strip("_").lower()
    if ascii_only:
        return ascii_only[:40].strip("_")
    return "task"


def _parse_blocked_by(raw_values: list[str] | None) -> list[int]:
    if not raw_values:
        return []
    result: list[int] = []
    for raw in raw_values:
        for token in re.split(r"[,\s]+", raw.strip()):
            if not token:
                continue
            dep_id = parse_issue_id(token)
            if dep_id not in result:
                result.append(dep_id)
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="新規 Issue を自動採番し issues/NNN_*.md および issues/index.json に追加します。"
    )
    parser.add_argument("--title", required=True, help="Issue タイトル")
    parser.add_argument(
        "--priority",
        required=True,
        choices=VALID_PRIORITIES,
        help="優先度 (P0 / P1 / P2)",
    )
    parser.add_argument(
        "--owner",
        required=True,
        help="担当エリア (例: area:core, area:web-lp, area:qa, area:infra)",
    )
    parser.add_argument("--body", required=True, help="Issue 本文（課題・再現手順・要件等）")
    parser.add_argument(
        "--blocked-by",
        action="append",
        default=[],
        help="依存 Issue ID（カンマ区切りまたは複数回指定可。例: --blocked-by 2,3）",
    )
    parser.add_argument(
        "--labels",
        default="",
        help="追加ラベル（カンマ区切り。例: bug,compliance）",
    )
    parser.add_argument(
        "--slug",
        default=None,
        help="ファイル名用ASCIIスラッグ（省略時はタイトルから自動生成）",
    )
    parser.add_argument(
        "--created-by",
        default="swarm-agent",
        help="起票者名",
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

    try:
        area_label = normalize_area_label(args.owner)
        blocked_by = _parse_blocked_by(args.blocked_by)
    except ValueError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    extra_labels = [lbl.strip() for lbl in args.labels.split(",") if lbl.strip()]
    issues_dir = args.index.parent
    lock_path = issues_dir / LOCK_PATH.name

    with file_lock(lock_path=lock_path):
        index_data = load_index(args.index)
        existing_issues = index_data.get("issues", [])
        existing_ids = {int(item["id"]) for item in existing_issues}

        missing_deps = [dep for dep in blocked_by if dep not in existing_ids]
        if missing_deps:
            missing_str = ", ".join(f"#{d}" for d in missing_deps)
            print(f"[ERROR] 指定された blocked_by Issue が存在しません: {missing_str}", file=sys.stderr)
            return 1

        next_id = max(existing_ids, default=0) + 1
        slug = _make_slug(args.title, args.slug)
        filename = f"{next_id:03d}_{slug}.md"
        now = utc_now_iso()

        labels: list[str] = []
        for lbl in [args.priority, area_label, *extra_labels]:
            if lbl not in labels:
                labels.append(lbl)

        record = {
            "id": next_id,
            "file": filename,
            "title": args.title.strip(),
            "priority": args.priority,
            "status": "open",
            "area": area_label,
            "labels": labels,
            "blocked_by": blocked_by,
            "claimed_by": None,
            "created_by": args.created_by,
            "created_at": now,
            "updated_at": now,
        }

        blocked_display = ", ".join(f"#{b}" for b in blocked_by) if blocked_by else "None"
        labels_display = ", ".join(f"`{lbl}`" for lbl in labels)
        md_content = (
            f"# #{next_id:03d} {record['title']}\n\n"
            f"- **ID**: `#{next_id:03d}`\n"
            f"- **Status**: `open`\n"
            f"- **Priority**: `{args.priority}`\n"
            f"- **Claimed By**: `unassigned`\n"
            f"- **Labels**: {labels_display}\n"
            f"- **Blocked By**: {blocked_display}\n"
            f"- **Created By**: `{args.created_by}`\n"
            f"- **Updated At**: `{now}`\n\n"
            f"## Description\n\n"
            f"{args.body.strip()}\n\n"
            f"## Activity Log\n"
            f"- `{now}` **CREATED** by `{args.created_by}`\n"
        )

        target_dir = issues_dir if issues_dir.exists() else ISSUES_DIR
        target_dir.mkdir(parents=True, exist_ok=True)
        md_path = target_dir / filename
        md_path.write_text(md_content, encoding="utf-8", newline="\n")

        existing_issues.append(record)
        index_data["next_id"] = next_id + 1
        save_index(index_data, args.index)

    print(
        json.dumps(
            {
                "action": "created",
                "issue_id": next_id,
                "file": str(md_path),
                "title": record["title"],
                "priority": record["priority"],
                "labels": record["labels"],
                "blocked_by": record["blocked_by"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
