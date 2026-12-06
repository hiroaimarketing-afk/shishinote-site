"""Swarm Playbook 準拠の共通ユーティリティ（Python 3.11 標準ライブラリのみ）."""

from __future__ import annotations

import contextlib
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

REPO_ROOT = Path(__file__).resolve().parents[2]
ISSUES_DIR = REPO_ROOT / "issues"
INDEX_PATH = ISSUES_DIR / "index.json"
LOCK_PATH = ISSUES_DIR / ".swarm.lock"

PRIORITY_ORDER: dict[str, int] = {"P0": 0, "P1": 1, "P2": 2}
VALID_PRIORITIES = tuple(PRIORITY_ORDER.keys())
VALID_STATUSES = ("open", "in_progress", "in_review", "done")


def configure_stdio() -> None:
    """Windows PowerShell 5.1 環境でも UTF-8 出力が文字化けしないよう調整する."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except OSError:
                pass


def utc_now_iso() -> str:
    """ISO-8601 UTC タイムスタンプ文字列を返す."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_issue_id(raw: str | int) -> int:
    """Issue ID 指定（1, #1, 001 等）を正の整数へ変換する."""
    if isinstance(raw, int):
        if raw <= 0:
            raise ValueError(f"Issue ID は正の整数である必要があります: {raw}")
        return raw
    cleaned = str(raw).strip().lstrip("#")
    if not cleaned.isdigit():
        raise ValueError(f"不正な Issue ID 形式です: {raw!r}")
    value = int(cleaned)
    if value <= 0:
        raise ValueError(f"Issue ID は正の整数である必要があります: {raw!r}")
    return value


def normalize_area_label(owner: str) -> str:
    """担当エリア文字列を `area:*` ラベル形式へ正規化する."""
    cleaned = owner.strip()
    if not cleaned:
        raise ValueError("owner / area は空にできません。")
    return cleaned if cleaned.startswith("area:") else f"area:{cleaned}"


@contextlib.contextmanager
def file_lock(
    lock_path: Path = LOCK_PATH,
    timeout_sec: float = 10.0,
    stale_sec: float = 120.0,
) -> Iterator[None]:
    """O_CREAT | O_EXCL によるクロスプラットフォーム原子ファイルロック."""
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.monotonic() + timeout_sec
    fd: int | None = None

    while True:
        try:
            fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            payload = f"pid={os.getpid()} acquired_at={utc_now_iso()}\n".encode("utf-8")
            os.write(fd, payload)
            os.close(fd)
            fd = None
            break
        except FileExistsError:
            try:
                age = time.time() - lock_path.stat().st_mtime
                if age > stale_sec:
                    lock_path.unlink(missing_ok=True)
                    continue
            except FileNotFoundError:
                continue
            if time.monotonic() >= deadline:
                raise TimeoutError(
                    f"ロック取得がタイムアウトしました ({timeout_sec}秒): {lock_path}"
                )
            time.sleep(0.05)

    try:
        yield
    finally:
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass
        try:
            lock_path.unlink(missing_ok=True)
        except OSError:
            pass


def load_index(index_path: Path = INDEX_PATH) -> dict[str, Any]:
    """issues/index.json を読み込む."""
    if not index_path.exists():
        raise FileNotFoundError(f"Issue インデックスが見つかりません: {index_path}")
    with index_path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict) or "issues" not in data:
        raise ValueError(f"index.json の形式が不正です: {index_path}")
    return data


