# #005 Gemini API / X API v2 / Meta Muse×Threads ブリッジ（Museプロンプトキュー＋MCP/ThreadsコンテナAPI）＆UTM配信モジュール実装

- **ID**: `#005`
- **Status**: `done`
- **Priority**: `P0`
- **Claimed By**: `core-engine`
- **Labels**: `P0`, `area:core`, `claimed:core-engine`, `status:done`
- **Blocked By**: #3, #4
- **Created By**: `ops-infra`
- **Updated At**: `2026-12-06T10:28:48Z`

## Description

`SPEC.md` セクション 7・8・9.2 に基づき、3つの外部連携アダプター（Gemini API / X API v2 / Meta Muse×Threads ブリッジ）と UTM自動付与・承認ゲート付き配信統括モジュール（Module 4）を Python 3.11 標準ライブラリ（`urllib.request` 等）のみで実装する。

## Owned Files

- `src/integrations/__init__.py`
- `src/integrations/gemini_client.py`
- `src/integrations/x_client.py`
- `src/integrations/threads_muse_bridge.py`
- `src/core/publisher.py`
- `tests/test_core_integrations.py`

## Acceptance Criteria

- [ ] `gemini_client.py`: `GEMINI_API_KEY` 設定時は Gemini REST API (`generateContent`) へヘッダ送信、未設定時はオフラインドライランへ安全にフォールバックし、キーを一切ログ出力しないこと
- [ ] `x_client.py`: X API v2 (`POST /2/tweets`) による本文投稿＋夜セールス時の `reply.in_reply_to_tweet_id` リプライ連結を実装し、本文URL混入時はハード拒否、未設定または `DRY_RUN=true` 時は検証ペイロードを返すこと
- [ ] `threads_muse_bridge.py`: Meta Muse 連携3モード（`queue`: `data/muse_queue.json` と Muse 向け構造化プロンプト出力 / `mcp`・`webhook`: MCPツールスキーマ出力＋HMAC署名Webhook / `threads_api`: Threads公式API 2段階コンテナ作成→公開）を統一インターフェースで実装すること
- [ ] `publisher.py`: `?utm_source={x|threads}&utm_medium=social&utm_campaign=...&utm_content=...` を自動付与し、**`compliance.status == "passed"` かつ `approval.status == "approved"` 以外の投稿は例外/ハードブロックで送信拒否**すること
- [ ] 全外部連携のオフライン／ドライランテストおよび未承認ブロックテストが全合格すること

## Activity Log
- `2026-12-06T09:55:00Z` **CREATED** by `ops-infra`
- `2026-12-06T10:22:17Z` **CLAIMED** by `core-engine` (`status: in_progress`)
- `2026-12-06T10:26:46Z` **COMPLETED -> IN_REVIEW** by `core-engine`
  - Summary: utm.py、publishers/(gemini_client.py, x_publisher.py, muse_threads_bridge.py, muse_mcp_server.py)、publisher.py、tests/test_core_integrations.pyを実装。Gemini REST/SDK(x-goog-api-keyヘッダ/gemini-4-hydrogen置換/エラー時キー赤塗り)、X API v2(OAuth1.0a/Bearer/夜リプライ連結/本文URLコードレベル拒否)、Meta Muse×Threads(queue+handoff JSON/MD+MCP JSON-RPC2.0全4ツール+HMAC Webhook+Threads2段階コンテナAPI)、未承認ハードブロックの単体・結合テスト34/34 PASS。
- `2026-12-06T10:28:48Z` **APPROVED & LANDED** by `reviewer` (`status: done`)
  - Test Command: `python -m unittest tests.test_core_integrations tests.test_core_planner tests.test_core_compliance tests.test_core_research` -> PASS
  - Notes: Issue #5 専任監査合格（34/34 PASS、Gemini/X v2/Meta Muse×Threads 4モード・MCP・UTM・未承認ハードブロック・シークレット非露出検証済、docs/reviews/review_005.md 記録済）
