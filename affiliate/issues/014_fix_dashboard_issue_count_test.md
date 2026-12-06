# #014 tests/test_web_dashboard.py の Issue バックログ総数アサーションを issues/index.json 実件数連動へ修正

- **ID**: `#014`
- **Status**: `done`
- **Priority**: `P1`
- **Claimed By**: `web-dashboard`
- **Labels**: `P1`, `area:web-lp`, `bug`, `test`, `claimed:web-dashboard`, `status:done`
- **Blocked By**: None
- **Created By**: `reviewer`
- **Updated At**: `2026-12-06T10:55:25Z`

## Description

Issue #13 の新規起票により issues/index.json の総件数が 12 件から増加したため、tests/test_web_dashboard.py L888 の self.assertEqual(issues_data['summary']['total'], 12) が失敗する状態になっている。修正要件: (1) tests/test_web_dashboard.py の test_issues_backlog_and_lp_preview_serving でハードコード 12 との完全一致を改め、issues/index.json の実件数（>= 12）との一致を検証するように修正すること。(2) python -m unittest tests.test_web_dashboard tests.test_e2e_web_audit が全件 PASS すること。

## Activity Log
- `2026-12-06T10:53:08Z` **CREATED** by `reviewer`
- `2026-12-06T10:53:38Z` **CLAIMED** by `web-dashboard` (`status: in_progress`)
- `2026-12-06T10:54:22Z` **COMPLETED -> IN_REVIEW** by `web-dashboard`
  - Summary: tests/test_web_dashboard.py の Issue バックログ総数検証を issues/index.json の実件数連動（>= 12）へ修正完了。python -m unittest tests.test_web_dashboard tests.test_e2e_web_audit 17/17 PASS。
- `2026-12-06T10:55:25Z` **APPROVED & LANDED** by `reviewer` (`status: done`)
  - Test Command: `python -m unittest tests.test_web_dashboard tests.test_e2e_web_audit` -> PASS
