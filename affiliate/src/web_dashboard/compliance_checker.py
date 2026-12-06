"""薬機法・景表法・医療広告GL・ステマ規制・案件別SNS規約の決定論的コンプライアンス審査エンジン."""

from __future__ import annotations

import re
from typing import Any

URL_REGEX = re.compile(r"https?://\S+", re.IGNORECASE)
PR_WORD_REGEX = re.compile(r"(?<![A-Za-z0-9])PR(?![A-Za-z0-9])")


def has_pr_marker(text: str, pr_markers: list[str] | None = None) -> bool:
    """PR表記を厳格判定する（PRICE / SPRING / APPROVE 等の英単語内 PR での誤通過を防止）."""
    markers = pr_markers or ["#PR", "PR", "プロモーションを含みます", "プロモーション（PR）を含みます", "広告を含みます"]
    for marker in markers:
        if marker == "PR":
            if PR_WORD_REGEX.search(text):
                return True
        elif marker and marker in text:
            return True
    return False

# 一般的な絵文字範囲（過度な絵文字・キラキラ表現検知用）
EMOJI_REGEX = re.compile(
    "["
    "\U0001F300-\U0001F5FF"
    "\U0001F600-\U0001F64F"
    "\U0001F680-\U0001F6FF"
    "\U0001F900-\U0001F9FF"
    "\U0001FA70-\U0001FAFF"
    "\u2600-\u26FF"
    "\u2700-\u27BF"
    "]",
    flags=re.UNICODE,
)

PLATFORM_MAX_CHARS: dict[str, int] = {
    "x": 280,
    "threads": 500,
    "lp": 20000,
    "note": 20000,
}


