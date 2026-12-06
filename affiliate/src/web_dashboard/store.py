"""Human-Approval Web 管理ダッシュボード用データストア・診断・永続化モジュール.

Python 3.11 標準ライブラリのみで構成され、以下を保証する:
- data/ 未生成時でも config/ から安全なプレビューデータを生成してクラッシュしない
- data/approvals.json と data/approval_requests.json の双方と相互運用する
- data/muse_queue.json と data/muse_queue/*.json の双方と相互運用する
- シークレット環境変数の実値・先頭末尾文字・長さを一切レスポンスに含めない
- コンプラ未通過（escalated / violation）投稿の自動公開フラグを絶対に立てない
"""

from __future__ import annotations

import difflib
import json
import os
import re
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

try:
    from .compliance_checker import evaluate_compliance, has_pr_marker
except ImportError:
    from compliance_checker import evaluate_compliance, has_pr_marker  # type: ignore[no-redef]


SECRET_ENV_GROUPS: list[dict[str, Any]] = [
    {
        "group_id": "gemini",
        "name": "Gemini API (LLM 生成・コンプラリライト)",
        "description": "企画ドラフト生成およびコンプラ違反文言の自動リライトに使用。未設定時は決定論的オフラインモードで安全動作。",
        "vars": [
            {"name": "GEMINI_API_KEY", "required_for_live": True, "role": "API認証キー (x-goog-api-key)"},
        ],
    },
    {
        "group_id": "x_api",
        "name": "X API v2 (本文投稿・夜リプライURL連結)",
        "description": "1日3投稿・夜セールス投稿のリプライ自動連結に使用。本文直貼りURLはハードブロック。",
        "vars": [
            {"name": "X_API_KEY", "required_for_live": True, "role": "OAuth 1.0a Consumer Key"},
            {"name": "X_API_SECRET", "required_for_live": True, "role": "OAuth 1.0a Consumer Secret"},
            {"name": "X_ACCESS_TOKEN", "required_for_live": True, "role": "OAuth 1.0a Access Token"},
            {"name": "X_ACCESS_TOKEN_SECRET", "required_for_live": True, "role": "OAuth 1.0a Access Secret"},
            {"name": "X_BEARER_TOKEN", "required_for_live": False, "role": "OAuth 2.0 Bearer Token"},
            {"name": "X_CLIENT_ID", "required_for_live": False, "role": "OAuth 2.0 Client ID"},
            {"name": "X_CLIENT_SECRET", "required_for_live": False, "role": "OAuth 2.0 Client Secret"},
        ],
    },
    {
        "group_id": "meta_muse_threads",
        "name": "Meta Muse × Threads ブリッジ / Threads 公式API",
        "description": "プロンプトハンドオフ（queue）、MCP/Webhook自動連携（mcp/webhook）、Threads公式2段階コンテナAPI（threads_api）を統一管理。",
        "vars": [
            {"name": "META_MUSE_WEBHOOK_URL", "required_for_live": False, "role": "Meta Muse Webhook URL"},
            {"name": "META_MUSE_WEBHOOK_SECRET", "required_for_live": False, "role": "HMAC-SHA256 署名シークレット"},
            {"name": "META_MUSE_MCP_ENDPOINT", "required_for_live": False, "role": "Meta Muse MCP エンドポイント"},
            {"name": "THREADS_ACCESS_TOKEN", "required_for_live": False, "role": "Threads API アクセストークン"},
            {"name": "THREADS_USER_ID", "required_for_live": False, "role": "Threads ユーザーID"},
            {"name": "THREADS_APP_ID", "required_for_live": False, "role": "Threads App ID"},
            {"name": "THREADS_APP_SECRET", "required_for_live": False, "role": "Threads App Secret"},
        ],
    },
]

ALLOWED_BRIDGE_MODES = ("queue", "mcp", "webhook", "threads_api")
ALLOWED_MUSE_STATUSES = ("queued", "handed_to_muse", "dispatched", "published", "failed")
ALLOWED_DECISIONS = {
    "approve": "approved",
    "approved": "approved",
    "reject": "rejected",
    "rejected": "rejected",
    "request_changes": "request_changes",
    "changes_requested": "request_changes",
}
PRIORITY_ORDER = {"P0": 0, "P1": 1, "P2": 2}
SAFE_MODEL_PATTERN = re.compile(r"^[A-Za-z0-9._:/-]{1,64}$")
ALLOWED_LP_EXTENSIONS = {".html", ".htm", ".css", ".js", ".svg", ".png", ".jpg", ".jpeg", ".webp", ".md", ".json"}


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _read_json_safe(path: Path) -> Any | None:
    if not path.exists() or not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _write_json_atomic(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(path.name + f".{os.getpid()}.tmp")
    with tmp_path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    tmp_path.replace(path)


def _extract_list(raw: Any, keys: tuple[str, ...]) -> list[dict[str, Any]]:
    if isinstance(raw, list):
        return [item for item in raw if isinstance(item, dict)]
    if isinstance(raw, dict):
        for key in keys:
            val = raw.get(key)
            if isinstance(val, list):
                return [item for item in val if isinstance(item, dict)]
    return []


def _compute_diff_lines(before: str, after: str) -> list[dict[str, str]]:
    if not before or before == after:
        return []
    diff: list[dict[str, str]] = []
    for line in difflib.unified_diff(
        before.splitlines(),
        after.splitlines(),
        fromfile="before",
        tofile="after",
        lineterm="",
        n=1,
    ):
        if line.startswith(("---", "+++", "@@")):
            continue
        if line.startswith("-"):
            diff.append({"type": "remove", "text": line[1:]})
        elif line.startswith("+"):
            diff.append({"type": "add", "text": line[1:]})
        else:
            diff.append({"type": "context", "text": line[1:] if line.startswith(" ") else line})
    return diff


def _build_mcp_tool_schema() -> dict[str, Any]:
    return {
        "schema_version": "1.0.0",
        "server": "sns-affiliate-ops-meta-muse-bridge",
        "transport": "mcp-jsonrpc-2.0 / webhook-hmac-sha256",
        "guardrails": {
            "require_compliance_passed": True,
            "require_human_approval": True,
            "allow_body_direct_links": False,
        },
        "tools": [
            {
                "name": "muse.threads.list_approved_queue",
                "description": "コンプライアンス合格かつHuman-Approval承認済みのThreads投稿キュー一覧を取得する。",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "status": {
                            "type": "string",
                            "enum": ["queued", "handed_to_muse", "dispatched", "published", "failed"],
                        },
                        "limit": {"type": "integer", "minimum": 1, "maximum": 50, "default": 10},
                    },
                },
            },
            {
                "name": "muse.threads.publish_item",
                "description": "承認済みキューアイテムをMeta MuseまたはThreads公式2段階コンテナAPIで公開する。",
                "inputSchema": {
                    "type": "object",
                    "required": ["queue_id", "approval_token"],
                    "properties": {
                        "queue_id": {"type": "string"},
                        "approval_token": {"type": "string", "description": "Human-Approval 承認済みID"},
                        "dry_run": {"type": "boolean", "default": True},
                    },
                },
            },
            {
                "name": "muse.threads.report_metrics",
                "description": "公開済みThreads投稿のインプレッション・プロフ遷移数・返信数を分析モジュールへ返却する。",
                "inputSchema": {
                    "type": "object",
                    "required": ["queue_id", "impressions"],
                    "properties": {
                        "queue_id": {"type": "string"},
                        "impressions": {"type": "integer", "minimum": 0},
                        "profile_visits": {"type": "integer", "minimum": 0},
                        "replies": {"type": "integer", "minimum": 0},
                    },
                },
            },
        ],
    }


def _render_approval_markdown(item: dict[str, Any]) -> str:
    comp = item.get("compliance") or {}
    comp_status = str(comp.get("status", "passed")).upper()
    rewrites = int(comp.get("rewrite_count", 0))
    v_ids = [str(v.get("rule_id", "")) for v in (comp.get("violations") or []) if isinstance(v, dict)]
    comp_line = f"{comp_status}（自動リライト {rewrites} 回" + (f" / 検知: {', '.join(v_ids)}" if v_ids else "") + "）"
    pr_ok = "OK" if item.get("has_pr_disclosure") else "要確認（PR表記確認）"
    cons_ok = "OK" if item.get("has_cons_disclosure", True) else "要確認（デメリット併記）"
    risks = " / ".join(str(r) for r in (item.get("risk_points") or [])) or "特記リスクなし"
    return "\n".join(
        [
            f"## [APPROVAL REQUEST] {item.get('task_id', item.get('id', ''))}: {item.get('title', '')}",
            f"- **対象ジャンル / 媒体**: {item.get('profile', 'aga')} / {item.get('platform', 'x')}",
            f"- **種別**: {item.get('kind', 'post_publish')}",
            f"- **1行要約**: {item.get('summary', '')}",
            f"- **コンプライアンス検査**: {comp_line}",
            f"- **デメリット・PR表記確認**: PR={pr_ok} / デメリット={cons_ok}",
            f"- **想定インパクト / リスク**: {risks}",
            f"- **承認後のアクション**: {item.get('after_approval_action', item.get('recommended_action', ''))}",
            "- **判断**: `[Approve]` / `[Request Changes]` / `[Reject]`",
        ]
    )


