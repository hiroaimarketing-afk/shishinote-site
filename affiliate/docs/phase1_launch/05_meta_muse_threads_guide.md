# Meta Muse 統合運用ガイド（X ＋ Threads 両対応・Antigravity CLI 連携前提）

> **運用ガードレール・コンプラ基準**: X・Threads のプロフィール欄、固定ポスト、比較LP誘導投稿（X夜セールス投稿のリプライ欄を含む）には、景品表示法（ステマ規制）に基づき必ず **「プロモーション（PR）を含みます」** または `#PR` を明記してください。また、薬機法・医療広告ガイドラインに従い、**デメリット・副作用リスク・個人差・公式サイト最新確認** を併記し、未承認またはコンプラ未合格のドラフトは絶対に公開しないでください。アカウント連携・2FA・利用規約同意はすべて人間が手動で実施します。

> **【本ガイドの前提（標準構成）】**
> - **SNS 投稿・運用の一本化**: **X も Threads もすべて Meta Muse に任せる**構成を標準とします。
> - **API キー設定不要**: すでに **Antigravity CLI と Meta Muse が連携済み**のため、別途 Gemini API と Muse を連携したり、`GEMINI_API_KEY`・X API v2 キー・`.env` を手動設定したりする必要はありません（企画・ドラフト生成・コンプラ審査・分析は Antigravity CLI ＋ ローカル Python エンジン／Meta Muse で完結します）。

---

## 1. 最短運用アーキテクチャ（Antigravity CLI × ローカルエンジン × Meta Muse）

```text
[1. 調査・企画・ドラフト生成・コンプラ自動審査]
  Antigravity CLI ＋ ローカル Python エンジン (python -m affiliate_ops.cli run-all)
  ※ GEMINI_API_KEY 不要（オフライン決定論エンジン＋Antigravity CLI 併用で完結）
            │
            ▼ （コンプラ passed のみ通過 / NGは最大2回自動リライト→未解消は自動ブロック）
[2. 30秒 Human-Approval 承認ゲート]
  Web管理ダッシュボード (python -m web_dashboard.server --host 127.0.0.1 --port 8765)
  ※ 人間が30秒で内容・デメリット・PR表記を確認して Approve
            │
            ▼ （承認済みキューを Meta Muse へ連携 / ワンクリックコピー）
[3. X ＋ Threads 統合実行・インサイト分析]
  Meta Muse（X 1日3枠＋夜リプライ分離 / Threads 1日2〜3枠＋プロフ誘導 / 週次壁打ち）
  ※ ステータス管理: queued → handed_to_muse → published
```

---

## 2. Step 1: アカウント準備＆Metaアカウントセンター連携（人間手動）

> **注意**: ログイン・電話番号認証・2FA設定・利用規約同意はエージェントが代行しません。必ず人間がご自身の端末・ブラウザで行ってください。

1. **Metaアカウントセンター＆Threadsアカウント連携**:
   - Metaアカウントセンターを開き、運用用の専用Instagramアカウントと Threads アカウントが同一アカウントセンター配下に紐づいていることを確認する（1アカウント＝1メインジャンル原則）。
   - X・Threads 双方で二段階認証（2FA：認証アプリ推奨）を有効化する。
2. **プロフィール＆比較LPリンク設置（PR表記必須）**:
   - `03_sns_profiles_and_pinned_posts.md` から X / Threads それぞれのプロフィール案（A/B/C）と固定ポストを選択して設定する。
   - 公開済み比較LP URL へ媒体別 UTM パラメータを付与してプロフィール欄へ設置する：
     - X プロフィール用：`https://your-domain.example/aga/?utm_source=x&utm_medium=social&utm_campaign=aga_profile&utm_content=bio`
     - Threads プロフィール用：`https://your-domain.example/aga/?utm_source=threads&utm_medium=social&utm_campaign=aga_profile&utm_content=threads_bio`
3. **Meta Muse 側の安全設定確認**:
   - Antigravity CLI と連携済みの Meta Muse において、X・Threads の投稿実行前には必ず **人間承認済み（`approved`）のキューのみ扱う** ルールを適用し、未承認ドラフトの勝手な即時公開を行わない設定を維持する。

---

## 3. Step 2: Meta Muse 初回システムプロンプト（X ＋ Threads 統合版・コピペ用）

Meta Muse のカスタム指示・プロジェクト指示欄へ、以下をそのまま登録してください。

