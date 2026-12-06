# #002 コアデータモデル・設定ローダー・リサーチモジュール (trends_and_pains.json) 実装

- **ID**: `#002`
- **Status**: `done`
- **Priority**: `P0`
- **Claimed By**: `core-engine`
- **Labels**: `P0`, `area:core`, `claimed:core-engine`, `status:done`
- **Blocked By**: #1
- **Created By**: `ops-infra`
- **Updated At**: `2026-12-06T10:12:24Z`

## Description

`SPEC.md` セクション 2・8・11 に準拠し、全パイプラインの土台となるデータモデル、設定＆環境変数ローダー（シークレットマスク機能付き）、および Module 1 リサーチモジュールを Python 3.11 標準ライブラリのみで実装する。

## Owned Files

- `src/__init__.py`
- `src/core/__init__.py`
- `src/core/models.py`
- `src/core/config_loader.py`
- `src/core/research.py`
- `tests/test_core_research.py`

## Acceptance Criteria

- [ ] `config_loader.py` が `config/strategy.json`, `offers_master.json`, `compliance_rules.json` および `.env`（存在時）を安全に読み込み、APIキー・シークレットのマスク表示ユーティリティを提供すること
- [ ] `active_profile` 切替（`aga` デフォルト、`hair_removal`、`skincare_d2c`）に応じて対象案件・プロファイル設定を正確にフィルタリングできること
- [ ] `research.py` がオフラインでも決定論的に `data/trends_and_pains.json` を生成でき、悩みクラスタ・比較軸・よくある誤解・検証ネタを含むこと
- [ ] `python -m unittest discover -s tests` が全合格すること

## Activity Log
- `2026-12-06T09:55:00Z` **CREATED** by `ops-infra`
- `2026-12-06T10:06:03Z` **CLAIMED** by `core-engine` (`status: in_progress`)
- `2026-12-06T10:10:57Z` **COMPLETED -> IN_REVIEW** by `core-engine`
  - Summary: src/affiliate_ops/(models.py, config_loader.py, research.py)とdata/trends_and_pains.json、tests/test_core_research.pyを実装。AGA/医療脱毛/D2C切替・シークレット非露出・薬機法クリーンリサーチ出力の単体テスト6件全PASS。
- `2026-12-06T10:12:24Z` **APPROVED & LANDED** by `reviewer` (`status: done`)
  - Test Command: `python -m unittest tests.test_core_research` -> PASS
  - Notes: Issue #2 専任監査合格（6/6 PASS、全3プロファイルCLI・シークレット非露出・コンプラ0違反確認、docs/reviews/review_002.md 記録済）
