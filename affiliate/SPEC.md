# SPEC.md — SNS高単価ASPアフィリエイト自動運用システム マスター仕様書

- **プロジェクト名**: `sns-affiliate-ops`
- **版数**: `1.1.0`（2026-12-06: Antigravity CLI × Meta Muse 一本化方針反映）
- **実行前提環境**: Windows PowerShell 5.1 / Python 3.11.9 / Git 2.53.0（Node.js・`gh` CLI 非依存、Python 3.11 標準ライブラリのみで完結動作）
- **標準連携アーキテクチャ**: **Antigravity CLI × Meta Muse 一本化**（X・Threads の SNS 連携・投稿実行・インサイト分析はすべて Meta Muse 経由。Antigravity CLI と Meta Muse が連携済み前提のため、標準運用では Gemini API / X API v2 / Threads API の個別キー設定・`.env` 作成不要）
- **運用原則**: Agent-Led / Human-Approval（調査・ドラフト・コンプラ自動審査・計測・改善案作成はエージェント主導、公開・対外送信・契約関連は必ず人間が30秒以内に判断・承認）

---

## 1. プロジェクト目的とビジネスモデル

### 1.1 目的
X および Threads において、**30〜45歳男性（会社員・管理職・自営業、年収500〜900万円）** が抱える「外見・老化の悩み（AGA・医療脱毛・スキンケア）」を論理的かつ実体験ベースで解決し、**高単価ASPアフィリエイト（A8.net / afb / アクセストレード / レントラックス等）** によって安定収益を創出する。

### 1.2 ビジネスモデル原則
- **高単価ASP専念**: 無料オンライン診療予約・初回処方・無料カウンセリング予約・定期D2C初回購入等の高単価リード/成約案件に集中する。
- **物販除外原則**: **Amazon・楽天等の低単価物販アフィリエイトは原則扱わない**（単価が低く価格競争に陥りやすく、専門アカウントのブランド毀損につながるため）。

---

## 2. 立ち上げ原則・ジャンル設計（汎用データ構造）

### 2.1 1アカウント ＝ 1メインジャンル
アルゴリズム評価・専門性・CVRを最大化するため、**1アカウントにつき1メインジャンル**を徹底する。

### 2.2 初期デフォルトと設定切替プロファイル
`config/strategy.json` の `active_profile` および `config/offers_master.json` の `genre` を切り替えるだけで、リサーチ・企画・コンプラ審査・配信・比較LP・note記事・管理ダッシュボードのすべてが追従する汎用データ構造を採用する。

| プロファイルID | ジャンル | 状態 | 代表案件例 | 主な成果地点 | 単価目安（円） |
| --- | --- | --- | --- | --- | --- |
| `aga` | **AGA治療特化（オンラインAGAクリニック）** | **初期デフォルト** | DMMオンラインクリニック、クリニックフォア、レバクリ、AGAヘアクリニック、ゴリラクリニックAGA 等 | 無料オンライン診療予約 / 初回処方 | `10,000〜25,000` |
| `hair_removal` | メンズ医療脱毛 | 設定切替対応 | ゴリラクリニック、メンズリゼ、湘南美容クリニック 等 | 無料カウンセリング予約 / 来院・契約 | `10,000〜30,000` |
| `skincare_d2c` | メンズ美容D2C・スキンケア | 設定切替対応 | 高単価メンズエイジングケアD2C案件 等 | 初回定期購入 / トライアル成約 | `3,000〜10,000` |

> **注記**: 料金・報酬単価・成果条件は変動するため、`config/offers_master.json` 上の数値は検証用プレースホルダー／目安として管理し、公開前に必ず公式サイトおよびASP管理画面の最新情報を確認する。

---

## 3. ターゲットペルソナ & キャラクター設計

### 3.1 ターゲットペルソナ
- **属性**: 30〜45歳男性、会社員・管理職・自営業、年収500〜900万円
- **心理・課題**:
  - 仕事・商談・部下との関係・清潔感の観点から「薄毛・ヒゲ・肌老化」を気にしているが、忙しく調べる時間がない。
  - 「高額なローンを組まされないか」「副作用は大丈夫か」「ステマや誇大広告に騙されたくない」という強い警戒心を持つ。
  - 感情的な煽りよりも、**料金体系・解約条件・副作用・向き不向きが整理された一次検証情報**を信頼する。

