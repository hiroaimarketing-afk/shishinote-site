# Review Report: Issue #013（PipelineRunner.step_review エスカレーション承認リクエストID二重生成バグ修正）

- **Reviewed By**: `reviewer`（専任レビュアー / `area:qa`）
- **Author**: `core-engine`
- **Review Date (UTC)**: `2026-12-06`
- **Verdict**: **PASS（承認・`land.py 13` 統合可）**

## 1. 修正内容の精査
- `src/affiliate_ops/compliance.py`: `review_batch()` で `escalated_posts` 各要素の `approval.request_id` へ `esc_req.request_id` を設定。
- `src/affiliate_ops/pipeline.py`: `step_review(register_approvals=True)` でエスカレーション済み投稿については `batch.escalation_requests` と同一の `request_id` を再利用し、`auto_publish_blocked=True`, `compliance_status="escalated"` を維持したまま `approvals.json` / `approval_requests.json` へ登録。
- `src/affiliate_ops/approval.py`: `decide()` 後のファイル同期対象を `escalations.json` へも拡張し、`auto_publish_blocked=True` およびコンプラ違反投稿への `blocked_by_compliance` 維持を確認。
- `tests/test_core_pipeline.py`: 回帰テスト `test_escalation_approval_dedup_and_reject_sync_with_dashboard` を追加し、3ファイル間 ID 1対1一致・`DashboardStore.get_approvals()` 総数7件非重複・`reject` 後のゴースト残存ゼロを検証。

## 2. テスト実行結果
- `python -m unittest tests.test_core_research tests.test_core_compliance tests.test_core_planner tests.test_core_integrations tests.test_core_pipeline tests.test_e2e_core_audit -v`: **Ran 58 tests in 4.158s — OK**

## 3. 判定
- 結合不具合が根治され、ハードガードレール #4 違反もなく所有境界厳守。`land.py 13` による統合を承認する。
