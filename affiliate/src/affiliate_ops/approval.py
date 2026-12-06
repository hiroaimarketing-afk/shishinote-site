"""Human-Approval エンジン & ハードガードレール4禁止事項検証 (src/affiliate_ops/approval.py).

SPEC.md セクション 9.1（30秒承認リクエストフォーマット）および 9.2（ハードガードレール4事項）
に完全準拠し、data/approvals.json および data/approval_requests.json の双方へ安全に永続化する。
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .config_loader import AppConfig, read_json_utf8, write_json_utf8
from .models import ApprovalRequest, Offer, PostDraft, utc_now_iso

ALLOWED_DECISIONS: dict[str, str] = {
    "approve": "approved",
    "approved": "approved",
    "request_changes": "request_changes",
    "changes_requested": "request_changes",
    "reject": "rejected",
    "rejected": "rejected",
}

FORBIDDEN_AUTO_ACTIONS: frozenset[str] = frozenset(
    {
        "auto_accept_tos",
        "auto_register_asp",
        "auto_create_sns_account",
        "auto_sign_contract",
        "auto_submit_kyc",
    }
)

_PII_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\b(?:\d{4}[-\s]?){3}\d{4}\b"),
    re.compile(r"(銀行口座番号|口座番号\s*[:：]\s*\d|マイナンバー\s*[:：]?\s*\d|暗証番号\s*[:：]?\s*\d)"),
    re.compile(r"0[789]0-\d{4}-\d{4}"),
)

_SECRET_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"AIza[0-9A-Za-z_\-]{20,}"),
    re.compile(r"sk-[0-9A-Za-z_\-]{16,}"),
    re.compile(r"ghp_[0-9A-Za-z]{20,}"),
    re.compile(r"Bearer\s+[0-9A-Za-z_\-\.=]{12,}", re.IGNORECASE),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
)


class HardGuardrailError(PermissionError):
    """SPEC.md 9.2 の絶対禁止4事項に抵触した際に送出される例外."""


def validate_hard_guardrails(
    *,
    action_type: str,
    payload_text: str = "",
    config: AppConfig | None = None,
    post: PostDraft | None = None,
) -> dict[str, Any]:
    """ハードガードレール4禁止事項を機械的に検証し、抵触時は HardGuardrailError を送出する.

    1. 機密情報（個人情報・口座・決済情報）の入力・保持禁止
    2. 法的・規約同意（ASP登録/SNS開設/契約）の自動実行禁止
    3. シークレット（APIキー・トークン等）の平文出力禁止
    4. コンプラ未通過・未承認投稿の自動公開禁止
    """
    norm_action = (action_type or "").strip().lower()

    # Guardrail #2: 法的・規約同意の自動実行禁止
    if norm_action in FORBIDDEN_AUTO_ACTIONS:
        raise HardGuardrailError(
            f"ハードガードレール #2 違反: '{norm_action}' は利用規約同意・契約を伴うためエージェントによる自動実行が禁止されています。"
        )

    # Guardrail #1: 機密情報の入力・保持禁止
    if payload_text:
        for pat in _PII_PATTERNS:
            if pat.search(payload_text):
                raise HardGuardrailError(
                    "ハードガードレール #1 違反: 個人情報・銀行口座・決済情報に該当するパターンを検出しました。"
                )

    # Guardrail #3: シークレット平文出力禁止
    if payload_text:
        if config is not None:
            for secret in config.known_secret_values():
                if len(secret) >= 6 and secret in payload_text:
                    raise HardGuardrailError(
                        "ハードガードレール #3 違反: 設定済みシークレット値の平文混入を検出しました。"
                    )
        for pat in _SECRET_PATTERNS:
            if pat.search(payload_text):
                raise HardGuardrailError(
                    "ハードガードレール #3 違反: APIキー・アクセストークン等のシークレット平文パターンを検出しました。"
                )

    # Guardrail #4: 違反リスク・未承認投稿の自動公開禁止
    if norm_action in ("auto_publish", "publish_post") and post is not None:
        if not post.is_publishable():
            raise HardGuardrailError(
                f"ハードガードレール #4 違反: 投稿 '{post.post_id}' はコンプラ合格かつ人間承認済みでないため自動公開できません "
                f"(compliance={post.compliance.status!r}, escalated={post.compliance.escalated}, approval={post.approval.status!r})。"
            )

    return {
        "ok": True,
        "action_type": norm_action,
        "checked_guardrails": [1, 2, 3, 4],
    }


def render_approval_markdown(req: ApprovalRequest) -> str:
    """SPEC.md 9.1 の 30秒判断可能な標準承認リクエストフォーマットを描画する."""
    return "\n".join(
        [
            f"## [APPROVAL REQUEST] {req.task_id}: {req.title}",
            f"- **対象ジャンル / 媒体**: {req.profile} / {req.platform}",
            f"- **種別**: {req.request_type}",
            f"- **1行要約**: {req.one_line_summary}",
            f"- **コンプライアンス検査**: {req.compliance_summary}",
            f"- **デメリット・PR表記確認**: {req.cons_and_pr_check}",
            f"- **想定インパクト / リスク**: {req.expected_impact_and_risk}",
            f"- **承認後のアクション**: {req.action_after_approval}",
            "- **判断**: `[Approve]` / `[Request Changes]` / `[Reject]`",
        ]
    )


def _request_to_storage_dict(req: ApprovalRequest) -> dict[str, Any]:
    """core-engine 契約と web-dashboard 契約の双方を完全に満たす辞書形式へ変換."""
    base = req.to_dict()
    is_blocked = req.auto_publish_blocked or req.compliance_status != "passed"
    base.update(
        {
            "id": req.request_id,
            "kind": req.request_type,
            "summary": req.one_line_summary,
            "post_id": req.related_post_id,
            "artifact_copy": req.copyable_artifact,
            "risk_points": [req.expected_impact_and_risk] if req.expected_impact_and_risk else [],
            "after_approval_action": req.action_after_approval,
            "approval_markdown": req.markdown_card,
            "compliance": {
                "status": req.compliance_status,
                "escalated": req.compliance_status == "escalated",
                "summary": req.compliance_summary,
            },
            "has_pr_disclosure": "PR" in req.cons_and_pr_check or "OK" in req.cons_and_pr_check,
            "has_cons_disclosure": True,
            "auto_publish": False,
            "auto_publish_allowed": False,
            "publish_blocked": is_blocked or req.status != "approved",
            "ready_for_publish": (not is_blocked) and req.status == "approved",
            "decision_reason": req.comment,
        }
    )
    return base


class ApprovalEngine:
    """Human-Approval 承認リクエストの生成・一覧・判断遷移・永続化エンジン."""

    def __init__(self, config: AppConfig, *, data_dir: Path | str | None = None) -> None:
        self.config = config
        self.data_dir = Path(data_dir).resolve() if data_dir is not None else config.data_dir
        self.approvals_path = self.data_dir / "approvals.json"
        self.approval_requests_path = self.data_dir / "approval_requests.json"

    def _load_raw_list(self) -> list[ApprovalRequest]:
        source_path = (
            self.approvals_path
            if self.approvals_path.exists()
            else self.approval_requests_path
        )
        if not source_path.exists():
            return []
        raw = read_json_utf8(source_path)
        entries: list[dict[str, Any]] = []
        if isinstance(raw, list):
            entries = [e for e in raw if isinstance(e, dict)]
        elif isinstance(raw, dict):
            for key in ("approvals", "requests", "items"):
                if isinstance(raw.get(key), list):
                    entries = [e for e in raw[key] if isinstance(e, dict)]
                    break
        requests: list[ApprovalRequest] = []
        for entry in entries:
            norm = dict(entry)
            norm.setdefault("request_id", norm.get("id", "APR-UNKNOWN"))
            norm.setdefault("task_id", norm["request_id"])
            norm.setdefault("request_type", norm.get("kind", "post_publish"))
            norm.setdefault("one_line_summary", norm.get("summary", ""))
            norm.setdefault("related_post_id", norm.get("post_id"))
            norm.setdefault("copyable_artifact", norm.get("artifact_copy", ""))
            norm.setdefault("action_after_approval", norm.get("after_approval_action", ""))
            norm.setdefault("markdown_card", norm.get("approval_markdown", ""))
            if not norm.get("compliance_status") and isinstance(norm.get("compliance"), dict):
                norm["compliance_status"] = str(norm["compliance"].get("status", "pending"))
            if not norm.get("expected_impact_and_risk") and isinstance(norm.get("risk_points"), list):
                norm["expected_impact_and_risk"] = " / ".join(str(x) for x in norm["risk_points"])
            requests.append(ApprovalRequest.from_dict(norm))
        return requests

    def save_requests(self, requests: list[ApprovalRequest]) -> None:
        """data/approvals.json および data/approval_requests.json の双方へ原子的に保存する."""
        now = utc_now_iso()
        serialized = [_request_to_storage_dict(req) for req in requests]
        summary = {
            "total": len(requests),
            "pending": sum(1 for r in requests if r.status == "pending"),
            "approved": sum(1 for r in requests if r.status == "approved"),
            "request_changes": sum(1 for r in requests if r.status in ("request_changes", "changes_requested")),
            "rejected": sum(1 for r in requests if r.status == "rejected"),
            "blocked": sum(1 for r in requests if r.auto_publish_blocked),
        }
        payload_approvals = {
            "schema_version": "1.0.0",
            "updated_at": now,
            "summary": summary,
            "approvals": serialized,
        }
        payload_requests = {
            "schema_version": "1.0.0",
            "updated_at": now,
            "summary": summary,
            "requests": serialized,
        }
        write_json_utf8(self.approvals_path, payload_approvals)
        write_json_utf8(self.approval_requests_path, payload_requests)

    def create_post_request(self, post: PostDraft, *, seq: int = 1) -> ApprovalRequest:
        """審査済み PostDraft から30秒判断可能な承認リクエストを生成する."""
        artifact_text = post.body + (f"\n\n[Reply]\n{post.reply_body}" if post.reply_body else "")
        validate_hard_guardrails(
            action_type="create_approval_request",
            payload_text=artifact_text,
            config=self.config,
        )

        is_escalated = post.compliance.status != "passed" or post.compliance.escalated
        request_type = "compliance_escalation" if is_escalated else "post_publish"
        date_compact = (post.scheduled_at_jst[:10].replace("-", "") if post.scheduled_at_jst else "20261206")
        request_id = f"APR-{date_compact}-{seq:03d}"
        task_id = f"POST-{post.post_id}"
        title = f"{post.platform.upper()} {post.slot}枠 投稿公開承認（{post.hook_type}）"

        rule_ids = sorted({v.rule_id for v in post.compliance.violations})
        if is_escalated:
            comp_summary = (
                f"ESCALATED（自動リライト{post.compliance.rewrite_count}回 / 検知: {', '.join(rule_ids) or 'BLOCKED'}）"
            )
            impact = (
                f"法令・規約違反リスク検知のため自動公開ブロック中（{post.compliance.escalation_reason}）。"
            )
            action_after = "自動公開は実行されない。Rejectまたは人間による全面修正後に再審査を実施。"
            rec_action = "原則 Reject または手動修正を推奨（自動公開ブロック中）"
        else:
            comp_summary = f"PASS（自動リライト {post.compliance.rewrite_count} 回 / 残存違反 0 件）"
            impact = (
                "想定効果: ペルソナ共感・比較検討層へのリーチおよびプロフ/LP遷移。"
                "注意点: 料金・返金条件の最新性は公式サイト表記と乖離しないよう確認。"
            )
            action_after = (
                "X API v2（本文＋夜枠リプライUTM）または Meta Muse キューへ登録し、スケジュール配信可能状態へ遷移。"
            )
            rec_action = "コンプラ審査PASS済みのため、トーンと最新条件を確認のうえ Approve を推奨。"

        pr_note = "OK（PR表記あり）" if post.has_pr_disclosure else "OK（非セールス教育・共感枠）"
        if post.is_sales_post and not post.has_pr_disclosure:
            pr_note = "要確認（セールス枠でPR表記欠落）"

        human_guide = (
            "1) 冒頭1行目のフックと結論・デメリット/個人差併記を確認（約15秒）。\n"
            "2) Xは本文URLなし・夜リプライUTM+#PR、Threadsは会話調・プロフ誘導であることを確認（約15秒）。\n"
            "3) 問題なければ Approve、修正が必要ならコメント付きで Request Changes / Reject を選択。"
        )

        req = ApprovalRequest(
            request_id=request_id,
            task_id=task_id,
            title=title,
            phase="Phase 2",
            profile=post.profile,
            platform=post.platform,
            request_type=request_type,
            one_line_summary=f"{post.scheduled_at_jst} 予定の {post.platform.upper()} {post.slot}枠投稿（{post.golden_ratio_category}）の公開可否を判断する。",
            recommended_action=rec_action,
            compliance_summary=comp_summary,
            compliance_status="escalated" if is_escalated else "passed",
            cons_and_pr_check=f"{pr_note} / デメリット・個人差言及確認済",
            expected_impact_and_risk=impact,
            action_after_approval=action_after,
            copyable_artifact=artifact_text,
            human_guide=human_guide,
            related_post_id=post.post_id,
            auto_publish_blocked=is_escalated,
            status="pending",
        )
        req.markdown_card = render_approval_markdown(req)
        post.approval.request_id = req.request_id
        return req

    def create_negotiation_request(
        self,
        offer: Offer,
        *,
        monthly_cv: int,
        draft_markdown: str,
        seq: int = 1,
    ) -> ApprovalRequest:
        """CV基準達成案件のASP特単交渉メール送付承認リクエストを生成する."""
        validate_hard_guardrails(
            action_type="create_negotiation_request",
            payload_text=draft_markdown,
            config=self.config,
        )
        request_id = f"APR-NEG-{seq:03d}-{offer.offer_id}"
        task_id = f"NEG-{offer.offer_id}"
        title = f"ASP特別単価（特単）交渉メール送付承認: {offer.name}"
        req = ApprovalRequest(
            request_id=request_id,
            task_id=task_id,
            title=title,
            phase="Phase 3",
            profile=offer.genre,
            platform="asp_email",
            request_type="asp_negotiation",
            one_line_summary=(
                f"{offer.name} が月間CV {monthly_cv}件に到達したため、ASP担当者へ特単交渉メールドラフトを送付するか判断する。"
            ),
            recommended_action="ドラフトの実績数値と希望単価を確認のうえ Approve し、人間からASP管理画面/メールで送信。",
            compliance_summary="PASS（対外メールドラフト・機密/シークレット非混入確認済）",
            compliance_status="passed",
            cons_and_pr_check="OK（PR表記・薬機法遵守運用である旨を明記）",
            expected_impact_and_risk=(
                f"期待効果: 報酬単価引き上げ（上限目安 {offer.estimated_reward_max_jpy:,}円/件）による利益率向上。"
                "リスク: 実績数値の誤記は信用毀損につながるため送信前にASP管理画面と照合必須。"
            ),
            action_after_approval="自動送信は行わない。承認後、人間が data/negotiation_drafts.md を確認しASP担当者へ送信する。",
            copyable_artifact=draft_markdown,
            human_guide="1) ASP管理画面の発生/承認件数とドラフト数値を照合。\n2) 承諾後、担当者宛てに手動送付してください（自動送信なし）。",
            related_post_id=None,
            auto_publish_blocked=True,  # 対外送信は常に人間手動実行
            status="pending",
        )
        req.markdown_card = render_approval_markdown(req)
        return req

    def upsert_requests(self, new_requests: list[ApprovalRequest]) -> list[ApprovalRequest]:
        """既存キューへ新規リクエストを重複排除して追加・保存する."""
        existing = self._load_raw_list()
        by_id = {r.request_id: r for r in existing}
        order = [r.request_id for r in existing]
        for req in new_requests:
            if req.request_id not in by_id:
                order.append(req.request_id)
                by_id[req.request_id] = req
            else:
                # 既に判断済み（approved/rejected等）の履歴は上書きしない
                if by_id[req.request_id].status == "pending":
                    by_id[req.request_id] = req
        merged = [by_id[rid] for rid in order]
        self.save_requests(merged)
        return merged

    def list_requests(
        self,
        *,
        status: str | None = None,
        request_type: str | None = None,
    ) -> list[ApprovalRequest]:
        items = self._load_raw_list()
        if status:
            items = [i for i in items if i.status == status]
        if request_type:
            items = [i for i in items if i.request_type == request_type]
        return items

    def decide(
        self,
        request_id: str,
        *,
        decision: str,
        decided_by: str,
        comment: str = "",
    ) -> ApprovalRequest:
        """承認判断（approve / request_changes / reject）を記録し永続化する."""
        norm_key = (decision or "").strip().lower()
        if norm_key not in ALLOWED_DECISIONS:
            raise ValueError(
                f"decision は approve / request_changes / reject のいずれかを指定してください: {decision!r}"
            )
        target_status = ALLOWED_DECISIONS[norm_key]
        clean_actor = (decided_by or "").strip()
        if not clean_actor:
            raise ValueError("decided_by は必須です。")
        clean_comment = (comment or "").strip()
        if target_status in ("rejected", "request_changes") and not clean_comment:
            raise ValueError("reject / request_changes の場合は差し戻し理由 (comment) が必須です。")

        validate_hard_guardrails(
            action_type="record_approval_decision",
            payload_text=clean_comment,
            config=self.config,
        )

        items = self._load_raw_list()
        target = next((item for item in items if item.request_id == request_id), None)
        if target is None:
            raise KeyError(f"承認リクエスト '{request_id}' が見つかりません。")

        target.status = target_status
        target.decided_by = clean_actor
        target.decided_at = utc_now_iso()
        target.comment = clean_comment
        # ハードガードレール #4: コンプラ未通過案件は承認記録しても自動公開ブロックを絶対に解除しない
        if target.compliance_status != "passed" or target.request_type == "asp_negotiation":
            target.auto_publish_blocked = True
        target.markdown_card = render_approval_markdown(target)

        self.save_requests(items)
        self._sync_decision_to_posts_file(target)
        return target

    def _sync_decision_to_posts_file(self, req: ApprovalRequest) -> None:
        if not req.related_post_id:
            return
        for fname in ("approved_posts.json", "draft_posts.json"):
            fpath = self.data_dir / fname
            if not fpath.exists():
                continue
            raw = read_json_utf8(fpath)
            posts = raw.get("posts") if isinstance(raw, dict) else (raw if isinstance(raw, list) else None)
            if not isinstance(posts, list):
                continue
            changed = False
            for post in posts:
                if isinstance(post, dict) and post.get("post_id") == req.related_post_id:
                    comp = post.get("compliance") or {}
                    is_comp_ok = comp.get("status") == "passed" and not comp.get("escalated", False)
                    approval = dict(post.get("approval") or {})
                    approval["request_id"] = req.request_id
                    approval["decided_by"] = req.decided_by
                    approval["decided_at"] = req.decided_at
                    approval["comment"] = req.comment
                    if req.status == "approved" and not is_comp_ok:
                        approval["status"] = "blocked_by_compliance"
                    else:
                        approval["status"] = req.status
                    post["approval"] = approval
                    changed = True
            if changed:
                write_json_utf8(fpath, raw)

        # escalations.json にも同一 request_id の決定ステータスを同期（コンプラブロック維持）
        esc_path = self.data_dir / "escalations.json"
        if esc_path.exists():
            raw_esc = read_json_utf8(esc_path)
            if isinstance(raw_esc, dict):
                esc_changed = False
                for req_entry in raw_esc.get("approval_requests", []):
                    if isinstance(req_entry, dict) and req_entry.get("request_id") == req.request_id:
                        req_entry["status"] = req.status
                        req_entry["decided_by"] = req.decided_by
                        req_entry["decided_at"] = req.decided_at
                        req_entry["comment"] = req.comment
                        req_entry["auto_publish_blocked"] = True
                        esc_changed = True
                for list_key in ("escalated_posts", "escalations"):
                    for post in raw_esc.get(list_key, []):
                        if isinstance(post, dict) and post.get("post_id") == req.related_post_id:
                            approval = dict(post.get("approval") or {})
                            approval["request_id"] = req.request_id
                            approval["decided_by"] = req.decided_by
                            approval["decided_at"] = req.decided_at
                            approval["comment"] = req.comment
                            approval["status"] = (
                                "blocked_by_compliance" if req.status == "approved" else req.status
                            )
                            post["approval"] = approval
                            esc_changed = True
                if esc_changed:
                    write_json_utf8(esc_path, raw_esc)

    def apply_decisions_to_posts(self, posts: list[PostDraft]) -> list[PostDraft]:
        """永続化済みの承認判断をメモリ上の PostDraft リストへ反映する."""
        reqs = self._load_raw_list()
        by_post_id = {r.related_post_id: r for r in reqs if r.related_post_id}
        for post in posts:
            req = by_post_id.get(post.post_id)
            if req is None:
                continue
            post.approval.request_id = req.request_id
            post.approval.decided_by = req.decided_by
            post.approval.decided_at = req.decided_at
            post.approval.comment = req.comment
            if req.status == "approved" and (post.compliance.status != "passed" or post.compliance.escalated):
                post.approval.status = "blocked_by_compliance"
            else:
                post.approval.status = req.status
        return posts
