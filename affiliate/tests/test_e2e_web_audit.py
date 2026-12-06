"""Issue #11 専任QA監査テスト: Webダッシュボード・比較LP・Phase1キット E2E/コンプラ/整合検証.

Dedicated Reviewer / area:qa による独立検証スイート:
1. lp_dist/ 全HTML・note Markdown および docs/phase1_launch/ 全7ファイルの
   クロスコンプライアンス監査（薬機法・景表法・医療広告GL・ステマPR表記・全9案件NG語・シークレット非漏洩）
2. Web管理ダッシュボードの実HTTP E2Eスイープ（port=0 空きポートバインド）:
   - 実 lp_dist/・config/・issues/ および ComplianceEngine 実出力データを用いた全6ビュー疎通
   - /lp/ プレビュー配信（ポータル・AGA・医療脱毛・スキンケアD2C・CSS・JS・note Markdown・CSP検証）
   - 承認操作・コンプラ未通過ハードロック・Meta Muse 状態遷移＆未承認公開ブロック・完全シークレットマスク・パストラバーサル遮断
3. ドキュメント整合検証（.env.example / config/*.json / docs/phase1_launch/ / lp_dist/ / web_dashboard）
"""

from __future__ import annotations

import http.client
import json
import re
import shutil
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

from affiliate_ops.compliance import ComplianceEngine  # noqa: E402
from affiliate_ops.config_loader import load_config  # noqa: E402
from affiliate_ops.draft_generator import generate_drafts  # noqa: E402
from affiliate_ops.models import PostDraft  # noqa: E402
from lp_generator.compliance_check import audit_generated_text, extract_visible_text  # noqa: E402
from lp_generator.loader import load_generator_config  # noqa: E402
from web_dashboard.server import create_server  # noqa: E402


