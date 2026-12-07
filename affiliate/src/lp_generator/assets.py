"""静的比較LPのスタイルシート（CSS）および安全なUTM引き継ぎスクリプト（JS）定義."""

from __future__ import annotations

import re
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

ALLOWED_UTM_KEYS: tuple[str, ...] = (
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_content",
    "utm_term",
)

_SAFE_UTM_VALUE_RE = re.compile(r"[^A-Za-z0-9._-]")


def sanitize_utm_value(raw: str, max_len: int = 120) -> str:
    """UTMパラメータ値を安全なASCIIトークンのみへサニタイズする."""
    cleaned = _SAFE_UTM_VALUE_RE.sub("", raw.strip())
    return cleaned[:max_len]


def merge_utm_params(target_url: str, incoming_query: dict[str, str]) -> str:
    """Python側検証・互換用: 既存クエリを保持しつつ安全にUTMパラメータを付与する."""
    parsed = urlparse(target_url.strip())
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return target_url

    existing_pairs = parse_qsl(parsed.query, keep_blank_values=True)
    merged: dict[str, str] = {}
    order: list[str] = []
    for k, v in existing_pairs:
        if k not in merged:
            order.append(k)
        merged[k] = v

    for key in ALLOWED_UTM_KEYS:
        if key in incoming_query:
            safe_val = sanitize_utm_value(str(incoming_query[key]))
            if safe_val:
                if key not in merged:
                    order.append(key)
                merged[key] = safe_val

    new_query = urlencode([(k, merged[k]) for k in order])
    return urlunparse(
        (
            parsed.scheme,
            parsed.netloc,
            parsed.path,
            parsed.params,
            new_query,
            parsed.fragment,
        )
    )