### 3.2 キャラクター設定
- **役割**: **「同じ悩みを持ち、徹底的に調べて自腹検証した30代の少し詳しい先輩（検証オタク）」**
- **トーン＆マナー（必須）**:
  - 結論ファースト・箇条書き・数値データ・論理的かつフラットな文体。
  - **デメリット・副作用・合わない人の特徴を必ず併記**する。
- **トーン＆マナー（禁止）**:
  - 過度な絵文字（1投稿3個超の絵文字羅列など）・キラキラ表現。
  - 恐怖煽り・コンプレックス煽り（「今すぐやらないと人生終了」「ハゲ確定」等）。
  - 根拠なき断定・過度な持ち上げ・他社誹謗中傷。

---

## 4. コンプライアンス要件（絶対遵守）

対象法令・規範: **薬機法（医薬品医療機器等法）・景品表示法（優良誤認・有利誤認）・医療広告ガイドライン・ステルスマーケティング規制（ステマ規制）**。

### 4.1 NG → OK 表現基準

| カテゴリ | 関連法規 | NG表現例（禁止） | OK表現例（推奨代替） |
| --- | --- | --- | --- |
| **効果断定** | 薬機法・医療広告GL | 「絶対に生える」「100%ツルツル」「完全に治る」「必ず発毛する」 | 「発毛効果が認められている成分」「自己処理が楽になった」「効果には個人差がある」 |
| **最上級・根拠なきNo.1** | 景品表示法 | 「業界最安」「最強」「一番効く」「絶対No.1」 | 「〇〇円〜（要公式確認）」「主要5社を比較した中で〜（調査条件・時点を明記）」 |
| **ビフォーアフター誇張** | 医療広告GL・景表法 | 加工・無条件の劇的変化訴求（「たった7日でフサフサ」等） | 体験・症例に触れる場合は **治療内容・費用・期間・主なリスク/副作用** を必ず併記 |
| **医療行為の診断/推奨** | 医師法・医療広告GL | 「あなたはAGAなのでフィナステリドを飲むべき」「この薬を飲めばOK」 | 「進行度や体質で適応が異なるため、無料オンライン診療で医師に確認するのが確実」 |
| **恐怖煽り・誹謗中傷・性的過激** | プラットフォーム規約・法令 | 「今すぐやらないと人生終了」「〇〇クリニックは詐欺」「性的過激表現」 | 事実・公式条件ベースの客観比較と、冷静な判断材料の提示 |

### 4.2 ステマ規制・ASP規約遵守
1. **PR表記の徹底**:
   - X・Threads のプロフィール欄、比較LP冒頭、note記事冒頭に **「プロモーション（PR）を含みます」** を必ず明記する。
   - 案件誘導を含むセールス投稿・リプライには `#PR` または `PR` 表記を付与する。
2. **ASP案件条件の自動照合**:
   - `config/offers_master.json` に定義された案件別の `sns_policy`（SNS掲載可否、本文直リンク可否、LP経由必須フラグ、案件別NG文言、必須注記）をコンプラエンジンで機械的に照合する。

---

## 5. 3ステップファネル設計

```text
[Step 1: フロント（認知・信頼）]
  X（論理・比較・図解/ツリー） / Threads（共感・体験談・独り言）
            │
            ▼ （プロフリンク / 固定ポスト / X夜セールス投稿のリプライ欄のみ）
[Step 2: ミドル（比較・検討・教育）]
  受け皿比較LP（静的サイト） / note 検証記事 / 公式LINE（拡張枠）
  ※ PR表記・デメリット併記・UTMパラメータ保持
            │
            ▼ （UTM引き継ぎ＋ASP個別規約準拠CTA）
[Step 3: バックエンド（成約・収益化）]
  高単価ASPアフィリエイトリンク
  （無料オンライン診療予約 / 初回処方 / 無料カウンセリング予約）
```

---

## 6. 媒体別運用仕様・投稿黄金比・フック4型

### 6.1 媒体別仕様

