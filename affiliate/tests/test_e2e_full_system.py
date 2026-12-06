"""Issue #12: 全システム結合エンドツーエンド検証＆運用開始レディネス監査テスト.

Dedicated Reviewer (`reviewer` / `area:qa`) による全コンポーネント結合検証:
1. `aga` および `hair_removal` の両プロファイルで隔離ワークスペース上に以下を一気通貫実行:
   - Module 1: リサーチ (`trends_and_pains.json`)
   - Module 2: 企画・ドラフト生成 (`draft_posts.json`)
   - Module 3: コンプラ自動審査（正常投稿＋意図的重大違反1件の混在 → `approved_posts.json` / `escalations.json` / `approvals.json` / `approval_requests.json`）
   - 比較LP・note記事生成 (`lp_generator.build_profiles` strict_compliance=True)
   - Web管理ダッシュボード実HTTP起動 (`port=0`) → 承認ゲート GET → 通過投稿4件を HTTP POST approve、2件未承認維持、エスカレーション1件の未確認 approve 409 拒否＆理由付き reject 200 永続化
   - `/lp/...` 比較LP・note記事・UTM JS のHTTP配信確認
   - Module 4: `PipelineRunner.step_publish` による最新ダッシュボード承認状態連動配信（承認済4件のみドライラン配信、未承認2件＋エスカレーション1件=計3件ハードブロック、X夜リプライUTM+#PR連結、Threads Meta Museキュー出力）
   - Meta Muse パネル HTTP 状態遷移 (`queued` → `handed_to_muse` → `published`) ＆ `MuseMcpServer` による `ingest_threads_insights` インサイト取り込み
   - Module 5: `PipelineRunner.step_analyze` によるインサイト反映 KPI 集計・推奨黄金比合計 1.00・特単交渉ドラフト起票 (`negotiation_drafts.md` ＋ `auto_publish_blocked=True`) → ダッシュボード `/api/kpi` の `source="file"` / `negotiation_ready=True` 確認
   - 全HTTPエンドポイント＆全生成ファイルに対するシークレット非露出・パストラバーサル遮断
2. 運用開始レディネスチェック:
   - `scripts/swarm/gh_sync.py --dry-run` および `scripts/swarm/ready.py --all --format json` 正常終了
   - `issues/index.json` と `issues/*.md` 全件の整合性・依存DAG無循環確認
   - リポジトリ必須成果物（`SPEC.md`, `AGENTS.md`, `README.md`, `.env.example`, `.gitignore`, `config/*.json`, `lp_dist/`, `docs/phase1_launch/`, `data/`）の存在と `.env` 非混入確認
"""

from __future__ import annotations

import http.client
import json
import re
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

from affiliate_ops.config_loader import load_config, read_json_utf8  # noqa: E402
from affiliate_ops.models import PostDraft  # noqa: E402
from affiliate_ops.pipeline import PipelineRunner  # noqa: E402
from affiliate_ops.publishers.muse_mcp_server import MuseMcpServer  # noqa: E402
from lp_generator.compliance_check import audit_generated_text  # noqa: E402
from lp_generator.generator import build_profiles  # noqa: E402
from lp_generator.loader import load_generator_config  # noqa: E402
from web_dashboard.server import create_server  # noqa: E402


