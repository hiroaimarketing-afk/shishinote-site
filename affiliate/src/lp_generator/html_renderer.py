"""受け皿比較LPおよびポータルページの静的HTMLレンダラー（全出力HTMLエスケープ徹底）."""

from __future__ import annotations

import html
import re
from typing import Iterable

from .assets import UTM_PROPAGATION_JS
from .content_data import get_profile_editorial_content, resolve_offer_display_meta
from .loader import GeneratorConfig, OfferSpec, ProfileSpec


PUBLIC_PRICING_NOTICE = (
    "本ページに記載している月額料金目安・診察料・全額返金保証等の条件は参考情報（調査時点の目安）です。"
    "キャンペーンやプラン改定により変動する場合があるため、お申し込み前に必ず各公式サイトにて最新料金・最新適用条件をご確認ください。"
)


def _esc(value: str) -> str:
    return html.escape(str(value), quote=True)


def _rich(value: str) -> str:
    return re.sub(r"\*\*(.+?)\*\*", r'<strong class="emph">\1</strong>', _esc(value))


def _format_pr_banner_text(profile: ProfileSpec) -> str:
    base = profile.pr_disclosure_text.strip()
    if "本ページはプロモーション（PR）を含みます" in base:
        return base
    # 必須文言を冒頭に明示しつつ、プロファイル個別の注記を結合する
    trimmed = base.lstrip("※").strip()
    if "プロモーション（PR）を含みます。" in trimmed:
        after = trimmed.split("プロモーション（PR）を含みます。", 1)[1].strip()
        if after:
            return f"本ページはプロモーション（PR）を含みます。{after}"
    return f"本ページはプロモーション（PR）を含みます。{trimmed}" if trimmed else "本ページはプロモーション（PR）を含みます。"


