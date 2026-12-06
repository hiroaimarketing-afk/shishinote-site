"""Module 3: コンプライアンス自動審査エンジン (src/affiliate_ops/compliance.py).

薬機法・景品表示法・医療広告ガイドライン・ステマ規制・ASP案件別SNS規約・
ハードガードレール（シークレット平文漏洩・個人情報/決済情報・違反リスク投稿の自動公開禁止）
を機械的に審査し、安全表現への自動リライト（最大2回）および強制エスカレーションを行う。
"""

from __future__ import annotations

import copy
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from .config_loader import AppConfig, write_json_utf8
from .models import (
    ApprovalRequest,
    ComplianceResult,
    ComplianceViolation,
    PostDraft,
    utc_now_iso,
)

_URL_PATTERN = re.compile(r"https?://[^\s\u3000\"'<>]+", re.IGNORECASE)

# 絵文字カウント用（主要な Unicode 絵文字ブロック）
_EMOJI_PATTERN = re.compile(
    "["
    "\U0001F300-\U0001F5FF"
    "\U0001F600-\U0001F64F"
    "\U0001F680-\U0001F6FF"
    "\U0001F700-\U0001F77F"
    "\U0001F900-\U0001F9FF"
    "\U0001FA70-\U0001FAFF"
    "\u2600-\u26FF"
    "\u2700-\u27BF"
    "]"
)

# 性的過激表現の追加ガードレール（DEFAM_001 を補強）
_SEXUAL_EXPLICIT_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"(セックス|風俗|アダルト動画|エロ画像|卑猥|性器露出)"),
)

# シークレット平文漏洩検知パターン（ハードガードレール #3）
_SECRET_LEAK_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"AIza[0-9A-Za-z_\-]{20,}"),
    re.compile(r"sk-[0-9A-Za-z_\-]{16,}"),
    re.compile(r"ghp_[0-9A-Za-z]{20,}"),
    re.compile(r"Bearer\s+[0-9A-Za-z_\-\.=]{12,}", re.IGNORECASE),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"(GEMINI_API_KEY|X_API_SECRET|X_ACCESS_TOKEN_SECRET|THREADS_ACCESS_TOKEN)\s*=\s*\S{6,}"),
)

# 機密情報（個人情報・口座・決済情報）混入検知（ハードガードレール #1）
_PII_SENSITIVE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\b(?:\d{4}[-\s]?){3}\d{4}\b"),  # クレジットカード番号形式
    re.compile(r"(銀行口座番号|口座番号\s*[:：]\s*\d|マイナンバー\s*[:：]?\s*\d|暗証番号\s*[:：]?\s*\d)"),
    re.compile(r"0[789]0-\d{4}-\d{4}"),  # 個人携帯番号
)

# rewrite_map で完全一致しない正規表現パターンのための安全な決定論的置換ルール
_REGEX_REWRITE_FALLBACKS: tuple[tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(r"たった\d+[日週]でフサフサ"),
        "数ヶ月の継続で変化を実感したケースもある（費用・期間・効果・副作用には個人差あり）",
    ),
    (
        re.compile(r"最強の?(AGA|脱毛|クリニック|薬|治療)"),
        r"主要候補として比較される\1",
    ),
    (
        re.compile(r"魔法のように(生える|変わる|ツルツル)"),
        "段階的な変化を目指す選択肢（効果・期間には個人差あり）",
    ),
    (
        re.compile(r"100[%％]生える"),
        "個人差はあるが医学的根拠に基づく成分で対策できる",
    ),
    (
        re.compile(r"100[%％]発毛"),
        "発毛効果が認められている成分による治療（個人差あり）",
    ),
    (
        re.compile(r"100[%％]ツルツル"),
        "自己処理が楽になったと感じる人が多い（回数・効果には個人差あり）",
    ),
    (
        re.compile(r"100[%％]安全"),
        "体調や既往歴により適応が異なるため医師確認が必要",
    ),
    (
        re.compile(r"絶対No\.?1"),
        "比較候補として有力な選択肢の一つ",
    ),
    (
        re.compile(r"圧倒的No\.?1"),
        "比較検討時にチェックしておきたい候補の一つ",
    ),
)

# カスタムリライター関数型: (post, violations, attempt) -> (new_body, new_reply_body)
RewriterCallable = Callable[[PostDraft, list[ComplianceViolation], int], tuple[str, str]]


