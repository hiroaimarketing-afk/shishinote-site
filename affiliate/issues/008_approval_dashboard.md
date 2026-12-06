# #008 Human-Approval Web管理ダッシュボード（30秒承認UI・コンプラ監視・Meta Muse連携パネル・KPI・API設定状態・Issueビュー）実装

- **ID**: `#008`
- **Status**: `done`
- **Priority**: `P0`
- **Claimed By**: `web-dashboard`
- **Labels**: `P0`, `area:web-lp`, `claimed:web-dashboard`, `status:done`
- **Blocked By**: #1
- **Created By**: `ops-infra`
- **Updated At**: `2026-12-06T10:26:19Z`

## Description

`SPEC.md` セクション 7・9・10 に基づき、Python 3.11 標準ライブラリ（`http.server` / `json` 等、Node.js非依存）のみで動作する Human-Approval Web 管理ダッシュボードを実装する。

## Owned Files

- `src/web/dashboard_server.py`
- `tests/test_web_dashboard.py`

## Acceptance Criteria

- [ ] 30秒で判断できる承認カード一覧（`## [APPROVAL REQUEST]` 準拠）を表示し、`Approve` / `Request Changes` / `Reject` ボタンで `data/approval_requests.json`（および投稿承認ステータス）を安全に更新できること
- [ ] コンプライアンス監視パネルで、審査通過数・自動リライト回数・エスカレーション中（違反リスク検知・公開ブロック済み）案件を一覧表示できること
- [ ] **Meta Muse 連携パネル**で、`data/muse_queue.json` の承認済みThreads投稿キュー、Meta Muse 向け構造化プロンプトのワンクリックコピー、MCPツールスキーマ表示、連携モード（`queue` / `mcp` / `webhook` / `threads_api`）確認ができること
- [ ] KPI進捗パネル（3ヶ月目目標レンジとの対比）、API設定状態パネル（Gemini / X API v2 / Meta Muse・Threads の接続有無を **シークレット完全マスク表示** で確認）、および `issues/index.json` 連携の Swarm Issue ビューを備えること
- [ ] `data/` 未生成状態でもクラッシュせず graceful に空状態・デモ案内を表示し、`tests/test_web_dashboard.py`（実HTTP起動→GET/POST API疎通→シークレット非露出確認）が全合格すること

## Activity Log
- `2026-12-06T09:55:00Z` **CREATED** by `ops-infra`
- `2026-12-06T10:05:21Z` **CLAIMED** by `web-dashboard` (`status: in_progress`)
- `2026-12-06T10:21:31Z` **COMPLETED -> IN_REVIEW** by `web-dashboard`
  - Summary: Human-Approval Web管理ダッシュボード実装完了（src/web_dashboard/ 7ファイル・6機能ビュー・REST API・Meta Museワンクリックコピー＆ステータス更新・ライブ薬機法/景表法チェッカー・コンプラ未通過ハードブロック・完全シークレットマスク・パストラバーサル拒否・lp_distプレビュー配信）。tests/test_web_dashboard.py 12/12 PASS、実リポ data/draft_posts.json(18件)＋lp_dist(7件)疎通確認済。
- `2026-12-06T10:26:19Z` **APPROVED & LANDED** by `reviewer` (`status: done`)
  - Test Command: `python -m unittest tests.test_web_dashboard` -> PASS
  - Notes: Issue #8 専任監査合格（#23指摘のコア契約結合互換修正済、13/13 PASS、XSS/パストラバーサル/シークレット非露出/ハードガードレール検証済、docs/reviews/review_008.md 記録済）
