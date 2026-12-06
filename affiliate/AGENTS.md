# AGENTS.md — Swarm チーム運用ルール & エンジニアリング規約

本リポジトリは **`kazunori279/agy-swarm-playbook`** のベストプラクティスに完全準拠してマルチエージェント開発・運用を行う。参加するすべてのワーカー・レビュアー・コーディネーターは本ドキュメントを遵守すること。

---

## 1. Swarm Playbook コア原則

1. **State lives outside the board（状態はボードの外に置く）**
   - タスクの進捗・担当・依存関係・レビュー結果はメッセージボードの会話だけに留めず、必ず Git 管理された `issues/index.json` および `issues/*.md` に永続化する。
   - ボードは通知・調整・ハンドオフの場であり、単一の真実（Single Source of Truth）はリポジトリ内の `SPEC.md` と `issues/` である。
2. **Code for mechanics, models for judgment（機械的処理はコード、判断はモデル）**
   - 実行可能 Issue の抽出、排他ロック付き Claim、状態遷移、テストゲート、直列 Git コミット、Issue 採番は必ず `scripts/swarm/*.py` を実行する。JSON や Markdown のステータスを手編集して整合性を壊してはならない。
3. **Dedicated Reviewer（専任レビュアーによる検証とマージ）**
   - 実装者本人は自分の Issue を `done` にしてはならない（自己 `land.py` 禁止）。
   - 実装完了後は `complete.py` で `in_review` へ遷移し、専任レビュアー（`area:qa` 等）がテスト・仕様準拠・ガードレールを検証したうえで `land.py` を実行する。
4. **Separate finding from fixing（発見と修正を分離する）**
   - レビュアー／QA は不具合や仕様逸脱を発見しても、勝手に別エリアの実装ファイルを書き換えない。
   - `scripts/swarm/create_issue.py` で再現手順・期待動作付きの Issue を起票するか、担当エリアのワーカーへ明確に差し戻す。
5. **Write decisions into SPEC.md, incidents into AGENTS.md**
   - 仕様変更・データ契約変更・設計合意は必ず `SPEC.md` の該当章および「設計決定ログ」に追記する。
   - 環境トラップ・バグ原因・再発防止策は本ファイル末尾の「インシデント＆教訓ログ」に追記し、チーム全体の知識にする。

---

## 2. 標準ワークフロー（決定論的コマンド）

すべてのコマンドはリポジトリルート（`sns-affiliate-ops`）から実行する。

```powershell
# 1. 着手可能な Issue を優先度順 (P0 > P1 > P2) に確認
python scripts/swarm/ready.py
python scripts/swarm/ready.py --area area:core --format json

# 2. ファイルロック付きで排他 Claim（status: open -> in_progress）
python scripts/swarm/claim.py 2 core-dev

# 3. 実装・単体テスト完了後、レビュー待ちへ遷移（status: in_progress -> in_review）
python scripts/swarm/complete.py 2 core-dev --summary "データモデル・設定ローダー・リサーチモジュール実装、単体テスト12件合格"

# 4. 【専任レビュアーのみ】テスト実行＋承認＋done遷移＋直列git commit
python scripts/swarm/land.py 2 --reviewer qa-reviewer

# 5. QA/レビュアーによる不具合・追加タスクの自動採番起票
python scripts/swarm/create_issue.py --title "X本文URLチェックのエッジケース修正" --priority P1 --owner area:core --body "再現条件..." --blocked-by 3

# 6. （任意）GitHub Issues 同期（gh CLI未導入環境では --dry-run で確認）
python scripts/swarm/gh_sync.py --dry-run
```

---

## 3. ファイル所有境界（競合防止ルール）

2つのエージェントが同一ファイルを同時編集してはならない。自分の担当エリア外のファイル変更が必要な場合は、所有エリア担当者へ依頼するか Issue を起票する。

| エリアラベル | 担当範囲（所有ファイル・ディレクトリ） | 禁止事項 |
| --- | --- | --- |
| `area:infra` | `SPEC.md`, `AGENTS.md`, `README.md`, `.gitignore`, `.env.example`, `pyproject.toml`, `requirements.txt`, `config/*`, `scripts/swarm/*`, `issues/*`（初期構築・起票） | `src/`・`lp_dist/`・`docs/phase1_launch/` の実装に踏み込まない |
| `area:core` | `src/affiliate_ops/*`, `data/*`, `tests/__init__.py`, `tests/test_core_*.py` | `src/lp_generator/`・`src/web_dashboard/`・`docs/phase1_launch/`・`scripts/swarm/` を書き換えない |
| `area:web-lp` | `lp-launch`: `src/lp_generator/*`, `lp_dist/*`, `docs/phase1_launch/*`, `tests/test_lp_generator.py`<br>`web-dashboard`: `src/web_dashboard/*`, `tests/test_web_dashboard.py` | `src/affiliate_ops/` のロジックを直接変更しない（データ契約に従い連携する） |
| `area:qa` | レビュー・監査・`docs/reviews/*`・`tests/test_e2e_*.py`・`create_issue.py` 起票・`land.py` 承認コミット | 発見した不具合を他エリアの `src/` に直接修正適用しない（Separate finding from fixing） |

