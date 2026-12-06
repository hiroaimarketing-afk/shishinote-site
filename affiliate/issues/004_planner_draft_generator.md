# #004 企画・ドラフト生成モジュール（黄金比・フック4型・X/Threads出し分け）実装

- **ID**: `#004`
- **Status**: `done`
- **Priority**: `P0`
- **Claimed By**: `core-engine`
- **Labels**: `P0`, `area:core`, `claimed:core-engine`, `status:done`
- **Blocked By**: #2, #3
- **Created By**: `ops-infra`
- **Updated At**: `2026-12-06T10:21:54Z`

## Description

`SPEC.md` セクション 3・6・8 に基づき、`trends_and_pains.json` と `strategy.json` / `offers_master.json` から X（1日3投稿）および Threads（1日2〜3投稿）の投稿ドラフトを生成する Module 2 を実装する。

## Owned Files

- `src/core/planner.py`
- `tests/test_core_planner.py`

## Acceptance Criteria

- [ ] 投稿黄金比（悩み共感30% / 比較データ30% / 失敗回避20% / 教育導線20%）に沿った日次・週次バッチ企画ができること
- [ ] 全ドラフトの1行目に冒頭フック4型（`loss_aversion` / `concrete_numbers` / `myth_busting` / `target_callout`）のいずれかを強制適用しメタデータ記録すること
- [ ] X投稿は朝（07:30-08:30）・昼（12:00-12:45）・夜（21:00-23:30）の3枠構成とし、本文にURLを入れず夜セールス投稿（1日1回上限）のみ `reply_body` へ導線と `#PR` を分離すること
- [ ] Threads投稿は X素材を「体験談・独り言・問いかけ調・短文＋改行多め」の会話調へリライトし、本文URL連投を避けプロフィール誘導にすること
- [ ] すべての比較・セールス投稿にデメリット・副作用・個人差の記述を含め、初期生成ドラフトが `compliance.py` を通過する品質であること
- [ ] `data/draft_posts.json` 出力とプロファイル切替（`aga` / `hair_removal`）の単体テストが全合格すること

## Activity Log
- `2026-12-06T09:55:00Z` **CREATED** by `ops-infra`
- `2026-12-06T10:18:04Z` **CLAIMED** by `core-engine` (`status: in_progress`)
- `2026-12-06T10:20:44Z` **COMPLETED -> IN_REVIEW** by `core-engine`
  - Summary: src/affiliate_ops/draft_generator.py、data/draft_posts.json、tests/test_core_planner.pyを実装。黄金比(30/30/20/20)・冒頭フック4型・X(朝昼夜3本/本文URL禁止/夜セールス1日1回リプライUTM+#PR)・Threads(会話調/短文改行/2-3本/プロフ誘導)・3プロファイル初期ドラフト全件ComplianceEngineリライト0通過を確認（テスト24/24 PASS）。
- `2026-12-06T10:21:54Z` **APPROVED & LANDED** by `reviewer` (`status: done`)
  - Test Command: `python -m unittest tests.test_core_planner tests.test_core_compliance tests.test_core_research` -> PASS
  - Notes: Issue #4 専任監査合格（24/24 PASS、黄金比・フック4型・X/Threads出し分け・全3プロファイル0リライト一発通過確認済、docs/reviews/review_004.md 記録済）
