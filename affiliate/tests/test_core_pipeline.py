"""Issue #6 単体・結合テスト: Human-Approval・ハードガードレール4事項・KPI分析・特単交渉・統合パイプライン＆CLI."""

from __future__ import annotations

import io
import json
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from affiliate_ops import cli  # noqa: E402
from affiliate_ops.analytics import AnalyticsEngine, PostMetricRecord  # noqa: E402
from affiliate_ops.approval import (  # noqa: E402
    ApprovalEngine,
    HardGuardrailError,
    validate_hard_guardrails,
)
from affiliate_ops.config_loader import load_config, write_json_utf8  # noqa: E402
from affiliate_ops.models import ApprovalState, ComplianceResult, PostDraft  # noqa: E402
from affiliate_ops.pipeline import PipelineRunner  # noqa: E402


class TestHardGuardrailsAndApproval(unittest.TestCase):
    def setUp(self) -> None:
        self.dummy_secret = "AIzaSyApprovalGuardrailTestSecret98765"
        self.cfg = load_config(
            REPO_ROOT,
            load_dotenv=False,
            env_override={"GEMINI_API_KEY": self.dummy_secret, "DRY_RUN": "true"},
        )

    def test_hard_guardrails_four_prohibitions(self) -> None:
        # 1. 機密情報（PII / 決済 / 口座）禁止
        with self.assertRaises(HardGuardrailError):
            validate_hard_guardrails(action_type="store", payload_text="カード 4111-2222-3333-4444")
        with self.assertRaises(HardGuardrailError):
            validate_hard_guardrails(action_type="store", payload_text="携帯 090-9876-5432")

        # 2. 法的・規約同意の自動実行禁止
        for forbidden_act in ("auto_accept_tos", "auto_register_asp", "auto_create_sns_account", "auto_sign_contract"):
            with self.assertRaises(HardGuardrailError):
                validate_hard_guardrails(action_type=forbidden_act)

        # 3. シークレット平文出力禁止
        with self.assertRaises(HardGuardrailError):
            validate_hard_guardrails(
                action_type="log",
                payload_text=f"key={self.dummy_secret}",
                config=self.cfg,
            )

        # 4. コンプラ未通過・未承認投稿の自動公開禁止
        unapproved = PostDraft(
            post_id="p_unapproved",
            profile="aga",
            platform="x",
            slot="morning",
            scheduled_at_jst="2026-12-07T08:00:00+09:00",
            golden_ratio_category="empathy_aruaru",
            hook_type="loss_aversion",
            offer_ids=[],
            is_sales_post=False,
            body="テスト本文。個人差あり。",
            compliance=ComplianceResult(status="passed", escalated=False),
            approval=ApprovalState(status="pending"),
        )
        with self.assertRaises(HardGuardrailError):
            validate_hard_guardrails(action_type="auto_publish", post=unapproved)

        # 承認済＋コンプラ通過のみ通過
        unapproved.approval.status = "approved"
        res = validate_hard_guardrails(action_type="auto_publish", post=unapproved, config=self.cfg)
        self.assertTrue(res["ok"])

    def test_approval_engine_lifecycle_markdown_and_escalation_lock(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            data_dir = Path(tmpdir)
            engine = ApprovalEngine(self.cfg, data_dir=data_dir)

            passed_post = PostDraft(
                post_id="20261207_aga_x_night_01",
                profile="aga",
                platform="x",
                slot="night",
                scheduled_at_jst="2026-12-07T22:00:00+09:00",
                golden_ratio_category="education_funnel_cta",
                hook_type="loss_aversion",
                offer_ids=["aga_dmm_online"],
                is_sales_post=True,
                body="オンラインAGAの費用と解約条件を整理した。副作用や効果には個人差あり。",
                reply_body="詳細比較（#PR）: https://example.com/aga-guide",
                has_pr_disclosure=True,
                compliance=ComplianceResult(status="passed", rewrite_count=0, escalated=False),
            )
            escalated_post = PostDraft(
                post_id="20261207_aga_x_esc_01",
                profile="aga",
                platform="x",
                slot="night",
                scheduled_at_jst="2026-12-07T23:00:00+09:00",
                golden_ratio_category="education_funnel_cta",
                hook_type="loss_aversion",
                offer_ids=["aga_dmm_online"],
                is_sales_post=True,
                body="あなたはAGA確定です。",
                reply_body="",
                has_pr_disclosure=False,
                compliance=ComplianceResult(
                    status="escalated",
                    rewrite_count=0,
                    escalated=True,
                    escalation_reason="医療診断表現を検知",
                ),
            )

            req_ok = engine.create_post_request(passed_post, seq=1)
            req_esc = engine.create_post_request(escalated_post, seq=2)
            engine.upsert_requests([req_ok, req_esc])

            # 両方のファイルへ永続化されること
            self.assertTrue((data_dir / "approvals.json").exists())
            self.assertTrue((data_dir / "approval_requests.json").exists())

            # SPEC 9.1 標準フォーマット検証
            self.assertIn("## [APPROVAL REQUEST] POST-20261207_aga_x_night_01:", req_ok.markdown_card)
            self.assertIn("`[Approve]` / `[Request Changes]` / `[Reject]`", req_ok.markdown_card)
            self.assertTrue(req_esc.auto_publish_blocked)

            # Reject / Request Changes で理由空は拒否
            with self.assertRaises(ValueError):
                engine.decide(req_ok.request_id, decision="reject", decided_by="owner", comment="")
            with self.assertRaises(ValueError):
                engine.decide(req_ok.request_id, decision="request_changes", decided_by="owner", comment="  ")

            # 承認遷移＆反映
            decided = engine.decide(
                req_ok.request_id,
                decision="approve",
                decided_by="owner",
                comment="OK",
            )
            self.assertEqual(decided.status, "approved")
            self.assertFalse(decided.auto_publish_blocked)

            # エスカレーション案件は仮に判断記録しても自動公開ブロックを維持
            decided_esc = engine.decide(
                req_esc.request_id,
                decision="approve",
                decided_by="owner",
                comment="手動修正予定",
            )
            self.assertTrue(decided_esc.auto_publish_blocked)
            engine.apply_decisions_to_posts([passed_post, escalated_post])
            self.assertTrue(passed_post.is_publishable())
            self.assertEqual(escalated_post.approval.status, "blocked_by_compliance")
            self.assertFalse(escalated_post.is_publishable())


class TestAnalyticsAndNegotiation(unittest.TestCase):
    def setUp(self) -> None:
        self.cfg = load_config(REPO_ROOT, load_dotenv=False, env_override={"DRY_RUN": "true"})

    def test_kpi_report_winning_patterns_insights_merge_and_negotiation_threshold(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            data_dir = Path(tmpdir)
            # Meta Muse MCP 経由で取り込まれたインサイトファイルを用意
            write_json_utf8(
                data_dir / "threads_insights.json",
                {
                    "schema_version": "1.0.0",
                    "insights": [
                        {"post_id": "p_threads_1", "impressions": 22000, "profile_visits": 330}
                    ],
                },
            )
            metrics = [
                PostMetricRecord(
                    post_id="p_x_1",
                    platform="x",
                    hook_type="loss_aversion",
                    golden_ratio_category="education_funnel_cta",
                    offer_ids=["aga_dmm_online"],
                    impressions=20000,
                    profile_visits=300,
                    lp_visits=45,
                    asp_clicks=12,
                    conversions=3,
                    revenue_jpy=48000,
                ),
                PostMetricRecord(
                    post_id="p_threads_1",
                    platform="threads",
                    hook_type="concrete_numbers",
                    golden_ratio_category="comparison_data_verification",
                    offer_ids=["aga_clinic_for"],
                    impressions=1000,  # threads_insights.json の 22000 で上書きされる
                    profile_visits=10,
                    lp_visits=40,
                    asp_clicks=10,
                    conversions=1,
                    revenue_jpy=15000,
                ),
            ]
            analytics = AnalyticsEngine(self.cfg, data_dir=data_dir)
            res = analytics.run_analysis(
                profile="aga",
                post_metrics=metrics,
                offer_monthly_conversions={"aga_dmm_online": 12, "aga_clinic_for": 4},
                save=True,
            )

            self.assertTrue((data_dir / "kpi_report.json").exists())
            self.assertTrue((data_dir / "negotiation_drafts.md").exists())

            # threads_insights の上書き確認: 20000 + 22000 = 42000 (×4週 = 168000)
            self.assertEqual(res.report_dict["summary"]["weekly_impressions"], 42000)
            self.assertEqual(res.report_dict["summary"]["monthly_impressions"], 168000)

            # 推奨黄金比の合計は厳密に 1.0
            rec_weights = res.report_dict["recommended_golden_ratio_weights"]
            self.assertAlmostEqual(sum(rec_weights.values()), 1.0, places=4)

            # CV >= 10 の aga_dmm_online のみ特単交渉メールが起票され、承認キューへ登録
            negs = res.report_dict["special_unit_price_negotiations"]
            self.assertEqual(len(negs), 1)
            self.assertEqual(negs[0]["offer_id"], "aga_dmm_online")
            self.assertEqual(len(res.negotiation_requests), 1)
            self.assertTrue(res.negotiation_requests[0].auto_publish_blocked)

            md_text = (data_dir / "negotiation_drafts.md").read_text(encoding="utf-8")
            self.assertIn("DMMオンラインクリニック", md_text)
            self.assertNotIn("クリニックフォア（オンラインAGA診療）", md_text)
            self.assertIn("自動送信は行われません", md_text)

            # 承認キューに asp_negotiation が永続化されていること
            neg_reqs = ApprovalEngine(self.cfg, data_dir=data_dir).list_requests(
                request_type="asp_negotiation"
            )
            self.assertEqual(len(neg_reqs), 1)

            # 全案件が閾値未満なら特単ドラフトは起票されない
            res_low = analytics.run_analysis(
                profile="aga",
                post_metrics=metrics,
                offer_monthly_conversions={"aga_dmm_online": 3},
                save=False,
            )
            self.assertEqual(len(res_low.negotiation_requests), 0)


class TestIntegratedPipelineAndCli(unittest.TestCase):
    def test_pipeline_run_all_for_aga_and_hair_removal_with_escalation_guard(self) -> None:
        for profile_id in ("aga", "hair_removal"):
            with tempfile.TemporaryDirectory() as tmpdir:
                data_dir = Path(tmpdir)
                cfg = load_config(
                    REPO_ROOT,
                    profile=profile_id,
                    load_dotenv=False,
                    env_override={"DRY_RUN": "true"},
                )
                runner = PipelineRunner(cfg, data_dir=data_dir)
                summary = runner.run_all(
                    profile=profile_id,
                    days=2,
                    start_date=date(2026, 12, 7),
                    approve_for_dry_run_demo=True,
                    include_sample_escalation=True,
                )

                self.assertEqual(summary["status"], "ok")
                self.assertEqual(summary["profile"], profile_id)
                self.assertEqual(summary["compliance"]["escalated"], 1)
                # 先頭6件（承認済）のみ配信、残り（未承認＋エスカレーション）は確実にブロック
                self.assertEqual(summary["publish"]["published_count"], 6)
                self.assertGreaterEqual(summary["publish"]["blocked_count"], 7)
                self.assertEqual(summary["muse_export"]["exported_count"], 3)

                for expected_file in (
                    "trends_and_pains.json",
                    "draft_posts.json",
                    "approved_posts.json",
                    "escalations.json",
                    "approvals.json",
                    "approval_requests.json",
                    "publish_log.json",
                    "muse_queue.json",
                    "kpi_report.json",
                    "negotiation_drafts.md",
                ):
                    self.assertTrue((data_dir / expected_file).exists(), f"{expected_file} 未生成")
                self.assertTrue((data_dir / "muse_queue" / "weekly_prompts.md").exists())
                self.assertGreaterEqual(len(list((data_dir / "muse_queue").glob("handoff_*.json"))), 3)
                self.assertGreaterEqual(len(list((data_dir / "muse_queue").glob("handoff_*.md"))), 3)

                # web-dashboard DashboardStore との実ファイル結合互換検証
                from web_dashboard.store import DashboardStore

                class _IsolatedDashboardStore(DashboardStore):
                    @property
                    def data_dir(self) -> Path:
                        return data_dir

                store = _IsolatedDashboardStore(repo_root=REPO_ROOT)
                approvals_api = store.get_approvals()
                self.assertEqual(approvals_api["source"], "file")
                self.assertGreater(approvals_api["summary"]["total"], 0)
                self.assertGreaterEqual(approvals_api["summary"]["compliance_blocked"], 1)

                comp_api = store.get_compliance_monitor()
                self.assertEqual(comp_api["source"], "file")
                self.assertGreaterEqual(comp_api["summary"]["escalated_count"], 1)

                muse_api = store.get_muse_queue()
                self.assertEqual(muse_api["source"], "file")
                self.assertEqual(muse_api["summary"]["total"], 3)

                kpi_api = store.get_kpi_dashboard()
                self.assertEqual(kpi_api["source"], "file")
                self.assertGreater(kpi_api["summary"]["impressions"], 0)
                self.assertEqual(len(kpi_api["hook_performance"]), 4)
                self.assertGreater(kpi_api["funnel_stages"][0]["current"], 0)

    def test_cli_all_subcommands_end_to_end_and_secret_mask(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            data_dir = Path(tmpdir)
            for cmd in (
                ["--data-dir", str(data_dir), "research", "--profile", "aga"],
                ["--data-dir", str(data_dir), "generate", "--profile", "aga", "--days", "1"],
                ["--data-dir", str(data_dir), "review", "--profile", "aga"],
                ["--data-dir", str(data_dir), "publish", "--dry-run"],
                ["--data-dir", str(data_dir), "muse-export", "--profile", "aga"],
                ["--data-dir", str(data_dir), "analyze", "--profile", "aga"],
                ["--data-dir", str(data_dir), "status", "--profile", "aga"],
            ):
                buf = io.StringIO()
                with redirect_stdout(buf):
                    rc = cli.main(cmd)
                self.assertEqual(rc, 0, f"CLI失敗: {cmd}")
                parsed = json.loads(buf.getvalue())
                self.assertEqual(parsed["command"], cmd[2])

            # 未承認状態では publish が全件ブロックされることを確認
            pub_log = json.loads((data_dir / "publish_log.json").read_text(encoding="utf-8"))
            self.assertEqual(pub_log["published_count"], 0)
            self.assertEqual(pub_log["blocked_count"], 6)

            # 1件承認して再 publish するとその1件だけ配信される
            approvals = json.loads((data_dir / "approvals.json").read_text(encoding="utf-8"))["approvals"]
            first_post_req = next(a for a in approvals if a["request_type"] == "post_publish")
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = cli.main(
                    [
                        "--data-dir",
                        str(data_dir),
                        "approve",
                        "--request-id",
                        first_post_req["request_id"],
                        "--decision",
                        "approve",
                        "--by",
                        "cli-tester",
                    ]
                )
            self.assertEqual(rc, 0)

            buf2 = io.StringIO()
            with redirect_stdout(buf2):
                rc2 = cli.main(["--data-dir", str(data_dir), "publish", "--dry-run"])
            self.assertEqual(rc2, 0)
            pub_res2 = json.loads(buf2.getvalue())
            self.assertEqual(pub_res2["published_count"], 1)
            self.assertEqual(pub_res2["blocked_count"], 5)

    def test_escalation_approval_dedup_and_reject_sync_with_dashboard(self) -> None:
        """Issue #13 回帰テスト: escalations.json / approvals.json / approval_requests.json のID 1対1統一と非重複・Reject同期."""
        from web_dashboard.store import DashboardStore

        with tempfile.TemporaryDirectory() as tmpdir:
            data_dir = Path(tmpdir)
            cfg = load_config(REPO_ROOT, profile="aga", load_dotenv=False, env_override={"DRY_RUN": "true"})
            runner = PipelineRunner(cfg, data_dir=data_dir)
            draft_batch = runner.step_generate(profile="aga", days=1, start_date=date(2026, 12, 7))
            self.assertEqual(len(draft_batch.posts), 6)

            escalated_post = PostDraft(
                post_id="20261207_aga_x_escalated_dup_check",
                profile="aga",
                platform="x",
                slot="night",
                scheduled_at_jst="2026-12-07T23:00:00+09:00",
                golden_ratio_category="education_funnel_cta",
                hook_type="loss_aversion",
                offer_ids=["aga_dmm_online"],
                is_sales_post=True,
                body="あなたはAGA確定なのでフィナステリドを飲むべきです。",
                reply_body="詳細ページ: https://example.com/aga-guide",
                has_pr_disclosure=False,
            )
            review_res = runner.step_review(
                profile="aga",
                posts=[*draft_batch.posts, escalated_post],
                register_approvals=True,
            )
            self.assertEqual(len(review_res.passed_posts), 6)
            self.assertEqual(len(review_res.escalated_posts), 1)

            esc_json = json.loads((data_dir / "escalations.json").read_text(encoding="utf-8"))
            app_json = json.loads((data_dir / "approvals.json").read_text(encoding="utf-8"))
            req_json = json.loads((data_dir / "approval_requests.json").read_text(encoding="utf-8"))

            esc_req_id = esc_json["approval_requests"][0]["request_id"]
            self.assertEqual(esc_json["escalated_posts"][0]["approval"]["request_id"], esc_req_id)

            app_for_esc = [a for a in app_json["approvals"] if a.get("related_post_id") == escalated_post.post_id]
            req_for_esc = [r for r in req_json["requests"] if r.get("related_post_id") == escalated_post.post_id]
            self.assertEqual(len(app_for_esc), 1)
            self.assertEqual(len(req_for_esc), 1)
            self.assertEqual(app_for_esc[0]["request_id"], esc_req_id)
            self.assertEqual(req_for_esc[0]["request_id"], esc_req_id)
            self.assertTrue(app_for_esc[0]["auto_publish_blocked"])
            self.assertEqual(app_for_esc[0]["compliance_status"], "escalated")

            # DashboardStore.get_approvals() で 6 + 1 = 7 件（重複なし！）であることを検証
            class _IsolatedDashboardStore(DashboardStore):
                @property
                def data_dir(self) -> Path:
                    return data_dir

            store = _IsolatedDashboardStore(repo_root=REPO_ROOT)
            before = store.get_approvals()
            self.assertEqual(before["summary"]["total"], 7)
            self.assertEqual(before["summary"]["pending"], 7)
            self.assertEqual(before["summary"]["compliance_blocked"], 1)
            esc_cards = [i for i in before["items"] if i.get("post_id") == escalated_post.post_id]
            self.assertEqual(len(esc_cards), 1)
            self.assertEqual(esc_cards[0]["id"], esc_req_id)
            self.assertTrue(esc_cards[0]["compliance_blocked"])
            self.assertTrue(esc_cards[0]["publish_blocked"])
            self.assertFalse(esc_cards[0]["auto_publish"])

            # DashboardStore 経由で Reject 後も重複カードが一切残存しないこと
            code, decided = store.decide_approval(
                esc_req_id,
                decision="reject",
                reason="医療診断表現およびPR欠落のため却下",
                decided_by="qa-reviewer",
            )
            self.assertEqual(code, 200)
            self.assertEqual(decided["item"]["status"], "rejected")

            after = store.get_approvals()
            self.assertEqual(after["summary"]["total"], 7)
            self.assertEqual(after["summary"]["rejected"], 1)
            self.assertEqual(after["summary"]["pending"], 6)
            after_esc_cards = [i for i in after["items"] if i.get("post_id") == escalated_post.post_id]
            self.assertEqual(len(after_esc_cards), 1)
            self.assertEqual(after_esc_cards[0]["status"], "rejected")

    def test_seed_data_files_have_zero_compliance_ng_violations(self) -> None:
        cfg = load_config(REPO_ROOT, load_dotenv=False, env_override={"DRY_RUN": "true"})
        compiled = [
            (r.rule_id, re.compile(p))
            for r in cfg.compliance_rules.rules
            for p in r.patterns
        ]
        with tempfile.TemporaryDirectory() as tmpdir:
            data_dir = Path(tmpdir)
            runner = PipelineRunner(cfg, data_dir=data_dir)
            runner.run_all(profile="aga", days=2, approve_for_dry_run_demo=True, include_sample_escalation=False)
            for path in sorted(data_dir.rglob("*")):
                if path.is_file() and path.suffix in (".json", ".md"):
                    content = path.read_text(encoding="utf-8")
                    for rule_id, regex in compiled:
                        self.assertIsNone(
                            regex.search(content),
                            f"生成ファイル {path.name} に {rule_id} NG表現が混入",
                        )


if __name__ == "__main__":
    unittest.main()