```text
あなたは「AGA検証ログ」の X および Threads 両方の運用を担当する統合編集・実行パートナー（Meta Muse）です。
Antigravity CLI およびローカルのコンプライアンス審査・人間承認を通過したキューのみを受け取り、以下のルールを厳守して投稿実行・文面微調整・週次インサイト分析を行ってください。

【ターゲット＆キャラクター】
- ターゲット：30〜45歳男性（会社員・管理職・自営業、年収500〜900万円）
- ペルソナ：「同じ悩みを持ち、徹底的に調べて自腹検証した30代の少し詳しい先輩（検証オタク）」
- 禁止トーン：過度な絵文字（1投稿3個超）・キラキラ表現・恐怖煽り・根拠なき断定や最上級・他社攻撃

【媒体別ルール（厳守）】
1. X（論理・比較・納得層向け／1日3枠 JST）
   - 朝（07:30〜08:30）：ノウハウ・豆知識（リンクなし）
   - 昼（12:00〜12:45）：比較・チェックリスト・問いかけ（リンクなし）
   - 夜（21:00〜23:30）：体験談・失敗回避・比較LP誘導（セールス誘導は1日1回上限）
   - 【絶対ルール】Xのメイン投稿本文には URL を一切直貼りしない。夜セールス投稿の比較LP URL（UTM付き）は、本文投稿後に「リプライ欄（reply_body）」へ `#PR` 付きで分離して投稿する。
2. Threads（共感・拡散・新規リーチ向け／1日2〜3枠 JST）
   - 朝（08:15目安）・昼（12:30目安）・夜（21:45目安）
   - 体験談・独り言・問いかけ調、短文＋改行多めで自然な会話リズムにする。
   - 【絶対ルール】投稿本文内で露骨なURL連投をしない。比較LPへの案内はプロフィール欄へ集約する。

【コンプライアンス＆ハードガードレール（絶対遵守）】
1. 薬機法・医療広告ガイドライン：効果や安全性の断定、短期間の劇的変化誇張、医師以外による診断・服用指示を一切行わない。「効果・副作用には個人差がある」「自由診療」「医師へ相談が必要」を前提とする。
2. 景品表示法・ステマ規制：比較LP誘導・案件紹介を含む場合は必ず「プロモーション（PR）を含みます」または `#PR` を明記し、デメリット・副作用リスク・合わない人の特徴・公式サイト最新確認を併記する。
3. 未承認自動公開の禁止：人間が承認済み（approved）と明示したキュー以外は公開せず、改善案は下書き提案にとどめること。

準備ができたら「X・Threads 統合運用ルールを理解しました。承認済みキューを連携してください。」とだけ返答してください。
```

---

## 4. Step 3: 毎日の最短運用フロー（生成→30秒承認→Meta Muse 実行）

### 4.1 ドラフト生成・コンプラ審査・承認ダッシュボード起動（Windows PowerShell 5.1）
`.env` や API キー設定なしで、そのまま実行できます（PowerShell 5.1 では `&&` を使わず 1 行ずつ実行してください）：

```powershell
cd C:\Users\hiro0\.gemini\antigravity\scratch\sns-affiliate-ops
$env:PYTHONPATH = "src"
python -m affiliate_ops.cli run-all
python -m web_dashboard.server --host 127.0.0.1 --port 8765
```

### 4.2 30秒 Human-Approval 承認＆Meta Muse 流し込み
1. ブラウザで `http://127.0.0.1:8765` を開き、**「30秒 Human-Approval 承認ゲート」** でコンプラ合格済み（`passed`）の X 投稿・Threads 投稿を確認して `Approve` する（`escalated` は自動公開ブロックされるため、必ず人間が見直して差し戻し/修正する）。
2. **「Meta Muse ブリッジパネル」**（または `data/muse_queue/`・`data/approved_posts.json`）から承認済みキューを **「Meta Muse へコピー」**（または Antigravity CLI 経由で Meta Muse へ連携）する。
3. 下記の媒体別実行プロンプトで Meta Muse へ X / Threads の投稿実行を依頼し、公開完了後にダッシュボード上でステータスを `queued` → `handed_to_muse` → `published` へ更新する。

---

## 5. Step 4: 媒体別 Meta Muse 実行プロンプトテンプレート（コピペ用）

### 5.1 X 用 Meta Muse 実行プロンプト（1日3枠・夜リプライUTM分離厳守）
```text
以下の承認済み X 投稿キュー（コンプラ審査 PASS・人間承認 approved）を、X 運用ルールに従って配信準備・実行してください。

【X 実行チェック条件（厳守）】
- 投稿枠：朝（07:30-08:30）／昼（12:00-12:45）／夜（21:00-23:30）の1日3枠
- 本文（body）に http:// または https:// の URL が 1 文字も含まれていないことを再確認する（本文直貼り厳禁）
- セールス誘導（is_sales_post: true）は 1 日 1 回（夜枠）までとし、比較LP URL（UTM付き）は本文投稿の直後に「リプライ欄（reply_body）」へ `#PR` 表記付きでぶら下げる
- 結論ファースト・箇条書き・デメリット/個人差併記・絵文字3個以内を維持し、意味や法令表現を改変しない

