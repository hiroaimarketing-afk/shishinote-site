"""note へそのままコピペ投稿できる比較記事 Markdown レンダラー."""

from __future__ import annotations

from .content_data import get_profile_editorial_content, resolve_offer_display_meta
from .loader import GeneratorConfig, OfferSpec, ProfileSpec


PUBLIC_PRICING_NOTICE = (
    "本記事に記載している料金目安・診察料・全額返金保証等の条件は参考情報です。"
    "キャンペーンやプラン改定により変動する場合があるため、お申し込み前に必ず各公式サイトで最新料金・最新規約をご確認ください。"
)


def _md_cell(value: str) -> str:
    return str(value).replace("|", "｜").replace("\r", " ").replace("\n", " ").strip()


def _format_pr_callout(profile: ProfileSpec) -> str:
    base = profile.pr_disclosure_text.strip()
    if "本ページはプロモーション（PR）を含みます" in base or "本記事はプロモーション（PR）を含みます" in base:
        return base
    trimmed = base.lstrip("※").strip()
    if "プロモーション（PR）を含みます。" in trimmed:
        after = trimmed.split("プロモーション（PR）を含みます。", 1)[1].strip()
        if after:
            return f"本記事はプロモーション（PR）を含みます。{after}"
    return f"本記事はプロモーション（PR）を含みます。{trimmed}" if trimmed else "本記事はプロモーション（PR）を含みます。"


