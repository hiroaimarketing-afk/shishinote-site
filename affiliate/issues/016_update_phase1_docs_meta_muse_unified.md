# #016 Phase 1 立ち上げ手順書（docs/phase1_launch/）を Meta Muse 一本化（X＋Threads）＆ Antigravity CLI 連携前提へ改訂

- **ID**: `#016`
- **Status**: `done`
- **Priority**: `P0`
- **Claimed By**: `lp-launch`
- **Labels**: `P0`, `area:web-lp`, `claimed:lp-launch`, `status:done`
- **Blocked By**: None
- **Created By**: `ops-infra`
- **Updated At**: `2026-12-06T15:00:05Z`

## Description

ユーザー方針変更（#43/#44）に伴い、docs/phase1_launch/ 一式（既存ファイル名維持）を X・Threads ともに Meta Muse へ一本化＋Antigravity CLI 連携済みで Gemini API / X API / .env キー設定不要の標準運用フローへ改訂する。05_meta_muse_threads_guide.md は X＋Threads 両対応の Meta Muse 統合運用ガイドへ拡張し（X 1日3枠・本文URL直貼り禁止・夜セールスのみリプライ欄UTM / Threads 1日2-3枠・会話調・プロフ誘導の各Museプロンプト付）、06_x_gemini_api_setup.md は冒頭で原則不要を明記した上で将来の任意オプション参考手順として整理し、作業ディレクトリ移動手順も明記する。既存コンプラ/PR/PowerShell 5.1/.env整合テスト含む全テストPASSを確認すること。

## Activity Log
- `2026-12-06T11:20:42Z` **CREATED** by `ops-infra`
- `2026-12-06T11:21:33Z` **CLAIMED** by `lp-launch` (`status: in_progress`)
- `2026-12-06T14:58:07Z` **COMPLETED -> IN_REVIEW** by `lp-launch`
  - Summary: docs/phase1_launch/ 一式（README.md, 01_approval_requests_phase1.md, 05_meta_muse_threads_guide.md, 06_x_gemini_api_setup.md）を Antigravity CLI × Meta Muse 一本化（X＋Threads両対応・APIキー/.env原則不要）へ改訂し、X/Threads各Meta Muse実行プロンプト・作業ディレクトリ移動手順・任意オプション整理を反映。tests/test_lp_generator.py に新方針検証を追加し tests.test_lp_generator + tests.test_e2e_web_audit 23/23 PASS を確認。
- `2026-12-06T15:00:05Z` **APPROVED & LANDED** by `reviewer` (`status: done`)
  - Test Command: `python -m unittest discover -s tests` -> PASS
