# Phase 1 立ち上げ実行キット（Antigravity CLI × Meta Muse 一本化構成）

> **運用ガードレール・コンプラ基準**: 本キットを用いた公開物（X/Threadsプロフィール・固定ポスト・比較LP・note記事）には、景品表示法（ステマ規制）に基づき必ず **「プロモーション（PR）を含みます」** を明記してください。また、薬機法・医療広告ガイドラインに基づき、効果や使用感には **個人差** があること、**デメリット・副作用リスク**、自由診療である旨、および最新料金・条件は必ず **公式サイト** で確認する旨を併記してください。

> **【標準運用方針：Antigravity CLI × Meta Muse 一本化】**
> 本システムでは、**X・Threads 双方の SNS 投稿実行およびインサイト分析をすべて Meta Muse へ一本化**して運用します。すでに **Antigravity CLI と Meta Muse が連携済み**の前提であるため、**別途 Gemini API と Muse を連携したり、`GEMINI_API_KEY` や X API v2 キーを `.env` へ手動設定したりする必要はありません**（`.env` 設定なしですぐ運用開始可能です）。

本ディレクトリは、`SPEC.md` セクション 10.2 の **Phase 1（Day 1〜7）** を、人間が **30〜60分** で安全かつ確実に承認・開設・Meta Muse 統合運用開始まで完了するための実行パッケージです。

---

## ハードガードレール（絶対禁止4事項）

本システムのエージェントおよび運用スクリプトは、以下4事項を厳格に禁止しています。該当操作は必ず人間が直接ブラウザ等で実施してください。

1. **機密情報の入力・保持禁止**: 個人情報（氏名・住所・電話番号・生年月日）、銀行口座情報、本人確認書類、クレジットカード情報をエージェントへ渡さず、リポジトリにも保存しない。
2. **法的・規約同意の自動代行禁止**: ASP登録、SNSアカウント開設、案件提携申請、各種利用規約同意のクリック操作は必ず人間が内容を確認して実行する。
3. **シークレット平文出力禁止**: パスワード・APIキー・アクセストークン・Webhookシークレットをチャット、ドキュメント、ログ、Gitコミットへ一切平文記載しない。
4. **違反リスク・未承認投稿の自動公開禁止**: コンプライアンス自動審査（`passed`）および人間承認（`approved`）の両方を満たさない投稿は絶対に外部公開しない。

---

## パッケージ構成と実行順（目安：合計 40〜55分）

| 順番 | ファイル | 主な用途 | 人間作業目安 |
| --- | --- | --- | --- |
| 1 | [01_approval_requests_phase1.md](01_approval_requests_phase1.md) | 30秒承認フォーマットによる Phase 1 意思決定ゲート（6件） | 約5分 |
| 2 | [02_asp_registration_pack.md](02_asp_registration_pack.md) | A8.net / afb / アクセストレード / レントラックス登録用説明文・カテゴリ・手順 | 約15分 |
| 3 | [03_sns_profiles_and_pinned_posts.md](03_sns_profiles_and_pinned_posts.md) | X / Threads プロフィール3案（PR表記込）・固定ポスト・トーン指針 | 約10分 |
| 4 | [04_offer_application_templates.md](04_offer_application_templates.md) | AGA高単価案件トップ5選定理由＆審査通過用提携申請メッセージ | 約10分 |
| 5 | [05_meta_muse_threads_guide.md](05_meta_muse_threads_guide.md) | **Meta Muse 統合運用ガイド（X ＋ Threads 両対応・Antigravity CLI 連携前提）** | 約10分 |
| 6 | [06_x_gemini_api_setup.md](06_x_gemini_api_setup.md) | **【原則不要・任意オプション】** 将来直接API自動化へ切り替える場合の X API v2 / Gemini API 参考設定手順 | 0分（原則不要） |

---

## Day 1〜Day 7 立ち上げチェックリスト（Windows PowerShell 5.1）

### Day 1（基盤確認・方針承認）
- [ ] `01_approval_requests_phase1.md` の6件の承認リクエストを確認し、立ち上げジャンル（初期デフォルト：`aga`）および Antigravity CLI × Meta Muse 一本化構成を承認する。
- [ ] リポジトリディレクトリへ移動し、受け皿比較LP・note記事を生成して PR表記・デメリット・副作用・自由診療注記を確認する（`.env` 設定不要）：
  ```powershell
  cd C:\Users\hiro0\.gemini\antigravity\scratch\sns-affiliate-ops
  $env:PYTHONPATH = "src"
  python -m lp_generator.build --all
  ```
- [ ] 生成された `lp_dist/aga/index.html` と `lp_dist/aga/note_article.md` をブラウザ・エディタで目視確認する。

### Day 2〜3（受け皿公開・ASP登録）
- [ ] `lp_dist/` を静的ホスティング（Cloudflare Pages / Netlify / GitHub Pages 等）へ公開し、公開URLを控える。
- [ ] `lp_dist/aga/note_article.md` を note に下書き貼り付けし、最新公式料金・PR表記を確認のうえ公開する。
- [ ] `02_asp_registration_pack.md` のドラフトを使い、A8.net / afb / アクセストレード（および準備完了後にレントラックス）へ人間手動で登録する。

### Day 4〜5（SNS開設・案件提携申請）
- [ ] `03_sns_profiles_and_pinned_posts.md` から X / Threads のプロフィール案と固定ポストを選定し、アカウント開設・設定（すべて人間手動操作・2FA有効化）。
- [ ] プロフィール欄および X 固定ポストに公開済み比較LP URL（UTM付き）と「プロモーション（PR）を含みます」を設置する。
- [ ] `04_offer_application_templates.md` を使い、AGA主要5案件へ提携申請し、承認後に `config/offers_master.json` の `affiliate_url_placeholder` と料金目安を最新公式値へ差し替えて LP を再生成する。

### Day 6〜7（Antigravity CLI × Meta Muse 統合運用テスト）
- [ ] `05_meta_muse_threads_guide.md` に従い、Meta Muse へ X ＋ Threads 統合システムプロンプトを設定する（X API / Gemini API / `.env` の手動設定は不要）。
- [ ] ローカルパイプラインのドラフト生成・コンプラ審査と Web管理ダッシュボードを起動し、承認済みキューを Meta Muse 経由で X・Threads へ流し込むテストを完了する：
  ```powershell
  cd C:\Users\hiro0\.gemini\antigravity\scratch\sns-affiliate-ops
  $env:PYTHONPATH = "src"
  python -m affiliate_ops.cli run-all
  python -m web_dashboard.server --host 127.0.0.1 --port 8765
  ```
- [ ] 全テストスイート合格を確認し、Phase 2（毎日運用・Human-Approval 30秒承認サイクル）へ移行する：
  ```powershell
  cd C:\Users\hiro0\.gemini\antigravity\scratch\sns-affiliate-ops
  python -m unittest discover -s tests -v
  ```