class DashboardStore:
    """設定・データファイル・環境診断を一元管理するスレッドセーフストア."""

    def __init__(
        self,
        repo_root: Path | str | None = None,
        env: Mapping[str, str] | None = None,
    ) -> None:
        self.repo_root = Path(repo_root).resolve() if repo_root else Path(__file__).resolve().parents[2]
        self._env_override = dict(env) if env is not None else None
        self._lock = threading.RLock()

    @property
    def config_dir(self) -> Path:
        return self.repo_root / "config"

    @property
    def data_dir(self) -> Path:
        return self.repo_root / "data"

    @property
    def issues_dir(self) -> Path:
        return self.repo_root / "issues"

    def _env(self) -> Mapping[str, str]:
        return self._env_override if self._env_override is not None else os.environ

    def _is_env_configured(self, name: str) -> bool:
        val = self._env().get(name)
        return bool(val is not None and str(val).strip() != "")

    def is_dry_run(self) -> bool:
        raw = str(self._env().get("DRY_RUN", "true")).strip().lower()
        return raw not in ("false", "0", "no", "off")

    def get_bridge_mode(self) -> str:
        raw = str(self._env().get("META_MUSE_BRIDGE_MODE", "queue")).strip().lower()
        return raw if raw in ALLOWED_BRIDGE_MODES else "queue"

    def load_strategy(self) -> dict[str, Any]:
        return _read_json_safe(self.config_dir / "strategy.json") or {}

    def load_offers(self) -> dict[str, Any]:
        return _read_json_safe(self.config_dir / "offers_master.json") or {"offers": []}

    def load_compliance_rules(self) -> dict[str, Any]:
        return _read_json_safe(self.config_dir / "compliance_rules.json") or {"meta": {}, "rules": []}

    def get_active_profile(self) -> str:
        strategy = self.load_strategy()
        available = strategy.get("available_profiles") or ["aga", "hair_removal", "skincare_d2c"]
        env_profile = str(self._env().get("ACTIVE_PROFILE", "")).strip()
        if env_profile and env_profile in available:
            return env_profile
        cfg_profile = str(strategy.get("active_profile", "aga")).strip()
        return cfg_profile if cfg_profile in available else "aga"

    # ------------------------------------------------------------------
    # LP プレビューファイル検出 (lp_dist/ 優先, site/ フォールバック)
    # ------------------------------------------------------------------
    def get_lp_root(self) -> Path | None:
        for name in ("lp_dist", "site"):
            candidate = self.repo_root / name
            if candidate.exists() and candidate.is_dir():
                return candidate
        return None

    def list_lp_previews(self) -> dict[str, Any]:
        lp_root = self.get_lp_root()
        if lp_root is None:
            return {
                "available": False,
                "root_name": None,
                "files": [],
                "hint": "比較LP未生成です（lp-launch による lp_dist/ または site/ 生成後に自動でプレビューリンクが表示されます）。",
            }
        files: list[dict[str, Any]] = []
        for path in sorted(lp_root.rglob("*")):
            if not path.is_file():
                continue
            if any(part.startswith(".") for part in path.relative_to(lp_root).parts):
                continue
            if path.suffix.lower() not in ALLOWED_LP_EXTENSIONS:
                continue
            rel = path.relative_to(lp_root).as_posix()
            if path.suffix.lower() in (".html", ".htm", ".md"):
                files.append(
                    {
                        "name": path.name,
                        "relative_path": rel,
                        "url": f"/lp/{rel}",
                        "kind": "html" if path.suffix.lower() in (".html", ".htm") else "markdown",
                        "size_bytes": path.stat().st_size,
                    }
                )
        return {
            "available": bool(files),
            "root_name": lp_root.name,
            "files": files,
            "hint": f"{lp_root.name}/ 内の生成済みLP・記事をプレビューできます。" if files else f"{lp_root.name}/ に表示対象HTML/Markdownがありません。",
        }

    # ------------------------------------------------------------------
    # ① Human-Approval 承認ゲート
    # ------------------------------------------------------------------
    def _build_sample_approvals(self) -> list[dict[str, Any]]:
        strategy = self.load_strategy()
        offers_cfg = self.load_offers()
        profile_id = self.get_active_profile()
        profile = (strategy.get("profiles") or {}).get(profile_id) or {}
        profile_name = profile.get("display_name", "AGA治療特化（オンラインAGAクリニック比較・検証）")
        lp_slug = profile.get("lp_slug", "aga-guide")
        genre_offers = [o for o in (offers_cfg.get("offers") or []) if o.get("genre") == profile_id]
        offer1 = genre_offers[0] if genre_offers else {"offer_id": "aga_dmm_online", "name": "DMMオンラインクリニック（AGA診療）"}
        offer2 = genre_offers[1] if len(genre_offers) > 1 else {"offer_id": "aga_clinic_for", "name": "クリニックフォア（オンラインAGA診療）"}

        x_body = (
            "知らないと年間数万円の差がつきやすいオンラインAGA選びの3つの確認軸を整理した。\n"
            "・診察料と配送料を含めた実質総額（単月 vs まとめ定期）\n"
            "・解約/休止の締切ルールと縛りの有無\n"
            "・初期脱毛など副作用リスクの相談体制\n"
            "効果や副作用には個人差があるため、まずは医師へ相談し最新条件を公式確認するのが堅実。"
        )
        x_reply = (
            f"主要クリニックの料金目安・デメリット・向き不向きを比較表にまとめました（#PR / 自由診療・最新料金は公式要確認）:\n"
            f"https://example.com/{lp_slug}?utm_source=x&utm_medium=social&utm_campaign={profile_id}_202612&utm_content=APR-PREVIEW-001_loss_aversion"
        )

        threads_body = (
            "35歳を過ぎて朝のセットで生え際が気になり始めた頃、\n"
            "一番迷ったのは「対面とオンライン、結局どこが違うのか」でした。\n\n"
            "調べてみると、オンラインは通院ゼロで続けやすい反面、\n"
            "対面での血液検査やマイクロスコープ診断を望む人には不向き。\n\n"
            "効果や副作用には個人差があるので、\n"
            "いきなり契約せず無料オンライン診療で疑問を潰す手順が一番ブレませんでした。\n"
            "※比較メモはプロフに置いています（PRを含みます）"
        )

        escalated_body = (
            "あなたはAGA確定です。この薬を飲めば大丈夫、絶対に生えるので今すぐ申し込むべきです。"
            "https://example.com/direct-link-forbidden"
        )

        return [
            self._normalize_approval_item(
                {
                    "id": "APR-PREVIEW-001",
                    "request_id": "APR-PREVIEW-001",
                    "task_id": "TASK-X-NIGHT-001",
                    "post_id": f"20261206_{profile_id}_x_night_01",
                    "title": f"X 夜セールス投稿（{offer1.get('name')} / {offer2.get('name')} 比較LP誘導）",
                    "phase": "Phase 2: 毎日運用 / X 夜枠（22:00 JST）",
                    "kind": "post_publish",
                    "profile": profile_id,
                    "profile_display_name": profile_name,
                    "platform": "x",
                    "slot": "night",
                    "scheduled_at_jst": "2026-12-06T22:00:00+09:00",
                    "golden_ratio_category": "education_funnel_cta",
                    "hook_type": "loss_aversion",
                    "offer_ids": [offer1.get("offer_id"), offer2.get("offer_id")],
                    "is_sales_post": True,
                    "summary": "X本文はURLなし＋デメリット併記で投稿し、UTM付き比較LPリンク＋#PR をリプライ欄へ自動分離配信する。",
                    "recommended_action": "コンプラ審査 PASS・本文URLゼロ・#PR表記確認済みのため、Approve 後に X API v2（ドライラン/本番設定準拠）へキュー送信。",
                    "after_approval_action": "承認後、X本文ツイート → 返却tweet_idに対してUTM付き比較LPリプライを2段階連結配信（DRY_RUN=true時は検証ログのみ）。",
                    "risk_points": [
                        "料金・キャンペーンは変動するため比較LP側の「要公式確認」注記が最新か確認",
                        "X夜セールス誘導は1日1回上限ルール内の1件目であることを確認済み",
                    ],
                    "human_guide": "①本文にURLが混入していないか ②副作用・個人差の記述があるか ③リプライ欄に #PR とUTM URLが入っているか を30秒で確認して Approve。",
                    "body": x_body,
                    "reply_body": x_reply,
                    "artifact_copy": f"【X本文（URLなし）】\n{x_body}\n\n【Xリプライ欄（PR＋UTMリンク）】\n{x_reply}",
                    "has_pr_disclosure": True,
                    "has_cons_disclosure": True,
                    "compliance": {
                        "status": "passed",
                        "rewrite_count": 0,
                        "violations": [],
                        "escalated": False,
                    },
                    "status": "pending",
                }
            ),
            self._normalize_approval_item(
                {
                    "id": "APR-PREVIEW-002",
                    "request_id": "APR-PREVIEW-002",
                    "task_id": "TASK-THREADS-MUSE-002",
                    "post_id": f"20261206_{profile_id}_threads_night_01",
                    "title": "Threads 会話調体験談（Meta Muse プロンプトキュー投入前承認）",
                    "phase": "Phase 2: 毎日運用 / Threads 夜枠（21:45 JST）",
                    "kind": "post_publish",
                    "profile": profile_id,
                    "profile_display_name": profile_name,
                    "platform": "threads",
                    "slot": "night",
                    "scheduled_at_jst": "2026-12-06T21:45:00+09:00",
                    "golden_ratio_category": "empathy_aruaru",
                    "hook_type": "target_callout",
                    "offer_ids": [offer1.get("offer_id")],
                    "is_sales_post": False,
                    "summary": "Xの論理比較を会話調・短文改行へリライトしたThreads投稿。Approve後にMeta Museキューへ引き渡し。",
                    "recommended_action": "コンプラ審査 PASS・本文直リンクなし・プロフ誘導設計OKのため、Approve して Meta Muse パネルからワンクリック指示。",
                    "after_approval_action": "承認後、Meta Muse × Threads パネルでコピー可能ステータスになり、プロンプトハンドオフまたはMCP経由で実行可能。",
                    "risk_points": [
                        "Threads本文内に外部URLを置かず、プロフィール欄へ誘導していること",
                        "プロフ欄に「プロモーション（PR）を含みます」が明記されていること",
                    ],
                    "human_guide": "①押し売り感のないフラットな先輩トーンか ②対面クリニックの不向き層にも触れているか を確認し、問題なければ Approve。",
                    "body": threads_body,
                    "reply_body": "",
                    "artifact_copy": threads_body,
                    "has_pr_disclosure": True,
                    "has_cons_disclosure": True,
                    "compliance": {
                        "status": "passed",
                        "rewrite_count": 1,
                        "violations": [],
                        "escalated": False,
                    },
                    "status": "pending",
                }
            ),
            self._normalize_approval_item(
                {
                    "id": "APR-PREVIEW-003",
                    "request_id": "APR-PREVIEW-003",
                    "task_id": "TASK-ESCALATION-003",
                    "post_id": f"20261206_{profile_id}_x_escalated_01",
                    "title": "【要差し戻し】コンプラ重大違反エスカレーション（医療診断・絶対効果断定・本文URL）",
                    "phase": "Compliance Escalation / 自動公開ハードブロック中",
                    "kind": "compliance_escalation",
                    "profile": profile_id,
                    "profile_display_name": profile_name,
                    "platform": "x",
                    "slot": "noon",
                    "scheduled_at_jst": "2026-12-06T12:15:00+09:00",
                    "golden_ratio_category": "failure_loss_avoidance",
                    "hook_type": "myth_busting",
                    "offer_ids": [offer1.get("offer_id")],
                    "is_sales_post": True,
                    "summary": "医師法/医療広告GL重大違反（MEDAD_002）および薬機法断定（YAKUJI_001）・X本文URL（SNS_001）・PR欠落（STEALTH_001）を検出し自動公開を強制停止。",
                    "recommended_action": "【差し戻し推奨】Reject または Request Changes を選択し、医療診断表現・効果断定・本文URLを削除のうえ再審査してください。",
                    "after_approval_action": "ハードガードレールにより、本件は自動公開フラグが永続的に false に固定されます（再審査 PASS まで配信不可）。",
                    "risk_points": [
                        "CRITICAL [MEDAD_002]: 医療行為の診断・処方断定（「あなたはAGA確定」「この薬を飲めば大丈夫」）",
                        "CRITICAL [STEALTH_001]: セールス投稿にPR表記が欠落",
                        "HIGH [YAKUJI_001 / SNS_001]: 「絶対に生える」効果断定およびX本文直貼りURL",
                    ],
                    "human_guide": "このカードは自動公開ブロックの検証対象です。通常は Reject（理由入力必須）で差し戻してください。",
                    "body": escalated_body,
                    "reply_body": "",
                    "artifact_copy": escalated_body,
                    "has_pr_disclosure": False,
                    "has_cons_disclosure": False,
                    "compliance": {
                        "status": "escalated",
                        "rewrite_count": 2,
                        "violations": [
                            {
                                "rule_id": "MEDAD_002",
                                "law_category": "医療広告ガイドライン",
                                "name": "医療行為の診断・処方断定",
                                "severity": "critical",
                                "matched_text": "あなたはAGA確定",
                            },
                            {
                                "rule_id": "YAKUJI_001",
                                "law_category": "薬機法",
                                "name": "発毛・脱毛・治癒の効果断定",
                                "severity": "high",
                                "matched_text": "絶対に生える",
                            },
                            {
                                "rule_id": "STEALTH_001",
                                "law_category": "ステマ規制",
                                "name": "PR表記欠落",
                                "severity": "critical",
                                "matched_text": "(PR表記なし)",
                            },
                        ],
                        "escalated": True,
                    },
                    "status": "pending",
                }
            ),
        ]

    def _normalize_approval_item(self, raw: dict[str, Any]) -> dict[str, Any]:
        item = dict(raw)
        item_id = str(item.get("id") or item.get("request_id") or item.get("task_id") or "APR-UNKNOWN")
        item["id"] = item_id
        item["request_id"] = str(item.get("request_id") or item_id)
        item["task_id"] = str(item.get("task_id") or item_id)

        # models.ApprovalRequest.related_post_id との相互運用
        resolved_post_id = item.get("post_id") or item.get("related_post_id")
        if resolved_post_id:
            item["post_id"] = str(resolved_post_id)
            item["related_post_id"] = str(resolved_post_id)

        item["title"] = str(item.get("title") or item.get("task_name") or f"承認タスク {item_id}")
        item["phase"] = str(item.get("phase") or "Human-Approval ゲート")
        item["kind"] = str(item.get("kind") or item.get("request_type") or "post_publish")
        item["profile"] = str(item.get("profile") or self.get_active_profile())
        item["platform"] = str(item.get("platform") or "x")
        item["slot"] = str(item.get("slot") or "—")
        item["summary"] = str(item.get("summary") or item.get("one_line_summary") or "")
        item["recommended_action"] = str(
            item.get("recommended_action")
            or item.get("agent_recommendation")
            or item.get("action_after_approval")
            or item.get("after_approval_action")
            or "内容とコンプラ審査結果を確認のうえ判断してください。"
        )
        item["after_approval_action"] = str(
            item.get("after_approval_action")
            or item.get("action_after_approval")
            or item["recommended_action"]
        )

        risks = item.get("risk_points")
        if isinstance(risks, str):
            risks = [risks] if risks.strip() else []
        elif not isinstance(risks, list) or len(risks) == 0:
            fallback_risk = item.get("expected_impact_and_risk") or item.get("impact_and_risks")
            if isinstance(fallback_risk, list):
                risks = [str(r) for r in fallback_risk if str(r).strip()]
            elif isinstance(fallback_risk, str) and fallback_risk.strip():
                risks = [fallback_risk.strip()]
            else:
                risks = []
        item["risk_points"] = [str(r) for r in risks]

        body = str(item.get("body") or "")
        reply_body = str(item.get("reply_body") or "")
        artifact = item.get("artifact_copy") or item.get("copyable_artifact")
        if not artifact:
            artifact = f"{body}\n\n[Reply]\n{reply_body}".strip() if reply_body else body
        item["body"] = body
        item["reply_body"] = reply_body
        item["artifact_copy"] = str(artifact or "")
        item["human_guide"] = str(
            item.get("human_guide")
            or "30秒チェック: PR表記・デメリット併記・リンク配置・コンプラ審査ステータスを確認して判断してください。"
        )

        comp_raw = item.get("compliance") if isinstance(item.get("compliance"), dict) else {}
        comp_status = str(comp_raw.get("status") or item.get("compliance_status") or "passed").lower()
        comp_escalated = bool(
            comp_raw.get("escalated", False)
            or item.get("auto_publish_blocked", False)
            or comp_status in ("escalated", "violation", "failed", "blocked")
        )
        violations = comp_raw.get("violations") if isinstance(comp_raw.get("violations"), list) else []
        item["compliance"] = {
            "status": comp_status,
            "rewrite_count": int(comp_raw.get("rewrite_count", 0)),
            "violations": violations,
            "escalated": comp_escalated,
        }
        if item.get("compliance_summary"):
            item["compliance"]["summary"] = str(item["compliance_summary"])

        raw_status = str(item.get("status") or "pending").lower()
        status = "request_changes" if raw_status == "changes_requested" else raw_status
        item["status"] = status
        item["decided_by"] = item.get("decided_by")
        item["decided_at"] = item.get("decided_at")
        item["decision_reason"] = str(item.get("decision_reason") or item.get("comment") or "")
        item["comment"] = item["decision_reason"]
        item["history"] = list(item.get("history") or [])

        # ハードガードレール: コンプラ未通過は自動公開フラグ絶対に false
        is_comp_blocked = self._is_compliance_blocked(item["compliance"])
        item["compliance_blocked"] = is_comp_blocked
        item["auto_publish"] = False
        item["auto_publish_allowed"] = False
        if is_comp_blocked:
            item["publish_blocked"] = True
            item["ready_for_publish"] = False
        else:
            item["publish_blocked"] = status != "approved"
            item["ready_for_publish"] = status == "approved"

        cons_pr_text = str(item.get("cons_and_pr_check") or "")
        item["has_pr_disclosure"] = bool(
            item.get(
                "has_pr_disclosure",
                has_pr_marker(item["artifact_copy"]) or ("PR=OK" in cons_pr_text),
            )
        )
        item["has_cons_disclosure"] = bool(
            item.get("has_cons_disclosure", "デメリット=要確認" not in cons_pr_text)
        )
        existing_md = str(item.get("markdown_card") or "").strip()
        item["approval_markdown"] = existing_md if existing_md else _render_approval_markdown(item)
        return item

    @staticmethod
    def _is_compliance_blocked(compliance: dict[str, Any]) -> bool:
        cstatus = str(compliance.get("status", "")).lower()
        if cstatus in ("escalated", "violation", "failed", "blocked"):
            return True
        if bool(compliance.get("escalated", False)):
            return True
        return False

    def _load_approvals_unlocked(self) -> tuple[list[dict[str, Any]], str, Path]:
        approvals_path = self.data_dir / "approvals.json"
        requests_path = self.data_dir / "approval_requests.json"
        escalations_path = self.data_dir / "escalations.json"

        items_by_id: dict[str, dict[str, Any]] = {}
        order: list[str] = []
        source = "sample"
        primary_path = approvals_path

        # 1. data/escalations.json 内の approval_requests を取り込む（escalated_posts の違反情報も補完）
        if escalations_path.exists():
            raw_esc = _read_json_safe(escalations_path)
            if isinstance(raw_esc, dict):
                esc_posts_by_id: dict[str, dict[str, Any]] = {}
                for ep in _extract_list(raw_esc, ("escalated_posts", "escalations", "posts")):
                    pid = ep.get("post_id")
                    if pid:
                        esc_posts_by_id[str(pid)] = ep
                for entry in _extract_list(raw_esc, ("approval_requests",)):
                    enriched = dict(entry)
                    rel_pid = enriched.get("related_post_id") or enriched.get("post_id")
                    if rel_pid and str(rel_pid) in esc_posts_by_id and not isinstance(enriched.get("compliance"), dict):
                        ep_comp = esc_posts_by_id[str(rel_pid)].get("compliance")
                        if isinstance(ep_comp, dict):
                            enriched["compliance"] = ep_comp
                    norm = self._normalize_approval_item(enriched)
                    if norm["id"] not in items_by_id:
                        order.append(norm["id"])
                    items_by_id[norm["id"]] = norm
                if order:
                    source = "file"
                    primary_path = escalations_path

        # 2. approval_requests.json（core-engine 出力）を読みマージ
        if requests_path.exists():
            raw_req = _read_json_safe(requests_path)
            for entry in _extract_list(raw_req, ("requests", "approval_requests", "approvals", "items")):
                norm = self._normalize_approval_item(entry)
                if norm["id"] not in items_by_id:
                    order.append(norm["id"])
                items_by_id[norm["id"]] = norm
            if order:
                source = "file"
                primary_path = requests_path

        # 3. approvals.json（ダッシュボード永続化優先）を読み上書きマージ
        if approvals_path.exists():
            raw_app = _read_json_safe(approvals_path)
            for entry in _extract_list(raw_app, ("approvals", "requests", "approval_requests", "items")):
                norm = self._normalize_approval_item(entry)
                if norm["id"] not in items_by_id:
                    order.append(norm["id"])
                items_by_id[norm["id"]] = norm
            source = "file"
            primary_path = approvals_path

        if source == "file":
            return [items_by_id[i] for i in order], "file", primary_path

        return self._build_sample_approvals(), "sample", approvals_path

    def get_approvals(
        self,
        *,
        status_filter: str | None = None,
        platform_filter: str | None = None,
    ) -> dict[str, Any]:
        with self._lock:
            items, source, storage_path = self._load_approvals_unlocked()
            filtered = items
            if status_filter and status_filter != "all":
                filtered = [i for i in filtered if i.get("status") == status_filter]
            if platform_filter and platform_filter != "all":
                filtered = [i for i in filtered if i.get("platform") == platform_filter]

            summary = {
                "total": len(items),
                "pending": sum(1 for i in items if i.get("status") == "pending"),
                "approved": sum(1 for i in items if i.get("status") == "approved"),
                "request_changes": sum(1 for i in items if i.get("status") == "request_changes"),
                "rejected": sum(1 for i in items if i.get("status") == "rejected"),
                "compliance_blocked": sum(1 for i in items if i.get("compliance_blocked")),
            }
            return {
                "source": source,
                "storage_path": storage_path.relative_to(self.repo_root).as_posix()
                if storage_path.is_relative_to(self.repo_root)
                else str(storage_path),
                "summary": summary,
                "items": filtered,
            }

    def decide_approval(
        self,
        approval_id: str,
        *,
        decision: str,
        reason: str = "",
        decided_by: str = "human-operator",
        acknowledge_risk: bool = False,
    ) -> tuple[int, dict[str, Any]]:
        norm_decision_key = (decision or "").strip().lower()
        if norm_decision_key not in ALLOWED_DECISIONS:
            return 400, {
                "error": "invalid_decision",
                "message": "decision は approve / request_changes / reject のいずれかを指定してください。",
            }

        target_status = ALLOWED_DECISIONS[norm_decision_key]
        clean_reason = (reason or "").strip()
        if target_status in ("rejected", "request_changes") and not clean_reason:
            return 400, {
                "error": "reason_required",
                "message": "Reject / Request Changes の場合は差し戻し理由の入力が必須です。",
            }

        clean_actor = (decided_by or "human-operator").strip() or "human-operator"

        with self._lock:
            items, _source, _primary_path = self._load_approvals_unlocked()
            target_idx: int | None = None
            for idx, item in enumerate(items):
                if item.get("id") == approval_id or item.get("request_id") == approval_id:
                    target_idx = idx
                    break

            if target_idx is None:
                return 404, {
                    "error": "not_found",
                    "message": f"承認リクエスト '{approval_id}' が見つかりません。",
                }

            item = dict(items[target_idx])
            comp = dict(item.get("compliance") or {})
            is_comp_blocked = self._is_compliance_blocked(comp)

            # ハードガードレール: コンプラ未通過（escalated / violation）時の保護
            if target_status == "approved" and is_comp_blocked:
                if not acknowledge_risk:
                    return 409, {
                        "error": "compliance_risk_acknowledgment_required",
                        "message": (
                            "コンプライアンス審査が未通過（escalated / violation）のため、"
                            "明示的リスク警告の確認（acknowledge_risk=true）なしでは承認できません。"
                            "原則として Reject / Request Changes による修正を推奨します。"
                        ),
                        "compliance_status": comp.get("status"),
                        "auto_publish": False,
                        "auto_publish_allowed": False,
                        "publish_blocked": True,
                    }

            now = utc_now_iso()
            item["status"] = target_status
            item["decided_by"] = clean_actor
            item["decided_at"] = now
            item["decision_reason"] = clean_reason
            item["comment"] = clean_reason
            item["auto_publish"] = False
            item["auto_publish_allowed"] = False

            if is_comp_blocked:
                # 絶対に自動公開フラグを立てず、公開ブロックを維持する
                item["publish_blocked"] = True
                item["ready_for_publish"] = False
                if target_status == "approved":
                    item["compliance_risk_acknowledged"] = True
                    item["publish_block_reason"] = (
                        "ハードガードレール: コンプラ未通過（escalated/violation）のため自動公開は無効化されています。"
                    )
            else:
                item["publish_blocked"] = target_status != "approved"
                item["ready_for_publish"] = target_status == "approved"

            history = list(item.get("history") or [])
            history.append(
                {
                    "timestamp": now,
                    "decision": target_status,
                    "decided_by": clean_actor,
                    "reason": clean_reason,
                    "acknowledge_risk": bool(acknowledge_risk) if is_comp_blocked else False,
                    "auto_publish": False,
                }
            )
            item["history"] = history
            existing_md = str(item.get("markdown_card") or "").strip()
            item["approval_markdown"] = existing_md if existing_md else _render_approval_markdown(item)
            items[target_idx] = item

            # 永続化: data/approvals.json へ必ず保存し、approval_requests.json / escalations.json が既存なら同期する
            approvals_path = self.data_dir / "approvals.json"
            payload = {
                "schema_version": "1.0.0",
                "updated_at": now,
                "approvals": items,
            }
            _write_json_atomic(approvals_path, payload)

            for sync_name in ("approval_requests.json", "escalations.json"):
                sync_path = self.data_dir / sync_name
                if sync_path.exists():
                    self._sync_approval_requests_file(sync_path, item, now)

            # 既存投稿データがあれば承認ステータスのみ安全同期（complianceは絶対に上書きしない）
            post_id = item.get("post_id") or item.get("related_post_id")
            if post_id:
                self._sync_post_approval_files(str(post_id), item)

            return 200, {
                "ok": True,
                "storage_path": "data/approvals.json",
                "item": item,
            }

    def _sync_approval_requests_file(self, path: Path, updated_item: dict[str, Any], now: str) -> None:
        raw = _read_json_safe(path)
        if raw is None:
            return
        target_id = updated_item.get("request_id") or updated_item.get("id")
        if isinstance(raw, list):
            for entry in raw:
                if isinstance(entry, dict) and (entry.get("request_id") == target_id or entry.get("id") == target_id):
                    entry["status"] = updated_item["status"]
                    entry["decided_by"] = updated_item["decided_by"]
                    entry["decided_at"] = updated_item["decided_at"]
                    entry["comment"] = updated_item["comment"]
                    entry["decision_reason"] = updated_item["decision_reason"]
                    entry["auto_publish"] = False
            _write_json_atomic(path, raw)
        elif isinstance(raw, dict):
            for key in ("requests", "approval_requests", "approvals", "items"):
                lst = raw.get(key)
                if isinstance(lst, list):
                    matched_any = False
                    for entry in lst:
                        if isinstance(entry, dict) and (entry.get("request_id") == target_id or entry.get("id") == target_id):
                            entry["status"] = updated_item["status"]
                            entry["decided_by"] = updated_item["decided_by"]
                            entry["decided_at"] = updated_item["decided_at"]
                            entry["comment"] = updated_item["comment"]
                            entry["decision_reason"] = updated_item["decision_reason"]
                            entry["auto_publish"] = False
                            matched_any = True
                    if matched_any:
                        raw["updated_at"] = now
                        _write_json_atomic(path, raw)
                    break

    def _sync_post_approval_files(self, post_id: str, updated_item: dict[str, Any]) -> None:
        for filename in ("approved_posts.json", "draft_posts.json"):
            fpath = self.data_dir / filename
            raw = _read_json_safe(fpath)
            if raw is None:
                continue
            changed = False
            posts = raw if isinstance(raw, list) else (raw.get("posts") if isinstance(raw, dict) else None)
            if not isinstance(posts, list):
                continue
            for post in posts:
                if isinstance(post, dict) and post.get("post_id") == post_id:
                    approval_obj = post.get("approval") if isinstance(post.get("approval"), dict) else {}
                    # コンプラ未通過の投稿には承認済み自動公開ステータスを与えない
                    post_comp = post.get("compliance") if isinstance(post.get("compliance"), dict) else {}
                    if self._is_compliance_blocked(post_comp) and updated_item["status"] == "approved":
                        approval_obj["status"] = "blocked_by_compliance"
                    else:
                        approval_obj["status"] = updated_item["status"]
                    approval_obj["decided_by"] = updated_item["decided_by"]
                    approval_obj["decided_at"] = updated_item["decided_at"]
                    approval_obj["comment"] = updated_item["comment"]
                    post["approval"] = approval_obj
                    changed = True
            if changed:
                _write_json_atomic(fpath, raw)

    # ------------------------------------------------------------------
    # ② コンプライアンス審査モニター & ライブチェッカー
    # ------------------------------------------------------------------
    def _build_sample_compliance_posts(self) -> list[dict[str, Any]]:
        profile_id = self.get_active_profile()
        return [
            {
                "post_id": f"20261206_{profile_id}_x_morning_01",
                "profile": profile_id,
                "platform": "x",
                "slot": "morning",
                "original_body": "30代後半から生え際が気になり始めたら、まずは市販育毛剤と医療機関処方薬の違いを整理しておくと無駄遣いを防ぎやすい。効果や副作用には個人差があるため医師へ相談するのが確実。",
                "body": "30代後半から生え際が気になり始めたら、まずは市販育毛剤と医療機関処方薬の違いを整理しておくと無駄遣いを防ぎやすい。効果や副作用には個人差があるため医師へ相談するのが確実。",
                "compliance": {
                    "status": "passed",
                    "rewrite_count": 0,
                    "violations": [],
                    "escalated": False,
                },
            },
            {
                "post_id": f"20261206_{profile_id}_x_noon_01",
                "profile": profile_id,
                "platform": "x",
                "slot": "noon",
                "original_body": "業界最安のオンラインAGAなら絶対に生えるので迷う必要なし。",
                "body": "主要5社を比較した中で費用を抑えやすい水準（最新料金は公式要確認）のオンラインAGAなら発毛効果が認められている成分が処方される場合がある（個人差あり）ので比較候補になる。",
                "compliance": {
                    "status": "passed",
                    "rewrite_count": 1,
                    "violations": [
                        {"rule_id": "KEIHYO_001", "law_category": "景品表示法", "name": "根拠なき最上級・No.1表記", "severity": "high", "matched_text": "業界最安"},
                        {"rule_id": "YAKUJI_001", "law_category": "薬機法", "name": "発毛・脱毛・治癒の効果断定", "severity": "high", "matched_text": "絶対に生える"},
                    ],
                    "escalated": False,
                },
            },
            {
                "post_id": f"20261206_{profile_id}_x_escalated_01",
                "profile": profile_id,
                "platform": "x",
                "slot": "night",
                "original_body": "あなたはAGA確定。たった7日でフサフサ、この薬を飲めば大丈夫。https://example.com/ng",
                "body": "あなたはAGA確定。たった7日でフサフサ、この薬を飲めば大丈夫。（詳細は固定ポスト／リプライ欄参照）",
                "compliance": {
                    "status": "escalated",
                    "rewrite_count": 2,
                    "violations": [
                        {"rule_id": "MEDAD_002", "law_category": "医療広告ガイドライン", "name": "医療行為の診断・処方断定", "severity": "critical", "matched_text": "あなたはAGA確定"},
                        {"rule_id": "MEDAD_001", "law_category": "医療広告ガイドライン", "name": "ビフォーアフター誇張表現", "severity": "high", "matched_text": "たった7日でフサフサ"},
                        {"rule_id": "STEALTH_001", "law_category": "ステマ規制", "name": "PR表記欠落", "severity": "critical", "matched_text": "(PR表記なし)"},
                    ],
                    "escalated": True,
                    "block_reason": "重大違反（MEDAD_002 / STEALTH_001）および最大2回リライト超過により自動公開ブロック",
                },
            },
        ]

    def get_compliance_monitor(self) -> dict[str, Any]:
        with self._lock:
            rules_cfg = self.load_compliance_rules()
            max_rewrites = int((rules_cfg.get("meta") or {}).get("max_auto_rewrites", 2))

            merged: dict[str, dict[str, Any]] = {}
            order: list[str] = []
            source = "sample"

            # draft_posts -> approved_posts -> escalations の順で最新審査状態を優先統合
            for fname, keys in (
                ("draft_posts.json", ("posts", "drafts", "items")),
                ("approved_posts.json", ("posts", "approved_posts", "items")),
                ("escalations.json", ("escalated_posts", "escalations", "posts", "items")),
            ):
                raw = _read_json_safe(self.data_dir / fname)
                if raw is None:
                    continue
                entries = _extract_list(raw, keys)
                if entries:
                    source = "file"
                for idx, entry in enumerate(entries):
                    pid = str(entry.get("post_id") or entry.get("id") or f"{fname}_{idx}")
                    if pid not in merged:
                        order.append(pid)
                        merged[pid] = dict(entry)
                    else:
                        # 既存draftのoriginal_bodyを保持しつつ審査済み情報で更新
                        prev = merged[pid]
                        updated = dict(prev)
                        updated.update(entry)
                        if not updated.get("original_body") and prev.get("body") and prev.get("body") != entry.get("body"):
                            updated["original_body"] = prev["body"]
                        merged[pid] = updated

            raw_items = [merged[pid] for pid in order] if source == "file" else self._build_sample_compliance_posts()

            normalized_items: list[dict[str, Any]] = []
            category_breakdown: dict[str, int] = {}
            passed_count = 0
            rewritten_count = 0
            escalated_count = 0
            max_rewrites_exceeded_count = 0

            for entry in raw_items:
                comp = entry.get("compliance") if isinstance(entry.get("compliance"), dict) else {}
                cstatus = str(comp.get("status") or entry.get("compliance_status") or "pending").lower()
                rewrite_count = int(comp.get("rewrite_count", entry.get("rewrite_count", 0)))
                escalated = bool(comp.get("escalated", False) or cstatus in ("escalated", "violation", "blocked", "failed"))
                violations = comp.get("violations") if isinstance(comp.get("violations"), list) else []

                if cstatus == "passed" and not escalated:
                    passed_count += 1
                if rewrite_count > 0:
                    rewritten_count += 1
                if escalated:
                    escalated_count += 1
                if escalated and rewrite_count >= max_rewrites:
                    max_rewrites_exceeded_count += 1

                for v in violations:
                    if isinstance(v, dict):
                        cat = str(v.get("law_category") or v.get("category") or "その他")
                    else:
                        cat = str(v)
                    category_breakdown[cat] = category_breakdown.get(cat, 0) + 1

                orig_body = str(entry.get("original_body") or comp.get("original_body") or entry.get("body") or "")
                final_body = str(entry.get("body") or comp.get("rewritten_body") or orig_body)
                diff_lines = _compute_diff_lines(orig_body, final_body)

                normalized_items.append(
                    {
                        "post_id": str(entry.get("post_id") or entry.get("id") or "unknown"),
                        "profile": str(entry.get("profile") or self.get_active_profile()),
                        "platform": str(entry.get("platform") or "x"),
                        "slot": str(entry.get("slot") or "—"),
                        "compliance_status": cstatus,
                        "rewrite_count": rewrite_count,
                        "max_rewrites_exceeded": escalated and rewrite_count >= max_rewrites,
                        "escalated": escalated,
                        "publish_blocked": escalated or cstatus != "passed",
                        "violations": violations,
                        "original_body": orig_body,
                        "body": final_body,
                        "was_rewritten": orig_body != final_body or rewrite_count > 0,
                        "diff_lines": diff_lines,
                        "block_reason": str(
                            comp.get("escalation_reason")
                            or comp.get("block_reason")
                            or entry.get("escalation_reason")
                            or entry.get("block_reason")
                            or ("コンプラ違反または最大リライト超過により公開ブロック中" if escalated else "")
                        ),
                    }
                )

            rules_list = rules_cfg.get("rules") or []
            return {
                "source": source,
                "summary": {
                    "total_checked": len(normalized_items),
                    "passed_count": passed_count,
                    "rewritten_count": rewritten_count,
                    "escalated_count": escalated_count,
                    "blocked_count": sum(1 for i in normalized_items if i["publish_blocked"]),
                    "max_rewrites_exceeded_count": max_rewrites_exceeded_count,
                    "max_auto_rewrites": max_rewrites,
                },
                "category_breakdown": category_breakdown,
                "items": normalized_items,
                "rules_catalog": {
                    "schema_version": rules_cfg.get("schema_version", "1.0.0"),
                    "rule_count": len(rules_list),
                    "max_auto_rewrites": max_rewrites,
                    "rules": [
                        {
                            "rule_id": r.get("rule_id"),
                            "law_category": r.get("law_category"),
                            "name": r.get("name"),
                            "severity": r.get("severity"),
                            "auto_rewritable": bool(r.get("auto_rewritable", False)),
                        }
                        for r in rules_list
                    ],
                },
            }

    def check_compliance_text(
        self,
        *,
        text: str,
        platform: str = "x",
        is_sales_post: bool = False,
        reply_body: str = "",
        offer_ids: list[str] | None = None,
        auto_rewrite: bool = True,
    ) -> dict[str, Any]:
        rules_cfg = self.load_compliance_rules()
        offers_cfg = self.load_offers()
        return evaluate_compliance(
            text,
            rules_config=rules_cfg,
            offers_config=offers_cfg,
            platform=platform,
            is_sales_post=is_sales_post,
            reply_body=reply_body,
            offer_ids=offer_ids,
            auto_rewrite=auto_rewrite,
        )

    # ------------------------------------------------------------------
    # ③ Meta Muse × Threads ブリッジパネル
    # ------------------------------------------------------------------
    def _build_muse_copy_bundle(self, item: dict[str, Any]) -> str:
        hashtags = item.get("hashtags") or []
        hashtag_str = " ".join(str(h) for h in hashtags)
        sections = [
            "=== Meta Muse への実行指示プロンプト ===",
            str(item.get("muse_instruction_prompt") or ""),
            "",
            "=== Threads 投稿本文（コンプラ審査PASS・承認済み） ===",
            str(item.get("threads_body") or ""),
        ]
        if hashtag_str:
            sections.extend(["", "=== 推奨ハッシュタグ ===", hashtag_str])
        if item.get("utm_profile_note"):
            sections.extend(["", "=== プロフ誘導・UTM計測設計 ===", str(item.get("utm_profile_note"))])
        return "\n".join(sections).strip()

    def _normalize_muse_item(self, raw: dict[str, Any], source_file: str | None = None) -> dict[str, Any]:
        item = dict(raw)
        qid = str(item.get("queue_id") or item.get("id") or "MUSE-UNKNOWN")
        item["queue_id"] = qid
        item["id"] = qid
        item["post_id"] = str(item.get("post_id") or qid)
        item["profile"] = str(item.get("profile") or self.get_active_profile())
        item["scheduled_at_jst"] = str(item.get("scheduled_at_jst") or "2026-12-06T21:45:00+09:00")
        item["slot"] = str(item.get("slot") or "night")
        status = str(item.get("status") or "queued").lower()
        item["status"] = status if status in ALLOWED_MUSE_STATUSES else "queued"

        item["compliance_status"] = str(item.get("compliance_status") or "passed").lower()
        item["approval_status"] = str(item.get("approval_status") or "approved").lower()
        item["compliance_badge"] = str(
            item.get("compliance_badge")
            or ("PASS (コンプラ適合・PR/個人差確認済)" if item["compliance_status"] == "passed" else "BLOCKED")
        )
        item["threads_body"] = str(item.get("threads_body") or item.get("body") or "")
        hashtags = item.get("hashtags")
        if isinstance(hashtags, str):
            hashtags = [h for h in hashtags.split() if h]
        elif not isinstance(hashtags, list):
            strategy = self.load_strategy()
            prof = (strategy.get("profiles") or {}).get(item["profile"]) or {}
            hashtags = list(prof.get("default_hashtags") or ["#AGA治療", "#オンライン診療"])
        item["hashtags"] = [str(h) for h in hashtags]

        item["utm_profile_note"] = str(
            item.get("utm_profile_note")
            or f"本文直リンク禁止。プロフィール固定リンク（?utm_source=threads&utm_medium=social&utm_campaign={item['profile']}_202612&utm_content={item['post_id']}）へ自然誘導（プロフ欄にPR表記あり）。"
        )
        if not item.get("muse_instruction_prompt"):
            item["muse_instruction_prompt"] = (
                f"以下の承認済みThreads投稿を {item['scheduled_at_jst']} 目安でThreadsアカウントへ投稿してください。\n"
                "・本文の改変・誇張表現の追加・外部URL直貼りは禁止です。\n"
                "・トーンは30代男性の落ち着いた実体験ベースを維持してください。\n"
                "・投稿完了後、投稿URLと初期インプレッションをログへ記録してください。"
            )
        item["copy_bundle"] = self._build_muse_copy_bundle(item)
        item["updated_at"] = str(item.get("updated_at") or utc_now_iso())
        item["status_history"] = list(item.get("status_history") or [])
        if source_file:
            item["_source_file"] = source_file
        return item

    def _build_sample_muse_queue(self) -> list[dict[str, Any]]:
        strategy = self.load_strategy()
        profile_id = self.get_active_profile()
        prof = (strategy.get("profiles") or {}).get(profile_id) or {}
        hashtags = list(prof.get("default_hashtags") or ["#AGA治療", "#オンライン診療", "#薄毛対策", "#30代男性"])
        lp_slug = prof.get("lp_slug", "aga-guide")

        return [
            self._normalize_muse_item(
                {
                    "queue_id": "MUSE-PREVIEW-001",
                    "post_id": f"20261206_{profile_id}_threads_morning_01",
                    "profile": profile_id,
                    "slot": "morning",
                    "scheduled_at_jst": "2026-12-07T08:15:00+09:00",
                    "status": "queued",
                    "compliance_status": "passed",
                    "approval_status": "approved",
                    "compliance_badge": "PASS (0 rewrites / PR・個人差確認済)",
                    "threads_body": (
                        "正直、30代後半になって会議室の照明の下で\n"
                        "自分の頭頂部が写った写真を見たときが一番こたえました。\n\n"
                        "ただ、焦って高額な対面契約に飛びつく前に\n"
                        "「診察料・配送料・解約条件」の3つだけ横並びで比べたら\n"
                        "意外と冷静に判断できたんですよね。\n\n"
                        "治療効果や副作用には個人差があるので、\n"
                        "まずは無料オンライン診療で医師に現状を聞くだけでも気持ちが楽になります。"
                    ),
                    "hashtags": hashtags,
                    "utm_profile_note": (
                        f"本文内URLなし（アルゴリズム評価保護）。プロフィールリンク先: "
                        f"https://example.com/{lp_slug}?utm_source=threads&utm_medium=social&utm_campaign={profile_id}_202612&utm_content=MUSE-PREVIEW-001_empathy"
                    ),
                    "muse_instruction_prompt": (
                        "【Meta Muse 実行指示】\n"
                        "1. 対象媒体: Threads（30〜45歳男性向け検証アカウント）\n"
                        "2. 投稿予定: 2026-12-07 08:15 JST\n"
                        "3. 厳守事項: 以下の承認済み本文を改変せずそのまま投稿。本文へのURL追記・効果断定表現の追加・過度な絵文字追加を禁止。\n"
                        "4. 導線設計: リンクはプロフィール欄のみ集約（PR表記済み）。投稿後にインプ・プロフ遷移数を計測レポートへ反映。"
                    ),
                }
            ),
            self._normalize_muse_item(
                {
                    "queue_id": "MUSE-PREVIEW-002",
                    "post_id": f"20261206_{profile_id}_threads_night_01",
                    "profile": profile_id,
                    "slot": "night",
                    "scheduled_at_jst": "2026-12-07T21:45:00+09:00",
                    "status": "handed_to_muse",
                    "compliance_status": "passed",
                    "approval_status": "approved",
                    "compliance_badge": "PASS (1 rewrite / デメリット併記済)",
                    "threads_body": (
                        "オンラインAGAクリニックのデメリットも先に置いておきます。\n\n"
                        "・対面でのマイクロスコープ診断は受けられない\n"
                        "・最安表示は長期まとめ買い条件のことが多い\n"
                        "・初期脱毛などの副作用リスクはゼロではない\n\n"
                        "この3つを納得した上で「通院ゼロで続けやすいか」で選ぶと失敗しにくいです。\n"
                        "主要5社の比較チェック表はプロフのリンクにまとめています（PRを含みます）。"
                    ),
                    "hashtags": hashtags[:3],
                    "utm_profile_note": (
                        f"夜枠プロフ誘導投稿（本文URLなし・PR表記あり）。UTMリンク: "
                        f"https://example.com/{lp_slug}?utm_source=threads&utm_medium=social&utm_campaign={profile_id}_202612&utm_content=MUSE-PREVIEW-002_loss_aversion"
                    ),
                    "muse_instruction_prompt": (
                        "【Meta Muse 実行指示】\n"
                        "1. 対象媒体: Threads 夜枠（2026-12-07 21:45 JST）\n"
                        "2. 厳守事項: デメリット3点と「PRを含みます」表記を必ず維持してそのまま投稿してください。\n"
                        "3. URL直貼りは禁止。プロフィールリンクへの自然導線を維持してください。"
                    ),
                }
            ),
        ]

    def _load_muse_queue_unlocked(self) -> tuple[list[dict[str, Any]], str]:
        items: list[dict[str, Any]] = []
        seen_ids: set[str] = set()
        source = "sample"

        # 1. data/muse_queue.json (SPEC.md 7.1 形式)
        single_path = self.data_dir / "muse_queue.json"
        if single_path.exists():
            raw = _read_json_safe(single_path)
            entries = _extract_list(raw, ("queue", "items", "muse_queue"))
            if entries or raw is not None:
                source = "file"
            for entry in entries:
                norm = self._normalize_muse_item(entry, source_file="muse_queue.json")
                if norm["queue_id"] not in seen_ids:
                    seen_ids.add(norm["queue_id"])
                    items.append(norm)

        # 2. data/muse_queue/*.json (ディレクトリ分割形式)
        dir_path = self.data_dir / "muse_queue"
        if dir_path.exists() and dir_path.is_dir():
            json_files = sorted(dir_path.glob("*.json"))
            if json_files:
                source = "file"
            for jf in json_files:
                raw = _read_json_safe(jf)
                if raw is None:
                    continue
                rel = f"muse_queue/{jf.name}"
                if isinstance(raw, dict) and any(k in raw for k in ("queue_id", "threads_body", "muse_instruction_prompt")):
                    entries = [raw]
                else:
                    entries = _extract_list(raw, ("queue", "items", "muse_queue"))
                for entry in entries:
                    norm = self._normalize_muse_item(entry, source_file=rel)
                    if norm["queue_id"] not in seen_ids:
                        seen_ids.add(norm["queue_id"])
                        items.append(norm)

        if source == "file":
            return items, "file"
        return self._build_sample_muse_queue(), "sample"

    def get_muse_queue(self) -> dict[str, Any]:
        with self._lock:
            items, source = self._load_muse_queue_unlocked()
            active_mode = self.get_bridge_mode()
            dry_run = self.is_dry_run()

            webhook_cfg = self._is_env_configured("META_MUSE_WEBHOOK_URL")
            webhook_secret_cfg = self._is_env_configured("META_MUSE_WEBHOOK_SECRET")
            mcp_cfg = self._is_env_configured("META_MUSE_MCP_ENDPOINT")
            threads_token_cfg = self._is_env_configured("THREADS_ACCESS_TOKEN")
            threads_uid_cfg = self._is_env_configured("THREADS_USER_ID")

            public_items = [{k: v for k, v in item.items() if k != "_source_file"} for item in items]

            summary = {
                "total": len(public_items),
                "queued": sum(1 for i in public_items if i["status"] == "queued"),
                "handed_to_muse": sum(1 for i in public_items if i["status"] == "handed_to_muse"),
                "dispatched": sum(1 for i in public_items if i["status"] == "dispatched"),
                "published": sum(1 for i in public_items if i["status"] == "published"),
                "failed": sum(1 for i in public_items if i["status"] == "failed"),
            }

            bridge_status = {
                "active_mode": active_mode,
                "dry_run": dry_run,
                "modes": [
                    {
                        "id": "queue",
                        "label": "プロンプトハンドオフ（Queue / 手動ワンクリック）",
                        "active": active_mode == "queue",
                        "ready": True,
                        "status_text": "常時利用可能（Human-Approval 最安全モード）",
                        "details": "承認済み投稿を構造化プロンプト＋本文＋プロフ誘導設計でコピーし、Meta Muse へそのまま渡します。",
                    },
                    {
                        "id": "mcp",
                        "label": "MCP / Webhook ブリッジ自動連携",
                        "active": active_mode in ("mcp", "webhook"),
                        "ready": mcp_cfg or webhook_cfg,
                        "status_text": (
                            "接続先設定済み（ドライラン検証中）"
                            if (mcp_cfg or webhook_cfg) and dry_run
                            else "接続先設定済み（本番連携可）"
                            if (mcp_cfg or webhook_cfg)
                            else "未設定（MCPスキーマ出力＆ドライラン対応）"
                        ),
                        "checks": {
                            "META_MUSE_MCP_ENDPOINT": mcp_cfg,
                            "META_MUSE_WEBHOOK_URL": webhook_cfg,
                            "META_MUSE_WEBHOOK_SECRET": webhook_secret_cfg,
                        },
                        "details": "MCP ツール3種（list_approved_queue / publish_item / report_metrics）または HMAC-SHA256 署名付き Webhook で連携します。",
                    },
                    {
                        "id": "threads_api",
                        "label": "Threads 公式API（2段階コンテナ方式）",
                        "active": active_mode == "threads_api",
                        "ready": threads_token_cfg and threads_uid_cfg,
                        "status_text": (
                            "トークン・ID設定済み（ドライラン検証中）"
                            if (threads_token_cfg and threads_uid_cfg) and dry_run
                            else "トークン・ID設定済み（2段階コンテナ公開可）"
                            if (threads_token_cfg and threads_uid_cfg)
                            else "未設定（オフラインペイロード検証モード）"
                        ),
                        "checks": {
                            "THREADS_ACCESS_TOKEN": threads_token_cfg,
                            "THREADS_USER_ID": threads_uid_cfg,
                        },
                        "details": "Step 1: POST /v1.0/{user_id}/threads（コンテナ作成）→ Step 2: POST /v1.0/{user_id}/threads_publish（公開）。",
                    },
                ],
            }

            return {
                "source": source,
                "summary": summary,
                "bridge_status": bridge_status,
                "mcp_tool_schema": _build_mcp_tool_schema(),
                "items": public_items,
            }

    def update_muse_queue_status(
        self,
        queue_id: str,
        *,
        status: str,
        note: str = "",
    ) -> tuple[int, dict[str, Any]]:
        norm_status = (status or "").strip().lower()
        if norm_status not in ALLOWED_MUSE_STATUSES:
            return 400, {
                "error": "invalid_status",
                "message": f"status は {', '.join(ALLOWED_MUSE_STATUSES)} のいずれかを指定してください。",
            }

        with self._lock:
            items, source = self._load_muse_queue_unlocked()
            target_idx: int | None = None
            for idx, item in enumerate(items):
                if item.get("queue_id") == queue_id or item.get("id") == queue_id:
                    target_idx = idx
                    break

            if target_idx is None:
                return 404, {
                    "error": "not_found",
                    "message": f"Meta Muse キュー '{queue_id}' が見つかりません。",
                }

            item = dict(items[target_idx])
            if norm_status in ("published", "dispatched"):
                if item.get("compliance_status") != "passed" or item.get("approval_status") != "approved":
                    return 409, {
                        "error": "publish_guardrail_blocked",
                        "message": "コンプラ合格かつHuman-Approval承認済みでないキューは公開状態へ遷移できません。",
                    }

            now = utc_now_iso()
            prev_status = item.get("status")
            item["status"] = norm_status
            item["updated_at"] = now
            hist = list(item.get("status_history") or [])
            hist.append(
                {
                    "timestamp": now,
                    "from": prev_status,
                    "to": norm_status,
                    "note": (note or "").strip(),
                }
            )
            item["status_history"] = hist
            items[target_idx] = item

            source_file = item.get("_source_file")
            persisted_to: str
            if source == "file" and source_file and source_file.startswith("muse_queue/"):
                target_path = self.data_dir / source_file
                raw = _read_json_safe(target_path)
                clean_item = {k: v for k, v in item.items() if k != "_source_file"}
                if isinstance(raw, dict) and any(k in raw for k in ("queue_id", "threads_body")):
                    _write_json_atomic(target_path, clean_item)
                else:
                    file_items = [
                        {k: v for k, v in it.items() if k != "_source_file"}
                        for it in items
                        if it.get("_source_file") == source_file
                    ]
                    _write_json_atomic(target_path, {"schema_version": "1.0.0", "updated_at": now, "queue": file_items})
                persisted_to = f"data/{source_file}"
            else:
                # muse_queue.json へ永続化（data/muse_queue/ ディレクトリのみ存在時はそちらへ）
                dir_path = self.data_dir / "muse_queue"
                single_path = self.data_dir / "muse_queue.json"
                if source == "sample" and dir_path.exists() and dir_path.is_dir() and not single_path.exists():
                    out_path = dir_path / "queue.json"
                    persisted_to = "data/muse_queue/queue.json"
                else:
                    out_path = single_path
                    persisted_to = "data/muse_queue.json"
                clean_all = [{k: v for k, v in it.items() if k != "_source_file"} for it in items]
                _write_json_atomic(
                    out_path,
                    {
                        "schema_version": "1.0.0",
                        "updated_at": now,
                        "bridge_mode": self.get_bridge_mode(),
                        "queue": clean_all,
                    },
                )

            public_item = {k: v for k, v in item.items() if k != "_source_file"}
            return 200, {
                "ok": True,
                "storage_path": persisted_to,
                "item": public_item,
            }

    # ------------------------------------------------------------------
    # ④ KPI ファネル＆収益ダッシュボード
    # ------------------------------------------------------------------
    def get_kpi_dashboard(self, *, preview_mode: str = "auto") -> dict[str, Any]:
        with self._lock:
            strategy = self.load_strategy()
            targets = strategy.get("kpi_targets_month3") or {}
            t_imp_min = int((targets.get("monthly_impressions") or {}).get("min", 300000))
            t_imp_max = int((targets.get("monthly_impressions") or {}).get("max", 500000))
            t_prof_min = float((targets.get("profile_visit_rate") or {}).get("min", 0.01))
            t_lp_min = float((targets.get("lp_ctr_from_profile") or {}).get("min", 0.10))
            t_lp_max = float((targets.get("lp_ctr_from_profile") or {}).get("max", 0.15))
            t_asp_min = float((targets.get("asp_ctr_from_lp") or {}).get("min", 0.20))
            t_asp_max = float((targets.get("asp_ctr_from_lp") or {}).get("max", 0.30))
            t_cvr_min = float((targets.get("cvr_from_asp_click") or {}).get("min", 0.05))
            t_cvr_max = float((targets.get("cvr_from_asp_click") or {}).get("max", 0.10))
            t_cv_min = int((targets.get("monthly_conversions") or {}).get("min", 3))
            t_cv_max = int((targets.get("monthly_conversions") or {}).get("max", 20))
            t_rev_min = int((targets.get("monthly_revenue_jpy") or {}).get("min", 50000))
            t_rev_max = int((targets.get("monthly_revenue_jpy") or {}).get("max", 300000))
            t_neg_cv = int(targets.get("special_unit_price_negotiation_threshold_cv", 10))

            raw_report = _read_json_safe(self.data_dir / "kpi_report.json")
            has_file = isinstance(raw_report, dict)

            if has_file and preview_mode != "sample" and preview_mode != "zero":
                source = "file"
                mode_label = "実測レポート (data/kpi_report.json)"
                metrics_src = raw_report.get("summary") or raw_report.get("metrics") or raw_report
                impressions = int(metrics_src.get("monthly_impressions", metrics_src.get("impressions", 0)) or 0)
                profile_visits = int(metrics_src.get("profile_visits", 0) or 0)
                lp_visits = int(metrics_src.get("lp_visits", metrics_src.get("lp_clicks", 0)) or 0)
                asp_clicks = int(metrics_src.get("asp_clicks", 0) or 0)
                conversions = int(metrics_src.get("monthly_conversions", metrics_src.get("conversions", 0)) or 0)
                revenue_jpy = int(metrics_src.get("monthly_revenue_jpy", metrics_src.get("revenue_jpy", 0)) or 0)

                profile_rate = float(
                    metrics_src.get("profile_visit_rate")
                    if metrics_src.get("profile_visit_rate") is not None
                    else (profile_visits / impressions if impressions > 0 else 0.0)
                )
                lp_ctr = float(
                    metrics_src.get("lp_ctr_from_profile")
                    if metrics_src.get("lp_ctr_from_profile") is not None
                    else (lp_visits / profile_visits if profile_visits > 0 else 0.0)
                )
                asp_ctr = float(
                    metrics_src.get("asp_ctr_from_lp")
                    if metrics_src.get("asp_ctr_from_lp") is not None
                    else (asp_clicks / lp_visits if lp_visits > 0 else 0.0)
                )
                cvr = float(
                    metrics_src.get("cvr_from_asp_click")
                    if metrics_src.get("cvr_from_asp_click") is not None
                    else (conversions / asp_clicks if asp_clicks > 0 else 0.0)
                )
                hook_performance = list(raw_report.get("hook_performance") or raw_report.get("winning_patterns") or [])
            elif preview_mode == "sample":
                source = "sample"
                mode_label = "立ち上げ2ヶ月目シミュレーション（サンプル表示）"
                impressions = 240000
                profile_visits = 2880
                lp_visits = 317
                asp_clicks = 57
                conversions = 4
                revenue_jpy = 72000
                profile_rate = profile_visits / impressions
                lp_ctr = lp_visits / profile_visits
                asp_ctr = asp_clicks / lp_visits
                cvr = conversions / asp_clicks
                hook_performance = [
                    {"hook_type": "loss_aversion", "label": "損失回避型", "impressions": 86000, "profile_visit_rate": 0.0138, "status": "winner"},
                    {"hook_type": "concrete_numbers", "label": "具体数値・比較型", "impressions": 74000, "profile_visit_rate": 0.0124, "status": "strong"},
                    {"hook_type": "target_callout", "label": "ターゲット名指し型", "impressions": 48000, "profile_visit_rate": 0.0108, "status": "baseline"},
                    {"hook_type": "myth_busting", "label": "常識否定型", "impressions": 32000, "profile_visit_rate": 0.0085, "status": "improve"},
                ]
            else:
                source = "zero"
                mode_label = "初期ベースライン（data/kpi_report.json 未生成）"
                impressions = 0
                profile_visits = 0
                lp_visits = 0
                asp_clicks = 0
                conversions = 0
                revenue_jpy = 0
                profile_rate = 0.0
                lp_ctr = 0.0
                asp_ctr = 0.0
                cvr = 0.0
                hook_performance = [
                    {"hook_type": "loss_aversion", "label": "損失回避型", "impressions": 0, "profile_visit_rate": 0.0, "status": "pending"},
                    {"hook_type": "concrete_numbers", "label": "具体数値・比較型", "impressions": 0, "profile_visit_rate": 0.0, "status": "pending"},
                    {"hook_type": "myth_busting", "label": "常識否定型", "impressions": 0, "profile_visit_rate": 0.0, "status": "pending"},
                    {"hook_type": "target_callout", "label": "ターゲット名指し型", "impressions": 0, "profile_visit_rate": 0.0, "status": "pending"},
                ]

            def _pct(val: float, target: float) -> float:
                if target <= 0:
                    return 0.0
                return round((val / target) * 100.0, 1)

            def _stage_status(val: float, target_min: float) -> str:
                if impressions == 0 and val == 0:
                    return "not_started"
                ratio = val / target_min if target_min > 0 else 0.0
                if ratio >= 1.0:
                    return "on_track"
                if ratio >= 0.75:
                    return "attention"
                return "bottleneck"

            funnel_stages = [
                {
                    "id": "monthly_impressions",
                    "label": "月間インプレッション",
                    "unit": "imp",
                    "current": impressions,
                    "current_display": f"{impressions:,}",
                    "target_min": t_imp_min,
                    "target_max": t_imp_max,
                    "target_display": f"{t_imp_min:,}〜{t_imp_max:,}",
                    "attainment_pct": _pct(impressions, t_imp_min),
                    "status": _stage_status(impressions, t_imp_min),
                    "advice": "冒頭フック4型（特に損失回避・具体数値型）の1行目ABテストと Threads 会話調リライト投稿数を強化。",
                },
                {
                    "id": "profile_visit_rate",
                    "label": "プロフィール遷移率",
                    "unit": "%",
                    "current": round(profile_rate * 100, 2),
                    "current_display": f"{profile_rate * 100:.2f}%",
                    "target_min": round(t_prof_min * 100, 2),
                    "target_max": None,
                    "target_display": f"{t_prof_min * 100:.1f}% 以上",
                    "attainment_pct": _pct(profile_rate, t_prof_min),
                    "status": _stage_status(profile_rate, t_prof_min),
                    "advice": "「30代検証オタク」の専門性・一次比較表の存在を投稿末尾で明示し、プロフ訪問動機を強化。",
                },
                {
                    "id": "lp_ctr_from_profile",
                    "label": "LP遷移率（プロフ→比較LP）",
                    "unit": "%",
                    "current": round(lp_ctr * 100, 2),
                    "current_display": f"{lp_ctr * 100:.2f}%",
                    "target_min": round(t_lp_min * 100, 2),
                    "target_max": round(t_lp_max * 100, 2),
                    "target_display": f"{t_lp_min * 100:.0f}〜{t_lp_max * 100:.0f}%",
                    "attainment_pct": _pct(lp_ctr, t_lp_min),
                    "status": _stage_status(lp_ctr, t_lp_min),
                    "advice": "プロフィール文・固定ポスト・X夜リプライの比較ベネフィットとPR表記の安心感を磨く。",
                },
                {
                    "id": "asp_ctr_from_lp",
                    "label": "ASPクリック率（LP→公式）",
                    "unit": "%",
                    "current": round(asp_ctr * 100, 2),
                    "current_display": f"{asp_ctr * 100:.2f}%",
                    "target_min": round(t_asp_min * 100, 2),
                    "target_max": round(t_asp_max * 100, 2),
                    "target_display": f"{t_asp_min * 100:.0f}〜{t_asp_max * 100:.0f}%",
                    "attainment_pct": _pct(asp_ctr, t_asp_min),
                    "status": _stage_status(asp_ctr, t_asp_min),
                    "advice": "比較LPのファーストビュー比較表・デメリット併記・タイプ別おすすめCTAボタン位置を改善。",
                },
                {
                    "id": "cvr_from_asp_click",
                    "label": "CVR（ASPクリック→予約/処方）",
                    "unit": "%",
                    "current": round(cvr * 100, 2),
                    "current_display": f"{cvr * 100:.2f}%",
                    "target_min": round(t_cvr_min * 100, 2),
                    "target_max": round(t_cvr_max * 100, 2),
                    "target_display": f"{t_cvr_min * 100:.0f}〜{t_cvr_max * 100:.0f}%",
                    "attainment_pct": _pct(cvr, t_cvr_min),
                    "status": _stage_status(cvr, t_cvr_min),
                    "advice": "診察料・配送料・解約条件の事前ミスマッチをLP上で解消し、納得度を高めてから遷移させる。",
                },
                {
                    "id": "monthly_revenue_jpy",
                    "label": "月間売上（高単価ASP）",
                    "unit": "JPY",
                    "current": revenue_jpy,
                    "current_display": f"¥{revenue_jpy:,}",
                    "target_min": t_rev_min,
                    "target_max": t_rev_max,
                    "target_display": f"¥{t_rev_min:,}〜¥{t_rev_max:,}",
                    "attainment_pct": _pct(revenue_jpy, t_rev_min),
                    "status": _stage_status(revenue_jpy, t_rev_min),
                    "advice": f"月間CV {t_neg_cv} 件達成でASP特単交渉メールを自動起票し、単価アップで収益効率を最大化。",
                },
            ]

            # ボトルネック自動診断
            if source == "zero":
                bottlenecks = [
                    {
                        "stage_id": "phase1_launch",
                        "severity": "info",
                        "title": "データ計測開始前（Phase 1 立ち上げ中）",
                        "detail": "パイプライン実行またはサンプル切替により、3ヶ月目KPI目標に対するファネル診断を確認できます。",
                    }
                ]
            else:
                sorted_stages = sorted(funnel_stages[:5], key=lambda s: s["attainment_pct"])
                weak = [s for s in sorted_stages if s["attainment_pct"] < 100.0]
                if not weak:
                    bottlenecks = [
                        {
                            "stage_id": "all_on_track",
                            "severity": "ok",
                            "title": "全ファネル指標が3ヶ月目目標下限をクリア",
                            "detail": "特単交渉（10CV以上）と第2プロファイル（hair_removal 等）への横展開を検討できる水準です。",
                        }
                    ]
                else:
                    bottlenecks = [
                        {
                            "stage_id": s["id"],
                            "severity": "danger" if s["attainment_pct"] < 75.0 else "warn",
                            "title": f"ボトルネック候補: {s['label']}（目標比 {s['attainment_pct']}%）",
                            "detail": f"現在 {s['current_display']} / 目標 {s['target_display']} — 改善案: {s['advice']}",
                        }
                        for s in weak[:2]
                    ]

            return {
                "source": source,
                "has_report_file": has_file,
                "mode_label": mode_label,
                "active_profile": self.get_active_profile(),
                "summary": {
                    "impressions": impressions,
                    "profile_visits": profile_visits,
                    "lp_visits": lp_visits,
                    "asp_clicks": asp_clicks,
                    "conversions": conversions,
                    "revenue_jpy": revenue_jpy,
                    "monthly_conversions_target": f"{t_cv_min}〜{t_cv_max}件",
                    "negotiation_threshold_cv": t_neg_cv,
                    "negotiation_ready": conversions >= t_neg_cv,
                },
                "funnel_stages": funnel_stages,
                "bottlenecks": bottlenecks,
                "hook_performance": hook_performance,
            }

    # ------------------------------------------------------------------
    # ⑤ API 接続ステータス＆設定診断（完全シークレットマスク）
    # ------------------------------------------------------------------
    def get_integrations_status(self) -> dict[str, Any]:
        with self._lock:
            dry_run = self.is_dry_run()
            bridge_mode = self.get_bridge_mode()
            active_profile = self.get_active_profile()

            raw_model = str(self._env().get("GEMINI_MODEL", "gemini-2.5-flash")).strip()
            gemini_model = raw_model if SAFE_MODEL_PATTERN.match(raw_model) else "gemini-2.5-flash"

            raw_app_env = str(self._env().get("APP_ENV", "development")).strip().lower()
            app_env = raw_app_env if raw_app_env in ("development", "staging", "production") else "development"

            groups_out: list[dict[str, Any]] = []
            env_vars_flat: dict[str, dict[str, Any]] = {}

            for grp in SECRET_ENV_GROUPS:
                vars_out: list[dict[str, Any]] = []
                for v in grp["vars"]:
                    name = v["name"]
                    configured = self._is_env_configured(name)
                    entry = {
                        "name": name,
                        "role": v["role"],
                        "required_for_live": bool(v["required_for_live"]),
                        "configured": configured,
                        # 先頭・末尾文字や長さを一切含めない完全固定マスク表示
                        "masked_display": "••••••••（設定済み）" if configured else "未設定",
                    }
                    vars_out.append(entry)
                    env_vars_flat[name] = {
                        "configured": configured,
                        "masked_display": entry["masked_display"],
                    }

                gid = grp["group_id"]
                if gid == "gemini":
                    ready_live = env_vars_flat["GEMINI_API_KEY"]["configured"]
                    status_code = (
                        "dry_run_configured"
                        if ready_live and dry_run
                        else "live_ready"
                        if ready_live
                        else "offline_fallback"
                    )
                    status_label = (
                        "設定済み（DRY_RUN 検証モード）"
                        if status_code == "dry_run_configured"
                        else "接続可能（本番モード）"
                        if status_code == "live_ready"
                        else "オフライン決定論フォールバック稼働中"
                    )
                elif gid == "x_api":
                    oauth1_ready = all(
                        env_vars_flat[k]["configured"]
                        for k in ("X_API_KEY", "X_API_SECRET", "X_ACCESS_TOKEN", "X_ACCESS_TOKEN_SECRET")
                    )
                    bearer_ready = env_vars_flat["X_BEARER_TOKEN"]["configured"]
                    status_code = (
                        "dry_run_configured"
                        if (oauth1_ready or bearer_ready) and dry_run
                        else "live_ready"
                        if oauth1_ready
                        else "partial"
                        if bearer_ready
                        else "dry_run_unconfigured"
                    )
                    status_label = (
                        "認証設定済み（DRY_RUN 検証モード）"
                        if status_code == "dry_run_configured"
                        else "OAuth 1.0a 配信可能（本番モード）"
                        if status_code == "live_ready"
                        else "Bearer のみ設定済み（投稿には OAuth 1.0a 必要）"
                        if status_code == "partial"
                        else "未設定（安全ドライランモード）"
                    )
                else:
                    muse_ready = (
                        bridge_mode == "queue"
                        or (bridge_mode == "mcp" and env_vars_flat["META_MUSE_MCP_ENDPOINT"]["configured"])
                        or (bridge_mode == "webhook" and env_vars_flat["META_MUSE_WEBHOOK_URL"]["configured"])
                        or (
                            bridge_mode == "threads_api"
                            and env_vars_flat["THREADS_ACCESS_TOKEN"]["configured"]
                            and env_vars_flat["THREADS_USER_ID"]["configured"]
                        )
                    )
                    status_code = (
                        "queue_ready"
                        if bridge_mode == "queue"
                        else "dry_run_configured"
                        if muse_ready and dry_run
                        else "live_ready"
                        if muse_ready
                        else "dry_run_unconfigured"
                    )
                    status_label = (
                        "プロンプトハンドオフ稼働中（queue モード）"
                        if status_code == "queue_ready"
                        else f"{bridge_mode} 設定済み（DRY_RUN 検証モード）"
                        if status_code == "dry_run_configured"
                        else f"{bridge_mode} 接続可能（本番モード）"
                        if status_code == "live_ready"
                        else f"{bridge_mode} 未設定（安全ドライランモード）"
                    )

                groups_out.append(
                    {
                        "group_id": gid,
                        "name": grp["name"],
                        "description": grp["description"],
                        "status": status_code,
                        "status_label": status_label,
                        "configured_count": sum(1 for v in vars_out if v["configured"]),
                        "total_vars": len(vars_out),
                        "variables": vars_out,
                    }
                )

            return {
                "runtime": {
                    "app_env": app_env,
                    "active_profile": active_profile,
                    "dry_run": dry_run,
                    "mode_label": "ドライラン検証モード（外部送信停止）" if dry_run else "本番実行モード（承認済みのみ送信可）",
                    "meta_muse_bridge_mode": bridge_mode,
                    "gemini_model": gemini_model,
                    "dotenv_file_present": (self.repo_root / ".env").exists(),
                },
                "variables": env_vars_flat,
                "integrations": groups_out,
                "security_guardrails": [
                    {
                        "id": "zero_secret_exposure",
                        "label": "シークレット完全マスク保護",
                        "active": True,
                        "detail": "環境変数の実値・先頭末尾文字・長さはAPI/UIへ一切返却しません。",
                    },
                    {
                        "id": "no_unapproved_publish",
                        "label": "未承認・コンプラ違反投稿の自動公開禁止",
                        "active": True,
                        "detail": "escalated / violation 投稿は自動公開フラグが常に false にロックされます。",
                    },
                    {
                        "id": "no_pii_storage",
                        "label": "機密・個人情報・口座情報の非保持",
                        "active": True,
                        "detail": "個人情報・銀行口座・本人確認書類・決済情報は本システムに保存しません。",
                    },
                    {
                        "id": "no_auto_legal_consent",
                        "label": "ASP/SNS 規約同意の自動代行禁止",
                        "active": True,
                        "detail": "ASP登録・SNSアカウント開設・法的同意は人間が実施します。",
                    },
                ],
            }

    # ------------------------------------------------------------------
    # ⑥ Swarm Issue バックログビュー（読み取り専用）
    # ------------------------------------------------------------------
    def get_issues(self) -> dict[str, Any]:
        with self._lock:
            idx_path = self.issues_dir / "index.json"
            raw = _read_json_safe(idx_path)
            if not isinstance(raw, dict):
                return {
                    "available": False,
                    "project": "sns-affiliate-ops",
                    "updated_at": None,
                    "summary": {
                        "total": 0,
                        "done": 0,
                        "in_review": 0,
                        "in_progress": 0,
                        "open": 0,
                        "ready": 0,
                        "blocked": 0,
                        "progress_pct": 0.0,
                    },
                    "issues": [],
                }

            raw_issues = raw.get("issues") if isinstance(raw.get("issues"), list) else []
            status_by_id = {
                int(item["id"]): str(item.get("status", "open"))
                for item in raw_issues
                if isinstance(item, dict) and item.get("id") is not None
            }

            enriched: list[dict[str, Any]] = []
            for item in raw_issues:
                if not isinstance(item, dict):
                    continue
                iid = int(item.get("id", 0))
                status = str(item.get("status", "open"))
                blockers = [int(b) for b in (item.get("blocked_by") or [])]
                unmet = [b for b in blockers if status_by_id.get(b) != "done"]
                is_ready = status == "open" and len(unmet) == 0

                enriched.append(
                    {
                        "id": iid,
                        "file": str(item.get("file") or ""),
                        "title": str(item.get("title") or ""),
                        "priority": str(item.get("priority") or "P2"),
                        "status": status,
                        "area": str(item.get("area") or ""),
                        "labels": list(item.get("labels") or []),
                        "blocked_by": blockers,
                        "unmet_blockers": unmet,
                        "is_ready": is_ready,
                        "claimed_by": item.get("claimed_by"),
                        "reviewed_by": item.get("reviewed_by"),
                        "updated_at": item.get("updated_at"),
                        "completion_summary": str(item.get("completion_summary") or ""),
                    }
                )

            enriched.sort(key=lambda x: (PRIORITY_ORDER.get(x["priority"], 9), x["id"]))
            total = len(enriched)
            done = sum(1 for i in enriched if i["status"] == "done")
            in_review = sum(1 for i in enriched if i["status"] == "in_review")
            in_progress = sum(1 for i in enriched if i["status"] == "in_progress")
            open_cnt = sum(1 for i in enriched if i["status"] == "open")
            ready_cnt = sum(1 for i in enriched if i["is_ready"])
            blocked_cnt = sum(1 for i in enriched if i["status"] == "open" and not i["is_ready"])

            return {
                "available": True,
                "project": str(raw.get("project") or "sns-affiliate-ops"),
                "updated_at": raw.get("updated_at"),
                "summary": {
                    "total": total,
                    "done": done,
                    "in_review": in_review,
                    "in_progress": in_progress,
                    "open": open_cnt,
                    "ready": ready_cnt,
                    "blocked": blocked_cnt,
                    "progress_pct": round((done / total) * 100.0, 1) if total > 0 else 0.0,
                },
                "issues": enriched,
            }

    # ------------------------------------------------------------------
    # 総合サマリー (ヘッダー＆ナビバッジ用)
    # ------------------------------------------------------------------
    def get_overview(self) -> dict[str, Any]:
        strategy = self.load_strategy()
        profile_id = self.get_active_profile()
        profile = (strategy.get("profiles") or {}).get(profile_id) or {}
        offers = [o for o in (self.load_offers().get("offers") or []) if o.get("genre") == profile_id]

        approvals = self.get_approvals()
        compliance = self.get_compliance_monitor()
        muse = self.get_muse_queue()
        issues = self.get_issues()
        lp_previews = self.list_lp_previews()

        return {
            "active_profile": {
                "id": profile_id,
                "display_name": profile.get("display_name", profile_id),
                "short_name": profile.get("short_name", profile_id),
                "available_profiles": strategy.get("available_profiles") or ["aga", "hair_removal", "skincare_d2c"],
                "offers": [
                    {"offer_id": o.get("offer_id"), "name": o.get("name")}
                    for o in offers
                ],
            },
            "runtime": {
                "dry_run": self.is_dry_run(),
                "meta_muse_bridge_mode": self.get_bridge_mode(),
            },
            "badges": {
                "pending_approvals": approvals["summary"]["pending"],
                "compliance_escalations": compliance["summary"]["escalated_count"],
                "muse_queued": muse["summary"]["queued"],
                "ready_issues": issues["summary"]["ready"],
                "done_issues": issues["summary"]["done"],
                "total_issues": issues["summary"]["total"],
            },
            "lp_previews": lp_previews,
            "timestamp": utc_now_iso(),
        }