class TestWebLpPhase1ComplianceAndDocsAudit(unittest.TestCase):
    """lp_dist/ と docs/phase1_launch/ のコンプラ＆ドキュメント整合監査."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.gen_cfg = load_generator_config(REPO_ROOT / "config")
        cls.core_cfg = load_config(REPO_ROOT, load_dotenv=False, env_override={"DRY_RUN": "true"})
        cls.lp_dist = REPO_ROOT / "lp_dist"
        cls.phase1_dir = REPO_ROOT / "docs" / "phase1_launch"
        cls.all_offers = [
            offer
            for offers in cls.gen_cfg.offers_by_profile.values()
            for offer in offers
        ]

    def test_all_lp_dist_artifacts_pass_cross_compliance_audit(self) -> None:
        """生成済み比較LP全HTML・note Markdownのコンプラ・PR・デメリット・UTM・シークレット監査."""
        expected_lp_files = [
            self.lp_dist / "index.html",
            self.lp_dist / "assets" / "styles.css",
            self.lp_dist / "assets" / "utm.js",
            self.lp_dist / "aga" / "index.html",
            self.lp_dist / "aga" / "note_article.md",
            self.lp_dist / "hair_removal" / "index.html",
            self.lp_dist / "hair_removal" / "note_article.md",
            self.lp_dist / "skincare_d2c" / "index.html",
            self.lp_dist / "skincare_d2c" / "note_article.md",
        ]
        for path in expected_lp_files:
            self.assertTrue(path.exists(), f"必須LP生成物が不足しています: {path}")

        for profile_id in ("aga", "hair_removal", "skincare_d2c"):
            offers = self.gen_cfg.offers_by_profile[profile_id]
            html_path = self.lp_dist / profile_id / "index.html"
            md_path = self.lp_dist / profile_id / "note_article.md"

            html_text = html_path.read_text(encoding="utf-8")
            md_text = md_path.read_text(encoding="utf-8")

            # lp_generator 自己監査
            h_res = audit_generated_text(
                html_text,
                compliance_rules=self.gen_cfg.compliance_rules,
                offers=offers,
                target=f"lp_dist/{profile_id}/index.html",
                is_html=True,
                require_pr_disclosure=True,
                require_cons_and_disclaimers=True,
            )
            self.assertTrue(h_res.passed, f"HTML audit failed ({profile_id}): {h_res.violations}")

            m_res = audit_generated_text(
                md_text,
                compliance_rules=self.gen_cfg.compliance_rules,
                offers=offers,
                target=f"lp_dist/{profile_id}/note_article.md",
                is_html=False,
                require_pr_disclosure=True,
                require_cons_and_disclaimers=True,
            )
            self.assertTrue(m_res.passed, f"Markdown audit failed ({profile_id}): {m_res.violations}")

            # ファーストビュー冒頭PR表記とUTM引き継ぎJS
            visible = extract_visible_text(html_text, is_html=True)
            self.assertIn("本ページはプロモーション（PR）を含みます", visible[:500])
            self.assertIn("プロモーション（PR）を含みます", md_text[:400])
            self.assertIn("UTM_PROPAGATION_JS" if False else "propagateUtmLinks", html_text)
            self.assertIn("sanitizeUtmValue", html_text)

            # 外部CTAリンクの rel="noopener noreferrer sponsored" とプレースホルダーURL確認
            self.assertNotIn("javascript:", html_text.lower())
            self.assertIn('rel="noopener noreferrer sponsored"', html_text)

    def test_all_phase1_docs_pass_compliance_and_hard_guardrail_audit(self) -> None:
        """docs/phase1_launch/ 全7ファイルの法規・案件NG・ハードガードレール・.env整合監査."""
        expected_docs = [
            "README.md",
            "01_approval_requests_phase1.md",
            "02_asp_registration_pack.md",
            "03_sns_profiles_and_pinned_posts.md",
            "04_offer_application_templates.md",
            "05_meta_muse_threads_guide.md",
            "06_x_gemini_api_setup.md",
        ]
        for fname in expected_docs:
            fpath = self.phase1_dir / fname
            self.assertTrue(fpath.exists(), f"Phase 1 ドキュメントが不足しています: {fname}")
            text = fpath.read_text(encoding="utf-8")

            res = audit_generated_text(
                text,
                compliance_rules=self.gen_cfg.compliance_rules,
                offers=self.all_offers,
                target=f"docs/phase1_launch/{fname}",
                is_html=False,
                require_pr_disclosure=True,
                require_cons_and_disclaimers=True,
            )
            self.assertTrue(res.passed, f"Phase 1 doc audit failed ({fname}): {res.violations}")

            # PowerShell 5.1 禁止構文 (`&&` コマンド連結) がコードブロックに混入していないこと
            ps_blocks = re.findall(r"```powershell\n(.*?)\n```", text, flags=re.DOTALL)
            for block in ps_blocks:
                self.assertNotIn("&&", block, f"PowerShell 5.1 非互換の '&&' が {fname} に含まれています")

        # .env.example の全主要キーが Phase 1 ガイド群（05/06）で網羅されていること
        env_example = (REPO_ROOT / ".env.example").read_text(encoding="utf-8")
        env_keys = set(re.findall(r"^([A-Z][A-Z0-9_]+)=", env_example, flags=re.MULTILINE))
        combined_guides = (
            (self.phase1_dir / "05_meta_muse_threads_guide.md").read_text(encoding="utf-8")
            + "\n"
            + (self.phase1_dir / "06_x_gemini_api_setup.md").read_text(encoding="utf-8")
        )
        required_doc_keys = {
            "ACTIVE_PROFILE",
            "DRY_RUN",
            "GEMINI_API_KEY",
            "GEMINI_MODEL",
            "X_API_KEY",
            "X_API_SECRET",
            "X_ACCESS_TOKEN",
            "X_ACCESS_TOKEN_SECRET",
            "X_BEARER_TOKEN",
            "META_MUSE_BRIDGE_MODE",
            "META_MUSE_WEBHOOK_URL",
            "META_MUSE_WEBHOOK_SECRET",
            "META_MUSE_MCP_ENDPOINT",
            "THREADS_ACCESS_TOKEN",
            "THREADS_USER_ID",
            "THREADS_APP_ID",
            "THREADS_APP_SECRET",
            "LP_BASE_URL",
        }
        self.assertTrue(required_doc_keys.issubset(env_keys), f"Missing keys in .env.example: {required_doc_keys - env_keys}")
        for key in required_doc_keys:
            self.assertIn(key, combined_guides, f".env.example キー {key} の説明が Phase 1 ガイドにありません")


class TestWebDashboardRealArtifactsE2ESweep(unittest.TestCase):
    """実 lp_dist/・config/・issues/・ComplianceEngine 実出力を用いたダッシュボードHTTP E2Eスイープ."""

    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.temp_repo = Path(self._tmpdir.name)

        # 実リポジトリの成果物一式を隔離コピー
        shutil.copytree(REPO_ROOT / "config", self.temp_repo / "config")
        shutil.copytree(REPO_ROOT / "lp_dist", self.temp_repo / "lp_dist")
        (self.temp_repo / "issues").mkdir(parents=True, exist_ok=True)
        shutil.copy2(REPO_ROOT / "issues" / "index.json", self.temp_repo / "issues" / "index.json")
        (self.temp_repo / ".env").write_text(
            "GEMINI_API_KEY=E2E_DOTENV_MUST_NOT_LEAK_777\n",
            encoding="utf-8",
        )

        # 実コアパイプライン（Module 2 + Module 3）を実行して実 data/*.json を生成
        core_cfg = load_config(self.temp_repo, load_dotenv=False, env_override={"DRY_RUN": "true"})
        batch = generate_drafts(core_cfg, profile="aga", days=1, save=True)
        engine = ComplianceEngine(core_cfg)

        # 正常ドラフト + 意図的な重大違反ドラフト1件を混ぜて審査・分離出力
        bad_post = PostDraft(
            post_id="20261206_e2e_critical_ng",
            profile="aga",
            platform="x",
            slot="night",
            scheduled_at_jst="2026-12-06T22:30:00+09:00",
            golden_ratio_category="education_funnel_cta",
            hook_type="loss_aversion",
            offer_ids=["aga_dmm_online"],
            is_sales_post=True,
            body="あなたはAGAです。絶対に生える薬はこちら https://example.com/ng",
            reply_body="",
            has_pr_disclosure=False,
        )
        engine.review_batch([*batch.posts, bad_post], profile="aga", save=True)

        self.dummy_secrets = {
            "GEMINI_API_KEY": "AIzaSyE2EAuditDummyKey1234567890XYZ",
            "X_API_KEY": "E2E_XKEY_9911223344",
            "X_API_SECRET": "E2E_XSEC_5566778899",
            "X_ACCESS_TOKEN": "E2E_XTOK_1122334455",
            "X_ACCESS_TOKEN_SECRET": "E2E_XTSEC_6677889900",
            "THREADS_ACCESS_TOKEN": "E2E_THRTK_AABBCCDD",
            "META_MUSE_WEBHOOK_SECRET": "E2E_MUSE_HMAC_EEFF0011",
        }
        self.server = create_server(
            host="127.0.0.1",
            port=0,
            repo_root=self.temp_repo,
            env={
                **self.dummy_secrets,
                "DRY_RUN": "true",
                "ACTIVE_PROFILE": "aga",
                "META_MUSE_BRIDGE_MODE": "queue",
            },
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

    def _get(self, path: str) -> tuple[int, dict[str, str], bytes]:
        req = Request(f"{self.base_url}{path}", method="GET")
        try:
            with self._opener.open(req, timeout=5) as resp:
                return resp.status, dict(resp.headers.items()), resp.read()
        except HTTPError as err:
            return err.code, dict(err.headers.items()), err.read()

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

    def test_e2e_lp_preview_serving_and_csp_headers(self) -> None:
        """実 lp_dist/ 全ページ・CSS・JS・note Markdown が /lp/... 経由で正常配信されること."""
        st, _h, raw = self._get("/api/lp")
        self.assertEqual(st, 200)
        lp_info = json.loads(raw.decode("utf-8"))
        self.assertTrue(lp_info["available"])
        self.assertEqual(lp_info["root_name"], "lp_dist")
        self.assertGreaterEqual(len(lp_info["files"]), 7)

        for path, expected_ct, expected_snippet in (
            ("/lp/", "text/html", "プロモーション（PR）を含みます"),
            ("/lp/aga/index.html", "text/html", "DMMオンラインクリニック"),
            ("/lp/hair_removal/index.html", "text/html", "ゴリラクリニック"),
            ("/lp/skincare_d2c/index.html", "text/html", "プロモーション（PR）を含みます"),
            ("/lp/assets/styles.css", "text/css", "--brand-navy"),
            ("/lp/assets/utm.js", "application/javascript", "propagateUtmLinks"),
            ("/lp/aga/note_article.md", "text/markdown", "#PR"),
            ("/lp/hair_removal/note_article.md", "text/markdown", "#PR"),
        ):
            code, headers, data = self._get(path)
            self.assertEqual(code, 200, f"GET {path} failed with {code}")
            lower_h = {k.lower(): v for k, v in headers.items()}
            self.assertIn(expected_ct, lower_h.get("content-type", ""), f"Wrong Content-Type for {path}")
            self.assertIn(expected_snippet, data.decode("utf-8"))
            if expected_ct == "text/html":
                self.assertIn("script-src 'self' 'unsafe-inline'", lower_h.get("content-security-policy", ""))

    def test_e2e_all_six_views_with_real_core_compliance_output_and_zero_secret_leak(self) -> None:
        """ComplianceEngine 実出力を読み込んだ全6ビューE2E・ハードガードレール・シークレット非露出."""
        # 1. コンプラモニターが実 approved_posts.json (6件PASS) と escalations.json (1件ESCALATED) を正確に集計
        st_mon, _h, raw_mon = self._get("/api/compliance/monitor")
        self.assertEqual(st_mon, 200)
        mon = json.loads(raw_mon.decode("utf-8"))
        self.assertEqual(mon["source"], "file")
        self.assertEqual(mon["summary"]["passed_count"], 6)
        self.assertEqual(mon["summary"]["escalated_count"], 1)
        esc_item = next(i for i in mon["items"] if i["post_id"] == "20261206_e2e_critical_ng")
        self.assertTrue(esc_item["escalated"])
        self.assertTrue(esc_item["publish_blocked"])
        self.assertIn("MEDAD_002", esc_item["block_reason"])

        # 2. 承認ゲートが escalations.json 内の approval_requests を自動取込し、ハードロックを維持
        st_app, _h, raw_app = self._get("/api/approvals")
        self.assertEqual(st_app, 200)
        approvals = json.loads(raw_app.decode("utf-8"))
        self.assertEqual(approvals["source"], "file")
        esc_req = next(
            i for i in approvals["items"] if i.get("post_id") == "20261206_e2e_critical_ng"
        )
        self.assertTrue(esc_req["compliance_blocked"])
        self.assertFalse(esc_req["auto_publish"])
        self.assertTrue(esc_req["publish_blocked"])
        self.assertIn("## [APPROVAL REQUEST]", esc_req["approval_markdown"])

        # リスク未確認の直接 Approve は 409 で拒否
        c409, res409 = self._post_json(
            f"/api/approvals/{esc_req['id']}/decision",
            {"decision": "approve", "acknowledge_risk": False},
        )
        self.assertEqual(c409, 409)
        self.assertFalse(res409["auto_publish"])

        # Reject 理由ありで差し戻し永続化
        c200, res200 = self._post_json(
            f"/api/approvals/{esc_req['id']}/decision",
            {"decision": "reject", "reason": "医療診断・断定・本文URL・PR欠落のため却下"},
        )
        self.assertEqual(c200, 200)
        self.assertEqual(res200["item"]["status"], "rejected")

        # 3. Meta Muse / KPI / Integrations / Issues / Overview の全ビュー疎通＆シークレット完全非露出
        for ep in (
            "/",
            "/static/app.js",
            "/static/styles.css",
            "/api/health",
            "/api/overview",
            "/api/approvals",
            "/api/compliance/monitor",
            "/api/muse/queue",
            "/api/muse/mcp-schema",
            "/api/kpi",
            "/api/kpi?mode=sample",
            "/api/integrations/status",
            "/api/issues",
            "/api/lp",
        ):
            code, _headers, raw_body = self._get(ep)
            self.assertEqual(code, 200, f"GET {ep} returned {code}")
            body_text = raw_body.decode("utf-8")
            for sec in self.dummy_secrets.values():
                self.assertNotIn(sec, body_text, f"Secret leaked in {ep}")
                self.assertNotIn(sec[:6], body_text, f"Secret prefix leaked in {ep}")
                self.assertNotIn(sec[-6:], body_text, f"Secret suffix leaked in {ep}")
            self.assertNotIn("E2E_DOTENV_MUST_NOT_LEAK_777", body_text)

        # 4. パストラバーサル遮断（生HTTP）
        for bad_path in ("/../.env", "/lp/../.env", "/static/%2e%2e/.env", "/lp/..%5c.env"):
            conn = http.client.HTTPConnection(self.host, self.port, timeout=5)
            try:
                conn.request("GET", bad_path)
                resp = conn.getresponse()
                body = resp.read()
                self.assertIn(resp.status, (403, 404), f"Expected 403/404 for {bad_path}, got {resp.status}")
                self.assertNotIn(b"E2E_DOTENV_MUST_NOT_LEAK_777", body)
            finally:
                conn.close()


if __name__ == "__main__":
    unittest.main()