#### X (Twitter)
- **役割**: 論理的納得・比較検討層の獲得・外部リンク遷移。
- **構成**: 結論 → 根拠（数値・条件比較）→ まとめ。図解・ツリー（スレッド）を活用。
- **リンク配置ルール（厳守）**:
  - リンク設置許可箇所: **固定ポスト・プロフィール欄・夜のセールス投稿のリプライ欄のみ**。
  - **通常投稿および夜投稿の本文直貼りはインプレッション低下防止のため厳禁**（コンプラ/配信モジュールでURL混入を自動ブロック）。
- **投稿スケジュール（JST・1日3投稿）**:
  1. **朝 (`07:30〜08:30`)**: ノウハウ / 豆知識（悩み共感・基礎知識、リンクなし）
  2. **昼 (`12:00〜12:45`)**: 比較 / チェックリスト / 問いかけ（数値・条件比較、リンクなし）
  3. **夜 (`21:00〜23:30`)**: 体験談 / 失敗回避 / LP誘導（セールス誘導は**1日1回まで**、LP URLはリプライ欄へ自動分離）

#### Threads
- **役割**: アルゴリズム拡散・新規リーチ・共感獲得。
- **構成**: 体験談・独り言・問いかけ調・短文＋改行多め（Xの論理投稿を自然な会話調にリライト）。
- **リンク配置ルール**: プロフィール欄にリンクを集約（投稿内での露骨なリンク連投禁止）。
- **投稿スケジュール（JST・1日2〜3投稿）**: 朝 (`08:15` 目安)・昼 (`12:30` 目安)・夜 (`21:45` 目安)。

### 6.2 投稿黄金比
全投稿の週次/日次配分は以下の比率を基準とする（`config/strategy.json` で管理）:
- **悩み共感・あるある**: `30%` (`empathy_aruaru`)
- **比較・データ・検証**: `30%` (`comparison_data_verification`)
- **失敗回避・損失回避**: `20%` (`failure_loss_avoidance`)
- **教育・導線誘導**: `20%` (`education_funnel_cta`)

### 6.3 冒頭フック4型（1行目に強制適用）
すべてのドラフトは1行目に以下の4型のいずれかを明示的にタグ付けして適用する:
1. **`loss_aversion`（損失回避型）**: 知らないと損する・失敗しやすい落とし穴を先出しする。
2. **`concrete_numbers`（具体数値・比較型）**: 社数・月額目安・診察時間・解約条件等の具体数値で興味を引く。
3. **`myth_busting`（常識否定型）**: よくある思い込みをフラットに覆し、検証結果を示す。
4. **`target_callout`（ターゲット名指し型）**: 「30代後半の会社員」「オンライン診療が初めての人」等、当事者を名指しする。

---

## 7. 外部連携仕様（Antigravity CLI × Meta Muse 一本化）

すべての外部連携コードは Python 3.11 標準ライブラリのみで実装し、**標準運用では `.env` の個別 API キー設定を一切不要とする**。

### 7.1 標準運用アーキテクチャ: Antigravity CLI × Meta Muse 一本化（X ＋ Threads 両対応）
本システムの標準運用では、**X・Threads 双方の SNS 連携・投稿実行・インサイト取得をすべて Meta 社のパーソナル AI エージェント「Meta Muse」へ一本化**する。また、すでに **Antigravity CLI と Meta Muse が連携済み** であるため、**別途 Gemini API と Meta Muse を連携したり、`GEMINI_API_KEY` や `X_*` API キーを手動設定したりする必要はない**（リサーチ・企画・ドラフト生成・コンプラ自動審査・KPI分析は Antigravity CLI ＋ ローカル Python エンジン ／ Meta Muse で完結する）。

1. **Meta Muse 運用時の媒体別ルール絶対遵守（X ＋ Threads）**:
   - **X（Meta Muse 経由）**:
     - 1日3投稿（朝 `07:30〜08:30` / 昼 `12:00〜12:45` / 夜 `21:00〜23:30`、JST）。
     - **本文への URL 直貼りは Meta Muse 経由の実行でも絶対禁止**。リンク配置は固定ポスト・プロフィール欄・**夜のセールス投稿（1日1回上限）のリプライ欄のみ**（UTM 自動付与 ＋ `#PR` 表記必須）。
   - **Threads（Meta Muse 経由）**:
     - 1日2〜3投稿の会話調・短文改行リライト。
     - 投稿本文への露骨なリンク連投禁止、プロフィール欄へのリンク集約を厳守。
   - **Human-Approval ゲート必須**: X・Threads ともに、`compliance.status == "passed"` かつ Web 管理ダッシュボード等で人間承認済み（`approval.status == "approved"`）の成果物のみ Meta Muse へハンドオフする。