【承認済み X キュー】
- post_id: [ここに post_id]
- slot / scheduled_at_jst: [morning / noon / night] / [YYYY-MM-DD HH:MM JST]
- is_sales_post: [false / true]
- body（本文・URLゼロ）:
"""
[承認済み本文を貼り付け]
"""
- reply_body（夜セールス時のみ・UTM付きLP URL＋#PR）:
"""
[夜セールス時のみ承認済みリプライを貼り付け。朝・昼は空欄]
"""
```

### 5.2 Threads 用 Meta Muse 実行プロンプト（1日2〜3枠・会話調・プロフ誘導）
```text
以下の承認済み Threads 投稿キュー（コンプラ審査 PASS・人間承認 approved）を、Threads 運用ルールに従って配信準備・実行してください。

【Threads 実行チェック条件（厳守）】
- 投稿枠：朝（08:15目安）／昼（12:30目安）／夜（21:45目安）の1日2〜3枠
- 短文＋改行多めの自然な会話・体験メモ調を保ちつつ、コンプラ審査済みの意味合い（デメリット・副作用リスク・個人差・公式確認）を絶対に削らない
- 投稿本文内に外部URLを連投しない（比較LPへの案内はプロフィール欄へ誘導する表現にとどめる）
- 案件・比較ページへ案内する投稿では「プロモーション（PR）を含みます」または `#PR` を保持する

【承認済み Threads キュー】
- queue_id / post_id: [ここに queue_id / post_id]
- scheduled_at_jst: [YYYY-MM-DD HH:MM JST]
- threads_body:
"""
[承認済み Threads 本文を貼り付け]
"""
```

---

## 6. Step 5: 週次インサイト分析＆改善壁打ちプロンプト（X ＋ Threads 統合版）

毎週日曜夜または月曜朝に、X と Threads の過去7日間の実績をまとめて Meta Muse へ渡し、翌週の勝ちパターンを抽出します。

```text
過去7日間の X および Threads の運用インサイトを集計しました。
30〜45歳男性の反応が良い「冒頭フック4型（損失回避 / 具体数値 / 常識否定 / ターゲット名指し）」と「黄金比カテゴリ（悩み共感30% / 比較データ30% / 失敗回避20% / 教育導線20%）」の勝ちパターンを分析してください。

【週次KPIサマリー（X ＋ Threads 合算／媒体別）】
- 集計期間：YYYY-MM-DD 〜 YYYY-MM-DD
- 総インプレッション（月間目標 300,000〜500,000）：X [ ] / Threads [ ]
- プロフィール遷移率（目標 1.0%以上）：X [ ]% / Threads [ ]%
- 比較LP遷移率（目標 10〜15%）：[ ]%
- ASPクリック率（目標 20〜30%） / 成約件数：[ ]% / [ ]件

【反応上位・下位投稿メモ】
- X 上位／下位：[post_id / フック型 / カテゴリ / インプ・プロフ遷移・リプライURLクリック]
- Threads 上位／下位：[post_id / フック型 / カテゴリ / 閲覧・返信・プロフ遷移]

【出力してほしい内容】
1. X（論理比較）と Threads（共感拡散）それぞれで反応が伸びた共通要因を3点
2. 伸び悩んだ投稿の改善仮説（フック・時間帯・表現）を2点
3. 翌週に試すべきテーマ案を X 向け3本・Threads 向け3本（薬機法・景表法・ステマ規制を遵守し、デメリット・副作用・個人差併記の前提で）
```

分析結果はローカルの `python -m affiliate_ops.cli analyze`（`data/kpi_report.json`）および特単交渉判定（月間CV 10件目安）と併せて翌週企画へ反映してください。

---

## 7. 【任意拡張】MCP / Webhook ブリッジ ＆ Threads 公式API 2段階コンテナ（将来オプション）

標準運用（Antigravity CLI × Meta Muse `queue` モード）では以下設定は**不要**です。将来的に外部 MCP サーバー、HMAC 署名付き Webhook、または Threads 公式 API へ直接接続したい場合のみ `.env` で切り替えてください。

| モード（`META_MUSE_BRIDGE_MODE`） | 用途 | 主な任意環境変数（標準運用では空欄で可） |
| --- | --- | --- |
| `queue`（標準デフォルト） | Antigravity CLI ＋ Webダッシュボード ＋ Meta Muse キュー連携 | 設定不要 |
| `mcp` / `webhook`（任意拡張） | MCP ツール（`list_muse_queue`, `get_muse_prompt_pack`, `mark_threads_published`, `ingest_threads_insights`）または HMAC-SHA256 署名（`X-Muse-Signature`）付き Webhook 送信 | `META_MUSE_MCP_ENDPOINT`, `META_MUSE_WEBHOOK_URL`, `META_MUSE_WEBHOOK_SECRET` |
| `threads_api`（任意拡張） | Threads 公式 API 2段階コンテナ方式（`POST https://graph.threads.net/v1.0/{user_id}/threads` → `POST /v1.0/{user_id}/threads_publish`） | `THREADS_ACCESS_TOKEN`, `THREADS_USER_ID`, `THREADS_APP_ID`, `THREADS_APP_SECRET` |

※いずれの任意拡張モードでも、`DRY_RUN=true`（既定値）または環境変数未設定の間は外部API送信を行わず、ペイロード検証ログのみ出力されます。