def _find_rule_violations(
    text: str,
    rules: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    violations: list[dict[str, Any]] = []
    for rule in rules:
        patterns = rule.get("patterns") or []
        for pattern in patterns:
            try:
                match = re.search(pattern, text)
            except re.error:
                continue
            if match:
                violations.append(
                    {
                        "rule_id": rule.get("rule_id", "UNKNOWN"),
                        "law_category": rule.get("law_category", "法令・規約"),
                        "name": rule.get("name", ""),
                        "severity": rule.get("severity", "high"),
                        "auto_rewritable": bool(rule.get("auto_rewritable", False)),
                        "matched_text": match.group(0),
                        "pattern": pattern,
                        "reason": rule.get("reason", ""),
                        "replacement_guidance": rule.get("replacement_guidance", ""),
                    }
                )
    return violations


def _find_offer_violations(
    text: str,
    offer_ids: list[str],
    offers_by_id: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    violations: list[dict[str, Any]] = []
    for offer_id in offer_ids:
        offer = offers_by_id.get(offer_id)
        if not offer:
            continue
        policy = offer.get("sns_policy") or {}
        for kw in policy.get("ng_keywords") or []:
            if kw and kw in text:
                violations.append(
                    {
                        "rule_id": f"OFFER_NG_{offer_id.upper()}",
                        "law_category": "案件別SNS規約",
                        "name": f"案件禁止文言 ({offer.get('name', offer_id)})",
                        "severity": "critical",
                        "auto_rewritable": False,
                        "matched_text": kw,
                        "pattern": kw,
                        "reason": f"案件「{offer.get('name', offer_id)}」のASP個別SNS規約で禁止されている表現です。",
                        "replacement_guidance": "該当NG文言を削除し、公式条件に基づく客観表現へ修正してください。",
                    }
                )
    return violations


def _find_structural_violations(
    text: str,
    *,
    platform: str,
    is_sales_post: bool,
    reply_body: str,
    rules_config: dict[str, Any],
    offer_ids: list[str],
    offers_by_id: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    violations: list[dict[str, Any]] = []
    meta = rules_config.get("meta") or {}
    req = rules_config.get("required_checks") or {}
    rules_by_id = {r.get("rule_id"): r for r in (rules_config.get("rules") or [])}

    # 1. X / Threads 本文直貼りURL禁止
    if platform == "x" and meta.get("x_forbid_body_url", True):
        url_match = URL_REGEX.search(text)
        if url_match:
            rule = rules_by_id.get("SNS_001") or {}
            violations.append(
                {
                    "rule_id": "SNS_001",
                    "law_category": rule.get("law_category", "媒体運用ルール"),
                    "name": rule.get("name", "X本文直貼りリンク禁止"),
                    "severity": rule.get("severity", "high"),
                    "auto_rewritable": True,
                    "matched_text": url_match.group(0),
                    "pattern": "https?://\\S+",
                    "reason": rule.get(
                        "reason",
                        "Xでは本文へのURL直貼りは禁止されています。夜セールス投稿のリプライ欄へ分離してください。",
                    ),
                    "replacement_guidance": rule.get(
                        "replacement_guidance",
                        "本文からURLを除去し、reply_body 欄へ移動する。",
                    ),
                }
            )
    elif platform == "threads":
        url_match = URL_REGEX.search(text)
        if url_match:
            violations.append(
                {
                    "rule_id": "SNS_THREADS_001",
                    "law_category": "媒体運用ルール",
                    "name": "Threads本文直貼りリンク禁止（プロフ欄へ集約）",
                    "severity": "high",
                    "auto_rewritable": True,
                    "matched_text": url_match.group(0),
                    "pattern": "https?://\\S+",
                    "reason": "Threadsでは外部リンクはプロフィール欄へ集約し、投稿本文内の直リンクは避ける規定です。",
                    "replacement_guidance": "本文からURLを削除し、「詳細はプロフリンク参照」の自然な案内へ置換する。",
                }
            )

    # 2. ステマ規制: PR表記チェック（セールス投稿 / 案件誘導時、PRICE等での誤通過防止）
    combined = f"{text}\n{reply_body}".strip()
    pr_markers = req.get("pr_markers") or ["#PR", "PR", "プロモーションを含みます"]
    has_offer_pr_req = any(
        bool((offers_by_id.get(oid) or {}).get("sns_policy", {}).get("pr_disclosure_required", True))
        for oid in offer_ids
        if oid in offers_by_id
    )
    if (is_sales_post or has_offer_pr_req) and not has_pr_marker(combined, pr_markers):
        rule = rules_by_id.get("STEALTH_001") or {}
        violations.append(
            {
                "rule_id": "STEALTH_001",
                "law_category": rule.get("law_category", "ステマ規制"),
                "name": rule.get("name", "PR表記欠落"),
                "severity": "critical",
                "auto_rewritable": False,
                "matched_text": "(PR表記なし)",
                "pattern": "required_pr_marker",
                "reason": rule.get(
                    "reason",
                    "アフィリエイト誘導・案件紹介を含む投稿にPR表記がない場合、ステマ規制違反となります。",
                ),
                "replacement_guidance": rule.get(
                    "replacement_guidance",
                    "投稿またはリプライ欄・冒頭に「#PR」または「プロモーション（PR）を含みます」を明記してください。",
                ),
            }
        )

    # 3. デメリット・副作用・個人差の併記チェック（比較・セールス・案件指定時）
    nuance_markers = req.get("nuance_and_cons_markers") or [
        "個人差",
        "副作用",
        "デメリット",
        "注意点",
        "リスク",
    ]
    is_comparison = ("比較" in text) or ("おすすめ" in text) or bool(offer_ids) or is_sales_post
    if is_comparison and not any(m in combined for m in nuance_markers):
        violations.append(
            {
                "rule_id": "TONE_CONS_001",
                "law_category": "トーン・ブランド規約",
                "name": "デメリット・副作用・個人差の併記不足",
                "severity": "medium",
                "auto_rewritable": True,
                "matched_text": "(デメリット/個人差の言及なし)",
                "pattern": "required_nuance_marker",
                "reason": "SPEC.md 3.2 / 8.2 により、比較・セールス投稿ではデメリット・副作用・個人差のいずれかを併記する必要があります。",
                "replacement_guidance": "「効果・副作用には個人差があるため、事前に医師・公式条件を確認するのが前提」等の注意書きを併記する。",
            }
        )

    # 4. ビフォーアフター言及時の必須要素チェック（費用・期間・リスク）
    ba_triggers = req.get("before_after_trigger_keywords") or []
    triggered_ba = [kw for kw in ba_triggers if kw in combined]
    if triggered_ba:
        ba_req = req.get("before_after_required_elements") or {}
        missing_elems: list[str] = []
        for elem_key, markers in ba_req.items():
            if not any(m in combined for m in markers):
                missing_elems.append(elem_key)
        if missing_elems:
            violations.append(
                {
                    "rule_id": "MEDAD_BA_001",
                    "law_category": "医療広告ガイドライン",
                    "name": "ビフォーアフター必須注記不足（費用・期間・リスク）",
                    "severity": "high",
                    "auto_rewritable": False,
                    "matched_text": ", ".join(triggered_ba),
                    "pattern": f"missing:{','.join(missing_elems)}",
                    "reason": f"体験・症例言及時に必要な要素（{', '.join(missing_elems)}）が不足しています。",
                    "replacement_guidance": "治療内容・費用目安・期間・主なリスク/副作用を必ず併記してください。",
                }
            )

    # 5. 絵文字過多チェック（3個超）
    max_emojis = int(meta.get("max_emojis_per_post", 3))
    emojis = EMOJI_REGEX.findall(text)
    if len(emojis) > max_emojis:
        violations.append(
            {
                "rule_id": "TONE_EMOJI_001",
                "law_category": "トーン・ブランド規約",
                "name": f"過度な絵文字使用 ({len(emojis)}個 > 上限{max_emojis}個)",
                "severity": "medium",
                "auto_rewritable": True,
                "matched_text": "".join(emojis[:6]),
                "pattern": f"emoji_count>{max_emojis}",
                "reason": "30〜45歳男性向け検証アカウントのトーン規定により、1投稿4個以上の絵文字羅列は禁止です。",
                "replacement_guidance": "絵文字を3個以内に抑え、論理的・フラットな文体に整える。",
            }
        )

    # 6. 文字数上限チェック（警告）
    max_chars = PLATFORM_MAX_CHARS.get(platform, 500)
    if len(text) > max_chars:
        violations.append(
            {
                "rule_id": "PLATFORM_LEN_001",
                "law_category": "媒体運用ルール",
                "name": f"{platform.upper()} 文字数目安超過 ({len(text)}文字 / 上限{max_chars}文字)",
                "severity": "medium",
                "auto_rewritable": False,
                "matched_text": f"{len(text)} chars",
                "pattern": f"len>{max_chars}",
                "reason": f"{platform.upper()} の推奨文字数上限（{max_chars}文字）を超えています。",
                "replacement_guidance": "要点を箇条書きに圧縮するか、スレッド構成へ分割してください。",
            }
        )

    return violations


def _apply_auto_rewrite_once(
    text: str,
    violations: list[dict[str, Any]],
    rules_config: dict[str, Any],
) -> tuple[str, list[str]]:
    """auto_rewritable な違反に対して1回分の決定論的リライトを適用する."""
    rewritten = text
    changes: list[str] = []
    rules = rules_config.get("rules") or []
    rewrite_maps: dict[str, dict[str, str]] = {
        str(r.get("rule_id")): dict(r.get("rewrite_map") or {}) for r in rules
    }
    meta = rules_config.get("meta") or {}
    max_emojis = int(meta.get("max_emojis_per_post", 3))

    for v in violations:
        if not v.get("auto_rewritable") or v.get("severity") == "critical":
            continue
        rid = str(v.get("rule_id", ""))
        matched = str(v.get("matched_text", ""))

        if rid == "SNS_001":
            updated = URL_REGEX.sub("（詳細は固定ポスト／リプライ欄参照）", rewritten)
            if updated != rewritten:
                rewritten = updated
                changes.append(f"[SNS_001] 本文URL「{matched}」を除去")
            continue

        if rid == "SNS_THREADS_001":
            updated = URL_REGEX.sub("（詳細はプロフリンク参照）", rewritten)
            if updated != rewritten:
                rewritten = updated
                changes.append(f"[SNS_THREADS_001] Threads本文URL「{matched}」を除去")
            continue

        if rid == "TONE_CONS_001":
            suffix = "\n※効果・副作用には個人差があるため、最新料金や適応は医師・公式サイトで要確認。"
            if "個人差" not in rewritten:
                rewritten = rewritten.rstrip() + suffix
                changes.append("[TONE_CONS_001] デメリット・個人差の注意書きを追記")
            continue

        if rid == "TONE_EMOJI_001":
            seen = 0

            def _keep_limited(m: re.Match[str]) -> str:
                nonlocal seen
                seen += 1
                return m.group(0) if seen <= max_emojis else ""

            updated = EMOJI_REGEX.sub(_keep_limited, rewritten)
            if updated != rewritten:
                rewritten = updated
                changes.append(f"[TONE_EMOJI_001] 絵文字を上限{max_emojis}個以内に削減")
            continue

        rmap = rewrite_maps.get(rid) or {}
        if matched in rmap:
            replacement = rmap[matched]
            if matched in rewritten:
                rewritten = rewritten.replace(matched, replacement, 1)
                changes.append(f"[{rid}] 「{matched}」→「{replacement}」")
                continue

        # rewrite_map に完全一致がない場合、正規表現パターン単位の安全置換を試みる
        for src_phrase, dst_phrase in rmap.items():
            if src_phrase and src_phrase in rewritten:
                rewritten = rewritten.replace(src_phrase, dst_phrase, 1)
                changes.append(f"[{rid}] 「{src_phrase}」→「{dst_phrase}」")
                break

    return rewritten, changes


def evaluate_compliance(
    text: str,
    *,
    rules_config: dict[str, Any],
    offers_config: dict[str, Any] | None = None,
    platform: str = "x",
    is_sales_post: bool = False,
    reply_body: str = "",
    offer_ids: list[str] | None = None,
    auto_rewrite: bool = True,
) -> dict[str, Any]:
    """テキストを薬機法/景表法/医療広告GL/ステマ規制/案件別規約で審査し、最大2回自動リライトする."""
    norm_platform = (platform or "x").strip().lower()
    if norm_platform not in PLATFORM_MAX_CHARS:
        norm_platform = "x"

    meta = rules_config.get("meta") or {}
    max_rewrites = int(meta.get("max_auto_rewrites", 2))
    escalate_severities = set(meta.get("escalate_severities") or ["critical"])
    rules = rules_config.get("rules") or []

    offers_by_id: dict[str, dict[str, Any]] = {}
    if offers_config:
        for offer in offers_config.get("offers") or []:
            oid = offer.get("offer_id")
            if oid:
                offers_by_id[str(oid)] = offer

    selected_offers = [str(o) for o in (offer_ids or []) if str(o).strip()]

    def _scan(candidate: str) -> list[dict[str, Any]]:
        found = _find_rule_violations(candidate, rules)
        found.extend(_find_offer_violations(candidate, selected_offers, offers_by_id))
        found.extend(
            _find_structural_violations(
                candidate,
                platform=norm_platform,
                is_sales_post=bool(is_sales_post),
                reply_body=reply_body or "",
                rules_config=rules_config,
                offer_ids=selected_offers,
                offers_by_id=offers_by_id,
            )
        )
        return found

    initial_violations = _scan(text)
    current_text = text
    current_violations = list(initial_violations)
    rewrite_count = 0
    rewrite_history: list[dict[str, Any]] = []

    if auto_rewrite:
        while current_violations and rewrite_count < max_rewrites:
            has_critical = any(v.get("severity") in escalate_severities for v in current_violations)
            if has_critical:
                break
            has_rewritable = any(bool(v.get("auto_rewritable")) for v in current_violations)
            if not has_rewritable:
                break

            next_text, changes = _apply_auto_rewrite_once(
                current_text, current_violations, rules_config
            )
            if not changes or next_text == current_text:
                break

            rewrite_count += 1
            rewrite_history.append(
                {
                    "attempt": rewrite_count,
                    "before": current_text,
                    "after": next_text,
                    "changes": changes,
                }
            )
            current_text = next_text
            current_violations = _scan(current_text)

    has_critical_final = any(v.get("severity") in escalate_severities for v in current_violations)
    max_exceeded = bool(current_violations) and rewrite_count >= max_rewrites
    escalated = bool(
        has_critical_final
        or max_exceeded
        or (bool(current_violations) and any(not v.get("auto_rewritable") for v in current_violations))
        or (bool(current_violations) and auto_rewrite)
    )

    if not current_violations:
        status = "passed"
        escalated = False
    elif escalated:
        status = "escalated"
    else:
        status = "violation"

    category_counts: dict[str, int] = {}
    for v in initial_violations:
        cat = str(v.get("law_category") or "その他")
        category_counts[cat] = category_counts.get(cat, 0) + 1

    return {
        "status": status,
        "escalated": escalated,
        "auto_publish_allowed": status == "passed" and not escalated,
        "publish_blocked": status != "passed",
        "platform": norm_platform,
        "is_sales_post": bool(is_sales_post),
        "offer_ids": selected_offers,
        "original_text": text,
        "final_text": current_text,
        "was_rewritten": current_text != text,
        "rewrite_count": rewrite_count,
        "max_auto_rewrites": max_rewrites,
        "max_rewrites_exceeded": max_exceeded,
        "initial_violations": initial_violations,
        "remaining_violations": current_violations,
        "violations": current_violations if current_violations else initial_violations,
        "category_counts": category_counts,
        "rewrite_history": rewrite_history,
        "summary_message": (
            "コンプライアンス審査合格（NG表現なし）"
            if status == "passed" and rewrite_count == 0
            else f"自動リライト {rewrite_count} 回によりコンプライアンス審査合格"
            if status == "passed"
            else "重大違反または最大リライト回数超過のため公開ブロック＆人間エスカレーション必須"
            if status == "escalated"
            else "コンプライアンス違反を検出しました（修正が必要です）"
        ),
    }
