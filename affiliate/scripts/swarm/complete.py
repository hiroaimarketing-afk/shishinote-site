#!/usr/bin/env python3
"""作業完了した Issue を in_review へ遷移させ、完了サマリーを記録するスクリプト."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.swarm import (  # noqa: E402
    INDEX_PATH,
    ISSUES_DIR,
    LOCK_PATH,
    configure_stdio,
    ensure_label,
    file_lock,
    find_issue,
    load_index,
    parse_issue_id,
    save_index,
    sync_issue_markdown,
    utc_now_iso,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="担当中の Issue を in_review へ遷移させ、レビュー待ち状態にします。"
    )
    parser.add_argument("issue_id", help="Issue ID (例: 1, #1, 001)")
    parser.add_argument("worker_name", help="完了を報告するワーカー名")
    parser.add_argument("--summary", required=True, help="完了サマリー（実装内容・テスト結果等）")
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
        issue_id = parse_issue_id(args.issue_id)
    except ValueError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    worker = args.worker_name.strip()
    if not worker or any(ch.isspace() for ch in worker):
        print(f"[ERROR] worker_name に空白は使用できません: {args.worker_name!r}", file=sys.stderr)
        return 1

    summary = args.summary.strip()
    if not summary:
        print("[ERROR] --summary は空にできません。", file=sys.stderr)
        return 1

    issues_dir = args.index.parent
    lock_path = issues_dir / LOCK_PATH.name

    with file_lock(lock_path=lock_path):
        index_data = load_index(args.index)
        issue = find_issue(index_data, issue_id)
        if issue is None:
            print(f"[ERROR] Issue #{issue_id} が見つかりません。", file=sys.stderr)
            return 1

        if issue.get("status") != "in_progress":
            print(
                f"[ERROR] Issue #{issue_id} は in_progress 状態ではありません (現在: {issue.get('status')})。",
                file=sys.stderr,
            )
            return 1

        claimed_by = issue.get("claimed_by")
        if claimed_by and claimed_by != worker:
            print(
                f"[ERROR] Issue #{issue_id} の担当は `{claimed_by}` です（指定された `{worker}` では完了できません）。",
                file=sys.stderr,
            )
            return 1

        now = utc_now_iso()
        labels = list(issue.get("labels", []))
        labels = ensure_label(labels, "needs-review")

        issue["status"] = "in_review"
        issue["labels"] = labels
        issue["completed_by"] = worker
        issue["completed_at"] = now
        issue["completion_summary"] = summary
        issue["updated_at"] = now

        save_index(index_data, args.index)
        log_entry = (
            f"- `{now}` **COMPLETED -> IN_REVIEW** by `{worker}`\n"
            f"  - Summary: {summary}"
        )
        sync_issue_markdown(
            issue,
            issues_dir=issues_dir if issues_dir.exists() else ISSUES_DIR,
            append_log=log_entry,
        )

    print(
        json.dumps(
            {
                "action": "completed_for_review",
                "issue_id": issue_id,
                "title": issue["title"],
                "worker": worker,
                "status": issue["status"],
                "labels": issue["labels"],
                "summary": summary,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
