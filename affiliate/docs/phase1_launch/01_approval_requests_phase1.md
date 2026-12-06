# Phase 1 承認リクエスト一式（30秒 Human-Approval フォーマット）

> **運用ガードレール・コンプラ基準**: 本承認ゲートは `SPEC.md` セクション 9（Agent-Led / Human-Approval）に準拠しています。すべての公開物には **「プロモーション（PR）を含みます」** を明記し、**デメリット・副作用リスク・個人差・公式サイト最新確認** を併記します。個人情報・口座情報入力および規約同意は必ず人間が手動で実施します。

以下の6件を上から順に確認し、各リクエスト末尾の `[Approve]` / `[Request Changes]` / `[Reject]` を判断してください（1件あたり確認目安：30秒）。

---

## [APPROVAL REQUEST] P1-001: 立ち上げメインジャンル決定（AGA治療特化デフォルト／設定切替構造）
- **対象ジャンル / 媒体**: `aga`（初期デフォルト、設定切替で `hair_removal`・`skincare_d2c` 対応） / X・Threads（Meta Muse 統合運用）・比較LP・note
- **種別**: `strategy_decision`
- **1行要約**: 「1アカウント＝1メインジャンル」原則に基づき、初期立ち上げをオンラインAGAクリニック比較特化（`active_profile: "aga"`）で開始する。
- **コンプライアンス検査**: PASS（`config/strategy.json` / `config/offers_master.json` 整合済・物販除外確認済）
- **デメリット・PR表記確認**: OK（自由診療・副作用リスク・初期脱毛・個人差・PR表記を全テンプレートへ組込済）
- **想定インパクト / リスク**:
  - 期待効果：単価目安 10,000〜25,000円（参考・要ASP確認）の高単価案件へ集中でき、30〜45歳男性の検索・相談ニーズと合致。
  - 注意点：医療広告ガイドライン・薬機法の審査が厳格な領域のため、コンプラ自動審査＋人間承認を全件必須とする。
- **承認後のアクション**: `config/strategy.json` の `active_profile: "aga"` を維持したまま、Phase 1 のASP登録・SNSプロフィール・比較LP公開を実行する。
- **人間操作ガイド**: 方針に異議がなければ Approve。医療脱毛（`hair_removal`）から開始したい場合は `Request Changes` でプロファイル切替を指示。
- **判断**: `[Approve]` / `[Request Changes]` / `[Reject]`

---

## [APPROVAL REQUEST] P1-002: 高単価ASPアカウント登録（A8.net / afb / アクセストレード / レントラックス）
- **対象ジャンル / 媒体**: `aga` / ASP 4社（高単価医療・美容リード案件）
- **種別**: `asp_registration`
- **1行要約**: 比較LP公開後、`02_asp_registration_pack.md` のサイト説明文・カテゴリ選定案を用いて主要ASPへの媒体登録を人間が手動実施する。
- **コンプライアンス検査**: PASS（薬機法・景表法・ステマ規制遵守方針をサイト紹介文に明記済・Amazon/楽天物販非扱い）
- **デメリット・PR表記確認**: OK（比較LP・SNSプロフ双方のPR表記およびデメリット併記方針を登録文へ反映済）
- **想定インパクト / リスク**:
  - 期待効果：オンラインAGA主要5案件を複数ASPで比較でき、条件の良いASP選定や将来の特別単価（特単）交渉基盤が整う。
  - 注意点：氏名・住所・銀行口座・本人確認・2FA・利用規約同意はハードガードレール上、エージェント代行不可（人間手動入力必須）。
- **承認後のアクション**: 人間が `02_asp_registration_pack.md` のコピペ文面を使い各ASP登録フォームへ入力・審査提出する。
- **人間操作ガイド**: 比較LP公開URLを用意したうえで、各ASP公式サイトから本人情報・口座情報・規約同意を直接入力する（目安15分）。
- **判断**: `[Approve]` / `[Request Changes]` / `[Reject]`

---

## [APPROVAL REQUEST] P1-003: X / Threads 専門アカウント開設・プロフィール設定・固定ポスト公開
- **対象ジャンル / 媒体**: `aga` / X・Threads（Meta Muse 一本化対象）
- **種別**: `sns_account_setup`
- **1行要約**: 「30代の検証オタク先輩」ペルソナに基づき、`03_sns_profiles_and_pinned_posts.md` のプロフィール案と固定ポストを公開する。
- **コンプライアンス検査**: PASS（NG表現ゼロ・過度な絵文字ゼロ・X通常本文URL直貼り禁止ルール準拠）
- **デメリット・PR表記確認**: OK（全パターンに「プロモーション（PR）を含みます」およびデメリット・個人差への言及あり）
- **想定インパクト / リスク**:
  - 期待効果：Xは論理比較層、Threadsは共感拡散層として役割分担し、プロフィール・固定ポストから受け皿比較LPへ自然誘導できる。
  - 注意点：アカウント作成・電話番号認証・2FA・利用規約同意は必ず人間が手動実施する。
- **承認後のアクション**: 人間が X / Threads アカウントを作成し、採用したプロフィール文（パターンA/B/Cから1つ）と固定ポストを設定する。
- **人間操作ガイド**: `03_sns_profiles_and_pinned_posts.md` から1パターンを選び、公開LP URL（UTM付き）を差し替えて設定する（目安10分）。
- **判断**: `[Approve]` / `[Request Changes]` / `[Reject]`

---