def save_index(data: dict[str, Any], index_path: Path = INDEX_PATH) -> None:
    """issues/index.json を一時ファイル経由で原子的に保存する."""
    data["updated_at"] = utc_now_iso()
    index_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = index_path.with_suffix(".json.tmp")
    with tmp_path.open("w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    os.replace(tmp_path, index_path)


def find_issue(index_data: dict[str, Any], issue_id: int) -> dict[str, Any] | None:
    """ID から Issue レコードを検索する."""
    for item in index_data.get("issues", []):
        if int(item["id"]) == issue_id:
            return item
    return None


def is_claimed(issue: dict[str, Any]) -> bool:
    """Issue が誰かに Claim 済みか判定する."""
    if issue.get("claimed_by"):
        return True
    return any(str(lbl).startswith("claimed:") for lbl in issue.get("labels", []))


def unresolved_blockers(issue: dict[str, Any], by_id: dict[int, dict[str, Any]]) -> list[int]:
    """未完了（done 以外）の依存 Issue ID 一覧を返す."""
    pending: list[int] = []
    for dep_id in issue.get("blocked_by", []):
        dep_num = int(dep_id)
        dep = by_id.get(dep_num)
        if dep is None or dep.get("status") != "done":
            pending.append(dep_num)
    return pending


def get_ready_issues(
    index_data: dict[str, Any],
    area: str | None = None,
) -> list[dict[str, Any]]:
    """open かつ未claim かつ全 blocked_by が done の Issue を P0 > P1 > P2 順に返す."""
    issues = index_data.get("issues", [])
    by_id = {int(item["id"]): item for item in issues}
    area_filter = normalize_area_label(area) if area else None

    ready: list[dict[str, Any]] = []
    for item in issues:
        if item.get("status") != "open":
            continue
        if is_claimed(item):
            continue
        if unresolved_blockers(item, by_id):
            continue
        if area_filter and area_filter not in item.get("labels", []):
            continue
        ready.append(item)

    ready.sort(key=lambda x: (PRIORITY_ORDER.get(str(x.get("priority", "P2")), 99), int(x["id"])))
    return ready


def ensure_label(labels: list[str], label: str) -> list[str]:
    """重複なしでラベルを追加する."""
    if label not in labels:
        labels.append(label)
    return labels


def remove_labels_with_prefix(labels: list[str], prefix: str) -> list[str]:
    """指定プレフィックスを持つラベルを削除する."""
    return [lbl for lbl in labels if not lbl.startswith(prefix)]


def sync_issue_markdown(
    issue: dict[str, Any],
    issues_dir: Path = ISSUES_DIR,
    append_log: str | None = None,
) -> Path:
    """Issue Markdown のメタデータ行と Activity Log を更新する."""
    md_path = issues_dir / str(issue["file"])
    if not md_path.exists():
        raise FileNotFoundError(f"Issue Markdown が見つかりません: {md_path}")

    text = md_path.read_text(encoding="utf-8")

    claimed_display = issue.get("claimed_by") or "unassigned"
    labels_display = ", ".join(f"`{lbl}`" for lbl in issue.get("labels", []))
    blocked_display = (
        ", ".join(f"#{b}" for b in issue.get("blocked_by", []))
        if issue.get("blocked_by")
        else "None"
    )
    updated_at = issue.get("updated_at") or utc_now_iso()

    replacements = {
        r"^- \*\*Status\*\*:.*$": f"- **Status**: `{issue['status']}`",
        r"^- \*\*Priority\*\*:.*$": f"- **Priority**: `{issue['priority']}`",
        r"^- \*\*Claimed By\*\*:.*$": f"- **Claimed By**: `{claimed_display}`",
        r"^- \*\*Labels\*\*:.*$": f"- **Labels**: {labels_display}",
        r"^- \*\*Blocked By\*\*:.*$": f"- **Blocked By**: {blocked_display}",
        r"^- \*\*Updated At\*\*:.*$": f"- **Updated At**: `{updated_at}`",
    }

    for pattern, repl in replacements.items():
        text, _ = re.subn(pattern, repl, text, count=1, flags=re.MULTILINE)

    if append_log:
        if "## Activity Log" not in text:
            text = text.rstrip() + "\n\n## Activity Log\n"
        text = text.rstrip() + "\n" + append_log.strip() + "\n"

    tmp_path = md_path.with_suffix(".md.tmp")
    with tmp_path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    os.replace(tmp_path, md_path)
    return md_path


def format_issues_table(issues: list[dict[str, Any]], all_by_id: dict[int, dict[str, Any]]) -> str:
    """Issue 一覧を人間が読みやすいテーブル文字列へ整形する."""
    if not issues:
        return "(該当する Issue はありません)"

    headers = ("ID", "Prio", "Status", "Area", "Claimed", "BlockedBy", "Title")
    rows: list[tuple[str, ...]] = []
    for item in issues:
        area = next((l for l in item.get("labels", []) if l.startswith("area:")), "-")
        claimed = str(item.get("claimed_by") or "-")
        pending = unresolved_blockers(item, all_by_id)
        if pending:
            blocked_str = ",".join(f"#{b}*" for b in pending)
        elif item.get("blocked_by"):
            blocked_str = ",".join(f"#{b}(done)" for b in item["blocked_by"])
        else:
            blocked_str = "-"
        rows.append(
            (
                f"#{int(item['id']):03d}",
                str(item.get("priority", "-")),
                str(item.get("status", "-")),
                area,
                claimed,
                blocked_str,
                str(item.get("title", "")),
            )
        )

    widths = [
        max(len(headers[i]), *(len(r[i]) for r in rows))
        for i in range(len(headers) - 1)
    ]

    def fmt_row(cols: tuple[str, ...]) -> str:
        padded = [cols[i].ljust(widths[i]) for i in range(len(widths))]
        padded.append(cols[-1])
        return " | ".join(padded)

    sep = "-+-".join("-" * w for w in widths) + "-+-" + "-" * 24
    lines = [fmt_row(headers), sep]
    lines.extend(fmt_row(r) for r in rows)
    return "\n".join(lines)