STYLES_CSS = """/* sns-affiliate-ops: 30-45歳男性向け クリーン・ビジネス調比較LPスタイルシート */
:root {
  --bg: #f8fafc;
  --surface: #ffffff;
  --surface-subtle: #f1f5f9;
  --border: #e2e8f0;
  --border-strong: #cbd5e1;
  --ink-primary: #0f172a;
  --ink-secondary: #334155;
  --ink-muted: #64748b;
  --brand-navy: #1e3a5f;
  --brand-navy-dark: #142842;
  --cta-teal: #0f766e;
  --cta-teal-hover: #115e59;
  --risk-bg: #fffbeb;
  --risk-border: #d97706;
  --risk-ink: #78350f;
  --ok-bg: #f0fdfa;
  --ok-border: #0f766e;
  --radius-sm: 6px;
  --radius-md: 10px;
  --radius-lg: 14px;
  --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.05);
  --shadow-md: 0 6px 20px rgba(15, 23, 42, 0.06);
  --max-width: 1060px;
}

*,
*::before,
*::after {
  box-sizing: border-box;
}

html {
  scroll-behavior: smooth;
  -webkit-text-size-adjust: 100%;
}

@media (prefers-reduced-motion: reduce) {
  html {
    scroll-behavior: auto;
  }
}

body {
  margin: 0;
  background-color: var(--bg);
  color: var(--ink-primary);
  font-family: "Hiragino Kaku Gothic ProN", "Hiragino Sans", "Yu Gothic UI", "Meiryo", system-ui, -apple-system, sans-serif;
  font-size: 16px;
  line-height: 1.8;
  font-variant-numeric: tabular-nums;
}

p {
  margin: 0 0 1.15em;
}

p:last-child {
  margin-bottom: 0;
}

a {
  color: var(--brand-navy);
}

a:focus-visible,
summary:focus-visible,
[tabindex]:focus-visible {
  outline: 3px solid var(--cta-teal);
  outline-offset: 2px;
}

.container {
  width: min(100% - 32px, var(--max-width));
  margin-inline: auto;
}

/* ファーストビュー最上部 PR表記バー（ステマ規制厳守） */
.pr-topbar {
  background-color: var(--surface-subtle);
  border-bottom: 1px solid var(--border);
  padding: 10px 0;
  font-size: 13px;
  color: var(--ink-secondary);
}

.pr-topbar__inner {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.pr-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 2px 8px;
  border-radius: 4px;
  background-color: var(--brand-navy);
  color: #ffffff;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.04em;
  flex-shrink: 0;
}

/* ヘッダー */
.site-header {
  background-color: var(--surface);
  border-bottom: 1px solid var(--border);
  position: sticky;
  top: 0;
  z-index: 20;
}

.site-header__inner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 14px 0;
  flex-wrap: wrap;
}

.site-brand {
  display: flex;
  align-items: center;
  gap: 10px;
  text-decoration: none;
  color: var(--ink-primary);
  font-weight: 700;
  font-size: 17px;
  letter-spacing: 0.02em;
}

.site-brand__mark {
  display: inline-grid;
  place-items: center;
  width: 30px;
  height: 30px;
  border-radius: var(--radius-sm);
  background-color: var(--brand-navy);
  color: #ffffff;
  font-size: 13px;
  font-weight: 700;
}

.site-nav {
  display: flex;
  align-items: center;
  gap: 18px;
  flex-wrap: wrap;
  font-size: 14px;
}

.site-nav a {
  text-decoration: none;
  color: var(--ink-secondary);
  font-weight: 600;
}

.site-nav a:hover {
  color: var(--brand-navy);
  text-decoration: underline;
  text-underline-offset: 4px;
}

/* ヒーロー */
.hero {
  background: linear-gradient(180deg, #ffffff 0%, #f1f5f9 100%);
  border-bottom: 1px solid var(--border);
  padding: 48px 0 44px;
}

.hero__eyebrow {
  display: inline-block;
  padding: 4px 12px;
  border-radius: 999px;
  background-color: #e2e8f0;
  color: var(--brand-navy);
  font-size: 13px;
  font-weight: 700;
  margin-bottom: 14px;
}

.hero h1 {
  margin: 0 0 18px;
  font-size: clamp(24px, 3.2vw, 34px);
  line-height: 1.35;
  color: var(--ink-primary);
  letter-spacing: -0.01em;
}

.hero__lead {
  margin: 0 0 26px;
  max-width: 76ch;
  color: var(--ink-secondary);
  font-size: 15.5px;
  line-height: 1.8;
}

.stance-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: 14px;
  margin: 24px 0;
}

.stance-card {
  background-color: var(--surface);
  border: 1px solid var(--border);
  border-left: 3px solid var(--brand-navy);
  border-radius: var(--radius-sm);
  padding: 14px 16px;
  font-size: 13.5px;
  line-height: 1.8;
  color: var(--ink-secondary);
  box-shadow: var(--shadow-sm);
}

.notice-box {
  margin: 20px 0;
  padding: 12px 20px;
  border-radius: 8px;
  background-color: rgba(30, 58, 95, 0.08);
  border: 1px solid rgba(30, 58, 95, 0.18);
  font-size: 13.5px;
  line-height: 1.8;
  color: var(--ink-secondary);
}

.notice-box > strong:first-child {
  display: block;
  margin-bottom: 4px;
  color: var(--brand-navy);
  font-weight: 700;
}

.toc-box {
  margin: 20px 0;
  padding: 12px 20px;
  border-radius: 8px;
  background-color: var(--surface-subtle);
}

.toc-box__title {
  margin: 0 0 4px;
  font-size: 16px;
  color: var(--brand-navy);
}

.toc-box__list {
  margin: 0;
  padding-inline-start: 1.5em;
}

.toc-box__list li::marker {
  color: var(--brand-navy);
  font-weight: 700;
}

/* セクション共通 */
.section {
  padding: 60px 0;
}

#criteria {
  padding-top: 0;
}

.section--alt {
  background-color: var(--surface);
  border-top: 1px solid var(--border);
  border-bottom: 1px solid var(--border);
}

.section__header {
  margin-bottom: 30px;
}

.emph {
  color: #c9331f;
  font-weight: 700;
  font-size: 1.07em;
}

.section__title {
  margin: 0 0 12px;
  font-size: clamp(20px, 2.5vw, 26px);
  line-height: 1.35;
  color: var(--ink-primary);
}

.section__desc {
  margin: 0;
  color: var(--ink-secondary);
  max-width: 76ch;
  font-size: 15px;
  line-height: 1.8;
}

/* 選び方（比較軸） */
.operator-box {
  margin: 24px 0;
  padding: 18px 20px;
  background-color: var(--surface);
  border: 1px solid var(--border);
  border-left: 3px solid var(--brand-navy);
  border-radius: 8px;
}

.verdict {
  background-color: var(--surface);
}

.verdict-cards {
  margin-top: 24px;
}

.verdict-cards,
.axes-cards,
.practice-grid {
  display: grid;
  gap: 18px;
}

.axes-cards {
  grid-template-columns: repeat(3, minmax(0, 1fr));
  margin-bottom: 24px;
}

.verdict-cards,
.practice-grid {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.verdict-card,
.axis-card,
.practice-card {
  padding: 18px 20px;
  background-color: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-sm);
}

.operator-box__title,
.verdict-card h3,
.axis-card h3,
.practice-card h3 {
  margin: 0 0 10px;
  font-size: 17px;
  color: var(--brand-navy);
}

.operator-box p,
.verdict-card p,
.axis-card p,
.practice-card p {
  margin: 0 0 12px;
  color: var(--ink-secondary);
  line-height: 1.8;
}

.operator-box p:last-child,
.axis-card p:last-child,
.practice-card p:last-child {
  margin-bottom: 0;
}

.axes-list {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 14px;
  list-style: none;
  padding: 0;
  margin: 0;
}

.axes-list li {
  position: relative;
  background-color: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 14px 16px 14px 32px;
  font-size: 14.5px;
  font-weight: 600;
  line-height: 1.8;
  color: var(--ink-primary);
  box-shadow: var(--shadow-sm);
}

.axes-list li::before {
  content: "";
  position: absolute;
  left: 14px;
  top: calc(14px + (1.8em - 7px) / 2);
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background-color: var(--brand-navy);
}

.axes-list__num {
  display: inline-block;
  margin-right: 8px;
  color: var(--cta-teal);
  font-size: 12.5px;
  font-weight: 700;
  letter-spacing: 0.04em;
}

/* 比較テーブル */
.table-hint {
  font-size: 13px;
  color: var(--ink-muted);
  margin: 0 0 10px;
}

.table-scroll {
  overflow-x: auto;
  background-color: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-md);
}

.compare-table {
  width: 100%;
  min-width: 820px;
  border-collapse: collapse;
  font-size: 14px;
}

.compare-table caption {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
}

.compare-table thead th {
  background-color: var(--brand-navy);
  color: #ffffff;
  text-align: left;
  padding: 13px 14px;
  font-weight: 700;
  font-size: 13px;
  border-bottom: 2px solid var(--brand-navy-dark);
  white-space: nowrap;
}

.compare-table tbody th,
.compare-table tbody td {
  padding: 14px;
  border-bottom: 1px solid var(--border);
  vertical-align: top;
  text-align: left;
}

.compare-table tbody tr:last-child th,
.compare-table tbody tr:last-child td {
  border-bottom: none;
}

.compare-table tbody tr:nth-child(even) {
  background-color: #f8fafc;
}

.compare-table__clinic {
  font-weight: 700;
  color: var(--ink-primary);
  min-width: 170px;
}

.compare-table__tag {
  display: inline-block;
  margin-top: 6px;
  padding: 2px 8px;
  border-radius: 4px;
  background-color: var(--surface-subtle);
  border: 1px solid var(--border);
  color: var(--ink-secondary);
  font-size: 11.5px;
  font-weight: 600;
}

.compare-table__anchor {
  display: inline-block;
  margin-top: 6px;
  font-size: 12px;
  color: var(--brand-navy);
  text-decoration: underline;
}

.table-footnote {
  margin: 14px 0 0;
  font-size: 13px;
  line-height: 1.75;
  color: var(--ink-muted);
}

/* CTA ボタン */
.cta-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 10px 16px;
  border-radius: var(--radius-sm);
  background-color: var(--cta-teal);
  color: #ffffff;
  text-decoration: none;
  font-weight: 700;
  font-size: 13.5px;
  line-height: 1.35;
  white-space: nowrap;
  transition: background-color 0.15s ease;
}

.cta-btn:hover {
  background-color: var(--cta-teal-hover);
}

.cta-btn--lg {
  padding: 12px 22px;
  font-size: 15px;
}

.cta-meta {
  display: block;
  margin-top: 5px;
  font-size: 11.5px;
  color: var(--ink-muted);
}

/* 詳細カード */
.offer-stack {
  display: grid;
  gap: 28px;
}

.offer-card {
  background-color: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  padding: 24px;
  box-shadow: var(--shadow-sm);
}

.offer-banner {
  display: grid;
  place-content: center;
  gap: 4px;
  aspect-ratio: 4 / 1;
  margin-bottom: 16px;
  padding: 12px;
  text-align: center;
  background-color: var(--surface-subtle);
  border: 1px dashed var(--border-strong);
  border-radius: var(--radius-md);
}

.offer-banner__name {
  color: var(--brand-navy);
  font-size: clamp(18px, 3vw, 26px);
  font-weight: 700;
}

.offer-banner__note {
  color: var(--ink-muted);
  font-size: 12px;
}

.offer-card__head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
  flex-wrap: wrap;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--border);
}

.offer-card__title {
  margin: 0 0 6px;
  font-size: 20px;
  color: var(--ink-primary);
}

.offer-card__badges {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.pill {
  display: inline-block;
  padding: 3px 10px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 600;
  background-color: var(--surface-subtle);
  color: var(--brand-navy);
  border: 1px solid var(--border);
}

.specs-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
  gap: 12px;
  margin: 18px 0;
}

.spec-item {
  background-color: var(--bg);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 12px;
}

.spec-item__label {
  display: block;
  font-size: 12px;
  font-weight: 700;
  color: var(--ink-muted);
  margin-bottom: 4px;
}

.spec-item__val {
  font-size: 14px;
  line-height: 1.75;
  color: var(--ink-primary);
}

.pros-cons-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 14px;
  margin: 18px 0;
}

.eval-box {
  border-radius: var(--radius-md);
  padding: 16px;
  border: 1px solid var(--border);
}

.eval-box--pros {
  background-color: var(--ok-bg);
  border-color: #99f6e4;
}

.eval-box--cons {
  background-color: var(--risk-bg);
  border-color: #fde68a;
}

.eval-box--unfit {
  background-color: var(--surface-subtle);
  border-color: var(--border-strong);
}

.eval-box h4 {
  margin: 0 0 10px;
  font-size: 14.5px;
  color: var(--ink-primary);
}

.eval-box ul {
  list-style: none;
  margin: 0;
  padding: 0;
  font-size: 14px;
  line-height: 1.8;
  color: var(--ink-secondary);
}

.eval-box li {
  position: relative;
  padding-left: 16px;
}

.eval-box li::before {
  content: "";
  position: absolute;
  left: 1px;
  top: calc((1.8em - 6px) / 2);
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background-color: var(--brand-navy);
}

.eval-box li + li {
  margin-top: 8px;
}

.offer-card__foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
  padding-top: 16px;
  border-top: 1px solid var(--border);
}

.offer-card__disclaimers {
  margin: 0;
  font-size: 12.5px;
  line-height: 1.75;
  color: var(--ink-muted);
}

/* ステップ */
.steps-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
  gap: 18px;
  margin-top: 24px;
}

.step-card {
  background-color: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 20px;
  box-shadow: var(--shadow-sm);
}

.step-card__meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 10px;
}

.step-card__no {
  display: inline-block;
  padding: 2px 10px;
  border-radius: 4px;
  background-color: var(--brand-navy);
  color: #ffffff;
  font-size: 12px;
  font-weight: 700;
}

.step-card__dur {
  font-size: 12px;
  color: var(--ink-muted);
  font-weight: 600;
}

.step-card h3 {
  margin: 0 0 10px;
  font-size: 16px;
  line-height: 1.4;
}

.step-card p {
  margin: 0 0 14px;
  font-size: 14px;
  line-height: 1.8;
  color: var(--ink-secondary);
}

.step-card__check {
  margin: 0;
  padding: 10px 12px;
  border-radius: var(--radius-sm);
  background-color: var(--surface-subtle);
  font-size: 12.5px;
  line-height: 1.75;
  color: var(--ink-primary);
}

.checklist-box {
  margin: 24px 0 0;
  background-color: rgba(30, 58, 95, 0.06);
  border: 1px solid rgba(30, 58, 95, 0.18);
  border-left: 4px solid var(--brand-navy);
  border-radius: 8px;
  padding: 16px 20px;
}

.checklist-box h3 {
  margin: 0 0 12px;
  font-size: 16px;
  color: var(--brand-navy);
}

.checklist-box ul {
  list-style: none;
  margin: 0;
  padding: 0;
  font-size: 14.5px;
  line-height: 1.8;
  color: var(--ink-secondary);
}

.checklist-box li {
  position: relative;
  padding-left: 18px;
}

.checklist-box li::before {
  content: "";
  position: absolute;
  left: 2px;
  top: calc((1.8em - 7px) / 2);
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background-color: var(--brand-navy);
}

.checklist-box li + li {
  margin-top: 8px;
}

/* リスク・副作用・自由診療セクション */
.risk-panel {
  background-color: var(--risk-bg);
  border: 1px solid #fcd34d;
  border-left: 5px solid var(--risk-border);
  border-radius: 8px;
  padding: 16px 20px;
  margin: 20px 0 24px;
}

.risk-panel h3 {
  margin: 0 0 8px;
  font-size: 17px;
  color: var(--risk-ink);
}

.risk-panel p {
  margin: 0;
  font-size: 14.5px;
  line-height: 1.8;
  color: var(--ink-secondary);
}

.risk-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 18px;
}

.risk-card {
  background-color: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 20px;
}

.risk-card h3 {
  margin: 0 0 12px;
  font-size: 16px;
  color: var(--ink-primary);
}

.risk-card ul {
  list-style: none;
  margin: 0;
  padding: 0;
  font-size: 14px;
  line-height: 1.8;
  color: var(--ink-secondary);
}

.risk-card li {
  position: relative;
  padding-left: 16px;
}

.risk-card li::before {
  content: "";
  position: absolute;
  left: 1px;
  top: calc((1.8em - 6px) / 2);
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background-color: var(--brand-navy);
}

.risk-card li + li {
  margin-top: 10px;
}

/* FAQ アコーディオン（ネイティブ details/summary） */
.faq-list {
  display: grid;
  gap: 14px;
}

.faq-item {
  background-color: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 0;
  box-shadow: var(--shadow-sm);
}

.faq-item summary {
  cursor: pointer;
  list-style: none;
  padding: 16px 20px;
  font-weight: 700;
  font-size: 15.5px;
  color: var(--ink-primary);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.faq-item summary::-webkit-details-marker {
  display: none;
}

.faq-item summary::after {
  content: "+";
  font-size: 20px;
  font-weight: 400;
  color: var(--brand-navy);
  flex-shrink: 0;
}

.faq-item[open] summary::after {
  content: "-";
}

.faq-item__body {
  padding: 14px 20px 18px;
  font-size: 14.5px;
  line-height: 1.8;
  color: var(--ink-secondary);
  border-top: 1px solid var(--border);
}

.faq-item__body p {
  margin: 0 0 12px;
}

.faq-item__body p:last-child {
  margin-bottom: 0;
}

/* ポータル（トップページ）カード */
.portal-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 18px;
  margin-top: 20px;
}

.portal-card {
  background-color: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  padding: 22px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 14px;
  box-shadow: var(--shadow-sm);
}

.portal-card--default {
  border-color: var(--brand-navy);
  box-shadow: var(--shadow-md);
}

.portal-card h2 {
  margin: 6px 0 8px;
  font-size: 19px;
}

.portal-card p {
  margin: 0 0 10px;
  font-size: 14px;
  line-height: 1.8;
  color: var(--ink-secondary);
}

.portal-card p:last-child {
  margin-bottom: 0;
}

.portal-card__actions {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  align-items: center;
}

/* フッター */
.site-footer {
  background-color: var(--brand-navy-dark);
  color: #cbd5e1;
  padding: 36px 0;
  font-size: 13.5px;
}

.site-footer h2 {
  margin: 0 0 12px;
  font-size: 15px;
  color: #ffffff;
}

.site-footer ul {
  margin: 0 0 16px;
  padding-left: 18px;
}

.site-footer li + li {
  margin-top: 6px;
}

.site-footer a {
  color: #99f6e4;
}

.footer-meta {
  padding-top: 16px;
  border-top: 1px solid rgba(255, 255, 255, 0.14);
  font-size: 12.5px;
  color: #94a3b8;
  display: flex;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}

@media (max-width: 640px) {
  .verdict-cards,
  .axes-cards,
  .practice-grid {
    grid-template-columns: minmax(0, 1fr);
  }
  .hero {
    padding: 34px 0 28px;
  }
  .section {
    padding: 40px 0;
  }
  .offer-card {
    padding: 18px;
  }
  .site-nav {
    gap: 12px;
    font-size: 13px;
  }
}

@media (max-width: 600px) {
  .table-hint {
    display: none;
  }

  .table-scroll {
    overflow: visible;
    background: transparent;
    border: 0;
    box-shadow: none;
  }

  .compare-table,
  .compare-table tbody,
  .compare-table tbody tr,
  .compare-table__clinic {
    display: block;
    min-width: 0;
  }

  .compare-table thead {
    position: absolute;
    width: 1px;
    height: 1px;
    padding: 0;
    margin: -1px;
    overflow: hidden;
    clip: rect(0, 0, 0, 0);
    white-space: nowrap;
  }

  .compare-table tbody tr,
  .compare-table tbody tr:nth-child(even) {
    margin-bottom: 12px;
    background-color: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius-md);
    box-shadow: var(--shadow-sm);
  }

  .compare-table tbody td {
    display: grid;
    grid-template-columns: minmax(0, 2fr) minmax(0, 3fr);
    gap: 4px 12px;
    align-items: start;
    overflow-wrap: anywhere;
  }

  .compare-table tbody td::before {
    content: attr(data-label);
    color: var(--brand-navy);
    font-weight: 700;
  }

  .compare-table tbody tr:last-child > :not(:last-child) {
    border-bottom: 1px solid var(--border);
  }

  .compare-table tbody td:last-child {
    border-bottom: 0;
  }

  .compare-table td .cta-btn {
    justify-self: start;
    white-space: normal;
  }

  .compare-table td .cta-meta {
    grid-column: 2;
  }
}
"""