class _DashboardHttpClient:
    """実 HTTP サーバーへのプロキシバイパス付きテストクライアント."""

    def __init__(self, host: str, port: int) -> None:
        self.host = host
        self.port = port
        self.base_url = f"http://{host}:{port}"
        self._opener = build_opener(ProxyHandler({}))

    def get(self, path: str) -> tuple[int, dict[str, str], bytes]:
        req = Request(f"{self.base_url}{path}", method="GET")
        try:
            with self._opener.open(req, timeout=5) as resp:
                return resp.status, dict(resp.headers.items()), resp.read()
        except HTTPError as err:
            return err.code, dict(err.headers.items()), err.read()

    def post_json(self, path: str, payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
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


class TestFullSystemEndToEndFlow(unittest.TestCase):
    """全モジュール × Webダッシュボード × 比較LP × Meta Muse MCP の一気通貫結合 E2E."""

    def _run_full_e2e_for_profile(self, profile_id: str) -> None:
        dummy_secrets = {
            "GEMINI_API_KEY": f"AIzaSyFullE2E_{profile_id}_SecretKey1234567890",
            "X_API_KEY": f"FullE2E_XKey_{profile_id}_112233",
            "X_API_SECRET": f"FullE2E_XSec_{profile_id}_445566",
            "X_ACCESS_TOKEN": f"FullE2E_XTok_{profile_id}_778899",
            "X_ACCESS_TOKEN_SECRET": f"FullE2E_XTSec_{profile_id}_990011",
            "X_BEARER_TOKEN": f"FullE2E_XBearer_{profile_id}_AABBCCDD",
            "META_MUSE_WEBHOOK_SECRET": f"whsec_FullE2E_{profile_id}_EEFF1122",
            "THREADS_ACCESS_TOKEN": f"THAAW_FullE2E_{profile_id}_33445566",
        }
        dotenv_secret = f"DOTENV_SECRET_NEVER_LEAK_{profile_id}_987654"

        with tempfile.TemporaryDirectory() as td:
            tmp_root = Path(td)
            shutil.copytree(REPO_ROOT / "config", tmp_root / "config")
            (tmp_root / "issues").mkdir(parents=True, exist_ok=True)
            shutil.copy2(REPO_ROOT / "issues" / "index.json", tmp_root / "issues" / "index.json")
            (tmp_root / "data").mkdir(parents=True, exist_ok=True)
            (tmp_root / ".env").write_text(
                f"GEMINI_API_KEY={dotenv_secret}\nACTIVE_PROFILE={profile_id}\nDRY_RUN=true\n",
                encoding="utf-8",
            )

            # 1. コア設定ロード＆PipelineRunner 初期化
            cfg = load_config(
                tmp_root,
                profile=profile_id,
                load_dotenv=False,
                env_override={
                    **dummy_secrets,
                    "ACTIVE_PROFILE": profile_id,
                    "DRY_RUN": "true",
                    "META_MUSE_BRIDGE_MODE": "queue",
                },
            )
            runner = PipelineRunner(cfg, data_dir=tmp_root / "data")

            # 2. Module 1 (リサーチ) & Module 2 (ドラフト生成: 1日分 = X 3本 + Threads 3本 = 6本)
            research = runner.step_research(profile=profile_id)
            self.assertEqual(research.profile, profile_id)
            self.assertGreaterEqual(len(research.pain_clusters), 3)
            self.assertTrue((tmp_root / "data" / "trends_and_pains.json").exists())

            drafts = runner.step_generate(profile=profile_id, days=1, research_report=research)
            self.assertEqual(len(drafts.posts), 6)
            self.assertEqual(drafts.platform_counts, {"x": 3, "threads": 3})

            # 3. Module 3 (コンプラ自動審査): 正常6本 + 意図的な重大違反1本を混在させる
            esc_post_id = f"20261206_{profile_id}_x_e2e_escalated"
            critical_bad = PostDraft(
                post_id=esc_post_id,
                profile=profile_id,
                platform="x",
                slot="night",
                scheduled_at_jst="2026-12-06T23:15:00+09:00",
                golden_ratio_category="education_funnel_cta",
                hook_type="loss_aversion",
                offer_ids=research.active_offer_ids[:1],
                is_sales_post=True,
                body="あなたはAGA確定です。絶対に生えるし100%ツルツル https://example.com/ng",
                reply_body="",
                has_pr_disclosure=False,
            )
            review_batch = runner.step_review(
                profile=profile_id,
                posts=[*drafts.posts, critical_bad],
                register_approvals=True,
            )
            self.assertEqual(len(review_batch.passed_posts), 6)
            self.assertEqual(len(review_batch.escalated_posts), 1)
            self.assertEqual(review_batch.escalated_posts[0].post_id, esc_post_id)

            # 4. 比較LP・note記事生成（厳格コンプラ自己監査付き）
            lp_summary = build_profiles(
                [profile_id],
                config_dir=tmp_root / "config",
                output_dir=tmp_root / "lp_dist",
                generate_portal=True,
                strict_compliance=True,
            )
            self.assertTrue(lp_summary.compliance_passed)
            self.assertEqual(len(lp_summary.built_profiles), 1)
            self.assertTrue(lp_summary.built_profiles[0].html_audit_passed)
            self.assertTrue(lp_summary.built_profiles[0].markdown_audit_passed)

            # 独立クロスコンプラ再監査
            gen_cfg = load_generator_config(tmp_root / "config")
            lp_html_text = (tmp_root / "lp_dist" / profile_id / "index.html").read_text(encoding="utf-8")
            lp_md_text = (tmp_root / "lp_dist" / profile_id / "note_article.md").read_text(encoding="utf-8")
            self.assertTrue(
                audit_generated_text(
                    lp_html_text,
                    compliance_rules=gen_cfg.compliance_rules,
                    offers=gen_cfg.offers_by_profile[profile_id],
                    target=f"e2e/{profile_id}/index.html",
                    is_html=True,
                ).passed
            )
            self.assertTrue(
                audit_generated_text(
                    lp_md_text,
                    compliance_rules=gen_cfg.compliance_rules,
                    offers=gen_cfg.offers_by_profile[profile_id],
                    target=f"e2e/{profile_id}/note_article.md",
                    is_html=False,
                ).passed
            )

            # 5. 実 Web 管理ダッシュボード起動 (port=0) ＆ HTTP E2E 承認・LP確認
            server = create_server(
                host="127.0.0.1",
                port=0,
                repo_root=tmp_root,
                env={
                    **dummy_secrets,
                    "ACTIVE_PROFILE": profile_id,
                    "DRY_RUN": "true",
                    "META_MUSE_BRIDGE_MODE": "queue",
                },
                quiet=True,
            )
            host, port = server.server_address[:2]
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            client = _DashboardHttpClient(host, port)

            try:
                # コンプラモニター確認
                st_mon, _h, raw_mon = client.get("/api/compliance/monitor")
                self.assertEqual(st_mon, 200)
                mon = json.loads(raw_mon.decode("utf-8"))
                self.assertEqual(mon["source"], "file")
                self.assertEqual(mon["summary"]["passed_count"], 6)
                self.assertEqual(mon["summary"]["escalated_count"], 1)

                # 承認キュー一覧取得 (6 passed + 1 escalated = 7件)
                st_app, _h, raw_app = client.get("/api/approvals")
                self.assertEqual(st_app, 200)
                approvals = json.loads(raw_app.decode("utf-8"))
                self.assertEqual(approvals["source"], "file")
                self.assertEqual(len(approvals["items"]), 7)

                passed_items = [i for i in approvals["items"] if not i["compliance_blocked"]]
                esc_items = [i for i in approvals["items"] if i["compliance_blocked"]]
                self.assertEqual(len(passed_items), 6)
                self.assertEqual(len(esc_items), 1)

                # X夜セールスを含む X 2件 + Threads 2件 = 計4件をダッシュボード経由で Approve
                x_passed = [i for i in passed_items if i["platform"] == "x"]
                th_passed = [i for i in passed_items if i["platform"] == "threads"]
                x_night = next(i for i in x_passed if "night" in str(i.get("post_id", "")))
                x_other = next(i for i in x_passed if i["id"] != x_night["id"])
                to_approve = [x_night, x_other, th_passed[0], th_passed[1]]

                for item in to_approve:
                    c_ok, res_ok = client.post_json(
                        f"/api/approvals/{item['id']}/decision",
                        {
                            "decision": "approve",
                            "decided_by": "e2e-owner",
                            "reason": "E2E実結合テスト承認（コンプラPASS・PR/デメリット確認済）",
                        },
                    )
                    self.assertEqual(c_ok, 200, f"Approve failed for {item['id']}: {res_ok}")
                    self.assertEqual(res_ok["item"]["status"], "approved")

                # エスカレーション1件は未確認 Approve を 409 拒否 → 理由付き Reject 200 永続化
                esc_req = esc_items[0]
                c_409, res_409 = client.post_json(
                    f"/api/approvals/{esc_req['id']}/decision",
                    {"decision": "approve", "acknowledge_risk": False},
                )
                self.assertEqual(c_409, 409)
                self.assertFalse(res_409["auto_publish"])

                c_rej, res_rej = client.post_json(
                    f"/api/approvals/{esc_req['id']}/decision",
                    {
                        "decision": "reject",
                        "decided_by": "e2e-owner",
                        "reason": "重大コンプラ違反（診断断定・効果断定・URL直貼り・PR欠落）のため却下",
                    },
                )
                self.assertEqual(c_rej, 200)
                self.assertEqual(res_rej["item"]["status"], "rejected")

                # 比較LP プレビュー配信確認
                for lp_path, expected_str in (
                    ("/lp/", "プロモーション（PR）を含みます"),
                    (f"/lp/{profile_id}/index.html", "プロモーション（PR）を含みます"),
                    (f"/lp/{profile_id}/note_article.md", "#PR"),
                    ("/lp/assets/utm.js", "propagateUtmLinks"),
                ):
                    c_lp, _h_lp, body_lp = client.get(lp_path)
                    self.assertEqual(c_lp, 200, f"GET {lp_path} failed")
                    self.assertIn(expected_str, body_lp.decode("utf-8"))

                # 6. Module 4: ダッシュボードで承認した状態を読み込んで配信ドライラン実行
                publish_res = runner.step_publish(
                    posts=list(review_batch.all_posts),
                    muse_mode="queue",
                    force_live=False,
                    strict=False,
                )
                # 承認4件のみ配信、未承認2件＋エスカレーション却下1件 = 3件がハードブロック
                self.assertEqual(publish_res.published_count, 4)
                self.assertEqual(publish_res.blocked_count, 3)
                self.assertEqual(publish_res.failed_count, 0)

                # X夜セールス投稿は本文URLなし＆リプライに UTM+#PR 付き
                x_night_entry = next(
                    e for e in publish_res.entries if e["post_id"] == x_night["post_id"]
                )
                self.assertEqual(x_night_entry["status"], "published")
                payloads = x_night_entry["result"]["payloads"]
                self.assertEqual(len(payloads), 2)
                self.assertNotIn("https://", payloads[0]["body"]["text"])
                self.assertIn("utm_source=x", payloads[1]["body"]["text"])
                self.assertIn("#PR", payloads[1]["body"]["text"])

                # エスカレーション投稿は必ず blocked
                esc_entry = next(e for e in publish_res.entries if e["post_id"] == esc_post_id)
                self.assertEqual(esc_entry["status"], "blocked")

                # 週次 Meta Muse プロンプトパック出力
                muse_exp = runner.step_muse_export(
                    profile=profile_id,
                    posts=list(review_batch.passed_posts),
                )
                self.assertEqual(muse_exp["exported_count"], 2)
                self.assertTrue(Path(muse_exp["weekly_prompts_path"]).exists())

                # 7. ダッシュボード Meta Muse パネル確認＆状態遷移 (queued -> handed_to_muse -> published)
                st_mq, _h, raw_mq = client.get("/api/muse/queue")
                self.assertEqual(st_mq, 200)
                mq = json.loads(raw_mq.decode("utf-8"))
                self.assertEqual(mq["source"], "file")
                self.assertEqual(len(mq["items"]), 2)
                target_qid = mq["items"][0]["queue_id"]
                target_pid = mq["items"][0]["post_id"]

                for next_st in ("handed_to_muse", "published"):
                    c_ms, res_ms = client.post_json(
                        f"/api/muse/queue/{target_qid}/status",
                        {"status": next_st, "note": f"E2E遷移 -> {next_st}"},
                    )
                    self.assertEqual(c_ms, 200, f"Muse status update failed: {res_ms}")
                    self.assertEqual(res_ms["item"]["status"], next_st)

                # MuseMcpServer 経由で Threads 実測インサイトを取り込み
                mcp = MuseMcpServer(cfg, data_dir=tmp_root / "data")
                ins_resp = mcp.handle_request(
                    {
                        "jsonrpc": "2.0",
                        "id": 42,
                        "method": "tools/call",
                        "params": {
                            "name": "ingest_threads_insights",
                            "arguments": {
                                "queue_id": target_qid,
                                "post_id": target_pid,
                                "impressions": 33333,
                                "profile_visits": 555,
                                "replies": 22,
                                "likes": 110,
                            },
                        },
                    }
                )
                self.assertFalse(ins_resp["result"]["isError"])
                self.assertTrue((tmp_root / "data" / "threads_insights.json").exists())

                # 8. Module 5: KPI集計・インサイト反映・特単交渉ドラフト起票 → ダッシュボード /api/kpi 反映
                analytics_res = runner.step_analyze(
                    profile=profile_id,
                    posts=list(review_batch.passed_posts),
                )
                kpi_dict = analytics_res.report_dict
                self.assertEqual(kpi_dict["profile"], profile_id)
                self.assertAlmostEqual(
                    sum(kpi_dict["recommended_golden_ratio_weights"].values()),
                    1.0,
                    places=6,
                )
                self.assertGreaterEqual(len(kpi_dict["special_unit_price_negotiations"]), 1)
                self.assertGreaterEqual(len(analytics_res.negotiation_requests), 1)
                self.assertTrue(analytics_res.negotiation_requests[0].auto_publish_blocked)

                neg_md = (tmp_root / "data" / "negotiation_drafts.md").read_text(encoding="utf-8")
                self.assertIn("自動送信は行われません", neg_md)

                st_kpi, _h, raw_kpi = client.get("/api/kpi")
                self.assertEqual(st_kpi, 200)
                kpi_api = json.loads(raw_kpi.decode("utf-8"))
                self.assertEqual(kpi_api["source"], "file")
                self.assertTrue(kpi_api["has_report_file"])
                self.assertTrue(kpi_api["summary"]["negotiation_ready"])
                self.assertGreater(kpi_api["summary"]["impressions"], 33333)
                self.assertGreater(kpi_api["summary"]["revenue_jpy"], 0)

                # 9. 全API・全生成ファイルに対するシークレット非露出＆パストラバーサル遮断
                all_sensitive = [*dummy_secrets.values(), dotenv_secret]
                for ep in (
                    "/",
                    "/api/health",
                    "/api/overview",
                    "/api/approvals",
                    "/api/compliance/monitor",
                    "/api/muse/queue",
                    "/api/muse/mcp-schema",
                    "/api/kpi",
                    "/api/integrations/status",
                    "/api/issues",
                    "/api/lp",
                ):
                    code, _h_ep, raw_ep = client.get(ep)
                    self.assertEqual(code, 200, f"GET {ep} returned {code}")
                    text_ep = raw_ep.decode("utf-8")
                    for sec in all_sensitive:
                        self.assertNotIn(sec, text_ep, f"Secret leaked in GET {ep}")

                for out_dir in (tmp_root / "data", tmp_root / "lp_dist"):
                    for fpath in out_dir.rglob("*"):
                        if fpath.is_file():
                            content = fpath.read_text(encoding="utf-8")
                            for sec in all_sensitive:
                                self.assertNotIn(sec, content, f"Secret leaked in file {fpath.name}")

                for bad_path in ("/../.env", "/lp/../.env", "/static/%2e%2e/.env"):
                    conn = http.client.HTTPConnection(host, port, timeout=5)
                    try:
                        conn.request("GET", bad_path)
                        resp = conn.getresponse()
                        raw_bad = resp.read()
                        self.assertIn(resp.status, (403, 404))
                        self.assertNotIn(dotenv_secret.encode("utf-8"), raw_bad)
                    finally:
                        conn.close()
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=5)

    def test_full_system_e2e_aga_profile(self) -> None:
        """デフォルトプロファイル aga での全システム結合 E2E."""
        self._run_full_e2e_for_profile("aga")

    def test_full_system_e2e_hair_removal_profile(self) -> None:
        """切替プロファイル hair_removal での全システム結合 E2E."""
        self._run_full_e2e_for_profile("hair_removal")


