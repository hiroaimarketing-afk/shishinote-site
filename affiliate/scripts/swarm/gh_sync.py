#!/usr/bin/env python3
"""issues/ のローカルバックログとラベルを GitHub Issues へ同期するスクリプト (--dry-run対応)."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.swarm import (  # noqa: E402
    INDEX_PATH,
    ISSUES_DIR,
    LOCK_PATH,
    REPO_ROOT,
    configure_stdio,
    file_lock,
    find_issue,
    load_index,
    save_index,
)

LABEL_STYLES: dict[str, tuple[str, str]] = {
    "P0": ("B60205", "最優先タスク（ブロッカー・必須基盤）"),
    "P1": ("D93F0B", "高優先タスク"),
    "P2": ("FBCA04", "通常優先タスク"),
    "area:infra": ("0E8A16", "基盤・仕様・設定・Swarmスクリプト"),
    "area:core": ("1D76DB", "コアパイプライン・コンプラ・外部API連携"),
    "area:web-lp": ("5319E7", "比較LP・管理ダッシュボード・Phase1実行キット"),
    "area:qa": ("006B75", "専任レビュー・テスト・監査・最終統合"),
    "needs-review": ("FBCA04", "専任レビュー待ち"),
    "status:done": ("0E8A16", "レビュー承認・テスト合格・完了"),
}


def _label_meta(label: str) -> tuple[str, str]:
    if label in LABEL_STYLES:
        return LABEL_STYLES[label]
    if label.startswith("claimed:"):
        worker = label.split(":", 1)[1]
        return ("C2E0C6", f"ワーカー {worker} が作業中")
    return ("EDEDED", f"Swarm管理ラベル: {label}")


def _collect_all_labels(issues: list[dict[str, Any]]) -> list[str]:
    seen: list[str] = list(LABEL_STYLES.keys())
    for item in issues:
        for lbl in item.get("labels", []):
            if lbl not in seen:
                seen.append(lbl)
    return seen


def _gh_title(issue: dict[str, Any]) -> str:
    return f"[#{int(issue['id']):03d}] {issue['title']}"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="issues/ 配下のローカル Issue とラベルを GitHub Issues (gh CLI) に同期します。"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="gh CLI を実行せず、同期予定のラベル・Issue・コマンド一覧を表示して終了します。",
    )
    parser.add_argument(
        "--repo",
        default=os.environ.get("GITHUB_REPO", "").strip() or None,
        help="対象 GitHub リポジトリ (owner/repo)。省略時は環境変数 GITHUB_REPO または現在の git remote を使用。",
    )
    parser.add_argument(
        "--index",
        type=Path,
        default=INDEX_PATH,
        help="index.json パス（テスト用オーバーライド）",
    )
    return parser


def _run_gh(args_list: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["gh", *args_list],
        cwd=str(REPO_ROOT),
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
    )


def main(argv: list[str] | None = None) -> int:
    configure_stdio()
    args = build_parser().parse_args(argv)

    index_data = load_index(args.index)
    issues = index_data.get("issues", [])
    issues_dir = args.index.parent if args.index.parent.exists() else ISSUES_DIR
    all_labels = _collect_all_labels(issues)
    repo_flag = ["--repo", args.repo] if args.repo else []

    plan_labels = []
    for lbl in all_labels:
        color, desc = _label_meta(lbl)
        cmd = ["gh", "label", "create", lbl, "--color", color, "--description", desc, "--force", *repo_flag]
        plan_labels.append({"name": lbl, "color": color, "description": desc, "command": cmd})

    plan_issues = []
    for issue in issues:
        md_path = issues_dir / str(issue["file"])
        title = _gh_title(issue)
        labels = list(issue.get("labels", []))
        gh_num = issue.get("github_issue_number")
        if gh_num:
            cmd = [
                "gh",
                "issue",
                "edit",
                str(gh_num),
                "--title",
                title,
                "--body-file",
                str(md_path),
                *repo_flag,
            ]
            for lbl in labels:
                cmd.extend(["--add-label", lbl])
            action = "update"
        else:
            cmd = [
                "gh",
                "issue",
                "create",
                "--title",
                title,
                "--body-file",
                str(md_path),
                *repo_flag,
            ]
            for lbl in labels:
                cmd.extend(["--label", lbl])
            action = "create"

        close_cmd = (
            ["gh", "issue", "close", str(gh_num or "<created_number>"), *repo_flag]
            if issue.get("status") == "done"
            else None
        )
        plan_issues.append(
            {
                "local_id": issue["id"],
                "action": action,
                "title": title,
                "status": issue.get("status"),
                "labels": labels,
                "body_file": str(md_path),
                "command": cmd,
                "close_command": close_cmd,
            }
        )

    if args.dry_run:
        print(
            json.dumps(
                {
                    "mode": "dry_run",
                    "gh_cli_installed": shutil.which("gh") is not None,
                    "repo": args.repo or "(default git remote)",
                    "label_count": len(plan_labels),
                    "issue_count": len(plan_issues),
                    "labels": plan_labels,
                    "issues": plan_issues,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    if shutil.which("gh") is None:
        print(
            "[ERROR] GitHub CLI (`gh`) がインストールされていません。\n"
            "  1. https://cli.github.com/ から gh CLI をインストール\n"
            "  2. `gh auth login` でログイン\n"
            "  3. `python scripts/swarm/gh_sync.py --repo <owner>/<repo>` を再実行\n"
            "※ 確認のみの場合は `--dry-run` を付けて実行してください。",
            file=sys.stderr,
        )
        return 1

    auth_res = _run_gh(["auth", "status"])
    if auth_res.returncode != 0:
        print(
            "[ERROR] `gh auth status` に失敗しました。先に `gh auth login` を完了してください。\n"
            f"{auth_res.stderr.strip()}",
            file=sys.stderr,
        )
        return 1

    # ラベル同期
    for entry in plan_labels:
        res = _run_gh(entry["command"][1:])
        if res.returncode != 0:
            print(f"[WARN] ラベル作成失敗 ({entry['name']}): {res.stderr.strip()}", file=sys.stderr)

    # 既存 GitHub Issues を取得して冪等に紐付け
    list_res = _run_gh(["issue", "list", "--state", "all", "--limit", "200", "--json", "number,title", *repo_flag])
    existing_by_prefix: dict[str, int] = {}
    if list_res.returncode == 0 and list_res.stdout.strip():
        for gh_item in json.loads(list_res.stdout):
            t = str(gh_item.get("title", ""))
            if t.startswith("[#") and "]" in t:
                existing_by_prefix[t.split("]", 1)[0] + "]"] = int(gh_item["number"])

    synced = 0
    gh_num_updates: dict[int, int] = {}
    for issue in issues:
        prefix = f"[#{int(issue['id']):03d}]"
        md_path = issues_dir / str(issue["file"])
        title = _gh_title(issue)
        labels = list(issue.get("labels", []))
        gh_num = issue.get("github_issue_number") or existing_by_prefix.get(prefix)

        if gh_num:
            cmd = ["issue", "edit", str(gh_num), "--title", title, "--body-file", str(md_path), *repo_flag]
            for lbl in labels:
                cmd.extend(["--add-label", lbl])
            res = _run_gh(cmd)
            if res.returncode != 0:
                print(f"[ERROR] Issue #{issue['id']} 更新失敗: {res.stderr.strip()}", file=sys.stderr)
                return 1
            gh_num_updates[int(issue["id"])] = int(gh_num)
        else:
            cmd = ["issue", "create", "--title", title, "--body-file", str(md_path), *repo_flag]
            for lbl in labels:
                cmd.extend(["--label", lbl])
            res = _run_gh(cmd)
            if res.returncode != 0:
                print(f"[ERROR] Issue #{issue['id']} 作成失敗: {res.stderr.strip()}", file=sys.stderr)
                return 1
            url = res.stdout.strip().splitlines()[-1] if res.stdout.strip() else ""
            if "/" in url and url.rsplit("/", 1)[-1].isdigit():
                gh_num_updates[int(issue["id"])] = int(url.rsplit("/", 1)[-1])

        resolved_gh_num = gh_num_updates.get(int(issue["id"])) or issue.get("github_issue_number")
        if issue.get("status") == "done" and resolved_gh_num:
            _run_gh(["issue", "close", str(resolved_gh_num), *repo_flag])
        synced += 1

    lock_path = args.index.parent / LOCK_PATH.name
    with file_lock(lock_path=lock_path):
        latest_index = load_index(args.index)
        for local_id, gh_number in gh_num_updates.items():
            target_issue = find_issue(latest_index, local_id)
            if target_issue is not None:
                target_issue["github_issue_number"] = gh_number
        save_index(latest_index, args.index)
    print(json.dumps({"mode": "synced", "synced_issues": synced}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