def render_note_markdown(
    config: GeneratorConfig,
    profile: ProfileSpec,
    offers: list[OfferSpec],
) -> str:
    """note.com へそのまま貼り付けて公開できる比較記事 Markdown を生成する."""
    editorial = get_profile_editorial_content(profile, len(offers))
    intro = editorial.hero_lead
    stance_points = editorial.stance_points
    # note記事はLP v2導入前の文案を維持する。
    if profile.profile_id == "aga":
        intro = (
            "「生え際や頭頂部が気になり始めたが、仕事が忙しく通院できない」「高額な営業や副作用が不安」"
            "という30〜45歳男性向けに、主要クリニックの料金目安・診察料・全額返金保証の条件・配送プライバシーを横並びで整理しました。"
            "良い面だけでなく、デメリット・副作用リスク・合わない人の特徴までフラットに記載しています。"
        )
        stance_points = [
            "結論ファースト：月額単価だけでなく「診察料・配送料・まとめ購入条件・解約しやすさ」を含めた総額視点で比較",
            *stance_points[1:],
        ]
    pr_callout = _format_pr_callout(profile)
    col_price, col_consult, col_refund, col_delivery, col_best = editorial.table_columns

    lines: list[str] = [
        f"# {editorial.note_title}",
        "",
        f"> **【PR表記】** {pr_callout}",
        f"> **【参考料金に関する注記】** {PUBLIC_PRICING_NOTICE}",
        "",
        "## はじめに（この記事の結論とスタンス）",
        "",
        intro,
        "",
        "本記事は、同じ悩みを抱える30〜45歳男性の視点から、以下の3基準でフラットに整理しています。",
        "",
    ]

    for point in stance_points:
        lines.append(f"- {point}")

    lines.extend(
        [
            "",
            "## 失敗しにくい選び方の比較軸",
            "",
        ]
    )
    for idx, axis in enumerate(profile.comparison_axes, start=1):
        lines.append(f"{idx}. **{axis}**")

    lines.extend(
        [
            "",
            f"## 主要{len(offers)}社 横並び比較表（参考目安）",
            "",
            f"| クリニック / サービス | {_md_cell(col_price)} | {_md_cell(col_consult)} | {_md_cell(col_refund)} | {_md_cell(col_delivery)} | {_md_cell(col_best)} |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
    )

    for offer in offers:
        meta = resolve_offer_display_meta(offer)
        lines.append(
            f"| **{_md_cell(offer.name)}** | {_md_cell(offer.price_placeholder)} | "
            f"{_md_cell(offer.consultation_fee_placeholder)} | {_md_cell(meta.refund_policy)} | "
            f"{_md_cell(meta.online_delivery)} | {_md_cell(meta.best_for)} |"
        )

    lines.extend(
        [
            "",
            "> ※上記は設計・確認用の参考目安です。実際の料金・診察料・キャンペーン・全額返金保証の適用条件は変動するため、必ず各公式サイトで最新情報をご確認ください。",
            "",
            "## 各クリニックの詳細レビュー（強み・デメリット・向いていない人）",
            "",
        ]
    )

    for idx, offer in enumerate(offers, start=1):
        meta = resolve_offer_display_meta(offer)
        disclaimers = " / ".join(offer.sns_policy.get("required_disclaimers", []))
        lines.extend(
            [
                f"### {idx}. {offer.name}（{meta.provider_label}）",
                "",
                f"- **{col_price}**: {offer.price_placeholder}",
                f"- **{col_consult}**: {offer.consultation_fee_placeholder}",
                f"- **{col_refund}**: {meta.refund_policy}",
                f"- **{col_delivery}**: {meta.online_delivery}",
                "",
                "**主な強み**",
            ]
        )
        for s in offer.strengths:
            lines.append(f"- {s}")

        lines.extend(["", "**デメリット・副作用リスク**"])
        for c in offer.cons_and_risks:
            lines.append(f"- {c}")

        lines.extend(["", "**向いていない人（合わない特徴）**"])
        for u in offer.not_recommended_for:
            lines.append(f"- {u}")

        lines.extend(
            [
                "",
                f"- 公式サイト確認リンク（PR）: [{offer.name} の最新条件を見る（PR）]({offer.affiliate_url_placeholder})",
                f"- 注記: {disclaimers or '自由診療・最新条件は公式要確認 / 効果・副作用には個人差あり'}",
                "",
            ]
        )

    lines.extend(
        [
            f"## {editorial.steps_heading}",
            "",
            editorial.steps_intro,
            "",
        ]
    )

    for step in editorial.steps:
        lines.extend(
            [
                f"### STEP {step.step_no}: {step.title}（{step.duration}）",
                "",
                step.detail,
                f"- **確認ポイント**: {step.checkpoint}",
                "",
            ]
        )

    lines.extend(["### 診察・相談時に確認しておきたい質問リスト", ""])
    for item in editorial.consultation_checklist:
        lines.append(f"- [ ] {item}")

    lines.extend(
        [
            "",
            f"## {editorial.risks_heading}",
            "",
            editorial.risks_summary,
            "",
            f"> **【自由診療・重要事項】** {editorial.free_medical_care_notice}",
            "",
            "### 期間・費用の目安と注意点",
            "",
        ]
    )
    for item in editorial.duration_and_cost_guide:
        lines.append(f"- {item}")

    lines.extend(["", "### 主な副作用・リスク", ""])
    for item in editorial.side_effects_list:
        lines.append(f"- {item}")

    lines.extend(["", "### この選択肢が合わない人の特徴", ""])
    for item in editorial.not_suitable_overview:
        lines.append(f"- {item}")

    lines.extend(["", "## よくある不安 FAQ", ""])
    for faq in editorial.faqs:
        lines.extend(
            [
                f"### Q. {faq.question}",
                "",
                faq.answer,
                "",
            ]
        )

    lines.extend(
        [
            "## まとめ・免責事項",
            "",
            "比較検討で大切なのは、月額の安さだけで即決せず「総額・解約条件・副作用時の相談体制」を自分の生活リズムと照らし合わせることです。",
            "気になるクリニックが2社程度に絞れたら、まずは無料診察・カウンセリングで自分の状態と最新条件を医師へ直接確認してみてください。",
            "",
        ]
    )
    for d in profile.required_disclaimers:
        lines.append(f"- {d}")
    lines.append(f"- {pr_callout}")

    tags = list(dict.fromkeys([*profile.default_hashtags, "#PR"]))
    lines.extend(["", "---", "", " ".join(tags), ""])

    return "\n".join(lines)