2. **Meta Muse ブリッジ実装（`src/affiliate_ops/publishers/muse_threads_bridge.py`, `muse_mcp_server.py`）**:
   - **`queue` モード（標準デフォルト）**: 承認済み・コンプラ合格済みの投稿・週次インサイト分析依頼・壁打ちプロンプトを、Meta Muse へそのまま渡せる構造化ハンドオフパック（`data/muse_queue.json` および `data/muse_queue/handoff_*.json` / `.md`、`weekly_prompts.md`）として出力し、Web 管理ダッシュボードからワンクリックコピー＆ステータス遷移（`queued` → `handed_to_muse` → `published`）できる。
   - **`mcp` / `webhook` モード（連携拡張）**: Meta Muse（MCP クライアント）から接続できる軽量 JSON-RPC 2.0 MCP サーバー（`list_muse_queue`, `get_muse_prompt_pack`, `mark_threads_published`, `ingest_threads_insights` および SPEC 互換エイリアス `muse.threads.list_approved_queue`, `muse.threads.publish_item`, `muse.threads.report_metrics`）および HMAC-SHA256 署名（`X-Muse-Signature`）付き Webhook インターフェースを提供。

### 7.2 将来の任意オプション（標準運用では設定不要・テスト互換維持）
既存の Python コード内の直接 API アダプターは、既存テスト互換性の維持および将来的に個別 API 自動化へ拡張したい場合の任意オプションとして保持する。通常運用（Antigravity CLI × Meta Muse）では環境変数未設定のままドライラン／オフライン状態で安全に動作する。

- **X API v2 直接接続（任意オプション）**: `src/affiliate_ops/publishers/x_publisher.py`（`POST https://api.x.com/2/tweets`、OAuth 1.0a / Bearer 対応、夜セールスの `reply.in_reply_to_tweet_id` 自動連結、本文 URL 混入のコードレベル拒否）。未設定または `DRY_RUN=true` 時は検証ペイロード生成のみ。
- **Threads 公式 API 2段階コンテナ方式（任意オプション）**: `muse_threads_bridge.py` の `threads_api` モード（Step 1: `POST /{user_id}/threads` → Step 2: `POST /{user_id}/threads_publish`）。未設定または `DRY_RUN=true` 時は検証ログのみ。
- **Gemini API 直接接続（任意オプション）**: `src/affiliate_ops/publishers/gemini_client.py`。Antigravity CLI × Meta Muse 連携済み環境では `GEMINI_API_KEY` 設定不要（未設定時は決定論的オフラインモード `offline_dry_run` で全パイプライン・テストが完走）。利用時でもキーはヘッダ `x-goog-api-key` 送信とし、URL クエリやログへ絶対露出しない。

---

## 8. 5モジュール・パイプライン仕様 & データ契約

全データファイルは UTF-8 JSON とし、`data/` ディレクトリ配下に保存する。