# ページ埋め込み用＆外部配信兼用 軽量UTM引き継ぎJavaScript（サニタイズ・既存クエリ保持・XSS防止）
UTM_PROPAGATION_JS = """(function () {
  "use strict";

  var ALLOWED_UTM_KEYS = [
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_content",
    "utm_term"
  ];

  function sanitizeUtmValue(raw) {
    if (typeof raw !== "string") {
      return "";
    }
    return raw.trim().replace(/[^A-Za-z0-9._-]/g, "").slice(0, 120);
  }

  function collectIncomingUtm(searchString) {
    var collected = {};
    var params = new URLSearchParams(searchString || "");
    for (var i = 0; i < ALLOWED_UTM_KEYS.length; i++) {
      var key = ALLOWED_UTM_KEYS[i];
      if (params.has(key)) {
        var clean = sanitizeUtmValue(params.get(key) || "");
        if (clean) {
          collected[key] = clean;
        }
      }
    }
    return collected;
  }

  function applyUtmToUrl(rawHref, utmParams, baseHref) {
    if (!rawHref || typeof rawHref !== "string") {
      return rawHref;
    }
    var trimmed = rawHref.trim();
    if (!trimmed || trimmed.charAt(0) === "#") {
      return rawHref;
    }
    var url;
    try {
      url = new URL(trimmed, baseHref || window.location.href);
    } catch (_err) {
      return rawHref;
    }
    if (url.protocol !== "https:" && url.protocol !== "http:") {
      return rawHref;
    }
    for (var i = 0; i < ALLOWED_UTM_KEYS.length; i++) {
      var key = ALLOWED_UTM_KEYS[i];
      if (Object.prototype.hasOwnProperty.call(utmParams, key) && utmParams[key]) {
        url.searchParams.set(key, utmParams[key]);
      }
    }
    return url.toString();
  }

  function propagateUtmLinks() {
    var utmParams = collectIncomingUtm(window.location.search);
    var keys = Object.keys(utmParams);
    if (keys.length === 0) {
      return;
    }
    var selector = 'a[data-cta-link="true"], a[data-utm-passthrough="true"]';
    var links = document.querySelectorAll(selector);
    for (var i = 0; i < links.length; i++) {
      var anchor = links[i];
      var originalHref = anchor.getAttribute("href");
      var updatedHref = applyUtmToUrl(originalHref, utmParams, window.location.href);
      if (updatedHref && updatedHref !== originalHref) {
        anchor.setAttribute("href", updatedHref);
        anchor.setAttribute("data-utm-applied", "true");
      }
    }
  }

  window.LP_UTM = {
    ALLOWED_UTM_KEYS: ALLOWED_UTM_KEYS,
    sanitizeUtmValue: sanitizeUtmValue,
    collectIncomingUtm: collectIncomingUtm,
    applyUtmToUrl: applyUtmToUrl,
    propagateUtmLinks: propagateUtmLinks
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", propagateUtmLinks);
  } else {
    propagateUtmLinks();
  }
})();
"""