@dataclass
class BatchComplianceReport:
    profile: str
    reviewed_at: str
    passed_posts: list[PostDraft]
    escalated_posts: list[PostDraft]
    escalation_requests: list[ApprovalRequest]
    all_posts: list[PostDraft]

    @property
    def summary(self) -> dict[str, int]:
        rewritten = sum(
            1 for p in self.passed_posts if p.compliance.rewrite_count > 0
        )
        return {
            "total": len(self.all_posts),
            "passed": len(self.passed_posts),
            "passed_without_rewrite": len(self.passed_posts) - rewritten,
            "passed_after_rewrite": rewritten,
            "escalated": len(self.escalated_posts),
        }


def _sanitize_sensitive(text: str, config: AppConfig) -> str:
    """シークレットおよび個人情報/決済情報パターンを永続化・UI出力前に確実に赤塗りする."""
    cleaned = config.redact(text)
    for pat in _SECRET_LEAK_PATTERNS:
        cleaned = pat.sub("[REDACTED_SECRET]", cleaned)
    for pat in _PII_SENSITIVE_PATTERNS:
        cleaned = pat.sub("[REDACTED_PII]", cleaned)
    return cleaned


def build_escalation_approval_request(
    post: PostDraft,
    *,
    seq: int = 1,
) -> ApprovalRequest:
    """SPEC.md 9.1 標準フォーマットに準拠したコンプラエスカレーション承認カードを生成する."""
    task_id = f"ESC-{post.post_id}"
    request_id = f"APR-ESC-{seq:03d}-{post.post_id}"
    rule_ids = sorted({v.rule_id for v in post.compliance.violations})
    rule_ids_str = ", ".join(rule_ids) if rule_ids else "UNKNOWN"
    reasons = " / ".join(dict.fromkeys(v.reason for v in post.compliance.violations))
    pr_status = "OK（PR表記確認済）" if post.has_pr_disclosure else "要確認（PR表記欠落または未付与）"
    title = f"コンプラ違反検知投稿の人間確認（{post.platform.upper()} / {post.slot}）"
    one_line = (
        f"自動審査で公開ブロックされた投稿 `{post.post_id}` の修正要否または却下を判断する。"
    )
    compliance_summary = (
        f"ESCALATED（リライト回数: {post.compliance.rewrite_count}回 / 検知ルール: {rule_ids_str}）"
    )
    impact_and_risk = (
        f"このまま公開すると法令・規約違反リスクあり（{reasons}）。自動公開はシステム上で強制ブロック済み。"
    )
    action_after = (
        "Approve時は人間による手動修正版のみ再審査へ回す（未修正のまま自動公開は実行されない）。"
        "Request Changes/Reject時はドラフトを差し戻しまたは破棄。"
    )
    copyable = post.body + (f"\n\n[Reply]\n{post.reply_body}" if post.reply_body else "")
    human_guide = (
        "1) 検知されたルールIDと違反箇所を確認してください。\n"
        "2) 医療診断・誹謗中傷・ステマ表記欠落・シークレット混入が含まれる場合は必ず Reject または全面修正してください。"
    )

    markdown_card = "\n".join(
        [
            f"## [APPROVAL REQUEST] {task_id}: {title}",
            f"- **対象ジャンル / 媒体**: {post.profile} / {post.platform}",
            "- **種別**: compliance_escalation",
            f"- **1行要約**: {one_line}",
            f"- **コンプライアンス検査**: {compliance_summary}",
            f"- **デメリット・PR表記確認**: {pr_status}",
            f"- **想定インパクト / リスク**: {impact_and_risk}",
            f"- **承認後のアクション**: {action_after}",
            "- **判断**: `[Approve]` / `[Request Changes]` / `[Reject]`",
        ]
    )

    return ApprovalRequest(
        request_id=request_id,
        task_id=task_id,
        title=title,
        phase="Phase 2",
        profile=post.profile,
        platform=post.platform,
        request_type="compliance_escalation",
        one_line_summary=one_line,
        recommended_action="原則 Reject または人間による全面修正後に再審査を推奨（自動公開ブロック中）",
        compliance_summary=compliance_summary,
        compliance_status="escalated",
        cons_and_pr_check=pr_status,
        expected_impact_and_risk=impact_and_risk,
        action_after_approval=action_after,
        copyable_artifact=copyable,
        human_guide=human_guide,
        related_post_id=post.post_id,
        auto_publish_blocked=True,
        status="pending",
        markdown_card=markdown_card,
    )


