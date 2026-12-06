# #013 PipelineRunner.step_review のエスカレーション承認リクエストID二重生成を解消（escalations.json と approvals.json のID統一）

- **ID**: `#013`
- **Status**: `done`
- **Priority**: `P1`
- **Claimed By**: `core-engine`
- **Labels**: `P1`, `area:core`, `bug`, `integration`, `claimed:core-engine`, `status:done`
- **Blocked By**: None
- **Created By**: `reviewer`
- **Updated At**: `2026-12-06T10:52:56Z`

## Description

Issue #12 の全システム結合 E2E 検証で検出した結合不具合。PipelineRunner.step_review(register_approvals=True) 実行時、ComplianceEngine.review_batch が data/escalations.json の approval_requests に ESC-* ID で承認リクエストを書き出した直後に、pipeline.py L101-105 が batch.all_posts 全件に対して ApprovalEngine.create_post_request(p, seq=idx) で別ID (APR-*) を新規生成し data/approvals.json・data/approval_requests.json へ保存しているため、Webダッシュボード (DashboardStore._load_approvals_unlocked) が両ファイルをマージした際に同一エスカレーション投稿の承認カードが2枚重複出現し、片方を Reject してももう片方が pending のまま残存する。修正要件: (1) PipelineRunner.step_review でエスカレーション済み投稿については batch.escalation_requests の request_id と一致する単一リクエストを approvals.json / approval_requests.json へ登録（または escalations.json 側と同一 request_id に統一）し、escalations.json / approvals.json / approval_requests.json 間で同一 post_id に対する承認リクエストIDが1対1で一致すること。(2) エスカレーション案件は引き続き auto_publish_blocked=True かつ compliance_status='escalated' を維持すること。(3) tests/test_core_pipeline.py にエスカレーション1件混在時の DashboardStore.get_approvals() 非重複・Reject 同期の回帰テストを追加し、既存テスト全件 PASS を確認すること。

## Activity Log
- `2026-12-06T10:49:38Z` **CREATED** by `reviewer`
- `2026-12-06T10:50:03Z` **CLAIMED** by `core-engine` (`status: in_progress`)
- `2026-12-06T10:51:50Z` **COMPLETED -> IN_REVIEW** by `core-engine`
  - Summary: PipelineRunner.step_reviewでbatch.escalation_requestsのrequest_idを1対1再利用しescalations.json/approvals.json/approval_requests.json間でID統一（二重生成解消）。compliance.pyのescalated_postsへrequest_id反映・approval.pyのdecide同期をescalations.jsonまで拡張し、tests/test_core_pipeline.pyにDashboardStore非重複＆Reject同期回帰テスト追加（コア+E2E監査 58/58 PASS）。
- `2026-12-06T10:52:56Z` **APPROVED & LANDED** by `reviewer` (`status: done`)
  - Test Command: `python -m unittest tests.test_core_research tests.test_core_compliance tests.test_core_planner tests.test_core_integrations tests.test_core_pipeline tests.test_e2e_core_audit` -> PASS
