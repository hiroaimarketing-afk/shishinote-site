# sns-affiliate-ops

**X・Threads × 高単価ASPアフィリエイト自動運用基盤（Antigravity CLI × Meta Muse 一本化 / Agent-Led・Human-Approval）**

30〜45歳男性の「外見・老化の悩み（初期デフォルト: AGA治療特化、設定切替でメンズ医療脱毛・メンズ美容D2C対応）」を論理的・検証ベースで解決し、高単価ASPアフィリエイトで安定収益を創出するための統合リポジトリです。  
**Antigravity CLI × Meta Muse 連携前提（X・Threads ともに SNS 投稿・運用は Meta Muse へ一本化、個別 API キーや `.env` 設定不要）** に加え、薬機法・景品表示法・医療広告ガイドライン・ステマ規制の自動審査ガードレール、30秒判断可能な Human-Approval Web 管理ダッシュボード、受け皿比較 LP／note 生成、および `kazunori279/agy-swarm-playbook` 準拠の Swarm 運用スクリプト群を備えています。

---

## 特長

- **ゼロ外部依存（Python 3.11 標準ライブラリ完結）**: Windows PowerShell 5.1 / Python 3.11 / Git のみで動作（Node.js・`gh` CLI・外部 pip パッケージ不要）。
- **Antigravity CLI × Meta Muse 一本化（`.env` の個別 API キー設定不要）**:
  - X・Threads の投稿実行・インサイト分析はすべて **Meta Muse** 経由で運用（構造化ハンドオフパック・Webダッシュボードワンクリックコピー・MCP JSON-RPC 2.0 サーバー対応）。
  - Antigravity CLI と Meta Muse が連携済みのため、`GEMINI_API_KEY` や X API v2 / Threads API の個別接続設定なしでそのまま運用可能（既存コード内の各 API アダプターはテスト互換維持および将来の任意オプションとして保持）。
- **厳格なコンプライアンス自動審査**: 薬機法・景表法・医療広告GL・ステマ規制および案件別 SNS 規約を自動チェック。NG時は最大2回自動リライト、未解消・重大違反は公開ブロック＋人間エスカレーション。
- **媒体別ルールの絶対遵守（Meta Muse 運用でも適用）**:
  - **X**: 1日3投稿（朝・昼・夜）、**本文直貼りリンク禁止**（固定ポスト・プロフ・夜セールス投稿のリプライ欄のみ・1日1回上限・UTM＋`#PR`付与）。
  - **Threads**: 1日2〜3投稿の会話調・短文改行リライト、投稿本文への露骨なリンク連投禁止・プロフィール欄集約。
- **Human-Approval ガバナンス**: コンプラ合格＋人間承認済みの投稿のみ配信・ハンドオフ可能。
- **Swarm Playbook 準拠**: `issues/` と `scripts/swarm/` により、状態管理・排他 Claim・専任レビュー・テストゲート付き直列コミットを決定論的に実行。

---

## ディレクトリ構成

| パス | 役割 |
| --- | --- |
| [SPEC.md](SPEC.md) | マスター仕様書（ビジネス要件・コンプラ基準・Antigravity CLI × Meta Muse 一本化構成・データ契約・KPI） |
| [AGENTS.md](AGENTS.md) | Swarm チーム運用ルール・所有境界・ハードガードレール・教訓ログ |
| `.env.example` | 任意オプション用環境変数テンプレート（標準の Antigravity CLI × Meta Muse 運用では設定不要） |
| `config/` | `strategy.json`（戦略/ジャンル設定）、`offers_master.json`（案件マスター）、`compliance_rules.json`（法規NG辞書） |
| `scripts/swarm/` | `ready.py`, `claim.py`, `complete.py`, `land.py`, `create_issue.py`, `gh_sync.py` |
| `issues/` | Git 管理バックログ（`index.json` および `001_*.md`〜） |
| `src/affiliate_ops/` | コア5モジュールパイプライン・コンプラ審査・承認エンジン・Meta Muse ブリッジ/MCP・統合 CLI（任意オプションの X/Gemini API アダプター含む） |
| `src/lp_generator/` | 受け皿比較 LP（静的 HTML/CSS/JS）＆ note 用 Markdown ジェネレーター |
| `src/web_dashboard/` | Human-Approval Web 管理ダッシュボード（30秒承認 UI・コンプラ監視・Meta Muse パネル・KPI・API 診断・Issue ビュー） |
| `lp_dist/` | 生成済み静的比較 LP（`aga`, `hair_removal`, `skincare_d2c`, ポータル）および note 記事 |
| `docs/phase1_launch/` | Phase 1 立ち上げ実行キット一式（ASP 登録・SNS プロフ・Meta Muse 統合運用ガイド・任意 API 参考手順） |
| `docs/reviews/` | 専任レビュアーによる Issue 別監査記録 |
| `data/` | パイプライン実行入出力 JSON・承認キュー・Meta Muse ハンドオフパック・KPI レポート |
| `tests/` | `unittest` テストスイート（単体・結合・E2E・コンプラ/セキュリティ監査） |

---

## クイックスタート（Windows PowerShell 5.1）

> **`.env` 設定は原則不要です**: すでに Antigravity CLI と Meta Muse が連携済みの環境では、API キーの手動設定や `.env` 作成を行わずにそのまま全機能（生成・コンプラ審査・比較 LP 生成・Web 管理ダッシュボード・Meta Muse ハンドオフ）を運用できます。将来的に X API v2 や Gemini API へ直接接続したい場合のみ `.env.example` を `.env` へコピーしてください（`.env` は `.gitignore` 対象、コミット厳禁）。

### 1. リポジトリディレクトリへ移動
```powershell
cd C:\Users\hiro0\.gemini\antigravity\scratch\sns-affiliate-ops
```

### 2. 全パイプライン実行（リサーチ→ドラフト→コンプラ審査→承認キュー＆Meta Muse 出力→KPI分析）
```powershell
$env:PYTHONPATH = "src"
python -m affiliate_ops.cli run-all --profile aga --days 3 --dry-run
```

### 3. 受け皿比較 LP・note 記事のビルド
```powershell
$env:PYTHONPATH = "src"
python -m lp_generator.build --all
```

### 4. Human-Approval Web 管理ダッシュボード起動（30秒承認・Meta Muse コピー）
```powershell
$env:PYTHONPATH = "src"
python -m web_dashboard.server --host 127.0.0.1 --port 8765
# ブラウザで http://127.0.0.1:8765 を開く
```

### 5. 全テストスイート実行 & Swarm バックログ操作
```powershell
# 全単体・結合・E2E テスト実行
python -m unittest discover -s tests -v

# Swarm バックログ確認・操作
python scripts/swarm/ready.py
python scripts/swarm/ready.py --all
python scripts/swarm/gh_sync.py --dry-run
```

---

## コンプライアンス・免責事項

- `config/offers_master.json` に含まれるクリニック料金・報酬単価・成果条件はシステム設計・検証用の参考プレースホルダーです。実際の公開・運用前に必ず各クリニック公式サイトおよび各 ASP 管理画面で最新条件・SNS 掲載規約を確認してください。
- エージェントによる利用規約への自動同意、個人・口座情報の保存、シークレット平文出力、および未承認・コンプラ違反リスクのある投稿の自動公開はシステム上厳格に禁止されています。
