# #003 コンプライアンス自動審査エンジン（薬機法/景表法/ステマ/最大2回リライト/強制エスカレーション）実装

- **ID**: `#003`
- **Status**: `done`
- **Priority**: `P0`
- **Claimed By**: `core-engine`
- **Labels**: `P0`, `area:core`, `claimed:core-engine`, `status:done`
- **Blocked By**: #2
- **Created By**: `ops-infra`
- **Updated At**: `2026-12-06T10:17:42Z`

## Description

`SPEC.md` セクション 4・8.2・9.2 および `config/compliance_rules.json` / `config/offers_master.json` に完全準拠したコンプライアンス自動審査エンジン（Module 3）を実装する。

## Owned Files

- `src/core/compliance.py`
- `tests/test_core_compliance.py`

## Acceptance Criteria

- [ ] 薬機法・景品表示法・医療広告ガイドライン・ステマ規制・ブランドトーン規約および案件別 `sns_policy.ng_keywords` を照合できること
- [ ] X本文のURL直貼り禁止、X夜セールス1日1回上限、セールス/誘導時のPR表記必須、ビフォーアフター言及時の費用/期間/リスク併記、絵文字上限(3個)、デメリット/個人差併記を機械的に検査できること
- [ ] `auto_rewritable == true` かつ `severity != "critical"` の違反は **最大2回まで自動リライト** して再検査し、解消した場合は `passed`、2回超で未解消または `critical` 違反は必ず `escalated`（自動公開ブロック＋標準承認リクエスト形式のエスカレーション生成）にすること
- [ ] `data/approved_posts.json` と `data/escalations.json` を分離出力できること
- [ ] 違反パターン（効果断定・根拠なきNo.1・医療診断・他社誹謗中傷・PR欠落・X本文URL等）を網羅する単体テストが全合格すること

## Activity Log
- `2026-12-06T09:55:00Z` **CREATED** by `ops-infra`
- `2026-12-06T10:12:43Z` **CLAIMED** by `core-engine` (`status: in_progress`)
- `2026-12-06T10:16:30Z` **COMPLETED -> IN_REVIEW** by `core-engine`
  - Summary: src/affiliate_ops/compliance.pyとtests/test_core_compliance.pyを実装。薬機法/景表法/医療広告GL/ステマPR(英語誤爆防止)/ASP案件規約/X本文URL/夜セールス1日1回上限/シークレット＆PII赤塗り/最大2回リライト→強制エスカレーション・approved_posts/escalations分離出力の単体テスト14件全PASS（#2軽微メモのLF改行も反映済）。
- `2026-12-06T10:17:42Z` **APPROVED & LANDED** by `reviewer` (`status: done`)
  - Test Command: `python -m unittest tests.test_core_compliance tests.test_core_research` -> PASS
  - Notes: Issue #3 専任監査合格（20/20 PASS、全コンプラ・最大2回リライト境界・強制エスカレーション・シークレット/PII赤塗り検証済、docs/reviews/review_003.md 記録済）