| # | モジュール | 実装ファイル | 主な出力ファイル | 責務 |
| --- | --- | --- | --- | --- |
| 1 | リサーチ | `src/affiliate_ops/research.py` | `data/trends_and_pains.json` | 対象プロファイルの悩みクラスタ・検索インテント・比較軸・よくある誤解・検証ネタを生成 |
| 2 | 企画・ドラフト生成 | `src/affiliate_ops/draft_generator.py` | `data/draft_posts.json` | 黄金比(30/30/20/20)・冒頭フック4型・X(朝昼夜＋夜リプライURL分離)・Threads(会話調リライト)のドラフト生成 |
| 3 | コンプラ自動審査 | `src/affiliate_ops/compliance.py` | `data/approved_posts.json`<br>`data/escalations.json` | `compliance_rules.json`＋`offers_master.json`照合。NG時は**最大2回自動リライト**。未解消または重大違反は**公開ブロック＋人間エスカレーション** |
| 4 | 配信・計測 | `src/affiliate_ops/publisher.py`<br>`src/affiliate_ops/publishers/*`<br>`src/affiliate_ops/utm.py` | `data/publish_log.json`<br>`data/muse_queue.json`<br>`data/muse_queue/*` | UTM自動付与（`?utm_source={x\|threads}&utm_medium=social&utm_campaign=...&utm_content=...`）。Human-Approval承認済かつコンプラ合格のみ配信・Meta Museハンドオフ許可 |
| 5 | 分析・改善ループ | `src/affiliate_ops/analytics.py`<br>`src/affiliate_ops/approval.py`<br>`src/affiliate_ops/pipeline.py`<br>`src/affiliate_ops/cli.py` | `data/kpi_report.json`<br>`data/negotiation_drafts.md`<br>`data/approvals.json`<br>`data/approval_requests.json` | 週次KPI集計・フック×カテゴリ勝ちパターン抽出・改善ウェイト提案・CV閾値達成案件の**特単交渉メール自動起票**・統合CLI |

### 8.1 共通 Post データ契約（`draft_posts.json` / `approved_posts.json`）
```json
{
  "post_id": "20261206_aga_x_night_01",
  "profile": "aga",
  "platform": "x",
  "slot": "night",
  "scheduled_at_jst": "2026-12-06T22:00:00+09:00",
  "golden_ratio_category": "education_funnel_cta",
  "hook_type": "loss_aversion",
  "offer_ids": ["aga_dmm_online", "aga_clinic_for"],
  "is_sales_post": true,
  "body": "（URLを含まない本文。結論ファースト・デメリット併記）",
  "reply_body": "詳細比較はこちら（PR）: https://example.com/aga-guide?utm_source=x&utm_medium=social&utm_campaign=aga_202612&utm_content=20261206_aga_x_night_01_loss_aversion",
  "has_pr_disclosure": true,
  "compliance": {
    "status": "passed",
    "rewrite_count": 0,
    "violations": [],
    "escalated": false
  },
  "approval": {
    "status": "pending",
    "request_id": "APR-20261206-001",
    "decided_by": null,
    "decided_at": null,
    "comment": ""
  }
}
```

### 8.2 コンプラ自動審査の厳格ルール
1. NG検出時: `auto_rewritable == true` かつ `severity != "critical"` の場合、**最大2回まで自動リライト**して再検査する。
2. エスカレーション条件:
   - `severity == "critical"`（医療診断、絶対効果断定、他社誹謗中傷、ステマ欠落等）に該当した場合。
   - 2回の自動リライト後も違反が残存した場合。
   - 対象案件の `sns_policy` に違反（掲載NG案件やNG文言を含む）した場合。
3. 構造ガードレール:
   - X投稿の `body` に `http://` または `https://` が含まれる場合は強制NG（リンクは `reply_body` のみ）。
   - Xの `is_sales_post == true` は **1日1件上限**。2件目以降は自動的に警告/ブロック。
   - 比較・セールス投稿にデメリット/副作用/個人差いずれかの言及がない場合はリライト対象。
4. 配信ゲート:
   - `publisher.py` は `compliance.status == "passed"` **かつ** `approval.status == "approved"` でない投稿を **例外送出/ハードブロック**し、いかなる経路でも送信してはならない。

---

## 9. ガバナンス仕様（Agent-Led / Human-Approval）

### 9.1 30秒判断可能な標準承認リクエストフォーマット
エージェントが人間に判断を求めるすべての承認カード・Markdown出力は以下フォーマットに従う:

```markdown
## [APPROVAL REQUEST] {タスクID}: {タスク名}
- **対象ジャンル / 媒体**: {profile} / {platform}
- **種別**: {post_publish | lp_release | asp_negotiation | compliance_escalation}
- **1行要約**: {何を実行/公開するか}
- **コンプライアンス検査**: {PASS / ESCALATED（リライト回数・検知ルールID）}
- **デメリット・PR表記確認**: {OK / 要確認}
- **想定インパクト / リスク**: {期待効果と注意点}
- **承認後のアクション**: {承認時にシステムが実行する具体処理}
- **判断**: `[Approve]` / `[Request Changes]` / `[Reject]`
```