def render_profile_lp_html(
    config: GeneratorConfig,
    profile: ProfileSpec,
    offers: list[OfferSpec],
    *,
    stylesheet_href: str = "../assets/styles.css",
    portal_href: str = "../index.html",
) -> str:
    """単一プロファイル向けの完結静的比較LP HTMLを生成する."""
    editorial = get_profile_editorial_content(profile, len(offers))
    pr_text = _format_pr_banner_text(profile)
    col_price, col_consult, col_refund, col_delivery, col_best = editorial.table_columns
    col_cta = "公式サイト（PR）"
    comparison_title = editorial.comparison_title.replace("{count}", str(len(offers)))
    sections = []
    if editorial.verdict_heading:
        sections.append(("verdict", editorial.verdict_heading, "結論"))
    sections.append(("criteria", editorial.criteria_title, "比較の軸"))
    if editorial.practice_notes:
        sections.append(("practice", editorial.practice_notes_heading, "運営者の実践メモ"))
    sections.extend((
        ("steps", editorial.steps_heading, "受診の流れ"),
        ("risks", editorial.risks_heading, "デメリット・副作用"),
        ("comparison", comparison_title, "比較表"),
        ("details", editorial.details_title, "各社詳細"),
        ("faq", editorial.faq_title, "よくある質問"),
    ))
    toc_links_html = "\n".join(
        f'          <li><a href="#{section_id}">{_esc(title)}</a></li>'
        for section_id, title, _ in sections
    )
    nav_links_html = "\n".join(
        f'        <a href="#{section_id}">{label}</a>'
        for section_id, _, label in sections
    )

    verdict_html = ""
    if editorial.verdict_heading:
        offers_by_id = {offer.offer_id: offer for offer in offers}
        verdict_cards = []
        for offer_id in editorial.verdict_offer_ids:
            offer = offers_by_id.get(offer_id)
            if offer is None:
                continue
            meta = resolve_offer_display_meta(offer)
            verdict_cards.append(
                f"""          <article class="verdict-card">
            <h3>{_esc(offer.name)}</h3>
            <span class="pill">{_esc(meta.provider_label)}</span>
            <p>{_esc(offer.price_placeholder)}</p>
            <p>{_esc(editorial.verdict_reasons.get(offer_id, ""))}</p>
            <a class="cta-btn" href="{_esc(offer.affiliate_url_placeholder)}" data-cta-link="true" data-offer-id="{_esc(offer_id)}" target="_blank" rel="noopener noreferrer sponsored">公式サイトで最新条件を確認（PR）</a>
          </article>"""
            )

        compare_html = ""
        if editorial.verdict_compare_label:
            compare_link = f'<a href="#comparison">{_esc(editorial.verdict_compare_link_text)}</a>'
            compare_label = _esc(editorial.verdict_compare_label).replace("[[compare]]", compare_link)
            compare_html = f'\n        <p>{compare_label}</p>'

        verdict_cards_html = ""
        if verdict_cards:
            cards = "\n".join(verdict_cards)
            verdict_cards_html = f"""
        <div class="verdict-cards">
{cards}
        </div>"""
        verdict_html = f"""

    <section class="section verdict" id="verdict">
      <div class="container">
        <h2 class="section__title">{_esc(editorial.verdict_heading)}</h2>
        <p>{_rich(editorial.verdict_body)}</p>{compare_html}{verdict_cards_html}
      </div>
    </section>"""

    # 比較軸
    axes_html = "\n".join(
        f'          <li><span class="axes-list__num">{idx:02d}</span>{_esc(axis)}</li>'
        for idx, axis in enumerate(profile.comparison_axes, start=1)
    )
    axes_cards_html = ""
    if editorial.selection_axes:
        axis_cards = "\n".join(
            f'          <article class="axis-card"><h3>{_esc(axis.title)}</h3><p>{_rich(axis.detail)}</p></article>'
            for axis in editorial.selection_axes
        )
        axes_cards_html = f'''
        <div class="axes-cards">
{axis_cards}
        </div>'''

    operator_html = ""
    if editorial.operator_profile:
        operator_html = f'''
        <div class="operator-box">
          <h2 class="operator-box__title">運営者について</h2>
          <p>{_rich(editorial.operator_profile)}</p>
        </div>'''

    practice_html = ""
    if editorial.practice_notes:
        practice_cards = "\n".join(
            f'          <article class="practice-card"><h3>{_esc(note.title)}</h3><p>{_rich(note.body)}</p></article>'
            for note in editorial.practice_notes
        )
        practice_html = f'''

    <section class="section section--alt" id="practice">
      <div class="container">
        <div class="section__header">
          <h2 class="section__title">{_esc(editorial.practice_notes_heading)}</h2>
          <p class="section__desc">{_esc(editorial.practice_notes_intro)}</p>
        </div>
        <div class="practice-grid">
{practice_cards}
        </div>
      </div>
    </section>'''

    # 比較テーブル行
    table_rows: list[str] = []
    for offer in offers:
        meta = resolve_offer_display_meta(offer)
        table_rows.append(
            f"""            <tr role="row">
              <th scope="row" role="rowheader" class="compare-table__clinic">
                <div>{_esc(offer.name)}</div>
                <span class="compare-table__tag">{_esc(meta.provider_label)}</span><br>
                <a class="compare-table__anchor" href="#{_esc(offer.lp_anchor)}">詳細・注意点を見る</a>
              </th>
              <td data-label="{_esc(col_price)}" role="cell">{_esc(offer.price_placeholder)}</td>
              <td data-label="{_esc(col_consult)}" role="cell">{_esc(offer.consultation_fee_placeholder)}</td>
              <td data-label="{_esc(col_refund)}" role="cell">{_esc(meta.refund_policy)}</td>
              <td data-label="{_esc(col_delivery)}" role="cell">{_esc(meta.online_delivery)}</td>
              <td data-label="{_esc(col_best)}" role="cell">{_esc(meta.best_for)}</td>
              <td data-label="{_esc(col_cta)}" role="cell">
                <a class="cta-btn" href="{_esc(offer.affiliate_url_placeholder)}" data-cta-link="true" data-offer-id="{_esc(offer.offer_id)}" target="_blank" rel="noopener noreferrer sponsored">公式サイトを見る</a>
                <span class="cta-meta">PR・最新条件を公式確認</span>
              </td>
            </tr>"""
        )
    table_rows_html = "\n".join(table_rows)

    # 詳細カード
    offer_cards: list[str] = []
    for idx, offer in enumerate(offers, start=1):
        meta = resolve_offer_display_meta(offer)
        strengths_li = "\n".join(f"                <li>{_esc(item)}</li>" for item in offer.strengths)
        cons_li = "\n".join(f"                <li>{_esc(item)}</li>" for item in offer.cons_and_risks)
        unfit_li = "\n".join(f"                <li>{_esc(item)}</li>" for item in offer.not_recommended_for)
        disclaimers_str = " / ".join(offer.sns_policy.get("required_disclaimers", []))
        if not disclaimers_str:
            disclaimers_str = "自由診療・最新条件は公式サイト要確認 / 効果・副作用には個人差あり"

        banner_html = ""
        if profile.profile_id == "aga":
            banner_html = f'''
            <div class="offer-banner" data-banner-slot="{_esc(offer.offer_id)}" role="img" aria-label="{_esc(offer.name)} 公式バナー掲載予定枠"><span class="offer-banner__name">{_esc(offer.name)}</span><span class="offer-banner__note">公式バナー（提携後に掲載）</span></div>'''
        additional_specs_html = "".join(
            f'''
              <div class="spec-item">
                <span class="spec-item__label">{_esc(label)}</span>
                <div class="spec-item__val">{_esc(value)}</div>
              </div>'''
            for label, value in (
                ("アフターフォロー", meta.followup_support),
                ("手続きのしやすさ", meta.procedure_ease),
            )
            if value
        )

        offer_cards.append(
            f"""          <article class="offer-card" id="{_esc(offer.lp_anchor)}">{banner_html}
            <div class="offer-card__head">
              <div>
                <h3 class="offer-card__title">{idx}. {_esc(offer.name)}</h3>
                <div class="offer-card__badges">
                  <span class="pill">{_esc(meta.provider_label)}</span>
                  <span class="pill">{_esc("オンライン完結可" if offer.online_available else "対面診療ベース")}</span>
                </div>
              </div>
              <div>
                <a class="cta-btn" href="{_esc(offer.affiliate_url_placeholder)}" data-cta-link="true" data-offer-id="{_esc(offer.offer_id)}" target="_blank" rel="noopener noreferrer sponsored">公式サイトで最新条件を確認（PR）</a>
              </div>
            </div>

            <div class="specs-grid">
              <div class="spec-item">
                <span class="spec-item__label">{_esc(col_price)}</span>
                <div class="spec-item__val">{_esc(offer.price_placeholder)}</div>
              </div>
              <div class="spec-item">
                <span class="spec-item__label">{_esc(col_consult)}</span>
                <div class="spec-item__val">{_esc(offer.consultation_fee_placeholder)}</div>
              </div>
              <div class="spec-item">
                <span class="spec-item__label">{_esc(col_refund)}</span>
                <div class="spec-item__val">{_esc(meta.refund_policy)}</div>
              </div>
              <div class="spec-item">
                <span class="spec-item__label">{_esc(col_delivery)}</span>
                <div class="spec-item__val">{_esc(meta.online_delivery)}</div>
              </div>{additional_specs_html}
            </div>

            <div class="pros-cons-grid">
              <div class="eval-box eval-box--pros">
                <h4>主な強み・向いている点</h4>
                <ul>
{strengths_li}
                </ul>
              </div>
              <div class="eval-box eval-box--cons">
                <h4>デメリット・副作用リスク</h4>
                <ul>
{cons_li}
                </ul>
              </div>
              <div class="eval-box eval-box--unfit">
                <h4>向いていない人（合わない特徴）</h4>
                <ul>
{unfit_li}
                </ul>
              </div>
            </div>

            <div class="offer-card__foot">
              <p class="offer-card__disclaimers">※注記: {_esc(disclaimers_str)}（最新料金・条件は必ず公式サイトでご確認ください）</p>
              <a class="cta-btn cta-btn--lg" href="{_esc(offer.affiliate_url_placeholder)}" data-cta-link="true" data-offer-id="{_esc(offer.offer_id)}" target="_blank" rel="noopener noreferrer sponsored">{_esc(offer.name)} の公式サイトへ（PR）</a>
            </div>
          </article>"""
        )
    offer_cards_html = "\n".join(offer_cards)

    # ステップ
    steps_html = "\n".join(
        f"""          <div class="step-card">
            <div class="step-card__meta">
              <span class="step-card__no">STEP {step.step_no}</span>
              <span class="step-card__dur">{_esc(step.duration)}</span>
            </div>
            <h3>{_esc(step.title)}</h3>
            <p>{_rich(step.detail)}</p>
            <p class="step-card__check"><strong>確認ポイント:</strong> {_rich(step.checkpoint)}</p>
          </div>"""
        for step in editorial.steps
    )

    checklist_html = "\n".join(
        f"            <li>{_rich(item)}</li>" for item in editorial.consultation_checklist
    )

    duration_cost_html = "\n".join(
        f"              <li>{_rich(item)}</li>" for item in editorial.duration_and_cost_guide
    )
    side_effects_html = "\n".join(
        f"              <li>{_rich(item)}</li>" for item in editorial.side_effects_list
    )
    not_suitable_html = "\n".join(
        f"              <li>{_rich(item)}</li>" for item in editorial.not_suitable_overview
    )

    faqs_html = "\n".join(
        f"""          <details class="faq-item">
            <summary>Q. {_esc(faq.question)}</summary>
            <div class="faq-item__body">
              <p>{_rich(faq.answer)}</p>
            </div>
          </details>"""
        for faq in editorial.faqs
    )

    stance_html = "\n".join(
        f'          <div class="stance-card">{_rich(point)}</div>' for point in editorial.stance_points
    )

    disclaimers_li = "\n".join(
        f"          <li>{_esc(d)}</li>" for d in profile.required_disclaimers
    )

    page_title = f"{editorial.hero_title} | {profile.short_name}"
    meta_desc = editorial.hero_lead[:155]

    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{_esc(page_title)}</title>
  <meta name="description" content="{_esc(meta_desc)}">
  <link rel="stylesheet" href="{_esc(stylesheet_href)}">
