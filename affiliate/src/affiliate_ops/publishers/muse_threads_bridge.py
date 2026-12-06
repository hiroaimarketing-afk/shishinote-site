"""Meta Muse × Threads 統一ブリッジ (src/affiliate_ops/publishers/muse_threads_bridge.py).

Meta社のパーソナルAIエージェント「Meta Muse」経由で Threads と安全に接続する2層＋公式API設計:
  1. queue モード（デフォルト・人間承認連携）:
     - 承認済み＆コンプラ合格済み Threads 投稿を Meta Muse へそのまま渡せる
       構造化ハンドオフパッケージ（data/muse_queue/handoff_<queue_id>.json / .md）および
       統合キュー（data/muse_queue.json）として出力・状態管理（queued / handed_to_muse / dispatched / published / failed）。
     - 週次インサイト分析依頼プロンプト＆壁打ちプロンプト生成も提供。
  2. mcp / webhook モード:
     - Meta Muse 向け MCP ツールスキーマ定義を出力。
     - META_MUSE_WEBHOOK_URL 設定時は HMAC-SHA256 署名（X-Muse-Signature）付きで POST 送信
       （未設定または DRY_RUN=true 時はペイロード検証ドライラン）。
  3. threads_api モード（Threads 公式API 2段階コンテナ方式）:
     - Step 1: POST https://graph.threads.net/v1.0/{user_id}/threads (media_type=TEXT, text, access_token)
     - Step 2: POST https://graph.threads.net/v1.0/{user_id}/threads_publish (creation_id, access_token)
     - THREADS_ACCESS_TOKEN / THREADS_USER_ID 未設定または DRY_RUN=true 時はペイロード検証ドライラン。
"""

from __future__ import annotations

import hashlib
import hmac
import json
import re
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode

from ..config_loader import AppConfig, mask_secret, read_json_utf8, write_json_utf8
from ..models import PostDraft, utc_now_iso
from ..utm import build_post_utm_url
from .x_publisher import BodyUrlForbiddenError, PublishBlockedError

ALLOWED_BRIDGE_MODES = frozenset({"queue", "mcp", "webhook", "threads_api"})
ALLOWED_QUEUE_STATUSES = frozenset({"queued", "handed_to_muse", "dispatched", "published", "failed"})
_URL_RE = re.compile(r"https?://[^\s\u3000\"'<>]+", re.IGNORECASE)
THREADS_GRAPH_BASE = "https://graph.threads.net/v1.0"

HttpOpener = Callable[[urllib.request.Request, float], tuple[int, str]]


def _default_http_opener(req: urllib.request.Request, timeout: float) -> tuple[int, str]:
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        status = int(getattr(resp, "status", 200))
        body = resp.read().decode("utf-8", errors="replace")
        return status, body


def compute_webhook_signature(secret: str, raw_body: bytes) -> str:
    """Meta Muse Webhook 用の HMAC-SHA256 署名 (sha256=<hex>) を算出する."""
    digest = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return f"sha256={digest}"