## [APPROVAL REQUEST] P1-004: AGA高単価案件トップ5への提携申請・最新公式条件の一次確認
- **対象ジャンル / 媒体**: `aga` / DMMオンラインクリニック・クリニックフォア・レバクリ・AGAヘアクリニック・ゴリラクリニック（AGA）
- **種別**: `offer_application`
- **1行要約**: `04_offer_application_templates.md` の選定理由・提携申請メッセージ案を使い、AGA主要5案件へ提携申請する。
- **コンプライアンス検査**: PASS（案件別 `sns_policy` 確認前提・LP経由必須フラグ遵守・個別NG文言照合設定済）
- **デメリット・PR表記確認**: OK（全5案件について強み・デメリット・副作用リスク・合わない人の特徴を整理済）
- **想定インパクト / リスク**:
  - 期待効果：オンライン完結型・対面併用型・男性専門対面型を網羅でき、読者の悩み別に適切な比較軸を提示できる。
  - 注意点：成果条件（無料診療予約／初回処方等）・リスティング禁止・SNS掲載可否・最新料金は必ずASP管理画面と各公式サイトで人間が一次確認する。
- **承認後のアクション**: 提携承認後、`config/offers_master.json` の `affiliate_url_placeholder` と料金目安を最新公式情報へ更新し、LPを再生成する。
- **人間操作ガイド**: ASP審査通過後、各案件詳細ページの禁止事項を読み、`04_offer_application_templates.md` の申請文で提携申請する（目安10分）。
- **判断**: `[Approve]` / `[Request Changes]` / `[Reject]`

---

## [APPROVAL REQUEST] P1-005: 受け皿比較LP静的サイト（`lp_dist/`）および note 比較記事の公開
- **対象ジャンル / 媒体**: `aga`（＋ポータル・切替プロファイル） / 静的比較LP（Cloudflare Pages等）・note
- **種別**: `lp_release`
- **1行要約**: `lp_generator.build` で生成した `lp_dist/` 静的比較LPと `lp_dist/aga/note_article.md` を公開し、SNSからの受け皿を確立する。
- **コンプライアンス検査**: PASS（`tests/test_lp_generator.py` セルフコンプラ監査・XSS/UTM検証 全件合格）
- **デメリット・PR表記確認**: OK（ファーストビュー最上部に「本ページはプロモーション（PR）を含みます」・比較表注記・自由診療/副作用/初期脱毛/FAQ完備）
- **想定インパクト / リスク**:
  - 期待効果：X・Threadsから流入した `?utm_source=...&utm_medium=...&utm_campaign=...&utm_content=...` を全CTAリンクへ安全に引き継ぎ、計測可能な3ステップファネルが完成する。
  - 注意点：公開前にプレースホルダーURL（`https://example.com/asp/placeholder/...`）を実際の提携済みASPリンクへ差し替え、最新料金を公式確認すること。
- **承認後のアクション**: 人間が `lp_dist/` を静的ホスティングへデプロイし、`note_article.md` を note へ公開する。
- **人間操作ガイド**: 提携リンク反映後に `python -m lp_generator.build --all` を再実行し、本番URLの動作確認（UTM付与含む）を行う（目安10分）。
- **判断**: `[Approve]` / `[Request Changes]` / `[Reject]`

---

## [APPROVAL REQUEST] P1-006: Antigravity CLI × Meta Muse 統合運用（X ＋ Threads 一本化・APIキー不要構成）の立ち上げ確認
- **対象ジャンル / 媒体**: `aga` / Antigravity CLI・Meta Muse（X ＋ Threads 両対応）・Web管理ダッシュボード
- **種別**: `integration_setup`
- **1行要約**: X も Threads もすべて Meta Muse に任せる一本化構成を採用し、すでに連携済みの Antigravity CLI ＋ ローカル Python エンジン ＋ Web管理ダッシュボードで `.env` APIキー設定不要のまま安全運用を開始する。
- **コンプライアンス検査**: PASS（シークレット平文非露出・未承認投稿ハードブロック・X本文URL直貼り禁止＆夜リプライUTM分離・Threadsプロフ誘導をプロンプト＆コード双方で担保済）
- **デメリット・PR表記確認**: OK（Meta Muse の X用・Threads用実行プロンプト双方に PR 表記・デメリット/副作用/個人差併記ルールを組込済）
- **想定インパクト / リスク**:
  - 期待効果：X API v2 や Gemini API キーの取得・課金管理・ローテーション負担をゼロにし、Antigravity CLI × Meta Muse 連携だけで最短立ち上げと安全な人間確認運用を実現できる。
  - 注意点：Meta Muse 経由であっても「未承認投稿の自動公開禁止」「X通常本文URL直貼り禁止（夜セールス1日1回のみリプライ欄へUTM＋`#PR`）」「Threadsプロフ誘導集約」のルールを必ず維持すること。
- **承認後のアクション**: `05_meta_muse_threads_guide.md` の手順に従い、Meta Muse へ X ＋ Threads 統合システムプロンプトを登録し、Web管理ダッシュボードからの承認済みキュー流し込みテストを実施する（`06_x_gemini_api_setup.md` は将来の任意オプションとして温存）。
- **人間操作ガイド**: `05_meta_muse_threads_guide.md` の初回システムプロンプトを Meta Muse へ設定し、`python -m affiliate_ops.cli run-all` と `python -m web_dashboard.server --host 127.0.0.1 --port 8765` で承認〜Muse流し込みの1サイクルを確認する（目安10分）。
- **判断**: `[Approve]` / `[Request Changes]` / `[Reject]`