</head>
<body data-profile="{_esc(profile.profile_id)}">
  <!-- ファーストビュー最上部 PR表記（景品表示法・ステルスマーケティング規制準拠） -->
  <div class="pr-topbar" role="note" aria-label="プロモーション表記">
    <div class="container pr-topbar__inner">
      <span class="pr-badge">PR</span>
      <span>{_esc(pr_text)}</span>
    </div>
  </div>

  <header class="site-header">
    <div class="container site-header__inner">
      <a class="site-brand" href="#top">
        <span class="site-brand__mark" aria-hidden="true">検</span>
        <span>{_esc(profile.short_name)}</span>
      </a>
      <nav class="site-nav" aria-label="ページ内ナビゲーション">
{nav_links_html}
        <a href="{_esc(portal_href)}" data-utm-passthrough="true">ジャンル一覧</a>
      </nav>
    </div>
  </header>

  <main id="top">
    <section class="hero">
      <div class="container">
        <span class="hero__eyebrow">{_esc(editorial.eyebrow)}</span>
        <h1>{_esc(editorial.hero_title)}</h1>
        <p class="hero__lead">{_rich(editorial.hero_lead)}</p>{operator_html}

        <div class="stance-grid">
{stance_html}
        </div>

        <div class="notice-box" role="note">
          <strong>【参考料金・最新情報確認のお願い】</strong> {_esc(PUBLIC_PRICING_NOTICE)}
        </div>
      </div>
    </section>{verdict_html}

    <div class="container">
      <nav class="toc-box" aria-label="目次">
        <h2 class="toc-box__title">目次</h2>
        <ol class="toc-box__list">
{toc_links_html}
        </ol>
      </nav>
    </div>

    <section class="section" id="criteria">
      <div class="container">
        <div class="section__header">
          <h2 class="section__title">{_esc(editorial.criteria_title)}</h2>
          <p class="section__desc">{_esc(editorial.criteria_desc)}</p>
        </div>{axes_cards_html}
        <ul class="axes-list">
{axes_html}
        </ul>
      </div>
    </section>{practice_html}

    <section class="section section--alt" id="steps">
      <div class="container">
        <div class="section__header">
          <h2 class="section__title">{_esc(editorial.steps_heading)}</h2>
          <p class="section__desc">{_esc(editorial.steps_intro)}</p>
        </div>

        <div class="steps-grid">
{steps_html}
        </div>

        <div class="checklist-box">
          <h3>診察・カウンセリング時に確認すべきチェックリスト</h3>
          <ul>
{checklist_html}
          </ul>
        </div>
      </div>
    </section>

    <section class="section" id="risks">
      <div class="container">
        <div class="section__header">
          <h2 class="section__title">{_esc(editorial.risks_heading)}</h2>
          <p class="section__desc">{_rich(editorial.risks_summary)}</p>
        </div>

        <div class="risk-panel" role="note">
          <h3>自由診療（保険適用外）・医薬品等の位置づけに関する重要事項</h3>
          <p>{_esc(editorial.free_medical_care_notice)}</p>
        </div>

        <div class="risk-grid">
          <div class="risk-card">
            <h3>治療期間・継続費用の目安と注意点</h3>
            <ul>
{duration_cost_html}
            </ul>
          </div>
          <div class="risk-card">
            <h3>主な副作用・肌トラブル等のリスク</h3>
            <ul>
{side_effects_html}
            </ul>
          </div>
          <div class="risk-card">
            <h3>この選択肢が合わない人の特徴</h3>
            <ul>
{not_suitable_html}
            </ul>
          </div>
        </div>
      </div>
    </section>

    <section class="section section--alt" id="comparison">
      <div class="container">
        <div class="section__header">
          <h2 class="section__title">{_esc(comparison_title)}</h2>
          <p class="section__desc">{_esc(editorial.comparison_desc)}</p>
        </div>

        <p class="table-hint">※スマートフォンでは表を左右にスクロールして全項目を確認できます。</p>
        <div class="table-scroll" role="region" aria-label="主要クリニック比較表" tabindex="0">
          <table class="compare-table" role="table">
            <caption>{_esc(profile.display_name)} 主要{len(offers)}社比較表</caption>
            <thead role="rowgroup">
              <tr role="row">
                <th scope="col" role="columnheader">クリニック / サービス</th>
                <th scope="col" role="columnheader">{_esc(col_price)}</th>
                <th scope="col" role="columnheader">{_esc(col_consult)}</th>
                <th scope="col" role="columnheader">{_esc(col_refund)}</th>
                <th scope="col" role="columnheader">{_esc(col_delivery)}</th>
                <th scope="col" role="columnheader">{_esc(col_best)}</th>
                <th scope="col" role="columnheader">{_esc(col_cta)}</th>
              </tr>
            </thead>
            <tbody role="rowgroup">
{table_rows_html}
            </tbody>
          </table>
        </div>
        <p class="table-footnote">※上記料金・診察料・全額返金保証等の条件は参考目安です。キャンペーンやプラン改定により変動するため、申込前に必ず各公式サイトで最新条件をご確認ください。</p>
      </div>
    </section>

    <section class="section" id="details">
      <div class="container">
        <div class="section__header">
          <h2 class="section__title">{_esc(editorial.details_title)}</h2>
          <p class="section__desc">どの選択肢にも向き不向きがあります。メリットだけでなく、デメリット・副作用リスク・合わない人の特徴を必ず確認してください。</p>
        </div>

        <div class="offer-stack">
{offer_cards_html}
        </div>
      </div>
    </section>

    <section class="section section--alt" id="faq">
      <div class="container">
        <div class="section__header">
          <h2 class="section__title">{_esc(editorial.faq_title)}</h2>
          <p class="section__desc">検討段階で特に多い「勧誘」「プライバシー」「副作用・解約」に関する疑問を整理しました。</p>
        </div>

        <div class="faq-list">
{faqs_html}
        </div>
      </div>
    </section>
  </main>

  <footer class="site-footer">
    <div class="container">
      <h2>免責事項・広告表記・運営スタンス</h2>
      <ul>
        <li>{_esc(pr_text)}</li>
{disclaimers_li}
        <li>{_esc(PUBLIC_PRICING_NOTICE)}</li>
      </ul>
      <div class="footer-meta">
        <span>{_esc(profile.short_name)}（profile: {_esc(profile.profile_id)}）</span>
        <a href="{_esc(portal_href)}" data-utm-passthrough="true">トップ（ジャンル一覧）へ戻る</a>
      </div>
    </div>
  </footer>

  <script>
{UTM_PROPAGATION_JS}
  </script>