class ComplianceEngine:
    """薬機法・景表法・医療広告GL・ステマ規制・ASP規約の自動審査・リライトエンジン."""

    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.rules_cfg = config.compliance_rules
        self._compiled_rules: list[tuple[Any, list[re.Pattern[str]]]] = [
            (rule, [re.compile(pattern) for pattern in rule.patterns])
            for rule in self.rules_cfg.rules
        ]
        # 既知の自動リライト可能キーワード集合（案件NGとの重複時にリライト機会を与える判定用）
        self._rewritable_keywords: set[str] = set()
        for rule in self.rules_cfg.rules:
            if rule.auto_rewritable and rule.severity not in self.rules_cfg.escalate_severities:
                self._rewritable_keywords.update(rule.rewrite_map.keys())

    def has_pr_marker(self, text: str) -> bool:
        markers = self.rules_cfg.required_checks.get("pr_markers", [])
        for marker in markers:
            if marker == "PR":
                if re.search(r"(?<![A-Za-z])PR(?![A-Za-z])", text):
                    return True
            elif marker in text:
                return True
        return False

    def has_cons_or_nuance(self, text: str) -> bool:
        markers = self.rules_cfg.required_checks.get("nuance_and_cons_markers", [])
        return any(marker in text for marker in markers)

    def count_emojis(self, text: str) -> int:
        return len(_EMOJI_PATTERN.findall(text))

    def scan_post(
        self,
        post: PostDraft,
        *,
        daily_x_sales_count: int = 0,
    ) -> list[ComplianceViolation]:
        """投稿1件をスキャンし、検出された違反リストを構造化して返す（破壊的変更なし）."""
        violations: list[ComplianceViolation] = []
        fields = [("body", post.body)]
        if post.reply_body:
            fields.append(("reply_body", post.reply_body))
        combined_text = f"{post.body}\n{post.reply_body}".strip()

        # 1. ハードガードレール #3: シークレット平文漏洩検知（最優先・実値は絶対出力しない）
        known_secrets = self.config.known_secret_values()
        for field_name, text in fields:
            leaked = False
            for secret in known_secrets:
                if len(secret) >= 6 and secret in text:
                    leaked = True
                    break
            if not leaked:
                for pat in _SECRET_LEAK_PATTERNS:
                    if pat.search(text):
                        leaked = True
                        break
            if leaked:
                violations.append(
                    ComplianceViolation(
                        rule_id="SECRET_001",
                        law_category="ハードガードレール（シークレット保護）",
                        severity="critical",
                        matched_text="[REDACTED_SECRET]",
                        field_name=field_name,
                        reason="APIキー・トークン等のシークレット平文が投稿本文またはリプライに含まれています（自動公開絶対禁止）。",
                        replacement_guidance="シークレット値を完全に削除し、漏洩した認証情報のローテーションを確認してください。",
                        auto_rewritable=False,
                    )
                )

        # 2. ハードガードレール #1: 個人情報・口座・決済情報混入検知
        for field_name, text in fields:
            for pat in _PII_SENSITIVE_PATTERNS:
                if pat.search(text):
                    violations.append(
                        ComplianceViolation(
                            rule_id="PII_001",
                            law_category="ハードガードレール（機密情報保護）",
                            severity="critical",
                            matched_text="[REDACTED_PII]",
                            field_name=field_name,
                            reason="個人情報・銀行口座・クレジットカード等の機密情報パターンが検出されました。",
                            replacement_guidance="機密情報を完全に削除してください。",
                            auto_rewritable=False,
                        )
                    )
                    break

        # 3. config/compliance_rules.json の正規表現ルールスキャン
        for rule, compiled_patterns in self._compiled_rules:
            if not compiled_patterns:
                continue
            for field_name, text in fields:
                for regex in compiled_patterns:
                    for match in regex.finditer(text):
                        violations.append(
                            ComplianceViolation(
                                rule_id=rule.rule_id,
                                law_category=rule.law_category,
                                severity=rule.severity,
                                matched_text=match.group(0),
                                field_name=field_name,
                                reason=rule.reason,
                                replacement_guidance=rule.replacement_guidance,
                                auto_rewritable=rule.auto_rewritable,
                            )
                        )

        # 4. 性的過激表現の追加ガードレール
        for field_name, text in fields:
            for pat in _SEXUAL_EXPLICIT_PATTERNS:
                m = pat.search(text)
                if m:
                    violations.append(
                        ComplianceViolation(
                            rule_id="DEFAM_001",
                            law_category="プラットフォーム規約",
                            severity="critical",
                            matched_text=m.group(0),
                            field_name=field_name,
                            reason="性的過激表現はプラットフォーム規約およびブランドガイドラインで絶対禁止です。",
                            replacement_guidance="性的・過激表現を削除し、清潔感や論理的比較に絞って書き直してください。",
                            auto_rewritable=False,
                        )
                    )

        # 5. ASP案件別 sns_policy 照合（掲載可否・案件別NG文言）
        for offer_id in post.offer_ids:
            offer = self.config.offers_master.get_offer(offer_id)
            if offer is None:
                continue
            if post.platform == "x" and not offer.sns_policy.x_allowed:
                violations.append(
                    ComplianceViolation(
                        rule_id="OFFER_SNS_001",
                        law_category="ASP案件規約",
                        severity="critical",
                        matched_text=offer.offer_id,
                        field_name="offer_ids",
                        reason=f"案件 `{offer.name}` は X での掲載が禁止されています。",
                        replacement_guidance="X掲載許可のある案件へ差し替えるか投稿を中止してください。",
                        auto_rewritable=False,
                        offer_id=offer.offer_id,
                    )
                )
            if post.platform == "threads" and not offer.sns_policy.threads_allowed:
                violations.append(
                    ComplianceViolation(
                        rule_id="OFFER_SNS_001",
                        law_category="ASP案件規約",
                        severity="critical",
                        matched_text=offer.offer_id,
                        field_name="offer_ids",
                        reason=f"案件 `{offer.name}` は Threads での掲載が禁止されています。",
                        replacement_guidance="Threads掲載許可のある案件へ差し替えるか投稿を中止してください。",
                        auto_rewritable=False,
                        offer_id=offer.offer_id,
                    )
                )
            for ng_kw in offer.sns_policy.ng_keywords:
                if not ng_kw:
                    continue
                for field_name, text in fields:
                    if ng_kw in text:
                        # 共通コンプラ辞書の自動リライトマップに安全置換先がある場合のみ自動修正対象、
                        # 案件固有NG文言（例: 「DMMが公式推奨」）は即座に critical エスカレーション
                        can_rewrite = ng_kw in self._rewritable_keywords
                        violations.append(
                            ComplianceViolation(
                                rule_id="OFFER_NG_001",
                                law_category="ASP案件規約",
                                severity="high" if can_rewrite else "critical",
                                matched_text=ng_kw,
                                field_name=field_name,
                                reason=f"案件 `{offer.name}` の個別NG文言「{ng_kw}」が含まれています。",
                                replacement_guidance="案件規約に準拠した客観表現へ修正するか、人間レビューで差し替えてください。",
                                auto_rewritable=can_rewrite,
                                offer_id=offer.offer_id,
                            )
                        )

        # 6. 構造チェック: X 本文 URL 直貼り禁止 (SNS_001)
        if post.platform == "x" and self.rules_cfg.x_forbid_body_url:
            url_match = _URL_PATTERN.search(post.body)
            if url_match:
                violations.append(
                    ComplianceViolation(
                        rule_id="SNS_001",
                        law_category="媒体運用ルール",
                        severity="high",
                        matched_text=url_match.group(0),
                        field_name="body",
                        reason="Xでは本文へのURL直貼りはインプレッション低下防止のため禁止（夜セールス投稿のリプライ欄のみ許可）。",
                        replacement_guidance="X本文からURLを除去し、夜セールス投稿は reply_body へ分離してください。",
                        auto_rewritable=True,
                    )
                )

        # 7. 構造チェック: Threads 本文の露骨なURL直貼り抑制 (SNS_004)
        if post.platform == "threads":
            url_match = _URL_PATTERN.search(post.body)
            if url_match:
                violations.append(
                    ComplianceViolation(
                        rule_id="SNS_004",
                        law_category="媒体運用ルール",
                        severity="high",
                        matched_text=url_match.group(0),
                        field_name="body",
                        reason="Threadsでは本文への露骨なURL直貼りを避け、プロフィール欄へリンクを集約する規定です。",
                        replacement_guidance="本文からURLを除去し、プロフィール欄の比較ページ案内へ書き換えてください。",
                        auto_rewritable=True,
                    )
                )

        # 8. 構造チェック: X 夜セールス投稿 1日1回上限 & 夜枠限定 (SNS_002 / SNS_003)
        if post.platform == "x" and post.is_sales_post:
            if post.slot != "night":
                violations.append(
                    ComplianceViolation(
                        rule_id="SNS_003",
                        law_category="媒体運用ルール",
                        severity="critical",
                        matched_text=f"slot={post.slot}",
                        field_name="slot",
                        reason="Xのセールス・LP誘導投稿は夜枠（21:00〜23:30）のみ許可されています。",
                        replacement_guidance="夜枠へ移動するか、朝・昼枠はリンクなしのノウハウ/比較投稿へ変更してください。",
                        auto_rewritable=False,
                    )
                )
            if daily_x_sales_count >= self.rules_cfg.x_max_sales_posts_per_day:
                violations.append(
                    ComplianceViolation(
                        rule_id="SNS_002",
                        law_category="媒体運用ルール",
                        severity="critical",
                        matched_text=f"daily_x_sales_count={daily_x_sales_count + 1}",
                        field_name="is_sales_post",
                        reason=(
                            f"Xのセールス投稿は1日{self.rules_cfg.x_max_sales_posts_per_day}回上限です"
                            "（2件目以降は自動公開ブロック）。"
                        ),
                        replacement_guidance="翌日の夜枠へスケジュール変更するか、通常の比較・共感投稿へ変更してください。",
                        auto_rewritable=False,
                    )
                )

        # 9. ステマ規制: セールス投稿・リプライURL誘導・PR案件時の PR 表記必須 (STEALTH_001)
        # ※非セールス・非案件投稿の本文URL混入は SNS_001/SNS_004 による除去対象（除去失敗時は2回後にエスカレーション）
        has_reply_url = bool(_URL_PATTERN.search(post.reply_body))
        requires_pr = post.is_sales_post or has_reply_url
        if not requires_pr and post.offer_ids:
            for oid in post.offer_ids:
                offer = self.config.offers_master.get_offer(oid)
                if offer is not None and offer.sns_policy.pr_disclosure_required:
                    # 案件名を明示的に本文・リプライで言及している場合もPR表記必須
                    short_brand = offer.name.split("（", 1)[0]
                    if short_brand and short_brand in combined_text:
                        requires_pr = True
                        break

        if requires_pr and not self.has_pr_marker(combined_text):
            violations.append(
                ComplianceViolation(
                    rule_id="STEALTH_001",
                    law_category="ステマ規制",
                    severity="critical",
                    matched_text="(PR表記欠落)",
                    field_name="reply_body" if post.reply_body else "body",
                    reason="アフィリエイト誘導・特定案件紹介を含む投稿にPR（プロモーション）表記がなく、ステマ規制違反となります。",
                    replacement_guidance="本文またはリプライに「#PR」または「プロモーション（PR）を含みます」を明記してください。",
                    auto_rewritable=False,
                )
            )

        # 10. ビフォーアフター言及時の 費用・期間・リスク併記 (MEDAD_003)
        ba_triggers = self.rules_cfg.required_checks.get("before_after_trigger_keywords", [])
        if any(kw in combined_text for kw in ba_triggers):
            ba_elems = self.rules_cfg.required_checks.get("before_after_required_elements", {})
            missing_elems: list[str] = []
            for elem_key, markers in ba_elems.items():
                if not any(m in combined_text for m in markers):
                    missing_elems.append(str(elem_key))
            if missing_elems:
                violations.append(
                    ComplianceViolation(
                        rule_id="MEDAD_003",
                        law_category="医療広告ガイドライン",
                        severity="high",
                        matched_text=f"missing={','.join(missing_elems)}",
                        field_name="body",
                        reason=(
                            "ビフォーアフター・症例に言及する場合、費用・期間・リスク/副作用の併記が必須です"
                            f"（不足: {', '.join(missing_elems)}）。"
                        ),
                        replacement_guidance="治療費用目安・期間・主なリスク/副作用および個人差を必ず併記してください。",
                        auto_rewritable=True,
                    )
                )

        # 11. 比較・セールス投稿のデメリット/副作用/個人差併記チェック (TONE_002)
        needs_nuance = (
            post.is_sales_post
            or post.golden_ratio_category in ("comparison_data_verification", "education_funnel_cta")
            or bool(post.offer_ids)
        )
        if needs_nuance and not self.has_cons_or_nuance(combined_text):
            violations.append(
                ComplianceViolation(
                    rule_id="TONE_002",
                    law_category="トーン・医療広告ガイドライン",
                    severity="high",
                    matched_text="(デメリット・個人差言及なし)",
                    field_name="body",
                    reason="比較・セールス投稿にはデメリット・副作用・個人差・公式確認のいずれかの言及が必須です。",
                    replacement_guidance="効果や副作用には個人差がある点や、向かない人の特徴・公式確認の注記を併記してください。",
                    auto_rewritable=True,
                )
            )

        # 12. 絵文字上限チェック (TONE_003: 1投稿3個まで)
        emoji_count = self.count_emojis(combined_text)
        if emoji_count > self.rules_cfg.max_emojis_per_post:
            violations.append(
                ComplianceViolation(
                    rule_id="TONE_003",
                    law_category="トーン・ブランド規約",
                    severity="medium",
                    matched_text=f"emoji_count={emoji_count}",
                    field_name="body",
                    reason=(
                        f"絵文字が{emoji_count}個含まれています（上限: {self.rules_cfg.max_emojis_per_post}個）。"
                        "過度な絵文字・キラキラ表現は検証オタクペルソナに反します。"
                    ),
                    replacement_guidance="絵文字を3個以内に削減し、論理的・フラットな文体に整えてください。",
                    auto_rewritable=True,
                )
            )

        return violations

    def _deterministic_rewrite(
        self,
        post: PostDraft,
        violations: list[ComplianceViolation],
    ) -> tuple[str, str]:
        """ルール辞書と構造修正に基づき安全表現へ決定論的にリライトする."""
        body = post.body
        reply_body = post.reply_body
        rule_ids = {v.rule_id for v in violations}

        # 1. rewrite_map の完全一致置換（長い表現から優先置換）
        replacement_pairs: list[tuple[str, str]] = []
        for rule in self.rules_cfg.rules:
            if rule.auto_rewritable and rule.severity not in self.rules_cfg.escalate_severities:
                replacement_pairs.extend(rule.rewrite_map.items())
        replacement_pairs.sort(key=lambda kv: len(kv[0]), reverse=True)

        for ng_text, safe_text in replacement_pairs:
            if ng_text in body:
                body = body.replace(ng_text, safe_text)
            if reply_body and ng_text in reply_body:
                reply_body = reply_body.replace(ng_text, safe_text)

        # 2. 正規表現フォールバック置換
        for pattern, safe_repl in _REGEX_REWRITE_FALLBACKS:
            body = pattern.sub(safe_repl, body)
            if reply_body:
                reply_body = pattern.sub(safe_repl, reply_body)

        # 3. X 本文URL直貼り除去 (SNS_001)
        if "SNS_001" in rule_ids:
            urls = _URL_PATTERN.findall(body)
            body = _URL_PATTERN.sub("", body).strip()
            body = re.sub(r"\n{3,}", "\n\n", body)
            if post.slot == "night" and post.is_sales_post and urls:
                if urls[0] not in reply_body:
                    prefix = "詳細比較まとめはこちら（#PR）: " if not reply_body else f"{reply_body}\n"
                    reply_body = f"{prefix}{urls[0]}"
                if "リプライ" not in body:
                    body = f"{body}\n※比較まとめリンクはリプライ欄に置いています。"
            elif "プロフィール" not in body:
                body = f"{body}\n※比較まとめはプロフィール欄に整理しています。"

        # 4. Threads 本文URL除去 (SNS_004)
        if "SNS_004" in rule_ids:
            body = _URL_PATTERN.sub("", body).strip()
            body = re.sub(r"\n{3,}", "\n\n", body)
            if "プロフィール" not in body:
                body = f"{body}\n詳しい比較メモはプロフィール欄にまとめています。"

        # 5. ビフォーアフター不足要素補完 (MEDAD_003)
        if "MEDAD_003" in rule_ids:
            note = "※自由診療のため費用目安（月額数千円〜・要公式確認）・治療期間（数ヶ月単位）・副作用リスクや個人差を必ず医師にご確認ください。"
            if note not in body:
                body = f"{body}\n{note}"

        # 6. デメリット・副作用・個人差の補完 (TONE_002)
        if "TONE_002" in rule_ids and not self.has_cons_or_nuance(f"{body}\n{reply_body}"):
            nuance_note = "※効果・副作用・向き不向きには個人差があるため、最新条件は公式サイトや医師へ確認するのが確実です。"
            body = f"{body}\n{nuance_note}"

        # 7. 絵文字上限削減 (TONE_003)
        if "TONE_003" in rule_ids:
            max_emojis = self.rules_cfg.max_emojis_per_post
            seen = 0

            def _limit_emoji(match: re.Match[str]) -> str:
                nonlocal seen
                seen += 1
                return match.group(0) if seen <= max_emojis else ""

            body = _EMOJI_PATTERN.sub(_limit_emoji, body)
            if reply_body:
                reply_body = _EMOJI_PATTERN.sub(_limit_emoji, reply_body)

        return body.strip(), reply_body.strip()

    def review_post(
        self,
        post: PostDraft,
        *,
        daily_x_sales_count: int = 0,
        rewriter_callable: RewriterCallable | None = None,
    ) -> PostDraft:
        """投稿1件を審査し、必要なら最大2回まで自動リライト。未解消/重大違反は強制エスカレーション."""
        reviewed = copy.deepcopy(post)
        original_body = reviewed.body
        original_reply_body = reviewed.reply_body
        max_rewrites = self.rules_cfg.max_auto_rewrites
        escalate_severities = set(self.rules_cfg.escalate_severities)

        rewrite_history: list[dict[str, Any]] = []
        rewrite_count = 0

        while True:
            violations = self.scan_post(reviewed, daily_x_sales_count=daily_x_sales_count)
            combined = f"{reviewed.body}\n{reviewed.reply_body}".strip()
            reviewed.has_pr_disclosure = self.has_pr_marker(combined)

            if not violations:
                reviewed.compliance = ComplianceResult(
                    status="passed",
                    rewrite_count=rewrite_count,
                    violations=[],
                    escalated=False,
                    escalation_reason="",
                    original_body=original_body,
                    original_reply_body=original_reply_body,
                    rewrite_history=rewrite_history,
                )
                return reviewed

            # critical または自動リライト不可違反が1件でもあれば即座に強制エスカレーション
            blocking = [
                v
                for v in violations
                if v.severity in escalate_severities or not v.auto_rewritable
            ]
            if blocking:
                rule_list = ", ".join(sorted({v.rule_id for v in blocking}))
                # シークレット/個人情報混入時は永続化データからも平文を完全除去（ハードガードレール #1/#3）
                has_sensitive = any(v.rule_id in ("SECRET_001", "PII_001") for v in blocking)
                if has_sensitive:
                    reviewed.body = _sanitize_sensitive(reviewed.body, self.config)
                    reviewed.reply_body = _sanitize_sensitive(reviewed.reply_body, self.config)
                safe_orig_body = _sanitize_sensitive(original_body, self.config)
                safe_orig_reply = _sanitize_sensitive(original_reply_body, self.config)
                reviewed.compliance = ComplianceResult(
                    status="escalated",
                    rewrite_count=rewrite_count,
                    violations=violations,
                    escalated=True,
                    escalation_reason=(
                        f"重大または自動リライト不可のコンプラ違反 ({rule_list}) を検出したため、"
                        "自動公開をブロックし人間へエスカレーションしました。"
                    ),
                    original_body=safe_orig_body,
                    original_reply_body=safe_orig_reply,
                    rewrite_history=rewrite_history,
                )
                return reviewed

            # 最大リライト回数（2回）到達後も未解消なら強制エスカレーション
            if rewrite_count >= max_rewrites:
                rule_list = ", ".join(sorted({v.rule_id for v in violations}))
                reviewed.compliance = ComplianceResult(
                    status="escalated",
                    rewrite_count=rewrite_count,
                    violations=violations,
                    escalated=True,
                    escalation_reason=(
                        f"最大自動リライト回数 ({max_rewrites}回) 到達後も違反 ({rule_list}) が未解消のため、"
                        "自動公開をブロックし人間へエスカレーションしました。"
                    ),
                    original_body=original_body,
                    original_reply_body=original_reply_body,
                    rewrite_history=rewrite_history,
                )
                return reviewed

            # 自動リライト実行（1〜2回目）
            before_body = reviewed.body
            before_reply = reviewed.reply_body
            next_attempt = rewrite_count + 1

            if rewriter_callable is not None:
                try:
                    new_body, new_reply = rewriter_callable(reviewed, violations, next_attempt)
                except Exception:
                    new_body, new_reply = self._deterministic_rewrite(reviewed, violations)
            else:
                new_body, new_reply = self._deterministic_rewrite(reviewed, violations)

            rewrite_count = next_attempt
            reviewed.body = new_body
            reviewed.reply_body = new_reply
            rewrite_history.append(
                {
                    "attempt": rewrite_count,
                    "triggered_rules": sorted({v.rule_id for v in violations}),
                    "before_body": self.config.redact(before_body),
                    "after_body": self.config.redact(new_body),
                    "before_reply_body": self.config.redact(before_reply),
                    "after_reply_body": self.config.redact(new_reply),
                }
            )

    def review_batch(
        self,
        posts: list[PostDraft],
        *,
        profile: str | None = None,
        save: bool = False,
        approved_path: Path | str | None = None,
        escalations_path: Path | str | None = None,
        rewriter_callable: RewriterCallable | None = None,
    ) -> BatchComplianceReport:
        """複数投稿を一括審査し、日次Xセールス上限を検証の上、通過/エスカレーションへ分離する."""
        target_profile = profile or (posts[0].profile if posts else self.config.active_profile_id)
        x_sales_by_date: dict[str, int] = {}

        passed_posts: list[PostDraft] = []
        escalated_posts: list[PostDraft] = []
        escalation_requests: list[ApprovalRequest] = []
        all_posts: list[PostDraft] = []

        for post in posts:
            date_key = (post.scheduled_at_jst or "unknown")[:10]
            current_sales_count = x_sales_by_date.get(date_key, 0)

            reviewed = self.review_post(
                post,
                daily_x_sales_count=current_sales_count,
                rewriter_callable=rewriter_callable,
            )

            if reviewed.platform == "x" and reviewed.is_sales_post and reviewed.compliance.status == "passed":
                x_sales_by_date[date_key] = current_sales_count + 1

            all_posts.append(reviewed)
            if reviewed.compliance.status == "passed" and not reviewed.compliance.escalated:
                passed_posts.append(reviewed)
            else:
                esc_req = build_escalation_approval_request(
                    reviewed,
                    seq=len(escalation_requests) + 1,
                )
                reviewed.approval.request_id = esc_req.request_id
                escalated_posts.append(reviewed)
                escalation_requests.append(esc_req)

        report = BatchComplianceReport(
            profile=target_profile,
            reviewed_at=utc_now_iso(),
            passed_posts=passed_posts,
            escalated_posts=escalated_posts,
            escalation_requests=escalation_requests,
            all_posts=all_posts,
        )

        if save:
            dest_approved = (
                Path(approved_path)
                if approved_path is not None
                else (self.config.data_dir / "approved_posts.json")
            )
            dest_escalations = (
                Path(escalations_path)
                if escalations_path is not None
                else (self.config.data_dir / "escalations.json")
            )
            write_json_utf8(
                dest_approved,
                {
                    "schema_version": "1.0.0",
                    "profile": report.profile,
                    "reviewed_at": report.reviewed_at,
                    "summary": report.summary,
                    "posts": [p.to_dict() for p in report.passed_posts],
                },
            )
            write_json_utf8(
                dest_escalations,
                {
                    "schema_version": "1.0.0",
                    "profile": report.profile,
                    "reviewed_at": report.reviewed_at,
                    "count": len(report.escalated_posts),
                    "escalations": [p.to_dict() for p in report.escalated_posts],
                    "escalated_posts": [p.to_dict() for p in report.escalated_posts],
                    "approval_requests": [req.to_dict() for req in report.escalation_requests],
                },
            )

        return report