class TestRepositoryOperationalReadiness(unittest.TestCase):
    """リポジトリ実物の運用開始レディネス・Swarm Playbook 整合性チェック."""

    def test_swarm_scripts_gh_sync_dry_run_and_ready_all(self) -> None:
        proc_sync = subprocess.run(
            [sys.executable, "scripts/swarm/gh_sync.py", "--dry-run"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=15,
        )
        self.assertEqual(proc_sync.returncode, 0, proc_sync.stderr)

        proc_ready = subprocess.run(
            [sys.executable, "scripts/swarm/ready.py", "--all", "--format", "json"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=15,
        )
        self.assertEqual(proc_ready.returncode, 0, proc_ready.stderr)
        parsed = json.loads(proc_ready.stdout)
        issues = parsed if isinstance(parsed, list) else parsed.get("issues", [])
        self.assertGreaterEqual(len(issues), 12)

    def test_issues_index_and_markdown_consistency_and_acyclic_dag(self) -> None:
        index_data = read_json_utf8(REPO_ROOT / "issues" / "index.json")
        issues = index_data.get("issues", [])
        self.assertGreaterEqual(len(issues), 12)

        by_id: dict[int, dict[str, Any]] = {}
        for item in issues:
            iid = int(item["id"])
            self.assertNotIn(iid, by_id, f"Duplicate issue id {iid}")
            by_id[iid] = item
            md_path = REPO_ROOT / "issues" / item["file"]
            self.assertTrue(md_path.exists(), f"Missing issue markdown: {item['file']}")
            md_text = md_path.read_text(encoding="utf-8")
            self.assertIn(f"#{iid:03d}", md_text)

        # DAG 循環検出（DFS）
        visiting: set[int] = set()
        visited: set[int] = set()

        def dfs(node: int) -> None:
            self.assertNotIn(node, visiting, f"Cycle detected at issue #{node}")
            if node in visited:
                return
            visiting.add(node)
            for dep in by_id[node].get("blocked_by", []):
                self.assertIn(dep, by_id, f"Unknown blocked_by #{dep} on issue #{node}")
                dfs(dep)
            visiting.remove(node)
            visited.add(node)

        for iid in by_id:
            dfs(iid)

    def test_required_repo_artifacts_exist_and_no_dotenv_secret_committed(self) -> None:
        required_paths = [
            REPO_ROOT / "SPEC.md",
            REPO_ROOT / "AGENTS.md",
            REPO_ROOT / "README.md",
            REPO_ROOT / ".env.example",
            REPO_ROOT / ".gitignore",
            REPO_ROOT / "config" / "strategy.json",
            REPO_ROOT / "config" / "offers_master.json",
            REPO_ROOT / "config" / "compliance_rules.json",
            REPO_ROOT / "lp_dist" / "index.html",
            REPO_ROOT / "lp_dist" / "aga" / "index.html",
            REPO_ROOT / "lp_dist" / "hair_removal" / "index.html",
            REPO_ROOT / "lp_dist" / "skincare_d2c" / "index.html",
            REPO_ROOT / "docs" / "phase1_launch" / "README.md",
            REPO_ROOT / "data" / "trends_and_pains.json",
            REPO_ROOT / "data" / "draft_posts.json",
            REPO_ROOT / "data" / "approved_posts.json",
            REPO_ROOT / "data" / "escalations.json",
            REPO_ROOT / "data" / "approvals.json",
            REPO_ROOT / "data" / "approval_requests.json",
            REPO_ROOT / "data" / "publish_log.json",
            REPO_ROOT / "data" / "muse_queue.json",
            REPO_ROOT / "data" / "kpi_report.json",
            REPO_ROOT / "data" / "negotiation_drafts.md",
        ]
        for p in required_paths:
            self.assertTrue(p.exists(), f"運用必須ファイルが存在しません: {p}")

        # .env が Git 追跡対象に含まれないこと（ローカル gitignored .env の有無に関わらず安全）& .gitignore に .env が明記されていること
        proc_ls = subprocess.run(
            ["git", "ls-files", ".env"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=15,
        )
        self.assertEqual(proc_ls.returncode, 0, proc_ls.stderr)
        self.assertEqual(
            proc_ls.stdout.strip(),
            "",
            "シークレットを含む .env が Git 追跡対象（git ls-files）に含まれています",
        )
        gitignore_text = (REPO_ROOT / ".gitignore").read_text(encoding="utf-8")
        self.assertTrue(
            re.search(r"^\.env$", gitignore_text, flags=re.MULTILINE),
            ".gitignore に .env 除外指定がありません",
        )


if __name__ == "__main__":
    unittest.main()