def build_mcp_tool_schema() -> dict[str, Any]:
    """Meta Muse（MCPクライアント）向けツールスキーマ定義を返す."""
    return {
        "schema_version": "1.0.0",
        "server": "sns-affiliate-ops-meta-muse-bridge",
        "protocol": "mcp-jsonrpc-2.0",
        "guardrails": {
            "require_compliance_passed": True,
            "require_human_approval": True,
            "allow_body_direct_links": False,
        },
        "tools": [
            {
                "name": "list_muse_queue",
                "aliases": ["muse.threads.list_approved_queue"],
                "description": "コンプライアンス合格かつHuman-Approval承認済みのThreads投稿キュー一覧を取得する。",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "status": {
                            "type": "string",
                            "enum": sorted(ALLOWED_QUEUE_STATUSES),
                        },
                        "limit": {"type": "integer", "minimum": 1, "maximum": 50, "default": 20},
                    },
                },
            },
            {
                "name": "get_muse_prompt_pack",
                "description": "指定 queue_id の Meta Muse 向け構造化ハンドオフプロンプト（JSON + Markdown）を取得する。",
                "inputSchema": {
                    "type": "object",
                    "required": ["queue_id"],
                    "properties": {
                        "queue_id": {"type": "string"},
                        "mark_handed": {"type": "boolean", "default": False},
                    },
                },
            },
            {
                "name": "mark_threads_published",
                "aliases": ["muse.threads.publish_item"],
                "description": "承認済みキューアイテムの Threads 公開完了ステータスと公開URLを記録する。",
                "inputSchema": {
                    "type": "object",
                    "required": ["queue_id"],
                    "properties": {
                        "queue_id": {"type": "string"},
                        "published_url": {"type": "string"},
                        "notes": {"type": "string"},
                    },
                },
            },
            {
                "name": "ingest_threads_insights",
                "aliases": ["muse.threads.report_metrics"],
                "description": "Meta Muse から取得した Threads インサイト指標を分析ストアへ取り込む。",
                "inputSchema": {
                    "type": "object",
                    "required": ["queue_id", "impressions"],
                    "properties": {
                        "queue_id": {"type": "string"},
                        "post_id": {"type": "string"},
                        "impressions": {"type": "integer", "minimum": 0},
                        "profile_visits": {"type": "integer", "minimum": 0, "default": 0},
                        "replies": {"type": "integer", "minimum": 0, "default": 0},
                        "likes": {"type": "integer", "minimum": 0, "default": 0},
                        "reposts": {"type": "integer", "minimum": 0, "default": 0},
                        "notes": {"type": "string", "default": ""},
                    },
                },
            },
        ],
    }


def build_weekly_insight_prompt(
    profile_display_name: str,
    kpi_summary: dict[str, Any] | None = None,
) -> str:
    """Meta Muse へ週次インサイト分析を依頼するための構造化プロンプトを生成する."""
    metrics_json = json.dumps(kpi_summary or {}, ensure_ascii=False, indent=2)
    return "\n".join(
        [
            "【Meta Muse 週次Threadsインサイト分析依頼】",
            f"- 対象ジャンル: {profile_display_name}",
            "- 依頼内容:",
            "  1. 直近7日間の Threads 投稿（朝/昼/夜）について、インプレッション・返信数・プロフィール遷移率を比較分析してください。",
            "  2. 冒頭フック4型（損失回避 / 具体数値 / 常識否定 / ターゲット名指し）のうち、最も共感・返信が伸びた切り口を上位2つ抽出してください。",
            "  3. 薬機法・景品表示法・医療広告ガイドライン・ステマ規制（PR表記・デメリット併記）を厳守したまま、翌週の会話調ネタ案を3本提案してください。",
            "- 直近KPIサマリー:",
            metrics_json,
        ]
    )


def build_brainstorm_prompt(
    profile_display_name: str,
    pain_themes: list[str],
) -> str:
    """Meta Muse との企画壁打ち用プロンプトを生成する."""
    bullets = "\n".join(f"  - {p}" for p in pain_themes[:5]) or "  - 料金・総額・解約条件の不透明さ"
    return "\n".join(
        [
            "【Meta Muse Threads 企画壁打ちプロンプト】",
            f"- 対象アカウント: {profile_display_name}（30〜45歳男性向け・検証オタク先輩トーン）",
            "- 現在の主要ペイン:",
            bullets,
            "- 相談したいこと:",
            "  - 上記ペインをThreads向けに「独り言・実体験・軽い問いかけ」形式へ落とし込む切り口を3案ください。",
            "  - 禁止事項: 効果の断定・根拠なきNo.1・恐怖煽り・本文へのURL直貼り・過度な絵文字。",
            "  - 必須事項: デメリット・副作用・個人差への冷静な言及、誘導時はプロフ欄（PR表記済）への自然案内。",
        ]
    )