### 9.2 ハードガードレール（絶対禁止4事項）
1. **機密情報の入力・保持禁止**: 個人情報（氏名・住所・電話番号）、銀行口座、本人確認書類、クレジットカード情報を一切入力・保存・ログ出力しない。
2. **法的・規約同意の自動実行禁止**: ASP登録、SNSアカウント作成、広告提携申請における利用規約・プライバシーポリシーの同意操作をエージェントが代行しない（ドラフト準備のみ行い、実行は人間が行う）。
3. **シークレット平文出力禁止**: パスワード・APIキー・アクセストークン・Webhookシークレットをコード、ログ、承認UI、ボード、Git履歴に平文で出力しない（表示時は先頭/末尾を除くマスク表示のみ）。
4. **違反リスク投稿の自動公開禁止**: コンプライアンス審査未通過・エスカレーション中・人間未承認の投稿を自動公開しない。

---

## 10. KPI目標 & 3フェーズ立ち上げロードマップ

### 10.1 3ヶ月目KPI目標（1アカウントあたり）

| 指標 | 目標レンジ | 備考 |
| --- | --- | --- |
| 月間インプレッション | `300,000〜500,000` | X + Threads 合計 |
| プロフィール遷移率 | `1.0% 以上` | インプ → プロフ訪問 |
| LP遷移率 | `10〜15%` | プロフ訪問 → 比較LP/note |
| ASPクリック率 | `20〜30%` | LP訪問 → ASPリンククリック |
| CVR（成約率） | `5〜10%` | ASPクリック → 予約/初回処方（月 `3〜20件`） |
| 月間売上目安 | `50,000〜300,000円` | 高単価10,000〜25,000円案件中心 |

### 10.2 立ち上げロードマップ
- **Phase 1（Day 1〜7）: 基盤整備・公開準備**
  - リポジトリ・設定マスター・5モジュールパイプライン・比較LP・承認ダッシュボード整備。
  - ASP（A8.net / afb / アクセストレード / レントラックス）登録・案件提携申請（人間実施、ドラフトは `docs/phase1_launch/` 実行キット利用）。
  - X/Threads プロフィール・PR表記・固定ポスト整備、**Antigravity CLI × Meta Muse 一本化運用フロー**（X＋Threads 両対応、個別 API キー・`.env` 設定不要）の疎通確認。
- **Phase 2（Day 8〜21）: 毎日運用・初期データ収集**
  - X 1日3投稿・Threads 1日2〜3投稿を全件 Human-Approval＋コンプラ自動審査経由で Meta Muse へハンドオフして継続。
  - フック4型×黄金比カテゴリ別のインプ・プロフ遷移率を週次集計し、反応の薄い型を改善。
- **Phase 3（Day 22〜90）: CVR最適化・特単交渉・横展開**
  - 比較LPのCTA配置・比較軸・デメリット説明をCVデータに基づき改善。
  - 月間発生/承認見込み件数が一定閾値（目安10件/月〜）を超えた案件に対し、自動起票された特単交渉メールを人間確認のうえ送付。
  - 月商5〜30万円ライン定着後、`hair_removal` 等の第2プロファイル立ち上げを検討。

---

## 11. 標準ディレクトリ構成と実装境界