> **共有状態の例外**: `issues/index.json` および `issues/*.md` は全メンバーが **`scripts/swarm/*.py` を経由してのみ** 更新する（ロック保護されているため安全）。

---

## 4. 技術制約・コーディング規約

1. **Python 3.11 標準ライブラリ優先**:
   - 本環境は Windows PowerShell 5.1 / Python 3.11.9 / Git 2.53.0（Node.js・`gh` CLI 未導入）。外部 pip パッケージや Node.js に依存せず、`python -m unittest discover -s tests` が即座に通ること。
2. **UTF-8 の徹底（Windows 罠対策）**:
   - すべてのテキストファイル読み書きに `encoding="utf-8"` を明示する。
   - JSON出力は `ensure_ascii=False, indent=2` を標準とする。
   - PowerShell 5.1 出力時の文字化けを防ぐため、CLIスクリプト冒頭で `sys.stdout.reconfigure(encoding="utf-8", errors="replace")` を安全に呼び出す。
3. **テスト必須**:
   - すべての機能 Issue は `tests/` 配下に `unittest` ベースのテストを追加し、`python -m unittest discover -s tests` 全合格を完了条件とする。
   - テストはネットワーク接続や実APIキーなしで 100% 決定論的に成功すること（外部APIはドライランまたはモック）。
4. **シークレット保護と外部連携前提（Antigravity CLI × Meta Muse 一本化）**:
   - 標準運用では **X・Threads 双方の SNS 連携・投稿実行を Meta Muse に一本化** し、すでに連携済みの Antigravity CLI × Meta Muse 構成で運用するため、**`.env` の作成や `GEMINI_API_KEY`・`X_*`・`THREADS_*` の手動設定は不要**である。既存の直接 API アダプターはテスト互換維持および将来の任意オプションとして保持する。
   - 任意オプションで `.env` を使用する場合でも `.env` を絶対にコミットしない。APIキー・トークン・パスワード等を `print`, `logging`, 例外メッセージ, JSON出力, Webダッシュボード表示に含めない（完全マスク表示のみ許可）。

---

## 5. ハードガードレール（絶対遵守・例外なし）

すべてのエージェントおよび実装コードは以下4項目を絶対禁止とする:
1. **機密情報の入力・保持禁止**: 個人情報・銀行口座・本人確認書類・決済情報を扱わない・保存しない。
2. **法的同意の自動代行禁止**: ASP・SNS・広告サービスの利用規約同意や契約締結を自動実行しない。
3. **シークレット平文出力禁止**: パスワード・APIキー・トークンを一切平文出力しない。
4. **違反リスク／未承認投稿の自動公開禁止**: コンプラ未合格（`compliance.status != "passed"`）または人間未承認（`approval.status != "approved"`）の投稿を外部配信してはならない。

---

## 6. コミュニケーション規約（Swarm ボード）

- 挨拶・単なる「了解しました」投稿は禁止（待機中エージェントを起こしトークンを浪費するため）。
- `@name` は次に動く相手への呼び出しベルとしてのみ使う。中間ハンドオフで `@coordinator` を CC しない。
- 作業完了の最終報告は `@coordinator [done] <要約>` の形式で、作成ファイルと検証結果（コマンドと結果）を簡潔に記載する。

---

## 7. インシデント＆教訓ログ (Incidents & Lessons Learned)

障害・環境制約・再発防止策が発生した場合は、以下に日付・事象・対策を追記すること。

- **2026-12-06 | Windows PowerShell 5.1 構文制約**: PowerShell 5.1 では `&&` / `||` が使えない。コマンド連結は `;` と `$LASTEXITCODE` チェック、または個別実行を使うこと。
- **2026-12-06 | Git グローバルユーザー未設定**: 初期環境では `git config --global user.name / user.email` が未設定の場合がある。リポジトリローカルに `user.name` / `user.email` および `core.quotepath false` を設定済み（`land.py` 実行前にローカル設定の存在を担保すること）。
- **2026-12-06 | Windows コンソールエンコーディング**: PowerShell 5.1 の既定エンコーディング（CP932）で日本語出力やファイル読み込みが失敗しやすいため、すべての Python スクリプトで `encoding="utf-8"` と `sys.stdout.reconfigure(encoding="utf-8", errors="replace")` を標準化する。
- **2026-12-06 | Windows `cmd.exe /c ""` 空コマンド抜け穴（#5 レビュー指摘）**: Windows では空のシェルコマンド文字列を `subprocess.run(..., shell=True)` へ渡すと exit 0 で成功する。`land.py` では `--test-cmd` の空白・空文字を事前拒否し、`git commit`／シークレット検査失敗時は `issues/index.json` と `issues/*.md` を元状態へロールバックする設計を必須とした。
