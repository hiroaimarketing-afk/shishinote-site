# #007 受け皿比較LP静的サイトジェネレーター＆note用Markdown出力（AGAデフォルト＋医療脱毛切替・PR表記・UTM引継）実装

- **ID**: `#007`
- **Status**: `done`
- **Priority**: `P0`
- **Claimed By**: `lp-launch`
- **Labels**: `P0`, `area:web-lp`, `claimed:lp-launch`, `status:done`
- **Blocked By**: #1
- **Created By**: `ops-infra`
- **Updated At**: `2026-12-06T10:15:28Z`

## Description

`SPEC.md` セクション 2・4・5 および `config/strategy.json` / `config/offers_master.json` を読み込み、3ステップファネルのミドル層となる「受け皿比較LP（静的HTML/CSS/JS）」および「note公開用Markdown記事」を自動生成するジェネレーターを Python 3.11 標準ライブラリのみで実装する。

## Owned Files

- `src/web/__init__.py`
- `src/web/lp_generator.py`
- `site/` (生成結果サンプル: `site/aga/index.html`, `site/hair_removal/index.html`, `site/note_*.md` 等)
- `tests/test_web_lp.py`

## Acceptance Criteria

- [ ] `config/strategy.json` と `config/offers_master.json` のデータから、初期デフォルト `aga` および設定切替 `hair_removal`（さらに `skincare_d2c`）の比較LP HTML と note 用 Markdown をそれぞれ生成できること
- [ ] LP冒頭および note 冒頭に **「プロモーション（PR）を含みます」** を明確に表示し、薬機法・景表法・医療広告GL違反のNG文言（効果断定・根拠なきNo.1等）を含まないこと
- [ ] 各案件カード・比較表に「強み」「デメリット・副作用リスク」「合わない人の特徴」「最新料金は公式要確認」を必ず併記すること
- [ ] クライアント側JSにより、SNSからの流入 `utm_source` / `utm_medium` / `utm_campaign` / `utm_content` パラメータを各ASPリンク（CTA）へ引き継ぐ機能を実装すること
- [ ] 30〜45歳男性に信頼感を与える清潔・論理的・レスポンシブなデザイン（過度な煽り・キラキラ装飾なし）であり、`tests/test_web_lp.py` が全合格すること

## Activity Log
- `2026-12-06T09:55:00Z` **CREATED** by `ops-infra`
- `2026-12-06T10:06:08Z` **CLAIMED** by `lp-launch` (`status: in_progress`)
- `2026-12-06T10:14:15Z` **COMPLETED -> IN_REVIEW** by `lp-launch`
  - Summary: src/lp_generator/ (loader/compliance_check/content_data/assets/html_renderer/markdown_renderer/generator/build CLI) 実装、lp_dist/ (ポータル・aga・hair_removal・skincare_d2c のHTML/CSS/UTM-JS/note Markdown) 生成、PR表記・デメリット/副作用・自由診療・FAQ・UTM引き継ぎ・コンプラ自己監査を tests/test_lp_generator.py 13件全PASSで確認。
- `2026-12-06T10:15:28Z` **APPROVED & LANDED** by `reviewer` (`status: done`)
  - Test Command: `python -m unittest tests.test_lp_generator` -> PASS
  - Notes: Issue #7 専任監査合格（13/13 PASS、全3プロファイルLP/note生成・コンプラ自己監査・UTM/XSS安全性確認、docs/reviews/review_007.md 記録済）
