#!/usr/bin/env python3
"""専任レビュアーによるテスト検証・done遷移・承認ログ追記・直列git commitを実行するスクリプト."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.swarm import (  # noqa: E402
    INDEX_PATH,
    ISSUES_DIR,
    LOCK_PATH,
    REPO_ROOT,
    configure_stdio,
    ensure_label,
    file_lock,
    find_issue,
    get_ready_issues,
    load_index,
    parse_issue_id,
    save_index,
    sync_issue_markdown,
    utc_now_iso,
)

DEFAULT_TEST_CMD = "python -m unittest discover -s tests"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="テスト実行に全合格した in_review Issue を done へ遷移し直列 git commit を実行します。"
    )
    parser.add_argument("issue_id", help="Issue ID (例: 1, #1, 001)")
    parser.add_argument("--reviewer", required=True, help="承認する専任レビュアー名")
    parser.add_argument(
        "--test-cmd",
        default=DEFAULT_TEST_CMD,
        help=f"合格必須のテストコマンド (デフォルト: {DEFAULT_TEST_CMD!r})",
    )
    parser.add_argument(
        "--notes",
        default="",
        help="レビュー承認メモ（任意）",
    )
    parser.add_argument(
        "--allow-self-review",
        action="store_true",
        help="やむを得ない場合のみ実装者本人のレビューを許可（通常は非推奨）",
    )
    parser.add_argument(
        "--no-commit",
        action="store_true",
        help="git add / git commit をスキップ（テスト・検証用）",
    )
    parser.add_argument(
        "--index",
        type=Path,
        default=INDEX_PATH,
        help="index.json パス（テスト用オーバーライド）",
    )
    return parser


def _resolve_test_cmd(cmd: str) -> str:
    stripped = cmd.strip()
    if stripped == DEFAULT_TEST_CMD:
        return f'"{sys.executable}" -m unittest discover -s tests'
    if stripped.startswith("python "):
        return f'"{sys.executable}" ' + stripped[len("python ") :]
    return stripped


def _is_forbidden_secret_path(rel_path: str) -> bool:
    """ハードガードレール: コミット禁止のシークレット・秘密鍵パスか判定する."""
    normalized = rel_path.replace("\\", "/")
    parts = [p.lower() for p in PurePathParts(normalized)]
    name = parts[-1] if parts else ""

    if "secrets" in parts[:-1] or name == "secrets":
        return True
    if name in (".env", ".env.local"):
        return True
    if name.startswith(".env.") and name not in (".env.example", ".env.sample", ".env.template"):
        return True
    if name.endswith((".pem", ".key", ".p12", ".pfx")):
        return True
    return False


def PurePathParts(normalized_path: str) -> list[str]:
    return [part for part in normalized_path.split("/") if part and part != "."]


def _restore_file_bytes(path: Path, content: bytes) -> None:
    tmp_path = path.with_suffix(path.suffix + ".rollback.tmp")
    tmp_path.write_bytes(content)
    tmp_path.replace(path)


def _run_subprocess(cmd: str | list[str], cwd: Path, shell: bool = False) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=str(cwd),
        shell=shell,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
    )


def main(argv: list[str] | None = None) -> int:
    configure_stdio()
    args = build_parser().parse_args(argv)

    try:
        issue_id = parse_issue_id(args.issue_id)
    except ValueError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    reviewer = args.reviewer.strip()
    if not reviewer or any(ch.isspace() for ch in reviewer):
        print(f"[ERROR] --reviewer に空白は使用できません: {args.reviewer!r}", file=sys.stderr)
        return 1

    if not args.test_cmd or not args.test_cmd.strip():
        print(
            "[ERROR] --test-cmd は空にできません（テスト未実行での通過は禁止されています）。",
            file=sys.stderr,
        )
        return 1

    issues_dir = args.index.parent
    lock_path = issues_dir / LOCK_PATH.name

    with file_lock(lock_path=lock_path):
        index_data = load_index(args.index)
        issue = find_issue(index_data, issue_id)
        if issue is None:
            print(f"[ERROR] Issue #{issue_id} が見つかりません。", file=sys.stderr)
            return 1

        if issue.get("status") != "in_review":
            print(
                f"[ERROR] Issue #{issue_id} は in_review 状態ではありません (現在: {issue.get('status')})。先に complete.py を実行してください。",
                file=sys.stderr,
            )
            return 1

        claimed_by = issue.get("claimed_by")
        completed_by = issue.get("completed_by")
        is_self = (claimed_by and claimed_by == reviewer) or (completed_by and completed_by == reviewer)
        if is_self and not args.allow_self_review:
            actor = claimed_by if claimed_by == reviewer else completed_by
            print(
                f"[ERROR] Dedicated Reviewer 原則違反: 実装・完了報告者 `{actor}` 本人は land.py を実行できません。別レビュアーが承認してください。",
                file=sys.stderr,
            )
            return 1

        # テストコマンド実行（失敗時は状態更新・コミットを一切行わず exit 1）
        resolved_cmd = _resolve_test_cmd(args.test_cmd)
        if not resolved_cmd:
            print("[ERROR] 解決後のテストコマンドが空のため実行を拒否しました。", file=sys.stderr)
            return 1

        test_res = _run_subprocess(resolved_cmd, cwd=REPO_ROOT, shell=True)
        if test_res.returncode != 0:
            print(f"[REJECTED] テスト失敗のため Issue #{issue_id} の land を拒否しました。", file=sys.stderr)
            print(f"Command: {resolved_cmd}", file=sys.stderr)
            if test_res.stdout.strip():
                print("--- STDOUT ---", file=sys.stderr)
                print(test_res.stdout.strip(), file=sys.stderr)
            if test_res.stderr.strip():
                print("--- STDERR ---", file=sys.stderr)
                print(test_res.stderr.strip(), file=sys.stderr)
            return 1

        target_issues_dir = issues_dir if issues_dir.exists() else ISSUES_DIR
        md_path = target_issues_dir / str(issue["file"])
        if not md_path.exists():
            print(f"[ERROR] Issue Markdown が見つかりません: {md_path}", file=sys.stderr)
            return 1

        # コミット失敗時に完全ロールバックできるよう元内容を退避
        orig_index_bytes = args.index.read_bytes()
        orig_md_bytes = md_path.read_bytes()

        def rollback(unstage_all: bool = False) -> None:
            if unstage_all:
                _run_subprocess(["git", "reset"], cwd=REPO_ROOT)
            _restore_file_bytes(args.index, orig_index_bytes)
            _restore_file_bytes(md_path, orig_md_bytes)

        now = utc_now_iso()
        labels = [lbl for lbl in issue.get("labels", []) if lbl not in ("needs-review", "status:in_review")]
        labels = ensure_label(labels, "status:done")

        issue["status"] = "done"
        issue["labels"] = labels
        issue["reviewed_by"] = reviewer
        issue["landed_at"] = now
        issue["last_test_cmd"] = args.test_cmd.strip()
        issue["updated_at"] = now

        save_index(index_data, args.index)
        notes_line = f"\n  - Notes: {args.notes.strip()}" if args.notes.strip() else ""
        log_entry = (
            f"- `{now}` **APPROVED & LANDED** by `{reviewer}` (`status: done`)\n"
            f"  - Test Command: `{args.test_cmd.strip()}` -> PASS{notes_line}"
        )
        sync_issue_markdown(
            issue,
            issues_dir=target_issues_dir,
            append_log=log_entry,
        )

        commit_hash: str | None = None
        if not args.no_commit:
            # Git 状態確認・ステージング・シークレット誤コミット防止
            status_check = _run_subprocess(["git", "status", "--porcelain"], cwd=REPO_ROOT)
            if status_check.returncode != 0:
                rollback(unstage_all=False)
                print(f"[ERROR] git status 失敗（状態をロールバックしました）: {status_check.stderr}", file=sys.stderr)
                return 1

            add_res = _run_subprocess(["git", "add", "-A"], cwd=REPO_ROOT)
            if add_res.returncode != 0:
                rollback(unstage_all=True)
                print(f"[ERROR] git add 失敗（状態をロールバックしました）: {add_res.stderr}", file=sys.stderr)
                return 1

            staged_res = _run_subprocess(["git", "diff", "--cached", "--name-only"], cwd=REPO_ROOT)
            if staged_res.returncode != 0:
                rollback(unstage_all=True)
                print(f"[ERROR] git diff --cached 失敗（状態をロールバックしました）: {staged_res.stderr}", file=sys.stderr)
                return 1

            staged_files = [line.strip() for line in staged_res.stdout.splitlines() if line.strip()]
            forbidden = [f for f in staged_files if _is_forbidden_secret_path(f)]
            if forbidden:
                rollback(unstage_all=True)
                print(
                    f"[ERROR] ハードガードレール違反: シークレットファイルがステージされたためロールバックしました: {forbidden}",
                    file=sys.stderr,
                )
                return 1

            if staged_files:
                commit_msg = f"land(#{issue_id:03d}): {issue['title']} [reviewed-by: {reviewer}]"
                commit_res = _run_subprocess(["git", "commit", "-m", commit_msg], cwd=REPO_ROOT)
                if commit_res.returncode != 0:
                    rollback(unstage_all=True)
                    print(
                        f"[ERROR] git commit 失敗（状態をロールバックしました）: {commit_res.stderr}\n{commit_res.stdout}",
                        file=sys.stderr,
                    )
                    return 1
                rev_res = _run_subprocess(["git", "rev-parse", "--short", "HEAD"], cwd=REPO_ROOT)
                commit_hash = rev_res.stdout.strip() or None

        newly_ready = [
            {"id": item["id"], "priority": item["priority"], "title": item["title"]}
            for item in get_ready_issues(index_data)
        ]

    print(
        json.dumps(
            {
                "action": "landed",
                "issue_id": issue_id,
                "title": issue["title"],
                "reviewer": reviewer,
                "status": "done",
                "test_cmd": args.test_cmd.strip(),
                "commit": commit_hash,
                "ready_next": newly_ready,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