@dataclass
class MuseBridgeResult:
    ok: bool
    bridge_mode: str  # queue | mcp | webhook | threads_api
    execution_mode: str  # queued | dry_run | live_webhook | live_threads_api | error
    queue_id: str
    post_id: str
    status: str
    handoff_json_path: str = ""
    handoff_md_path: str = ""
    queue_index_path: str = ""
    container_id: str = ""
    published_thread_id: str = ""
    payloads: list[dict[str, Any]] = field(default_factory=list)
    error: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class MetaMuseThreadsBridge:
    """Meta Muse × Threads 統一ブリッジ（Queue / MCP / Webhook / Threads 2段階API）."""

    def __init__(
        self,
        config: AppConfig,
        *,
        data_dir: Path | str | None = None,
        timeout_seconds: float = 20.0,
        http_opener: HttpOpener | None = None,
    ) -> None:
        self.config = config
        self.data_dir = Path(data_dir).resolve() if data_dir is not None else config.data_dir
        self.queue_dir = self.data_dir / "muse_queue"
        self.queue_index_path = self.data_dir / "muse_queue.json"
        self.insights_path = self.data_dir / "threads_insights.json"
        self.timeout_seconds = timeout_seconds
        self._http_opener = http_opener or _default_http_opener

    @property
    def bridge_mode(self) -> str:
        raw = self.config.get_env("META_MUSE_BRIDGE_MODE", "queue").strip().lower()
        return raw if raw in ALLOWED_BRIDGE_MODES else "queue"

    def validate_for_threads(self, post: PostDraft) -> None:
        """Threads 配信・キュー投入前のハードガードレール検証."""
        if post.platform != "threads":
            raise ValueError(
                f"MetaMuseThreadsBridge は platform='threads' のみ受け付けます (受信: {post.platform!r})"
            )
        if not post.is_publishable():
            raise PublishBlockedError(
                f"ハードガードレール違反: 投稿 '{post.post_id}' はコンプラ合格かつ人間承認済みではありません "
                f"(compliance={post.compliance.status!r}, escalated={post.compliance.escalated}, "
                f"approval={post.approval.status!r})。"
            )
        if _URL_RE.search(post.body):
            raise BodyUrlForbiddenError(
                f"Threads 本文への露骨なURL直貼りは禁止されています (post_id={post.post_id})。"
            )
        max_chars = self.config.strategy.platforms["threads"].max_chars
        if len(post.body) > max_chars:
            raise ValueError(
                f"Threads 本文が上限({max_chars})を超過しています: {len(post.body)}文字"
            )

    def _build_queue_record(self, post: PostDraft, *, bridge_mode: str) -> dict[str, Any]:
        profile_cfg = self.config.get_profile(post.profile)
        utm_url = post.utm_url.strip() or build_post_utm_url(post, self.config)
        queue_id = f"MUSE-{post.post_id}"
        now = utc_now_iso()
        hashtags = list(post.hashtags or profile_cfg.default_hashtags[:3])
        badge = (
            f"PASS (rewrites={post.compliance.rewrite_count} / "
            f"approval={post.approval.status} / PR・デメリット確認済)"
        )
        utm_profile_note = (
            f"本文直リンク禁止。プロフィール固定リンク（{utm_url}）へ自然誘導"
            "（プロフ欄に「プロモーション（PR）を含みます」明記）。"
        )
        instruction_prompt = "\n".join(
            [
                "【Meta Muse 実行指示（承認済み Threads 投稿）】",
                f"1. 対象ジャンル: {profile_cfg.display_name}",
                f"2. 投稿予定時刻: {post.scheduled_at_jst}（枠: {post.slot} / フック型: {post.hook_type}）",
                "3. 厳守ルール: 以下のコンプラ審査通過・人間承認済み本文を改変せず投稿してください。"
                "効果断定・根拠なきNo.1・過度な絵文字・本文へのURL直貼りの追記は禁止です。",
                f"4. 導線・UTM設計: {utm_profile_note}",
                "5. 投稿後アクション: 公開URLおよび24時間後のインプレッション・返信数・プロフ遷移数を報告してください。",
            ]
        )
        weekly_prompt = build_weekly_insight_prompt(profile_cfg.display_name)
        brainstorm_prompt = build_brainstorm_prompt(
            profile_cfg.display_name,
            list(profile_cfg.main_pains),
        )

        return {
            "queue_id": queue_id,
            "post_id": post.post_id,
            "profile": post.profile,
            "slot": post.slot,
            "scheduled_at_jst": post.scheduled_at_jst,
            "hook_type": post.hook_type,
            "golden_ratio_category": post.golden_ratio_category,
            "status": "queued",
            "bridge_mode": bridge_mode,
            "compliance_status": post.compliance.status,
            "approval_status": post.approval.status,
            "compliance_badge": badge,
            "threads_body": post.body,
            "hashtags": hashtags,
            "utm_url": utm_url,
            "utm_profile_note": utm_profile_note,
            "muse_instruction_prompt": instruction_prompt,
            "weekly_insight_prompt": weekly_prompt,
            "brainstorm_prompt": brainstorm_prompt,
            "published_url": "",
            "created_at": now,
            "updated_at": now,
            "status_history": [
                {"timestamp": now, "status": "queued", "note": f"enqueued via {bridge_mode}"}
            ],
        }

    def _render_handoff_markdown(self, record: dict[str, Any]) -> str:
        tags_line = " ".join(record.get("hashtags", []))
        return "\n".join(
            [
                f"# Meta Muse Handoff Package: {record['queue_id']}",
                "",
                f"- **Post ID**: `{record['post_id']}`",
                f"- **Profile / Slot**: `{record['profile']}` / `{record['slot']}`",
                f"- **Scheduled (JST)**: `{record['scheduled_at_jst']}`",
                f"- **Status**: `{record['status']}`",
                f"- **Compliance**: `{record['compliance_badge']}`",
                "",
                "## 1. Meta Muse 実行指示プロンプト（そのままコピー可）",
                "```text",
                record["muse_instruction_prompt"],
                "```",
                "",
                "## 2. 承認済み Threads 投稿本文（改変禁止）",
                "```text",
                record["threads_body"],
                "```",
                "",
                f"- **推奨ハッシュタグ**: {tags_line}",
                f"- **プロフ誘導・UTM設計**: {record['utm_profile_note']}",
                "",
                "## 3. 週次インサイト分析プロンプト（Meta Muse 依頼用）",
                "```text",
                record.get("weekly_insight_prompt", ""),
                "```",
                "",
                "## 4. 次週ネタ壁打ちプロンプト（Meta Muse 対話用）",
                "```text",
                record.get("brainstorm_prompt", ""),
                "```",
                "",
            ]
        )

    def _save_queue_record(self, record: dict[str, Any]) -> tuple[Path, Path]:
        self.queue_dir.mkdir(parents=True, exist_ok=True)
        safe_id = re.sub(r"[^A-Za-z0-9._\-]+", "_", record["queue_id"])
        json_path = self.queue_dir / f"handoff_{safe_id}.json"
        md_path = self.queue_dir / f"handoff_{safe_id}.md"

        write_json_utf8(json_path, record)
        md_tmp = md_path.with_suffix(".md.tmp")
        md_tmp.write_text(self._render_handoff_markdown(record), encoding="utf-8", newline="\n")
        md_tmp.replace(md_path)

        # 統合キューインデックス data/muse_queue.json を同期更新
        existing_items = self.list_queue()
        by_id: dict[str, dict[str, Any]] = {item["queue_id"]: item for item in existing_items}
        by_id[record["queue_id"]] = record
        ordered = list(by_id.values())
        write_json_utf8(
            self.queue_index_path,
            {
                "schema_version": "1.0.0",
                "updated_at": utc_now_iso(),
                "bridge_mode": self.bridge_mode,
                "count": len(ordered),
                "queue": ordered,
            },
        )
        return json_path, md_path

    def list_queue(self, *, status: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
        """data/muse_queue.json および data/muse_queue/handoff_*.json からキュー一覧を統合取得."""
        items_by_id: dict[str, dict[str, Any]] = {}
        order: list[str] = []

        if self.queue_index_path.exists():
            raw = read_json_utf8(self.queue_index_path)
            entries = raw.get("queue", []) if isinstance(raw, dict) else (raw if isinstance(raw, list) else [])
            for entry in entries:
                if isinstance(entry, dict) and entry.get("queue_id"):
                    qid = str(entry["queue_id"])
                    if qid not in items_by_id:
                        order.append(qid)
                    items_by_id[qid] = entry

        if self.queue_dir.exists():
            for jf in sorted(self.queue_dir.glob("handoff_*.json")):
                entry = read_json_utf8(jf)
                if isinstance(entry, dict) and entry.get("queue_id"):
                    qid = str(entry["queue_id"])
                    if qid not in items_by_id:
                        order.append(qid)
                    items_by_id[qid] = entry

        result = [items_by_id[qid] for qid in order]
        if status:
            result = [item for item in result if item.get("status") == status]
        return result[: max(1, limit)]

    def update_queue_status(
        self,
        queue_id: str,
        new_status: str,
        *,
        published_url: str = "",
        note: str = "",
    ) -> dict[str, Any]:
        """キューアイテムの状態（queued / handed_to_muse / dispatched / published / failed）を更新永続化."""
        if new_status not in ALLOWED_QUEUE_STATUSES:
            raise ValueError(f"不正なキューステータスです: {new_status!r}")
        items = self.list_queue(limit=500)
        target = next((item for item in items if item.get("queue_id") == queue_id), None)
        if target is None:
            raise KeyError(f"キューアイテム '{queue_id}' が見つかりません。")

        if new_status == "published":
            if target.get("compliance_status") != "passed" or target.get("approval_status") != "approved":
                raise PublishBlockedError(
                    f"未承認またはコンプラ未通過のキューアイテム '{queue_id}' は published に遷移できません。"
                )

        clean_url = (published_url or "").strip()
        if clean_url and not clean_url.lower().startswith(("https://", "http://")):
            raise ValueError(f"published_url は http:// または https:// で始まる必要があります: {clean_url!r}")

        now = utc_now_iso()
        target["status"] = new_status
        target["updated_at"] = now
        if clean_url:
            target["published_url"] = clean_url
        history = list(target.get("status_history", []))
        history.append({"timestamp": now, "status": new_status, "note": note})
        target["status_history"] = history
        self._save_queue_record(target)
        return target

    def ingest_insights(
        self,
        *,
        queue_id: str,
        impressions: int,
        profile_visits: int = 0,
        replies: int = 0,
        likes: int = 0,
        reposts: int = 0,
        post_id: str = "",
        notes: str = "",
    ) -> dict[str, Any]:
        """Meta Muse から返却された Threads インサイトを data/threads_insights.json へ蓄積する."""
        existing: list[dict[str, Any]] = []
        if self.insights_path.exists():
            raw = read_json_utf8(self.insights_path)
            if isinstance(raw, dict) and isinstance(raw.get("insights"), list):
                existing = list(raw["insights"])

        record = {
            "queue_id": queue_id,
            "post_id": post_id or queue_id.removeprefix("MUSE-"),
            "impressions": max(0, int(impressions)),
            "profile_visits": max(0, int(profile_visits)),
            "replies": max(0, int(replies)),
            "likes": max(0, int(likes)),
            "reposts": max(0, int(reposts)),
            "notes": notes,
            "ingested_at": utc_now_iso(),
        }
        existing.append(record)
        write_json_utf8(
            self.insights_path,
            {
                "schema_version": "1.0.0",
                "updated_at": utc_now_iso(),
                "count": len(existing),
                "insights": existing,
            },
        )
        return record

    def _deliver_webhook(
        self,
        record: dict[str, Any],
        *,
        force_live: bool = False,
    ) -> tuple[str, list[dict[str, Any]], str]:
        webhook_url = self.config.get_env("META_MUSE_WEBHOOK_URL", "").strip()
        webhook_secret = self.config.get_secret("META_MUSE_WEBHOOK_SECRET")
        payload_obj = {
            "event": "muse.threads.approved_post",
            "queue_id": record["queue_id"],
            "post_id": record["post_id"],
            "profile": record["profile"],
            "scheduled_at_jst": record["scheduled_at_jst"],
            "threads_body": record["threads_body"],
            "hashtags": record["hashtags"],
            "muse_instruction_prompt": record["muse_instruction_prompt"],
            "compliance_badge": record["compliance_badge"],
            "utm_profile_note": record["utm_profile_note"],
        }
        raw_bytes = json.dumps(payload_obj, ensure_ascii=False).encode("utf-8")
        signature = compute_webhook_signature(webhook_secret or "dry-run-placeholder", raw_bytes)

        safe_payload_log = {
            "endpoint": webhook_url or "(unset:META_MUSE_WEBHOOK_URL)",
            "headers": {
                "Content-Type": "application/json",
                "X-Muse-Signature": signature if webhook_secret else "(dry-run-signature)",
                "X-Muse-Secret-Status": mask_secret(webhook_secret),
            },
            "body": payload_obj,
        }

        if not webhook_url or (self.config.dry_run and not force_live):
            return "dry_run", [safe_payload_log], ""

        req = urllib.request.Request(
            webhook_url,
            data=raw_bytes,
            headers={
                "Content-Type": "application/json; charset=utf-8",
                "X-Muse-Signature": signature,
            },
            method="POST",
        )
        try:
            status, _resp = self._http_opener(req, self.timeout_seconds)
            safe_payload_log["http_status"] = status
            return "live_webhook", [safe_payload_log], ""
        except Exception as exc:
            return "error", [safe_payload_log], self.config.redact(f"{type(exc).__name__}: {exc}")

    def _deliver_threads_api(
        self,
        record: dict[str, Any],
        *,
        force_live: bool = False,
    ) -> tuple[str, str, str, list[dict[str, Any]], str]:
        """Threads 公式API 2段階コンテナ方式: Step 1 コンテナ作成 → Step 2 公開."""
        access_token = self.config.get_secret("THREADS_ACCESS_TOKEN")
        user_id = self.config.get_env("THREADS_USER_ID", "").strip()

        step1_url = f"{THREADS_GRAPH_BASE}/{user_id or '{user_id}'}/threads"
        step2_url = f"{THREADS_GRAPH_BASE}/{user_id or '{user_id}'}/threads_publish"

        step1_preview = {
            "step": 1,
            "endpoint": step1_url,
            "body": {
                "media_type": "TEXT",
                "text": record["threads_body"],
                "access_token": mask_secret(access_token),
            },
        }
        step2_preview = {
            "step": 2,
            "endpoint": step2_url,
            "body": {
                "creation_id": "<CONTAINER_ID_FROM_STEP_1>",
                "access_token": mask_secret(access_token),
            },
        }

        if not access_token or not user_id or (self.config.dry_run and not force_live):
            dry_container = f"dry_container_{record['post_id']}"
            dry_thread_id = f"dry_thread_{record['post_id']}"
            step2_preview["body"]["creation_id"] = dry_container
            return "dry_run", dry_container, dry_thread_id, [step1_preview, step2_preview], ""

        # Step 1: コンテナ作成（トークンはURLクエリではなくPOSTフォームボディへ格納）
        try:
            form1 = urlencode(
                {
                    "media_type": "TEXT",
                    "text": record["threads_body"],
                    "access_token": access_token,
                }
            ).encode("utf-8")
            req1 = urllib.request.Request(
                step1_url,
                data=form1,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                method="POST",
            )
            status1, body1 = self._http_opener(req1, self.timeout_seconds)
            data1 = json.loads(body1)
            container_id = str(data1.get("id") or "")
            step1_preview["http_status"] = status1
            if not container_id:
                return (
                    "error",
                    "",
                    "",
                    [step1_preview],
                    "Threads API Step 1 レスポンスから creation_id (id) を取得できませんでした。",
                )

            # Step 2: コンテナ公開
            form2 = urlencode(
                {
                    "creation_id": container_id,
                    "access_token": access_token,
                }
            ).encode("utf-8")
            req2 = urllib.request.Request(
                step2_url,
                data=form2,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                method="POST",
            )
            status2, body2 = self._http_opener(req2, self.timeout_seconds)
            data2 = json.loads(body2)
            published_id = str(data2.get("id") or "")
            step2_preview["body"]["creation_id"] = container_id
            step2_preview["http_status"] = status2
            return "live_threads_api", container_id, published_id, [step1_preview, step2_preview], ""
        except urllib.error.HTTPError as exc:
            err_text = ""
            try:
                err_text = exc.read().decode("utf-8", errors="replace")[:300]
            except Exception:
                pass
            return (
                "error",
                "",
                "",
                [step1_preview, step2_preview],
                self.config.redact(f"Threads API HTTP {exc.code}: {err_text}"),
            )
        except Exception as exc:
            return (
                "error",
                "",
                "",
                [step1_preview, step2_preview],
                self.config.redact(f"{type(exc).__name__}: {exc}"),
            )

    def dispatch(
        self,
        post: PostDraft,
        *,
        mode: str | None = None,
        force_live: bool = False,
    ) -> MuseBridgeResult:
        """承認済み Threads 投稿を指定モード（queue / mcp / webhook / threads_api）で処理する."""
        self.validate_for_threads(post)
        active_mode = (mode or self.bridge_mode).strip().lower()
        if active_mode not in ALLOWED_BRIDGE_MODES:
            raise ValueError(f"未対応の Meta Muse ブリッジモードです: {active_mode!r}")

        record = self._build_queue_record(post, bridge_mode=active_mode)
        json_path, md_path = self._save_queue_record(record)

        if active_mode in ("queue", "mcp"):
            payloads = [build_mcp_tool_schema()] if active_mode == "mcp" else []
            return MuseBridgeResult(
                ok=True,
                bridge_mode=active_mode,
                execution_mode="queued",
                queue_id=record["queue_id"],
                post_id=post.post_id,
                status=record["status"],
                handoff_json_path=str(json_path),
                handoff_md_path=str(md_path),
                queue_index_path=str(self.queue_index_path),
                payloads=payloads,
            )

        if active_mode == "webhook":
            exec_mode, payloads, err = self._deliver_webhook(record, force_live=force_live)
            if exec_mode == "live_webhook":
                self.update_queue_status(record["queue_id"], "dispatched", note="webhook delivered")
                final_status = "dispatched"
            elif exec_mode == "error":
                self.update_queue_status(record["queue_id"], "failed", note=err)
                final_status = "failed"
            else:
                final_status = "queued"
            return MuseBridgeResult(
                ok=exec_mode != "error",
                bridge_mode="webhook",
                execution_mode=exec_mode,
                queue_id=record["queue_id"],
                post_id=post.post_id,
                status=final_status,
                handoff_json_path=str(json_path),
                handoff_md_path=str(md_path),
                queue_index_path=str(self.queue_index_path),
                payloads=payloads,
                error=err,
            )

        # threads_api (2段階コンテナ方式)
        exec_mode, container_id, pub_id, payloads, err = self._deliver_threads_api(
            record,
            force_live=force_live,
        )
        if exec_mode == "live_threads_api":
            self.update_queue_status(
                record["queue_id"],
                "published",
                published_url=f"https://www.threads.net/post/{pub_id}" if pub_id else "",
                note=f"threads_api published container={container_id}",
            )
            final_status = "published"
        elif exec_mode == "error":
            self.update_queue_status(record["queue_id"], "failed", note=err)
            final_status = "failed"
        else:
            final_status = "queued"

        return MuseBridgeResult(
            ok=exec_mode != "error",
            bridge_mode="threads_api",
            execution_mode=exec_mode,
            queue_id=record["queue_id"],
            post_id=post.post_id,
            status=final_status,
            handoff_json_path=str(json_path),
            handoff_md_path=str(md_path),
            queue_index_path=str(self.queue_index_path),
            container_id=container_id,
            published_thread_id=pub_id,
            payloads=payloads,
            error=err,
        )
