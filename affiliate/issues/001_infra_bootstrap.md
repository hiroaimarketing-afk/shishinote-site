# #001 リポジトリ・SPEC.md・AGENTS.md・Playbookスクリプト・設定マスター整備

- **ID**: `#001`
- **Status**: `done`
- **Priority**: `P0`
- **Claimed By**: `ops-infra`
- **Labels**: `P0`, `area:infra`, `claimed:ops-infra`, `status:done`
- **Blocked By**: None
- **Created By**: `ops-infra`
- **Updated At**: `2026-12-06T10:02:42Z`

## Description

`kazunori279/agy-swarm-playbook` 準拠のプロジェクト基盤を構築し、後続の `area:core` / `area:web-lp` / `area:qa` ワーカーが安全かつ並列に実装できる単一の真実（SPEC・AGENTS・共通JSON設定・Swarmスクリプト・初期バックログ）を整備する。

## Deliverables

- `git init -b main` によるリポジトリ初期化
- `SPEC.md`, `AGENTS.md`, `README.md`
- `.gitignore`, `.env.example`, `pyproject.toml`, `requirements.txt`
- `config/strategy.json`, `config/offers_master.json`, `config/compliance_rules.json`
- `scripts/swarm/` (`__init__.py`, `ready.py`, `claim.py`, `complete.py`, `land.py`, `create_issue.py`, `gh_sync.py`)
- `issues/index.json` および `001_*.md` 〜 `012_*.md`

## Acceptance Criteria

- [ ] Python 3.11 標準ライブラリのみで `ready.py`, `claim.py`, `complete.py`, `land.py`, `create_issue.py`, `gh_sync.py --dry-run` が Windows PowerShell 5.1 上で正常動作すること
- [ ] `config/*.json` 3ファイルがすべて UTF-8 有効 JSON かつ正規表現ルールがコンパイル可能であること
- [ ] Issue `#1` が `claim.py` → `complete.py` により `in_review` となり、初期コミットが作成されていること

## Activity Log
- `2026-12-06T09:55:00Z` **CREATED** by `ops-infra`
- `2026-12-06T09:55:40Z` **CLAIMED** by `ops-infra` (`status: in_progress`)
- `2026-12-06T09:55:41Z` **COMPLETED -> IN_REVIEW** by `ops-infra`
  - Summary: git init(main)、SPEC.md、AGENTS.md、README.md、.gitignore/.env.example/pyproject.toml/requirements.txt、config 3種JSON(50正規表現検証済)、scripts/swarm 7本(12項目の排他/遷移/テストゲート/gh_sync検証済)、初期バックログIssues #1-#12を整備完了。
- `2026-12-06T10:02:42Z` **APPROVED & LANDED** by `reviewer` (`status: done`)
  - Test Command: `python scripts/swarm/ready.py --format json` -> PASS
  - Notes: 専任監査合格（#5指摘修正コミットb7adfd2再検証PASS、docs/reviews/review_001.md 記録済）