</body>
</html>
"""


def render_portal_index_html(
    config: GeneratorConfig,
    built_profiles: Iterable[str],
    *,
    stylesheet_href: str = "./assets/styles.css",
) -> str:
    """lp_dist/index.html（トップポータルページ）を生成する."""
    profile_ids = list(built_profiles)
    cards: list[str] = []
    for pid in profile_ids:
        profile = config.profiles[pid]
        offers = config.offers_by_profile.get(pid, [])
        is_default = pid == config.active_profile
        badge = "初期デフォルト（主力ジャンル）" if is_default else "設定切替プロファイル"
        card_cls = "portal-card portal-card--default" if is_default else "portal-card"
        cards.append(
            f"""          <article class="{card_cls}">
            <div>
              <span class="pill">{_esc(badge)}</span>
              <h2>{_esc(profile.short_name)}</h2>
              <p>{_esc(profile.display_name)}</p>
              <p style="margin-top:8px;">掲載比較対象: {len(offers)}件 / デメリット・副作用リスク・公式確認注記併記</p>
            </div>
            <div class="portal-card__actions">
              <a class="cta-btn" href="./{_esc(pid)}/index.html" data-utm-passthrough="true">比較LPを開く</a>
              <span class="cta-meta">note用Markdown: ./{_esc(pid)}/note_article.md</span>
            </div>
          </article>"""
        )

    cards_html = "\n".join(cards)
    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>30〜45歳男性向け 一次条件比較ポータル | 検証ログ</title>
  <meta name="description" content="30〜45歳男性向けにAGA治療・メンズ医療脱毛・スキンケアの条件・デメリット・副作用リスクを冷静に整理した比較ガイド一覧です。">
  <link rel="stylesheet" href="{_esc(stylesheet_href)}">
</head>
<body data-profile="portal">
  <div class="pr-topbar" role="note" aria-label="プロモーション表記">
    <div class="container pr-topbar__inner">
      <span class="pr-badge">PR</span>
      <span>本ページはプロモーション（PR）を含みます。治療・施術の効果や副作用・使用感には個人差があるため、詳細は必ず医師および各公式サイトでご確認ください。</span>
    </div>
  </div>

  <header class="site-header">
    <div class="container site-header__inner">
      <a class="site-brand" href="#top">
        <span class="site-brand__mark" aria-hidden="true">検</span>
        <span>検証ログ｜比較LPポータル</span>
      </a>
    </div>
  </header>

  <main id="top">
    <section class="hero">
      <div class="container">
        <span class="hero__eyebrow">30〜45歳男性向け・論理的比較ガイド</span>
        <h1>外見・清潔感の悩みを一次条件で比較するガイド一覧</h1>
        <p class="hero__lead">料金目安・診察料・解約条件だけでなく、デメリット・副作用リスク・合わない人の特徴までフラットに整理したジャンル別の比較ページです。</p>
        <div class="notice-box" role="note">
          <strong>【参考情報・公式確認のお願い】</strong> {_esc(PUBLIC_PRICING_NOTICE)}
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section__header">
          <h2 class="section__title">公開比較LP一覧</h2>
          <p class="section__desc">1アカウント＝1メインジャンル原則に基づき、各専門比較LPへ進めます（流入時のUTMパラメータは自動で引き継がれます）。</p>
        </div>

        <div class="portal-grid">
{cards_html}
        </div>
      </div>
    </section>
  </main>

  <footer class="site-footer">
    <div class="container">
      <h2>免責事項・ステマ規制遵守方針</h2>
      <ul>
        <li>本サイトの各比較ページはプロモーション（PR）を含みます。</li>
        <li>医療行為・治療薬・医療脱毛は自由診療（保険適用外）であり、効果や副作用・痛み・必要回数には個人差があります。</li>
        <li>記載の料金・キャンペーン・返金条件は参考目安です。必ず各公式サイトで最新条件をご確認のうえ、医師へご相談ください。</li>
      </ul>
      <div class="footer-meta">
        <span>sns-affiliate-ops 静的比較LPポータル</span>
        <span>active_profile: {_esc(config.active_profile)}</span>
      </div>
    </div>
  </footer>

  <script>
{UTM_PROPAGATION_JS}
  </script>
</body>
</html>
"""
