#!/usr/bin/env python3
"""ファイルロックを用いて Issue を排他的に Claim (in_progress) するスクリプト."""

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
    is_claimed,
    load_index,
    parse_issue_id,
    remove_labels_with_prefix,
    save_index,
    sync_issue_markdown,
    unresolved_blockers,
    utc_now_iso,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="指定した Issue を排他的に Claim し status=in_progress へ遷移させます。"
    )
    parser.add_argument("issue_id", help="Issue ID (例: 1, #1, 001)")
    parser.add_argument("worker_name", help="着手するワーカー名 (例: ops-infra, core-dev)")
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

    issues_dir = args.index.parent
    lock_path = issues_dir / LOCK_PATH.name

    with file_lock(lock_path=lock_path):
        index_data = load_index(args.index)
        issue = find_issue(index_data, issue_id)
        if issue is None:
            print(f"[ERROR] Issue #{issue_id} が見つかりません。", file=sys.stderr)
            return 1

        if is_claimed(issue):
            print(
                f"[ERROR] Issue #{issue_id} は既に Claim 済みです (claimed_by={issue.get('claimed_by')}, status={issue.get('status')})。",
                file=sys.stderr,
            )
            return 1

        if issue.get("status") != "open":
            print(
                f"[ERROR] Issue #{issue_id} は open 状態ではありません (現在: {issue.get('status')})。",
                file=sys.stderr,
            )
            return 1

        by_id = {int(item["id"]): item for item in index_data.get("issues", [])}
        pending = unresolved_blockers(issue, by_id)
        if pending:
            blockers_str = ", ".join(f"#{b}" for b in pending)
            print(
                f"[ERROR] Issue #{issue_id} は未完了の依存 Issue によりブロックされています: {blockers_str}",
                file=sys.stderr,
            )
            return 1

        now = utc_now_iso()
        labels = list(issue.get("labels", []))
        labels = remove_labels_with_prefix(labels, "claimed:")
        labels = ensure_label(labels, f"claimed:{worker}")

        issue["status"] = "in_progress"
        issue["claimed_by"] = worker
        issue["labels"] = labels
        issue["claimed_at"] = now
        issue["updated_at"] = now

        save_index(index_data, args.index)
        sync_issue_markdown(
            issue,
            issues_dir=issues_dir if issues_dir.exists() else ISSUES_DIR,
            append_log=f"- `{now}` **CLAIMED** by `{worker}` (`status: in_progress`)",
        )

    print(
        json.dumps(
            {
                "action": "claimed",
                "issue_id": issue_id,
                "title": issue["title"],
                "worker": worker,
                "status": issue["status"],
                "labels": issue["labels"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
