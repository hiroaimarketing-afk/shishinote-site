# 【原則不要・任意オプション】X API v2 / Gemini API 参考設定ガイド

> **【原則不要のご案内】**
> **Antigravity CLI × Meta Muse 連携済み環境では、X API v2 や Gemini API の個別設定・`.env` への API キー手動入力は原則不要です。**
> - X も Threads も SNS 投稿・インサイト運用はすべて **Meta Muse** へ一本化します（手順：[05_meta_muse_threads_guide.md](05_meta_muse_threads_guide.md)）。
> - 企画・ドラフト生成・コンプラ審査・分析は **Antigravity CLI ＋ ローカル Python エンジン**（オフライン決定論フォールバック内蔵）で完結するため、`GEMINI_API_KEY` を取得したり Meta Muse へ別途 Gemini API を連携したりする必要はありません。
>
> 本ドキュメントは、**将来的に Meta Muse 経由ではなく Python スクリプトから直接 X API v2 / Gemini API へ自動接続したくなった場合のみの「任意オプション・参考手順」**として保管しています。

> **運用ガードレール・コンプラ基準**: 将来的に直接APIオプションを利用する場合でも、すべての公開物・X固定ポスト・夜セールス投稿リプライには景品表示法（ステマ規制）に基づく **「プロモーション（PR）を含みます」** または `#PR` 表記と、薬機法・医療広告ガイドラインに沿った **デメリット・副作用リスク・個人差・公式サイト最新確認** を徹底してください。APIキーの平文保護と未承認投稿の自動公開禁止はコードレベルで強制されます。

---

## 1. 通常運用（APIキー不要）のクイック確認（Windows PowerShell 5.1）

`.env` を作成しなくても、以下の手順だけで全パイプライン・比較LP生成・Web管理ダッシュボードが動作します（PowerShell 5.1 では `&&` を使わず 1 行ずつ実行してください）：

```powershell
cd C:\Users\hiro0\.gemini\antigravity\scratch\sns-affiliate-ops
$env:PYTHONPATH = "src"
python -m lp_generator.build --all
python -m affiliate_ops.cli run-all
python -m web_dashboard.server --host 127.0.0.1 --port 8765
```

通常運用はここまでで完了です。以降のセクション 2〜5 は、**将来的に直接 API 自動化を有効化したい場合のみ**参照してください。

---

## 2. 【任意オプション】`.env` ファイル作成手順

将来の直接 API 連携や `LP_BASE_URL` / `ACTIVE_PROFILE` のローカル上書きを行いたい場合のみ、テンプレートから `.env` を作成します。

```powershell
cd C:\Users\hiro0\.gemini\antigravity\scratch\sns-affiliate-ops
Copy-Item .env.example .env
git check-ignore -v .env
```

`.gitignore` で除外されていることを確認し、**`.env` は絶対に `git add` / `git commit` しないでください。**

```dotenv
APP_ENV=development
ACTIVE_PROFILE=aga
DRY_RUN=true
LP_BASE_URL=https://your-domain.example/aga
UTM_DEFAULT_CAMPAIGN=aga_launch_2026
```

---

## 3. 【任意オプション】Gemini API 直接呼び出し設定（通常は不要）

※Antigravity CLI ＋ ローカル Python エンジンで完結するため、通常運用では空欄のままで問題ありません。

1. Google AI Studio へご自身の Google アカウントでログインし、利用規約・課金条件を人間が確認のうえ API キーを発行する。
2. `.env` へ以下を設定する：
   ```dotenv
   GEMINI_API_KEY=<YOUR_GEMINI_API_KEY>
   GEMINI_MODEL=gemini-2.5-flash
   ```
3. **セキュリティ仕様**:
   - エンドポイント：`POST https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent`
   - APIキーは **HTTPヘッダ `x-goog-api-key`** で送信し、URLクエリ・ログ・例外・出力JSONへは一切露出しません。

---

## 4. 【任意オプション】X API v2 直接投稿設定（通常は Meta Muse へ一本化のため不要）

※通常運用では X 投稿も Meta Muse に任せるため設定不要です。将来 Python から直接 `POST https://api.x.com/2/tweets` へ送信したい場合のみ使用します。

### 4.1 X Developer Portal での権限スコープ（人間手動操作）
1. X Developer Portal で Project / App を作成し、利用規約・プランの月間投稿上限を確認する。
2. **User authentication settings** で **App permissions** を **Read and write** に設定する（OAuth 2.0 スコープ：`tweet.read`, `tweet.write`, `users.read`）。
3. **Keys and tokens** で Access Token を **Read and write 変更後に再生成**し、人間が直接 `.env` へ転記する：
   ```dotenv
   X_API_KEY=<YOUR_X_API_KEY>
   X_API_SECRET=<YOUR_X_API_SECRET>
   X_ACCESS_TOKEN=<YOUR_X_ACCESS_TOKEN>
   X_ACCESS_TOKEN_SECRET=<YOUR_X_ACCESS_TOKEN_SECRET>
   X_BEARER_TOKEN=<YOUR_X_BEARER_TOKEN>
   X_CLIENT_ID=<YOUR_X_CLIENT_ID>
   X_CLIENT_SECRET=<YOUR_X_CLIENT_SECRET>
   ```

### 4.2 直接 API 配信時のハードガードレール
- **本文直貼りURL完全禁止**: メイン投稿 `body` に `http://` / `https://` が含まれる場合はコードレベルで拒否します。
- **夜セールス投稿（1日1回上限）の2段階配信**: 本文投稿後に返却された `tweet_id` を `reply.in_reply_to_tweet_id` に指定し、UTM付き比較LP URL＋`#PR` をリプライ欄へ自動連結します。
- **承認ゲート**: `compliance.status == "passed"` かつ `approval.status == "approved"` でない投稿は例外送出でハードブロックされます。

---

## 5. APIキー管理のハードガードレール＆ドライラン→本番切替（任意オプション利用時）

1. **シークレット保護**:
   - `.env` / `.env.local` / `*.pem` / `*.key` / `secrets/` は `.gitignore` と `scripts/swarm/land.py` で二重遮断されます。
   - Web管理ダッシュボード（`GET /api/integrations/status`）は環境変数の設定有無（`configured: true / false`）のみを返し、キーの実値は先頭・末尾文字を含め一切出力しません。
   - 万が一キーを誤露出した場合は、発行元ポータルで即座に無効化（Revoke）→再発行してください。
2. **ドライラン確認から本番切替・緊急停止**:
   - 初期状態は必ず `DRY_RUN=true` のまま `python -m unittest discover -s tests -v` と `python -m affiliate_ops.cli run-all` でペイロード検証のみ実施してください。
   - 比較LP公開・実ASPリンク差し替え・PR表記・Read and write 権限をすべて確認した後のみ、人間が手動で `.env` を `DRY_RUN=false` へ切り替え、承認済み1件でテスト送信します。
   - 異常発生時は直ちに `.env` を **`DRY_RUN=true`** へ戻して保存すれば、外部API送信は即座に安全停止します。
