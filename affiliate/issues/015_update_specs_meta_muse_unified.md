# #015 設計書・設定テンプレート（SPEC.md / AGENTS.md / README.md / .env.example）を Antigravity CLI × Meta Muse 一本化前提へ改訂

- **ID**: `#015`
- **Status**: `done`
- **Priority**: `P0`
- **Claimed By**: `ops-infra`
- **Labels**: `P0`, `area:infra`, `claimed:ops-infra`, `status:done`
- **Blocked By**: None
- **Created By**: `ops-infra`
- **Updated At**: `2026-12-06T14:59:46Z`

## Description

ユーザー方針変更（#43）に伴い、SPEC.md・AGENTS.md・README.md・.env.example を Antigravity CLI × Meta Muse 一本化前提（X・Threads ともに SNS 連携・投稿実行を Meta Muse 経由へ統一し、Antigravity CLI × Muse 連携済み環境では Gemini API / X API / Threads API の個別キー設定・.env 設定を不要とし、既存アダプターは将来の任意オプション扱い）へ改訂する。X の本文URL直貼り禁止→夜セールスのみリプライ欄UTMおよび Threads のプロフ誘導ルールは Muse 運用でも絶対遵守とし、README.md・SPEC.md・AGENTS.md のディレクトリ構成表も実リポジトリ（src/affiliate_ops/, src/lp_generator/, src/web_dashboard/, lp_dist/, docs/phase1_launch/）へ最新化する。既存99テスト全PASSを維持すること。

## Activity Log
- `2026-12-06T11:20:42Z` **CREATED** by `ops-infra`
- `2026-12-06T11:20:42Z` **CLAIMED** by `ops-infra` (`status: in_progress`)
- `2026-12-06T11:23:01Z` **COMPLETED -> IN_REVIEW** by `ops-infra`
  - Summary: Issue #15/#16起票後、SPEC.md(v1.1.0)・AGENTS.md・README.md・.env.exampleをAntigravity CLI × Meta Muse一本化（X＋Threads両対応・.env/個別APIキー不要・既存APIアダプター任意オプション化・X本文URL禁止→夜リプライUTM＆Threadsプロフ誘導維持・実ディレクトリ構成最新化）へ改訂完了。discover -s testsは98/99 PASS（唯一の失敗はユーザー作業ディレクトリにgitignoredな.envが実在するためのtest_e2e_full_system.py:530の.exists()判定のみ、.envは未追跡）。
- `2026-12-06T14:59:46Z` **APPROVED & LANDED** by `reviewer` (`status: done`)
  - Test Command: `python -m unittest discover -s tests` -> PASS