```text
sns-affiliate-ops/
├── SPEC.md                          # マスター仕様書 (area:infra)
├── AGENTS.md                        # Swarm運用ルール・ガードレール・教訓ログ (area:infra)
├── README.md                        # 導入・クイックスタートガイド (area:infra)
├── .gitignore / .env.example        # Git除外・任意オプション環境変数テンプレート (area:infra)
├── pyproject.toml / requirements.txt# Python 3.11 標準ライブラリ構成定義 (area:infra)
├── config/                          # 共通設定マスターJSON (area:infra)
│   ├── strategy.json                # ジャンルプロファイル・黄金比・スケジュール・KPI
│   ├── offers_master.json           # 高単価ASP案件マスター・SNS規約・NG文言
│   └── compliance_rules.json        # 薬機法/景表法/医療広告GL/ステマ規制辞書
├── scripts/swarm/                   # Playbook準拠 決定論的運用スクリプト (area:infra)
│   ├── __init__.py
│   ├── ready.py                     # 実行可能Issue抽出 (P0>P1>P2)
│   ├── claim.py                     # ファイルロック付き排他Claim
│   ├── complete.py                  # レビュー依頼 (in_review遷移)
│   ├── land.py                      # テスト実行＋done遷移＋直列git commit
│   ├── create_issue.py              # 自動採番Issue起票
│   └── gh_sync.py                   # GitHub Issues同期 (--dry-run対応)
├── issues/                          # Git管理された永続バックログ
│   ├── index.json
│   └── 001_*.md 〜 016_*.md
├── src/
│   ├── affiliate_ops/               # コア5モジュールパイプライン・CLI (area:core)
│   │   ├── models.py                # データクラス・バリデーション
│   │   ├── config_loader.py         # config/*.json & .env ローダー（シークレットマスク付）
│   │   ├── research.py              # Module 1: リサーチ
│   │   ├── compliance.py            # Module 3: コンプラ自動審査・最大2回リライト
│   │   ├── draft_generator.py       # Module 2: 企画・ドラフト生成
│   │   ├── utm.py                   # UTMパラメータ生成・検証
│   │   ├── publisher.py             # Module 4: 承認ゲート・配信統括
│   │   ├── approval.py              # Human-Approval 承認リクエスト＆ハードガードレール
│   │   ├── analytics.py             # Module 5: KPI集計・勝ちパターン・特単交渉起票
│   │   ├── pipeline.py / cli.py     # 統合ランナー＆CLI (`python -m affiliate_ops.cli ...`)
│   │   └── publishers/              # Meta Museブリッジ＆任意APIオプション (area:core)
│   │       ├── muse_threads_bridge.py # Meta Museハンドオフ/Webhook/Threads API
│   │       ├── muse_mcp_server.py   # Meta Muse連携 MCP JSON-RPC 2.0 サーバー
│   │       ├── x_publisher.py       # X API v2 アダプター（任意オプション・本文URL拒否）
│   │       └── gemini_client.py     # Gemini API アダプター（任意オプション・オフライン標準）
│   ├── lp_generator/                # 受け皿比較LP＆note Markdown生成 (area:web-lp)
│   └── web_dashboard/               # Human-Approval Web管理ダッシュボード (area:web-lp)
├── lp_dist/                         # 生成済み静的比較LP・note記事一式 (area:web-lp)
├── docs/
│   ├── phase1_launch/               # Phase 1 立ち上げ実行キット一式 (area:web-lp)
│   └── reviews/                     # 専任レビュアー監査記録 (area:qa)
├── data/                            # パイプライン実行入出力JSON・Meta Museキュー (area:core)
└── tests/                           # unittest テストスイート (area:core / area:web-lp / area:qa)
```

---

## 12. 設計決定ログ (Decision Log)
- **2026-12-06 (v1.0.0)**: Windows PowerShell 5.1 / Python 3.11.9 / Git 2.53.0（Node.js・`gh` CLI なし）環境でゼロ依存かつ再現性高く運用するため、コア・Webダッシュボード・LP生成・Swarmスクリプトのすべてを Python 3.11 標準ライブラリで実装する方針を確定。
- **2026-12-06 (v1.0.0)**: Threads 連携は Meta Muse 経由の安全運用（構造化プロンプトキュー出力＋MCP/Webhookブリッジ）を主軸とし、Threads 公式API 2段階コンテナ方式も同一インターフェースで切替可能とする方針を確定。
- **2026-12-06 (v1.1.0)**: ユーザー方針変更（Issue #15 / #16）により、**X・Threads 双方の SNS 連携・投稿実行をすべて Meta Muse へ一本化**し、すでに Antigravity CLI と Meta Muse が連携済みであるため **Gemini API / X API v2 / Threads API の個別接続設定および `.env` 手動APIキー設定を標準フローから除外（将来の任意オプション位置づけ）** する方針を確定。既存の Python API アダプターはテスト互換維持のため削除せず保持し、X の本文URL直貼り禁止→夜セールスのみリプライ欄UTMおよび Threads のプロフ誘導ルールは Meta Muse 運用でも絶対遵守とする。
