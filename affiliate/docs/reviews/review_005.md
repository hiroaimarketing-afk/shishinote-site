# Review Record #005 — Issue #5 外部API連携・Meta Muse×Threadsブリッジ・配信モジュール 専任監査記録

- **対象 Issue**: `#005` Gemini API / X API v2 / Meta Muse×Threads ブリッジ（Museプロンプトキュー＋MCP/ThreadsコンテナAPI）＆UTM配信モジュール実装
- **実装担当**: `core-engine`
- **専任レビュアー**: `reviewer`
- **監査日**: `2026-12-06`
- **最終判定**: **APPROVED（合格）**

---

## 1. 監査観点別チェック結果

| 観点 | 結果 | 確認内容 |
| --- | --- | --- |
| **UTM モジュール (`utm.py`)** | PASS | 既存クエリ・フラグメント保持、`javascript:`/`data:` 等危険スキーム拒否、`x`/`threads` ソース検証、トークンサニタイズ、リプライUTM統一を確認。 |
| **Gemini API (`gemini_client.py`)** | PASS | Python 標準ライブラリ `urllib.request`（`generateContent` / `interactions`）＋任意 `google-genai` SDK 対応。APIキーは `x-goog-api-key` ヘッダ限定（URLクエリ非露出）、プレビューは `mask_secret`、例外・応答テキストは `config.redact` で完全赤塗り。未設定/`DRY_RUN=true` 時はオフライン決定論フォールバック。 |
| **X API v2 (`x_publisher.py`)** | PASS | 標準ライブラリ OAuth 1.0a HMAC-SHA1（RFC 5849）/ Bearer 両対応。`post.is_publishable()` 未達・本文URL直貼り（`BodyUrlForbiddenError`）・朝セールス・PR欠落をコードレベルでハード拒否。夜セールスは本文→`reply.in_reply_to_tweet_id` の2段階連結。認証情報非露出。 |
| **Meta Muse × Threads (`muse_threads_bridge.py` / `muse_mcp_server.py`)** | PASS | `queue`（`data/muse_queue.json`＋`handoff_*.json`/`.md`＋週次インサイト/壁打ちプロンプト＋状態遷移）、`mcp`（JSON-RPC 2.0 サーバー全4ツール＋SPEC 7.1エイリアス・承認済フィルタ・危険URL拒否）、`webhook`（HMAC-SHA256 `X-Muse-Signature`）、`threads_api`（2段階コンテナ方式・トークンはPOSTフォーム送信でURL非露出）のすべてを確認。 |
| **統括配信 (`publisher.py`)** | PASS | `publish_post` / `publish_batch` でハードガードレール#4（コンプラ通過＋人間承認必須）を二重強制。未承認時は `PublishBlockedError` または `blocked` 記録＋`data/publish_log.json` 永続化・シークレット赤塗りを確認。 |
| **テスト検証** | PASS | `python -m unittest tests.test_core_integrations tests.test_core_planner tests.test_core_compliance tests.test_core_research -v` 34/34 PASS（0.345s）。 |

---

## 2. 軽微メモ（ブロッカーなし）

- `muse_threads_bridge.py` の `_deliver_webhook` にて `META_MUSE_WEBHOOK_URL` にクエリトークンが含まれるケースに備え、ログ出力時の `endpoint` に `config.redact(webhook_url)` を通すとさらに堅牢。

---

## 3. 承認アクション

- `python scripts/swarm/land.py 5 --reviewer reviewer --test-cmd "python -m unittest tests.test_core_integrations tests.test_core_planner tests.test_core_compliance tests.test_core_research"` により Issue `#5` を `done` へ遷移・コミットし、Issue `#6` をアンブロックする。
