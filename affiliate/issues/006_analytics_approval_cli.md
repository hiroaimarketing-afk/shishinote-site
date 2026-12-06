# #006 KPI分析・改善ループ・Human-Approval エンジン・特単交渉メール生成・CLI統合パイプライン実装

- **ID**: `#006`
- **Status**: `done`
- **Priority**: `P1`
- **Claimed By**: `core-engine`
- **Labels**: `P1`, `area:core`, `claimed:core-engine`, `status:done`
- **Blocked By**: #4, #5
- **Created By**: `ops-infra`
- **Updated At**: `2026-12-06T10:40:25Z`

## Description

`SPEC.md` セクション 8・9・10 に基づき、Module 5（週次KPI集計・勝ちパターン抽出・改善ウェイト提案・ASP特単交渉メール自動起票）、30秒判断可能な Human-Approval エンジン、および全5モジュールを一気通貫で実行できる統合CLIを実装する。

## Owned Files

- `src/core/approval.py`
- `src/core/analytics.py`
- `src/core/pipeline.py`
- `tests/test_core_pipeline.py`

## Acceptance Criteria

- [ ] `approval.py` が `SPEC.md` 9.1 の標準フォーマット（`## [APPROVAL REQUEST] {タスクID}: {タスク名}`）で承認リクエストを生成・一覧化・`approve` / `request_changes` / `reject` 遷移し `data/approval_requests.json` へ永続化できること
- [ ] `analytics.py` が週次KPI（インプ・プロフ遷移率・LP遷移率・ASPクリック率・CVR・発生報酬）を3ヶ月目目標レンジと比較集計し、フック4型×黄金比カテゴリ別の勝ちパターンを抽出して `data/kpi_report.json` へ出力すること
- [ ] 発生/承認件数が閾値（`special_unit_price_negotiation_threshold_cv`）以上の案件について、ASP特単交渉メールドラフトを `data/negotiation_drafts.md` へ自動起票し Human-Approval キューへ登録すること
- [ ] `python -m src.core.pipeline --profile aga --dry-run`（および `hair_removal` 切替）で Module 1→2→3→承認キュー生成→(承認後)4→5 がエラーなく完走すること
- [ ] 単体・統合テストが全合格すること

## Activity Log
- `2026-12-06T09:55:00Z` **CREATED** by `ops-infra`
- `2026-12-06T10:29:19Z` **CLAIMED** by `core-engine` (`status: in_progress`)
- `2026-12-06T10:35:34Z` **COMPLETED -> IN_REVIEW** by `core-engine`
  - Summary: approval.py、analytics.py、pipeline.py、cli.py、tests/test_core_pipeline.pyおよびdata/初回サンプル出力一式(trends_and_pains/draft_posts/approved_posts/escalations/approvals/approval_requests/publish_log/muse_queue+handoff+weekly_prompts/kpi_report/negotiation_drafts)を実装。ハードガードレール4事項・30秒承認・週次KPI＆特単交渉・全CLIサブコマンド・DashboardStore結合互換を確認(コア40/40・全テスト76/76 PASS)。
- `2026-12-06T10:40:25Z` **APPROVED & LANDED** by `reviewer` (`status: done`)
  - Test Command: `python -m unittest tests.test_core_research tests.test_core_compliance tests.test_core_planner tests.test_core_integrations tests.test_core_pipeline` -> PASS
