# Review Report: Issue #014（tests/test_web_dashboard.py Issue バックログ総数アサーション実件数連動修正）

- **Reviewed By**: `reviewer`（専任レビュアー / `area:qa`）
- **Author**: `web-dashboard`
- **Review Date (UTC)**: `2026-12-06`
- **Verdict**: **PASS（承認・`land.py 14` 統合可）**

## 1. 修正内容の精査
- `tests/test_web_dashboard.py`: `test_issues_backlog_and_lp_preview_serving()` にて、`issues/index.json` から実件数 `expected_total` を動的に取得し、`expected_total >= 12`、`issues_data["summary"]["total"] == expected_total`、`len(issues_data["issues"]) == expected_total` を検証するよう修正。今後の Issue 起票でもテストが破損しない健全なアサーションとなった。

## 2. テスト実行結果
- `python -m unittest tests.test_web_dashboard tests.test_e2e_web_audit -v`: **Ran 17 tests in 9.370s — OK**

## 3. 判定
- 最小限かつ適切な修正であり、`land.py 14` による統合を承認する。