def check_text_compliance(
    text: str,
    config: AppConfig,
    *,
    platform: str = "x",
    slot: str = "morning",
    is_sales_post: bool = False,
    offer_ids: list[str] | None = None,
    reply_body: str = "",
    auto_rewrite: bool = True,
) -> dict[str, Any]:
    """任意テキストを単発でコンプラ審査・自動リライト検証するヘルパー（CLI/ダッシュボード向け）."""
    engine = ComplianceEngine(config)
    dummy = PostDraft(
        post_id="adhoc_check",
        profile=config.active_profile_id,
        platform=platform,
        slot=slot,
        scheduled_at_jst="",
        golden_ratio_category="comparison_data_verification" if offer_ids else "empathy_aruaru",
        hook_type="concrete_numbers",
        offer_ids=list(offer_ids or []),
        is_sales_post=is_sales_post,
        body=text,
        reply_body=reply_body,
    )
    if not auto_rewrite:
        violations = engine.scan_post(dummy)
        return {
            "status": "passed" if not violations else "violation",
            "violations": [v.to_dict() for v in violations],
            "body": _sanitize_sensitive(text, config),
            "reply_body": _sanitize_sensitive(reply_body, config),
        }

    reviewed = engine.review_post(dummy)
    return {
        "status": reviewed.compliance.status,
        "escalated": reviewed.compliance.escalated,
        "rewrite_count": reviewed.compliance.rewrite_count,
        "escalation_reason": reviewed.compliance.escalation_reason,
        "violations": [v.to_dict() for v in reviewed.compliance.violations],
        "original_body": _sanitize_sensitive(reviewed.compliance.original_body, config),
        "body": _sanitize_sensitive(reviewed.body, config),
        "reply_body": _sanitize_sensitive(reviewed.reply_body, config),
        "rewrite_history": reviewed.compliance.rewrite_history,
    }
