# #009 Phase 1 立ち上げ実行キット一式（ASP登録ドラフト・SNSプロフ・提携申請文・Meta Muse接続ガイド・X/Gemini API設定手順）作成

- **ID**: `#009`
- **Status**: `done`
- **Priority**: `P1`
- **Claimed By**: `lp-launch`
- **Labels**: `P1`, `area:web-lp`, `claimed:lp-launch`, `status:done`
- **Blocked By**: #1
- **Created By**: `ops-infra`
- **Updated At**: `2026-12-06T10:20:04Z`

## Description

`SPEC.md` セクション 10.2 の Phase 1（Day 1〜7）を人間がハードガードレール（規約同意・個人情報入力は人間実施）を守りながら最短で完遂できるよう、実務ドラフトと手順書を `docs/phase1/` 配下に整備する。

## Owned Files

- `docs/phase1/README.md`
- `docs/phase1/01_asp_registration_and_apply_drafts.md`
- `docs/phase1/02_sns_profiles_and_pinned_posts.md`
- `docs/phase1/03_meta_muse_threads_setup_guide.md`
- `docs/phase1/04_x_and_gemini_api_setup_guide.md`
- `docs/phase1/05_day1_to_day7_checklist.md`

## Acceptance Criteria

- [ ] A8.net / afb / アクセストレード / レントラックス向けのサイト紹介文・AGA/医療脱毛案件提携申請メッセージのコピペ用ドラフト（PR表記・薬機法遵守方針明記）を含むこと
- [ ] X・Threads のプロフィール文・固定ポスト・プロフィール導線構成（AGAデフォルト＋医療脱毛切替案、すべて「プロモーション（PR）を含みます」明記、誇大表現なし）を含むこと
- [ ] **Meta Muse 経由で Threads と接続する具体的手順**（`queue` プロンプト運用・MCP/Webhookブリッジ・Threads公式API 2段階コンテナ設定）をステップバイステップで網羅すること
- [ ] X API v2 および Gemini API のキー取得〜`.env` 設定〜ドライラン確認までの Windows PowerShell 5.1 手順を網羅すること
- [ ] 個人情報・口座番号・パスワード等の入力欄には必ず人間手動入力の注意書きを付記し、ハードガードレールを完全遵守すること

## Activity Log
- `2026-12-06T09:55:00Z` **CREATED** by `ops-infra`
- `2026-12-06T10:14:25Z` **CLAIMED** by `lp-launch` (`status: in_progress`)
- `2026-12-06T10:19:01Z` **COMPLETED -> IN_REVIEW** by `lp-launch`
  - Summary: docs/phase1_launch/ 一式7ファイル（README, 01承認リクエスト6件, 02 ASP4社登録パック, 03 X/Threadsプロフ＆固定ポスト各3案, 04 AGAトップ5選定＆提携申請文, 05 Meta Muse×Threads連携ガイド, 06 X API v2/Gemini API設定ガイド）作成、tests/test_lp_generator.py へコンプラ・シークレット非漏洩・設定整合テスト6件追加し計19/19 PASS確認。
- `2026-12-06T10:20:04Z` **APPROVED & LANDED** by `reviewer` (`status: done`)
  - Test Command: `python -m unittest tests.test_lp_generator` -> PASS
  - Notes: Issue #9 専任監査合格（19/19 PASS、docs/phase1_launch/ 全7ファイルのコンプラ/PR表記/シークレット非露出/.env整合確認済、docs/reviews/review_009.md 記録済）
