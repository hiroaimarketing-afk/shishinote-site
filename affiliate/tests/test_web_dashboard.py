"""Human-Approval Web 管理ダッシュボード 単体・統合・セキュリティテスト.

Windows サンドボックス制約に準拠し、テスト内でスレッド起動 (port=0 空きポートバインド)
-> urllib.request / http.client で全エンドポイント検証 -> 確実停止、で完結する。
"""

from __future__ import annotations

import http.client
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from typing import Any
from urllib.error import HTTPError
from urllib.request import ProxyHandler, Request, build_opener

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from web_dashboard.compliance_checker import evaluate_compliance  # noqa: E402
from web_dashboard.server import STATIC_DIR, create_server  # noqa: E402


class TestWebDashboard(unittest.TestCase):
    """実HTTPサーバー起動による全6ビューAPI・永続化・ガードレール・セキュリティ検証."""

    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.temp_repo = Path(self._tmpdir.name)

        # 実際の config/*.json と issues/index.json を隔離一時リポジトリへコピー
        shutil.copytree(REPO_ROOT / "config", self.temp_repo / "config")
        (self.temp_repo / "issues").mkdir(parents=True, exist_ok=True)
        shutil.copy2(REPO_ROOT / "issues" / "index.json", self.temp_repo / "issues" / "index.json")

        # パストラバーサル検証用のダミー .env を配置（絶対に配信されてはならない）
        (self.temp_repo / ".env").write_text(
            "GEMINI_API_KEY=TOP_SECRET_DOTENV_LEAK_99999\n",
            encoding="utf-8",
        )

        # シークレット非漏洩テスト用のダミー環境変数（キー名と衝突しない固有ランダム値）
        self.dummy_secrets = {
            "GEMINI_API_KEY": "SUPER_SECRET_TEST_TOKEN_12345",
            "X_API_KEY": "QK9M2_DUMMY_KEY_AABBCC11",
            "X_API_SECRET": "PL8N3_DUMMY_VAL_DDEEFF22",
            "X_ACCESS_TOKEN": "ZR7B4_DUMMY_TOK_GGHHII33",
            "X_ACCESS_TOKEN_SECRET": "WT6V5_DUMMY_SEC_JJKKLL44",
            "X_BEARER_TOKEN": "YM5C6_DUMMY_BRR_MMNNOO55",
            "THREADS_ACCESS_TOKEN": "HN4X7_DUMMY_THR_777888",
            "THREADS_USER_ID": "KJ3Z8_DUMMY_UID_665544",
            "META_MUSE_WEBHOOK_URL": "https://secret-hook.internal/token-abc999",
            "META_MUSE_WEBHOOK_SECRET": "FD2W9_DUMMY_HMC_999000",
        }
        self.test_env = {
            **self.dummy_secrets,
            "DRY_RUN": "true",
            "ACTIVE_PROFILE": "aga",
            "META_MUSE_BRIDGE_MODE": "queue",
            "GEMINI_MODEL": "gemini-2.5-flash",
        }

        self.server = create_server(
            host="127.0.0.1",
            port=0,
            repo_root=self.temp_repo,
            env=self.test_env,
            quiet=True,
        )
        self.host, self.port = self.server.server_address[:2]
        self.base_url = f"http://{self.host}:{self.port}"
        self._opener = build_opener(ProxyHandler({}))
        self._thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self._thread.start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self._thread.join(timeout=5)
        self._tmpdir.cleanup()

    # ------------------------------------------------------------------
    # HTTP ヘルパー
    # ------------------------------------------------------------------
    def _get(self, path: str) -> tuple[int, dict[str, str], bytes]:
        req = Request(f"{self.base_url}{path}", method="GET")
        try:
            with self._opener.open(req, timeout=5) as resp:
                return resp.status, dict(resp.headers.items()), resp.read()
        except HTTPError as err:
            return err.code, dict(err.headers.items()), err.read()

    def _get_json(self, path: str) -> tuple[int, dict[str, Any]]:
        status, _headers, raw = self._get(path)
        return status, json.loads(raw.decode("utf-8"))

    def _post_json(self, path: str, payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = Request(
            f"{self.base_url}{path}",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with self._opener.open(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except HTTPError as err:
            return err.code, json.loads(err.read().decode("utf-8"))

    def _raw_http_get(self, raw_path: str) -> tuple[int, bytes]:
        """パス正規化を行わずに生リクエストを送りパストラバーサル耐性を検証する."""
        conn = http.client.HTTPConnection(self.host, self.port, timeout=5)
        try:
            conn.request("GET", raw_path)
            resp = conn.getresponse()
            return resp.status, resp.read()
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # 1. HTML / 静的ファイル / セキュリティヘッダ / XSS 対策
    # ------------------------------------------------------------------
    def test_html_and_static_assets_served_with_security_headers(self) -> None:
        status, headers, body = self._get("/")
        self.assertEqual(status, 200)
        html = body.decode("utf-8")
        self.assertIn("Human-Approval", html)
        self.assertIn('/static/app.js', html)
        self.assertIn('/static/styles.css', html)
        lower_headers = {k.lower(): v for k, v in headers.items()}
        self.assertEqual(lower_headers.get("x-content-type-options"), "nosniff")
        self.assertIn("script-src 'self'", lower_headers.get("content-security-policy", ""))

        css_status, css_headers, css_body = self._get("/static/styles.css")
        self.assertEqual(css_status, 200)
        self.assertIn("text/css", {k.lower(): v for k, v in css_headers.items()}.get("content-type", ""))
        self.assertIn("--bg-canvas", css_body.decode("utf-8"))

        js_status, js_headers, js_body = self._get("/static/app.js")
        self.assertEqual(js_status, 200)
        js_text = js_body.decode("utf-8")
        self.assertIn("application/javascript", {k.lower(): v for k, v in js_headers.items()}.get("content-type", ""))
        # XSS防止: フロントエンドJSで innerHTML 代入を一切使っていないこと
        self.assertNotIn(".innerHTML", js_text)
        self.assertNotIn("insertAdjacentHTML", js_text)

    # ------------------------------------------------------------------
    # 2. パストラバーサル & ドットファイル拒否テスト
    # ------------------------------------------------------------------
    def test_path_traversal_and_dotenv_blocked(self) -> None:
        attack_paths = [
            "/../.env",
            "/../../.env",
            "/.env",
            "/static/../.env",
            "/static/../../.env",
            "/static/%2e%2e/%2e%2e/.env",
            "/static/..%2f..%2f.env",
            "/static/..%5c..%5c.env",
            "/static/%252e%252e/.env",
            "/lp/../.env",
            "/lp/%2e%2e/.env",
        ]
        for path in attack_paths:
            status, raw = self._raw_http_get(path)
            self.assertIn(status, (403, 404), f"Expected 403/404 for {path}, got {status}")
            self.assertNotIn(b"TOP_SECRET_DOTENV_LEAK", raw, f"Secret leaked on {path}")

    # ------------------------------------------------------------------
    # 3. ① 30秒 Human-Approval 承認ゲート（Approve / Reject / Guardrail / 永続化）
    # ------------------------------------------------------------------
    def test_approvals_workflow_and_compliance_guardrail(self) -> None:
        # data/ 未生成時は config ベースのプレビューがクラッシュせず返る
        status, data = self._get_json("/api/approvals")
        self.assertEqual(status, 200)
        self.assertEqual(data["source"], "sample")
        self.assertGreaterEqual(len(data["items"]), 3)

        # 正常サンプル投稿が compliance_rules.json に照らして違反ゼロであることを検証
        rules_cfg = json.loads((self.temp_repo / "config" / "compliance_rules.json").read_text(encoding="utf-8"))
        offers_cfg = json.loads((self.temp_repo / "config" / "offers_master.json").read_text(encoding="utf-8"))
        for item in data["items"]:
            if not item["compliance_blocked"]:
                eval_res = evaluate_compliance(
                    item["body"],
                    rules_config=rules_cfg,
                    offers_config=offers_cfg,
                    platform=item["platform"],
                    is_sales_post=bool(item.get("is_sales_post", False)),
                    reply_body=item.get("reply_body", ""),
                    offer_ids=item.get("offer_ids", []),
                    auto_rewrite=False,
                )
                self.assertEqual(eval_res["status"], "passed", f"Preview item {item['id']} failed compliance: {eval_res}")

        # 1クリック Approve -> data/approvals.json へ永続化
        code, res = self._post_json(
            "/api/approvals/APR-PREVIEW-001/decision",
            {"decision": "approve", "decided_by": "qa-operator"},
        )
        self.assertEqual(code, 200)
        self.assertEqual(res["item"]["status"], "approved")
        self.assertTrue((self.temp_repo / "data" / "approvals.json").exists())

        # 再読み込みで file ソース＆永続化確認
        status2, data2 = self._get_json("/api/approvals")
        self.assertEqual(status2, 200)
        self.assertEqual(data2["source"], "file")
        approved_item = next(i for i in data2["items"] if i["id"] == "APR-PREVIEW-001")
        self.assertEqual(approved_item["status"], "approved")
        self.assertEqual(approved_item["decided_by"], "qa-operator")

        # Reject 理由空は 400 拒否
        code_empty, err_empty = self._post_json(
            "/api/approvals/APR-PREVIEW-002/decision",
            {"decision": "reject", "reason": "   "},
        )
        self.assertEqual(code_empty, 400)
        self.assertEqual(err_empty["error"], "reason_required")

        # Request Changes も理由空は 400 拒否
        code_rc_empty, _ = self._post_json(
            "/api/approvals/APR-PREVIEW-002/decision",
            {"decision": "request_changes", "reason": ""},
        )
        self.assertEqual(code_rc_empty, 400)

        # Reject 理由ありは 200 で永続化
        code_rej, res_rej = self._post_json(
            "/api/approvals/APR-PREVIEW-002/decision",
            {"decision": "reject", "reason": "冒頭フックを具体数値型へ変更してください"},
        )
        self.assertEqual(code_rej, 200)
        self.assertEqual(res_rej["item"]["status"], "rejected")
        self.assertEqual(res_rej["item"]["decision_reason"], "冒頭フックを具体数値型へ変更してください")

        # ハードガードレール: escalated 投稿の直接 Approve（リスク未確認）は 409 で拒否
        code_esc_block, res_esc_block = self._post_json(
            "/api/approvals/APR-PREVIEW-003/decision",
            {"decision": "approve", "acknowledge_risk": False},
        )
        self.assertEqual(code_esc_block, 409)
        self.assertEqual(res_esc_block["error"], "compliance_risk_acknowledgment_required")
        self.assertFalse(res_esc_block["auto_publish"])
        self.assertTrue(res_esc_block["publish_blocked"])

        # 明示的リスク確認付きでも自動公開フラグは絶対に False、公開ブロック維持
        code_esc_ack, res_esc_ack = self._post_json(
            "/api/approvals/APR-PREVIEW-003/decision",
            {"decision": "approve", "acknowledge_risk": True, "reason": "内容確認のみ、手動書き直し予定"},
        )
        self.assertEqual(code_esc_ack, 200)
        item_esc = res_esc_ack["item"]
        self.assertFalse(item_esc["auto_publish"])
        self.assertFalse(item_esc["auto_publish_allowed"])
        self.assertTrue(item_esc["publish_blocked"])
        self.assertFalse(item_esc["ready_for_publish"])
        self.assertEqual(item_esc["compliance"]["status"], "escalated")

    def test_approvals_interoperates_with_core_approval_requests_json(self) -> None:
        data_dir = self.temp_repo / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        (data_dir / "approval_requests.json").write_text(
            json.dumps(
                {
                    "requests": [
                        {
                            "request_id": "APR-CORE-901",
                            "post_id": "post_core_901",
                            "title": "コアパイプライン生成承認カード",
                            "profile": "aga",
                            "platform": "x",
                            "summary": "コア出力の相互運用テスト",
                            "body": "比較検証メモ。効果や副作用には個人差あり。",
                            "has_pr_disclosure": True,
                            "compliance": {"status": "passed", "rewrite_count": 0, "violations": [], "escalated": False},
                            "status": "pending",
                        }
                    ]
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        (data_dir / "approved_posts.json").write_text(
            json.dumps(
                [
                    {
                        "post_id": "post_core_901",
                        "profile": "aga",
                        "platform": "x",
                        "body": "比較検証メモ。効果や副作用には個人差あり。",
                        "compliance": {"status": "passed", "rewrite_count": 0, "violations": [], "escalated": False},
                        "approval": {"status": "pending", "request_id": "APR-CORE-901"},
                    }
                ],
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        status, data = self._get_json("/api/approvals")
        self.assertEqual(status, 200)
        self.assertEqual(data["source"], "file")
        self.assertEqual(data["items"][0]["id"], "APR-CORE-901")

        code, _ = self._post_json("/api/approvals/APR-CORE-901/decision", {"decision": "approve"})
        self.assertEqual(code, 200)

        # approval_requests.json と approved_posts.json の双方へ安全同期されていること
        synced_req = json.loads((data_dir / "approval_requests.json").read_text(encoding="utf-8"))
        self.assertEqual(synced_req["requests"][0]["status"], "approved")
        synced_posts = json.loads((data_dir / "approved_posts.json").read_text(encoding="utf-8"))
        self.assertEqual(synced_posts[0]["approval"]["status"], "approved")

    def test_core_engine_compliance_and_approval_request_full_interop(self) -> None:
        """core-engine (models.ApprovalRequest / compliance.py) 実出力スキーマとの完全結合互換テスト."""
        data_dir = self.temp_repo / "data"
        data_dir.mkdir(parents=True, exist_ok=True)

        # 1. compliance.py の approved_posts.json 実出力形式 ({"posts": [...]})
        (data_dir / "approved_posts.json").write_text(
            json.dumps(
                {
                    "schema_version": "1.0.0",
                    "profile": "aga",
                    "reviewed_at": "2026-12-06T10:20:00Z",
                    "posts": [
                        {
                            "post_id": "20261206_aga_x_night_real",
                            "profile": "aga",
                            "platform": "x",
                            "slot": "night",
                            "body": "主要5社比較で費用を抑えやすい水準のオンラインAGA整理。効果・副作用には個人差あり。",
                            "compliance": {
                                "status": "passed",
                                "rewrite_count": 1,
                                "violations": [
                                    {
                                        "rule_id": "KEIHYO_001",
                                        "law_category": "景品表示法",
                                        "severity": "high",
                                        "matched_text": "業界最安",
                                    }
                                ],
                                "escalated": False,
                                "escalation_reason": "",
                                "original_body": "業界最安のオンラインAGA整理。",
                            },
                            "approval": {"status": "pending", "request_id": "APR-REAL-001"},
                        }
                    ],
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        # 2. compliance.py の escalations.json 実出力形式 ({"escalated_posts": [...], "approval_requests": [...]})
        esc_md = "## [APPROVAL REQUEST] ESC-REAL-001: 重大違反エスカレーション"
        (data_dir / "escalations.json").write_text(
            json.dumps(
                {
                    "schema_version": "1.0.0",
                    "profile": "aga",
                    "reviewed_at": "2026-12-06T10:20:00Z",
                    "count": 1,
                    "escalated_posts": [
                        {
                            "post_id": "20261206_aga_x_esc_real",
                            "profile": "aga",
                            "platform": "x",
                            "slot": "noon",
                            "body": "あなたはAGA確定です。",
                            "compliance": {
                                "status": "escalated",
                                "rewrite_count": 2,
                                "violations": [
                                    {
                                        "rule_id": "MEDAD_002",
                                        "law_category": "医療広告ガイドライン",
                                        "severity": "critical",
                                        "matched_text": "あなたはAGA確定",
                                    }
                                ],
                                "escalated": True,
                                "escalation_reason": "MEDAD_002 重大違反のため自動公開ブロック",
                                "original_body": "あなたはAGA確定です。",
                            },
                        }
                    ],
                    "approval_requests": [
                        {
                            "request_id": "ESC-REAL-001",
                            "task_id": "ESC-REAL-001",
                            "title": "エスカレーション審査: 20261206_aga_x_esc_real",
                            "phase": "Phase 2 / コンプラ審査",
                            "profile": "aga",
                            "platform": "x",
                            "request_type": "compliance_escalation",
                            "one_line_summary": "医療診断表現のため公開ブロック",
                            "recommended_action": "差し戻して表現を全面修正してください",
                            "compliance_summary": "ESCALATED (MEDAD_002)",
                            "compliance_status": "escalated",
                            "cons_and_pr_check": "PR=要確認 / デメリット=要確認",
                            "expected_impact_and_risk": "医師法・医療広告GL違反リスク（自動公開不可）",
                            "action_after_approval": "自動公開は不可。手動書き直し後に再審査。",
                            "copyable_artifact": "あなたはAGA確定です。",
                            "human_guide": "Rejectで差し戻してください。",
                            "related_post_id": "20261206_aga_x_esc_real",
                            "auto_publish_blocked": True,
                            "status": "pending",
                            "markdown_card": esc_md,
                        }
                    ],
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        # 3. models.ApprovalRequest 形式の approval_requests.json (related_post_id / copyable_artifact / changes_requested)
        pass_md = "## [APPROVAL REQUEST] APR-REAL-001: X夜セールス投稿承認"
        (data_dir / "approval_requests.json").write_text(
            json.dumps(
                {
                    "requests": [
                        {
                            "request_id": "APR-REAL-001",
                            "task_id": "TASK-REAL-001",
                            "title": "X夜セールス投稿（ApprovalRequest実スキーマ）",
                            "phase": "Phase 2",
                            "profile": "aga",
                            "platform": "x",
                            "request_type": "post_publish",
                            "one_line_summary": "X夜セールス投稿の配信承認",
                            "recommended_action": "コンプラPASS済みのため承認推奨",
                            "compliance_summary": "PASS (1 rewrite)",
                            "compliance_status": "passed",
                            "cons_and_pr_check": "PR=OK / デメリット=OK",
                            "expected_impact_and_risk": "LP遷移・高単価ASP予約獲得 / 料金変動確認要",
                            "action_after_approval": "X API v2 で本文＋リプライ2段階配信",
                            "copyable_artifact": "主要5社比較で費用を抑えやすい水準のオンラインAGA整理。効果・副作用には個人差あり。",
                            "human_guide": "30秒確認後にApprove",
                            "related_post_id": "20261206_aga_x_night_real",
                            "auto_publish_blocked": False,
                            "status": "pending",
                            "markdown_card": pass_md,
                        },
                        {
                            "request_id": "APR-REAL-002",
                            "task_id": "TASK-REAL-002",
                            "title": "修正依頼ステータス正規化確認",
                            "phase": "Phase 2",
                            "profile": "aga",
                            "platform": "threads",
                            "request_type": "post_publish",
                            "one_line_summary": "changes_requested 正規化確認",
                            "recommended_action": "修正後に再提出",
                            "compliance_summary": "PASS",
                            "compliance_status": "passed",
                            "cons_and_pr_check": "PR=OK / デメリット=OK",
                            "expected_impact_and_risk": "文体調整",
                            "action_after_approval": "Meta Muse キュー登録",
                            "copyable_artifact": "Threads体験談ドラフト（個人差あり）",
                            "related_post_id": None,
                            "auto_publish_blocked": False,
                            "status": "changes_requested",
                            "comment": "冒頭1行目を短縮してください",
                        },
                    ]
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        # A. コンプラモニターで escalated_posts と escalation_reason・リライト差分が正しく表示されること
        st_mon, mon = self._get_json("/api/compliance/monitor")
        self.assertEqual(st_mon, 200)
        self.assertEqual(mon["source"], "file")
        self.assertEqual(mon["summary"]["passed_count"], 1)
        self.assertEqual(mon["summary"]["escalated_count"], 1)
        self.assertEqual(mon["summary"]["max_rewrites_exceeded_count"], 1)
        esc_mon_item = next(i for i in mon["items"] if i["post_id"] == "20261206_aga_x_esc_real")
        self.assertEqual(esc_mon_item["block_reason"], "MEDAD_002 重大違反のため自動公開ブロック")
        pass_mon_item = next(i for i in mon["items"] if i["post_id"] == "20261206_aga_x_night_real")
        self.assertGreater(len(pass_mon_item["diff_lines"]), 0)

        # B. 承認ゲートで escalations.json["approval_requests"] + approval_requests.json 全件と全フィールド吸収を確認
        st_app, app_data = self._get_json("/api/approvals")
        self.assertEqual(st_app, 200)
        self.assertEqual(app_data["source"], "file")
        by_id = {i["id"]: i for i in app_data["items"]}
        self.assertIn("ESC-REAL-001", by_id)
        self.assertIn("APR-REAL-001", by_id)
        self.assertIn("APR-REAL-002", by_id)

        real_ok = by_id["APR-REAL-001"]
        self.assertEqual(real_ok["post_id"], "20261206_aga_x_night_real")
        self.assertIn("主要5社比較", real_ok["artifact_copy"])
        self.assertEqual(real_ok["risk_points"], ["LP遷移・高単価ASP予約獲得 / 料金変動確認要"])
        self.assertEqual(real_ok["after_approval_action"], "X API v2 で本文＋リプライ2段階配信")
        self.assertEqual(real_ok["approval_markdown"], pass_md)

        real_esc = by_id["ESC-REAL-001"]
        self.assertTrue(real_esc["compliance_blocked"])
        self.assertEqual(real_esc["approval_markdown"], esc_md)
        self.assertEqual(len(real_esc["compliance"]["violations"]), 1)

        real_chg = by_id["APR-REAL-002"]
        self.assertEqual(real_chg["status"], "request_changes")

        # C. decision="changes_requested" を受理して request_changes へ正規化できること
        c_chg, r_chg = self._post_json(
            "/api/approvals/APR-REAL-002/decision",
            {"decision": "changes_requested", "reason": "箇条書きを3点に絞ってください"},
        )
        self.assertEqual(c_chg, 200)
        self.assertEqual(r_chg["item"]["status"], "request_changes")

        # D. related_post_id 経由で approved_posts.json["posts"] へ承認ステータスが同期されること
        c_ok, r_ok = self._post_json(
            "/api/approvals/APR-REAL-001/decision",
            {"decision": "approve", "decided_by": "qa-lead"},
        )
        self.assertEqual(c_ok, 200)
        self.assertEqual(r_ok["item"]["status"], "approved")
        synced_posts = json.loads((data_dir / "approved_posts.json").read_text(encoding="utf-8"))
        self.assertEqual(synced_posts["posts"][0]["approval"]["status"], "approved")
        self.assertEqual(synced_posts["posts"][0]["approval"]["decided_by"], "qa-lead")

        # E. escalations.json 由来アイテムの自動公開ハードブロック維持
        c_esc_409, _ = self._post_json(
            "/api/approvals/ESC-REAL-001/decision",
            {"decision": "approve", "acknowledge_risk": False},
        )
        self.assertEqual(c_esc_409, 409)
        c_esc_ack, r_esc_ack = self._post_json(
            "/api/approvals/ESC-REAL-001/decision",
            {"decision": "approve", "acknowledge_risk": True},
        )
        self.assertEqual(c_esc_ack, 200)
        self.assertFalse(r_esc_ack["item"]["auto_publish"])
        self.assertTrue(r_esc_ack["item"]["publish_blocked"])

    # ------------------------------------------------------------------
    # 4. ② コンプライアンス審査モニター & ライブチェッカー API
    # ------------------------------------------------------------------
    def test_compliance_monitor_and_live_checker_api(self) -> None:
        status, mon = self._get_json("/api/compliance/monitor")
        self.assertEqual(status, 200)
        self.assertIn("summary", mon)
        self.assertIn("category_breakdown", mon)
        self.assertGreaterEqual(mon["rules_catalog"]["rule_count"], 9)

        # OK テキスト
        c1, r1 = self._post_json(
            "/api/compliance/check",
            {
                "text": "主要5社のオンラインAGAを診察料・配送料・解約条件で比較した。効果・副作用には個人差があるため医師へ相談し最新料金は公式サイトで要確認。",
                "platform": "x",
                "is_sales_post": True,
                "reply_body": "詳細比較はこちら（#PR）: https://example.com/aga",
            },
        )
        self.assertEqual(c1, 200)
        self.assertEqual(r1["status"], "passed")
        self.assertEqual(r1["rewrite_count"], 0)
        self.assertFalse(r1["escalated"])

        # 自動リライトで合格できるNG表現（薬機法＋景表法）
        c2, r2 = self._post_json(
            "/api/compliance/check",
            {
                "text": "業界最安のオンラインAGAなら絶対に生えるので注目。個人差あり。",
                "platform": "x",
                "is_sales_post": False,
                "auto_rewrite": True,
            },
        )
        self.assertEqual(c2, 200)
        self.assertEqual(r2["status"], "passed")
        self.assertTrue(r2["was_rewritten"])
        self.assertGreaterEqual(r2["rewrite_count"], 1)
        self.assertNotIn("絶対に生える", r2["final_text"])
        self.assertNotIn("業界最安", r2["final_text"])

        # 重大違反（医師法診断＋PR欠落＋本文直URL）は強制エスカレーション＆公開ブロック
        c3, r3 = self._post_json(
            "/api/compliance/check",
            {
                "text": "あなたはAGA確定です。フィナステリドを飲むべき https://example.com/direct",
                "platform": "x",
                "is_sales_post": True,
                "auto_rewrite": True,
            },
        )
        self.assertEqual(c3, 200)
        self.assertEqual(r3["status"], "escalated")
        self.assertTrue(r3["escalated"])
        self.assertFalse(r3["auto_publish_allowed"])
        self.assertTrue(r3["publish_blocked"])
        rule_ids = {v["rule_id"] for v in r3["violations"]}
        self.assertIn("MEDAD_002", rule_ids)
        self.assertIn("STEALTH_001", rule_ids)

        # PRICE 等の英単語内 "PR" では STEALTH_001 を誤通過しないこと
        c_price, r_price = self._post_json(
            "/api/compliance/check",
            {
                "text": "PRICE 2000円目安で検討できるオンラインAGA比較。効果・副作用には個人差あり。",
                "platform": "x",
                "is_sales_post": True,
                "auto_rewrite": True,
            },
        )
        self.assertEqual(c_price, 200)
        self.assertEqual(r_price["status"], "escalated")
        self.assertIn("STEALTH_001", {v["rule_id"] for v in r_price["violations"]})

        # Threads 本文直URL は SNS_THREADS_001 検知＆自動リライト除去されること
        c_thr, r_thr = self._post_json(
            "/api/compliance/check",
            {
                "text": "オンラインAGAを比較しました https://example.com/aga 効果には個人差あり。",
                "platform": "threads",
                "is_sales_post": False,
                "auto_rewrite": True,
            },
        )
        self.assertEqual(c_thr, 200)
        self.assertEqual(r_thr["status"], "passed")
        self.assertNotIn("https://example.com/aga", r_thr["final_text"])

        # 案件別 NG キーワード (offers_master.json) 検知でエスカレーション
        c_offer, r_offer = self._post_json(
            "/api/compliance/check",
            {
                "text": "DMMが公式推奨のプランです。効果には個人差あり。",
                "platform": "x",
                "offer_ids": ["aga_dmm_online"],
                "is_sales_post": False,
                "auto_rewrite": True,
            },
        )
        self.assertEqual(c_offer, 200)
        self.assertEqual(r_offer["status"], "escalated")
        self.assertIn("OFFER_NG_AGA_DMM_ONLINE", {v["rule_id"] for v in r_offer["violations"]})

        # 実データ (draft_posts.json / approved_posts.json / escalations.json) の差分＆最大2回超過集計
        data_dir = self.temp_repo / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        (data_dir / "draft_posts.json").write_text(
            json.dumps(
                [
                    {
                        "post_id": "p_rewritten_1",
                        "profile": "aga",
                        "platform": "x",
                        "body": "業界最安で絶対に生えるAGA。",
                    }
                ],
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        (data_dir / "approved_posts.json").write_text(
            json.dumps(
                [
                    {
                        "post_id": "p_rewritten_1",
                        "profile": "aga",
                        "platform": "x",
                        "body": "主要5社比較で費用を抑えやすい水準のAGA（個人差あり）。",
                        "compliance": {
                            "status": "passed",
                            "rewrite_count": 1,
                            "violations": [{"rule_id": "KEIHYO_001", "law_category": "景品表示法"}],
                            "escalated": False,
                        },
                    }
                ],
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        (data_dir / "escalations.json").write_text(
            json.dumps(
                [
                    {
                        "post_id": "p_esc_1",
                        "profile": "aga",
                        "platform": "x",
                        "body": "あなたはAGA確定です。",
                        "compliance": {
                            "status": "escalated",
                            "rewrite_count": 2,
                            "violations": [{"rule_id": "MEDAD_002", "law_category": "医療広告ガイドライン"}],
                            "escalated": True,
                        },
                    }
                ],
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        mon_code, mon_file = self._get_json("/api/compliance/monitor")
        self.assertEqual(mon_code, 200)
        self.assertEqual(mon_file["source"], "file")
        self.assertEqual(mon_file["summary"]["passed_count"], 1)
        self.assertEqual(mon_file["summary"]["escalated_count"], 1)
        self.assertEqual(mon_file["summary"]["max_rewrites_exceeded_count"], 1)
        rw_item = next(i for i in mon_file["items"] if i["post_id"] == "p_rewritten_1")
        self.assertTrue(rw_item["was_rewritten"])
        self.assertGreater(len(rw_item["diff_lines"]), 0)

        # 空テキストは 400
        c4, _ = self._post_json("/api/compliance/check", {"text": "   "})
        self.assertEqual(c4, 400)

    # ------------------------------------------------------------------
    # 5. ③ Meta Muse × Threads ブリッジパネル & ステータス更新
    # ------------------------------------------------------------------
    def test_meta_muse_queue_and_status_transitions(self) -> None:
        status, muse = self._get_json("/api/muse/queue")
        self.assertEqual(status, 200)
        self.assertEqual(muse["bridge_status"]["active_mode"], "queue")
        self.assertEqual(len(muse["bridge_status"]["modes"]), 3)
        self.assertEqual(len(muse["mcp_tool_schema"]["tools"]), 3)
        self.assertGreaterEqual(len(muse["items"]), 2)

        first = muse["items"][0]
        self.assertIn("Meta Muse", first["copy_bundle"])
        self.assertIn(first["threads_body"], first["copy_bundle"])

        # queued -> handed_to_muse -> published 永続化
        qid = first["queue_id"]
        c1, r1 = self._post_json(f"/api/muse/queue/{qid}/status", {"status": "handed_to_muse"})
        self.assertEqual(c1, 200)
        self.assertEqual(r1["item"]["status"], "handed_to_muse")

        c2, r2 = self._post_json(f"/api/muse/queue/{qid}/status", {"status": "published"})
        self.assertEqual(c2, 200)
        self.assertEqual(r2["item"]["status"], "published")

        # 再取得して永続化確認
        status2, muse2 = self._get_json("/api/muse/queue")
        self.assertEqual(status2, 200)
        self.assertEqual(muse2["source"], "file")
        updated = next(i for i in muse2["items"] if i["queue_id"] == qid)
        self.assertEqual(updated["status"], "published")

        # 不正ステータスは 400、存在しないIDは 404
        c_bad, _ = self._post_json(f"/api/muse/queue/{qid}/status", {"status": "invalid_state"})
        self.assertEqual(c_bad, 400)
        c_404, _ = self._post_json("/api/muse/queue/NON_EXISTENT/status", {"status": "published"})
        self.assertEqual(c_404, 404)

    def test_meta_muse_directory_mode_and_unapproved_publish_guardrail(self) -> None:
        mq_dir = self.temp_repo / "data" / "muse_queue"
        mq_dir.mkdir(parents=True, exist_ok=True)
        (mq_dir / "item_blocked.json").write_text(
            json.dumps(
                {
                    "queue_id": "MUSE-DIR-BLOCKED",
                    "post_id": "threads_unapproved_01",
                    "threads_body": "未承認テスト投稿（個人差あり）",
                    "compliance_status": "escalated",
                    "approval_status": "pending",
                    "status": "queued",
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        status, muse = self._get_json("/api/muse/queue")
        self.assertEqual(status, 200)
        self.assertEqual(muse["source"], "file")
        self.assertEqual(muse["items"][0]["queue_id"], "MUSE-DIR-BLOCKED")

        # 未承認・コンプラ未通過キューの published 遷移は 409 ブロック
        code, err = self._post_json("/api/muse/queue/MUSE-DIR-BLOCKED/status", {"status": "published"})
        self.assertEqual(code, 409)
        self.assertEqual(err["error"], "publish_guardrail_blocked")

    # ------------------------------------------------------------------
    # 6. ④ KPI ファネル＆収益ダッシュボード
    # ------------------------------------------------------------------
    def test_kpi_zero_sample_and_file_modes(self) -> None:
        s0, k0 = self._get_json("/api/kpi")
        self.assertEqual(s0, 200)
        self.assertEqual(k0["source"], "zero")
        self.assertEqual(len(k0["funnel_stages"]), 6)

        s1, k1 = self._get_json("/api/kpi?mode=sample")
        self.assertEqual(s1, 200)
        self.assertEqual(k1["source"], "sample")
        self.assertGreater(k1["summary"]["impressions"], 0)
        self.assertGreaterEqual(len(k1["bottlenecks"]), 1)

        # 実測 kpi_report.json 読み込み検証
        data_dir = self.temp_repo / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        (data_dir / "kpi_report.json").write_text(
            json.dumps(
                {
                    "summary": {
                        "monthly_impressions": 400000,
                        "profile_visits": 5000,
                        "lp_visits": 650,
                        "asp_clicks": 170,
                        "monthly_conversions": 12,
                        "monthly_revenue_jpy": 192000,
                    }
                }
            ),
            encoding="utf-8",
        )
        s2, k2 = self._get_json("/api/kpi")
        self.assertEqual(s2, 200)
        self.assertEqual(k2["source"], "file")
        self.assertTrue(k2["summary"]["negotiation_ready"])
        self.assertEqual(k2["summary"]["revenue_jpy"], 192000)

    # ------------------------------------------------------------------
    # 7. ⑤ API 接続ステータス＆完全シークレット保護検証
    # ------------------------------------------------------------------
    def test_integrations_status_never_leaks_any_secret_value_or_fragment(self) -> None:
        endpoints = [
            "/api/integrations/status",
            "/api/overview",
            "/api/muse/queue",
            "/api/health",
            "/api/approvals",
            "/api/compliance/monitor",
            "/api/kpi",
            "/api/issues",
            "/",
        ]
        # 秘密文字列全体および先頭/末尾断片（URLの場合はホスト＆末尾トークン）が一切含まれないことを全エンドポイントで検査
        forbidden_tokens: list[str] = []
        for secret_val in self.dummy_secrets.values():
            forbidden_tokens.append(secret_val)
            if secret_val.startswith("https://"):
                forbidden_tokens.append("secret-hook.internal")
                forbidden_tokens.append(secret_val[-10:])
            else:
                forbidden_tokens.append(secret_val[:6])
                forbidden_tokens.append(secret_val[-6:])

        for ep in endpoints:
            status, _headers, raw_bytes = self._get(ep)
            self.assertEqual(status, 200, f"{ep} returned {status}")
            text = raw_bytes.decode("utf-8")
            for token in forbidden_tokens:
                self.assertNotIn(token, text, f"Secret fragment {token!r} leaked in {ep}!")

        status, integ = self._get_json("/api/integrations/status")
        self.assertEqual(status, 200)
        self.assertTrue(integ["variables"]["GEMINI_API_KEY"]["configured"])
        self.assertTrue(integ["variables"]["X_API_KEY"]["configured"])
        self.assertTrue(integ["variables"]["X_BEARER_TOKEN"]["configured"])
        self.assertTrue(integ["variables"]["THREADS_ACCESS_TOKEN"]["configured"])
        self.assertFalse(integ["variables"]["X_CLIENT_ID"]["configured"])
        self.assertEqual(integ["variables"]["GEMINI_API_KEY"]["masked_display"], "••••••••（設定済み）")
        self.assertTrue(integ["runtime"]["dry_run"])
        self.assertEqual(integ["runtime"]["meta_muse_bridge_mode"], "queue")
        self.assertEqual(len(integ["security_guardrails"]), 4)

    # ------------------------------------------------------------------
    # 8. ⑥ Swarm Issue バックログビュー & LP プレビュー配信
    # ------------------------------------------------------------------
    def test_issues_backlog_and_lp_preview_serving(self) -> None:
        index_data = json.loads((self.temp_repo / "issues" / "index.json").read_text(encoding="utf-8"))
        expected_total = len(index_data["issues"])
        self.assertGreaterEqual(expected_total, 12)

        status, issues_data = self._get_json("/api/issues")
        self.assertEqual(status, 200)
        self.assertTrue(issues_data["available"])
        self.assertEqual(issues_data["summary"]["total"], expected_total)
        self.assertEqual(len(issues_data["issues"]), expected_total)
        issue_1 = next(i for i in issues_data["issues"] if i["id"] == 1)
        self.assertEqual(issue_1["status"], "done")

        # lp_dist/ 配置時に /api/lp と /lp/... 配信が動作すること
        lp_dir = self.temp_repo / "lp_dist" / "aga"
        lp_dir.mkdir(parents=True, exist_ok=True)
        (lp_dir / "index.html").write_text(
            "<!doctype html><html lang='ja'><body><h1>AGA比較LPプレビュー</h1></body></html>",
            encoding="utf-8",
        )
        lp_api_status, lp_meta = self._get_json("/api/lp")
        self.assertEqual(lp_api_status, 200)
        self.assertTrue(lp_meta["available"])
        self.assertEqual(lp_meta["root_name"], "lp_dist")
        self.assertEqual(lp_meta["files"][0]["url"], "/lp/aga/index.html")

        lp_page_status, _headers, lp_body = self._get("/lp/aga/index.html")
        self.assertEqual(lp_page_status, 200)
        self.assertIn("AGA比較LPプレビュー", lp_body.decode("utf-8"))

    # ------------------------------------------------------------------
    # 9. 不正JSON / 未知エンドポイント / フィルタ & CLI 起動検証
    # ------------------------------------------------------------------
    def test_malformed_json_and_filtering(self) -> None:
        req = Request(
            f"{self.base_url}/api/compliance/check",
            data=b"{not-valid-json",
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            self._opener.open(req, timeout=5)
            self.fail("Expected HTTP 400 for malformed JSON")
        except HTTPError as err:
            self.assertEqual(err.code, 400)

        st_404, _ = self._get_json("/api/unknown-route")
        self.assertEqual(st_404, 404)

        st_filt, filtered = self._get_json("/api/approvals?status=pending&platform=x")
        self.assertEqual(st_filt, 200)
        for item in filtered["items"]:
            self.assertEqual(item["status"], "pending")
            self.assertEqual(item["platform"], "x")

    def test_cli_module_help_succeeds(self) -> None:
        env = dict(os.environ)
        env["PYTHONPATH"] = str(SRC_DIR)
        for cmd in (
            [sys.executable, "-m", "web_dashboard.server", "--help"],
            [sys.executable, "-m", "src.web_dashboard.server", "--help"],
            [sys.executable, str(SRC_DIR / "web_dashboard" / "server.py"), "--help"],
        ):
            proc = subprocess.run(
                cmd,
                cwd=str(REPO_ROOT),
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=10,
            )
            self.assertEqual(proc.returncode, 0, f"CLI failed for {cmd}: {proc.stderr}")
            self.assertIn("--host", proc.stdout)
            self.assertIn("--port", proc.stdout)


if __name__ == "__main__":
    unittest.main()
