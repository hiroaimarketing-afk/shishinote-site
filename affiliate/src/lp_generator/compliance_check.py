"""生成HTML・Markdown・ドキュメントに対するセルフコンプライアンス＆シークレット監査モジュール."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from html.parser import HTMLParser
from typing import Any, Iterable

from .loader import OfferSpec

# シークレット平文漏洩検知パターン（ハードガードレール）
SECRET_LEAK_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("SECRET_GOOGLE_API_KEY", re.compile(r"\bAIza[0-9A-Za-z\-_]{35}\b")),
    ("SECRET_OPENAI_KEY", re.compile(r"\bsk-[A-Za-z0-9]{20,}\b")),
    ("SECRET_AWS_ACCESS_KEY", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("SECRET_GITHUB_TOKEN", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b")),
    ("SECRET_PRIVATE_KEY_BLOCK", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    (
        "SECRET_X_BEARER_LITERAL",
        re.compile(r"\bAAAAAAAAAAAAAAAAAAAAA[A-Za-z0-9%]{15,}\b"),
    ),
]


class _VisibleTextExtractor(HTMLParser):
    """HTMLから script/style を除いた可視テキストを安全に抽出するパーサー."""

    def __init__(self) -> None:
        super().__init__()
        self._skip_depth = 0
        self._chunks: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() in ("script", "style", "noscript"):
            self._skip_depth += 1

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in ("script", "style", "noscript") and self._skip_depth > 0:
            self._skip_depth -= 1

    def handle_data(self, data: str) -> None:
        if self._skip_depth == 0 and data:
            self._chunks.append(data)

    def get_text(self) -> str:
        return "\n".join(self._chunks)


def extract_visible_text(content: str, *, is_html: bool) -> str:
    if not is_html:
        return content
    parser = _VisibleTextExtractor()
    parser.feed(content)
    parser.close()
    return parser.get_text()


@dataclass(frozen=True)
class ComplianceViolation:
    rule_id: str
    law_category: str
    severity: str
    matched_text: str
    reason: str


@dataclass(frozen=True)
class ComplianceAuditResult:
    target: str
    passed: bool
    violations: list[ComplianceViolation] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def audit_generated_text(
    content: str,
    *,
    compliance_rules: dict[str, Any],
    offers: Iterable[OfferSpec] = (),
    target: str = "document",
    is_html: bool = False,
    require_pr_disclosure: bool = True,
    require_cons_and_disclaimers: bool = True,
    pr_prefix_window_chars: int = 1200,
) -> ComplianceAuditResult:
    """config/compliance_rules.json と案件別NG文言・PR表記・シークレット非漏洩を検証する."""
    text = extract_visible_text(content, is_html=is_html)
    violations: list[ComplianceViolation] = []
    warnings: list[str] = []

    # 1. config/compliance_rules.json の全正規表現ルール検査
    for rule in compliance_rules.get("rules", []):
        rule_id = str(rule.get("rule_id", "UNKNOWN"))
        law_cat = str(rule.get("law_category", "法令"))
        severity = str(rule.get("severity", "high"))
        reason = str(rule.get("reason", "コンプライアンス規定違反"))
        for pattern in rule.get("patterns", []):
            match = re.search(pattern, text)
            if match:
                violations.append(
                    ComplianceViolation(
                        rule_id=rule_id,
                        law_category=law_cat,
                        severity=severity,
                        matched_text=match.group(0),
                        reason=reason,
                    )
                )

    # 2. 案件別 sns_policy.ng_keywords 検査
    for offer in offers:
        ng_keywords = offer.sns_policy.get("ng_keywords", [])
        for kw in ng_keywords:
            if kw and kw in text:
                violations.append(
                    ComplianceViolation(
                        rule_id=f"OFFER_NG_{offer.offer_id}",
                        law_category="ASP案件個別規約",
                        severity="high",
                        matched_text=str(kw),
                        reason=f"案件 {offer.name} の個別禁止表現「{kw}」が検出されました。",
                    )
                )

    # 3. ステマ規制: 冒頭PR表記の必須検査
    required_checks = compliance_rules.get("required_checks", {})
    if require_pr_disclosure:
        pr_markers = required_checks.get(
            "pr_markers",
            ["プロモーション（PR）を含みます", "プロモーションを含みます"],
        )
        head_text = text[:pr_prefix_window_chars]
        if not any(marker in head_text for marker in pr_markers):
            violations.append(
                ComplianceViolation(
                    rule_id="STEALTH_001",
                    law_category="ステマ規制",
                    severity="critical",
                    matched_text="(PR表記欠落)",
                    reason="冒頭領域にPR（プロモーション）表記が見つかりません。",
                )
            )

    # 4. デメリット・副作用・個人差・公式確認注記の必須検査
    if require_cons_and_disclaimers:
        nuance_markers = required_checks.get(
            "nuance_and_cons_markers",
            ["個人差", "副作用", "デメリット", "リスク"],
        )
        hit_markers = [m for m in nuance_markers if m in text]
        if len(hit_markers) < 3:
            violations.append(
                ComplianceViolation(
                    rule_id="MEDAD_CONS_MISSING",
                    law_category="医療広告ガイドライン",
                    severity="high",
                    matched_text=f"一致マーカー数={len(hit_markers)}",
                    reason="デメリット・副作用リスク・個人差・公式確認の併記が不足しています。",
                )
            )

    # 5. ビフォーアフター言及時の必須要素検査
    ba_triggers = required_checks.get("before_after_trigger_keywords", [])
    if any(trigger in text for trigger in ba_triggers):
        ba_req = required_checks.get("before_after_required_elements", {})
        for elem_key, markers in ba_req.items():
            if not any(m in text for m in markers):
                violations.append(
                    ComplianceViolation(
                        rule_id=f"MEDAD_BA_{elem_key.upper()}",
                        law_category="医療広告ガイドライン",
                        severity="high",
                        matched_text=elem_key,
                        reason=f"症例・ビフォーアフター言及時の必須要素（{elem_key}）が不足しています。",
                    )
                )

    # 6. シークレット平文漏洩検査（生コンテンツ・可視テキスト双方）
    for sec_id, sec_pat in SECRET_LEAK_PATTERNS:
        m = sec_pat.search(content)
        if m:
            violations.append(
                ComplianceViolation(
                    rule_id=sec_id,
                    law_category="ハードガードレール（シークレット保護）",
                    severity="critical",
                    matched_text="(REDACTED_SECRET_PATTERN)",
                    reason=f"シークレット平文パターン（{sec_id}）が検出されました。",
                )
            )

    return ComplianceAuditResult(
        target=target,
        passed=len(violations) == 0,
        violations=violations,
        warnings=warnings,
    )
