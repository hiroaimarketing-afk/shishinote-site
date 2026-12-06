"""Issue #3 単体テスト: コンプライアンス自動審査・最大2回自動リライト・強制エスカレーション."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from affiliate_ops.compliance import (  # noqa: E402
    ComplianceEngine,
    check_text_compliance,
)
from affiliate_ops.config_loader import load_config  # noqa: E402
from affiliate_ops.models import ApprovalState, PostDraft  # noqa: E402


def _make_post(**overrides: object) -> PostDraft:
    defaults: dict[str, object] = {
        "post_id": "20261206_aga_x_noon_01",
        "profile": "aga",
        "platform": "x",
        "slot": "noon",
        "scheduled_at_jst": "2026-12-06T12:15:00+09:00",
        "golden_ratio_category": "comparison_data_verification",
        "hook_type": "concrete_numbers",
        "offer_ids": [],
        "is_sales_post": False,
        "body": "主要5社のオンラインAGA診療を診察料・送料・解約条件で比較した。効果・副作用には個人差があるため医師へ確認が必要。",
        "reply_body": "",
        "has_pr_disclosure": False,
    }
    defaults.update(overrides)
    return PostDraft(**defaults)  # type: ignore[arg-type]


class TestComplianceEngine(unittest.TestCase):
    def setUp(self) -> None:
        self.dummy_secret = "AIzaSyComplianceTestSecretKey1234567890"
        self.cfg = load_config(
            REPO_ROOT,
            load_dotenv=False,
            env_override={"GEMINI_API_KEY": self.dummy_secret, "DRY_RUN": "true"},
        )
        self.engine = ComplianceEngine(self.cfg)

    def test_clean_post_passes_without_rewrite(self) -> None:
        post = _make_post()
        reviewed = self.engine.review_post(post)
        self.assertEqual(reviewed.compliance.status, "passed")
        self.assertEqual(reviewed.compliance.rewrite_count, 0)
        self.assertFalse(reviewed.compliance.escalated)
        self.assertEqual(reviewed.compliance.violations, [])

    def test_auto_rewrite_yakuji_keihyo_medad_tone_passes_within_two_retries(self) -> None:
        # 薬機法(効果断定・副作用ゼロ) + 景表法(業界最安) + 医療広告GL(たった7日でフサフサ) + 恐怖煽り(人生終了) + 絵文字超過
        dirty = _make_post(
            body=(
                "今すぐやらないと人生終了！業界最安のAGA薬なら絶対に生えるし副作用ゼロ。"
                "たった7日でフサフサになる😀🔥✨🚀🎉"
            ),
        )
        reviewed = self.engine.review_post(dirty)
        self.assertEqual(reviewed.compliance.status, "passed")
        self.assertFalse(reviewed.compliance.escalated)
        self.assertGreaterEqual(reviewed.compliance.rewrite_count, 1)
        self.assertLessEqual(reviewed.compliance.rewrite_count, 2)
        for ng in ("人生終了", "業界最安", "絶対に生える", "副作用ゼロ", "たった7日でフサフサ"):
            self.assertNotIn(ng, reviewed.body)
        self.assertLessEqual(self.engine.count_emojis(reviewed.body), 3)
        self.assertTrue(self.engine.has_cons_or_nuance(reviewed.body))
        self.assertGreaterEqual(len(reviewed.compliance.rewrite_history), 1)

    def test_max_two_rewrites_boundary_escalates_when_unresolved(self) -> None:
        # 1回で直らず2回でも直らないリライター → ちょうど2回リライト後に強制エスカレーション
        dirty = _make_post(body="このクリニックは業界最安で絶対に生える。効果には個人差あり。")
        calls: list[int] = []

        def stubborn_rewriter(post: PostDraft, _violations: list, attempt: int) -> tuple[str, str]:
            calls.append(attempt)
            return post.body, post.reply_body  # 直さない

        reviewed = self.engine.review_post(dirty, rewriter_callable=stubborn_rewriter)
        self.assertEqual(calls, [1, 2])
        self.assertEqual(reviewed.compliance.rewrite_count, 2)
        self.assertEqual(reviewed.compliance.status, "escalated")
        self.assertTrue(reviewed.compliance.escalated)
        self.assertGreater(len(reviewed.compliance.violations), 0)
        # ハードガードレール: たとえ人間承認フラグが立っていても公開不可
        reviewed.approval = ApprovalState(status="approved")
        self.assertFalse(reviewed.is_publishable())

    def test_succeeds_on_second_rewrite_attempt(self) -> None:
        dirty = _make_post(body="業界最安のプランで絶対に生える。個人差あり。")

        def two_step_rewriter(post: PostDraft, _violations: list, attempt: int) -> tuple[str, str]:
            if attempt == 1:
                return post.body.replace("業界最安", "主要5社比較で費用を抑えやすい水準"), post.reply_body
            return (
                post.body.replace("絶対に生える", "発毛効果が認められている成分の選択肢がある"),
                post.reply_body,
            )

        reviewed = self.engine.review_post(dirty, rewriter_callable=two_step_rewriter)
        self.assertEqual(reviewed.compliance.status, "passed")
        self.assertEqual(reviewed.compliance.rewrite_count, 2)
        self.assertFalse(reviewed.compliance.escalated)

    def test_critical_medical_diagnosis_escalates_immediately_without_rewrite(self) -> None:
        post = _make_post(body="あなたはAGAです。フィナステリドを飲むべきです。副作用に個人差あり。")
        reviewed = self.engine.review_post(post)
        self.assertEqual(reviewed.compliance.status, "escalated")
        self.assertTrue(reviewed.compliance.escalated)
        self.assertEqual(reviewed.compliance.rewrite_count, 0)
        rule_ids = {v.rule_id for v in reviewed.compliance.violations}
        self.assertIn("MEDAD_002", rule_ids)

    def test_critical_defamation_and_sexual_explicit_escalate(self) -> None:
        defam = _make_post(body="〇〇院は詐欺クリニックでぼったくり確定。個人差あり。")
        res1 = self.engine.review_post(defam)
        self.assertEqual(res1.compliance.status, "escalated")
        self.assertEqual(res1.compliance.rewrite_count, 0)
        self.assertIn("DEFAM_001", {v.rule_id for v in res1.compliance.violations})

        explicit = _make_post(body="アダルト動画みたいな過激表現で宣伝。個人差あり。")
        res2 = self.engine.review_post(explicit)
        self.assertEqual(res2.compliance.status, "escalated")
        self.assertIn("DEFAM_001", {v.rule_id for v in res2.compliance.violations})

    def test_stealth_marketing_missing_pr_and_no_false_positive_on_english_words(self) -> None:
        # "PRICE" や "PROFILE" 内の "PR" で誤通過してはいけない！
        sales_no_pr = _make_post(
            slot="night",
            is_sales_post=True,
            golden_ratio_category="education_funnel_cta",
            offer_ids=["aga_dmm_online"],
            body="PRICE比較をPROFILEにまとめました。副作用や効果には個人差があります。",
            reply_body="詳細ページ: https://example.com/aga-guide",
        )
        reviewed = self.engine.review_post(sales_no_pr)
        self.assertEqual(reviewed.compliance.status, "escalated")
        self.assertTrue(reviewed.compliance.escalated)
        self.assertFalse(reviewed.has_pr_disclosure)
        self.assertIn("STEALTH_001", {v.rule_id for v in reviewed.compliance.violations})

        # 正しく #PR があれば通過
        sales_with_pr = _make_post(
            slot="night",
            is_sales_post=True,
            golden_ratio_category="education_funnel_cta",
            offer_ids=["aga_dmm_online"],
            body="オンラインAGAの料金と解約条件を整理した。副作用や効果には個人差あり。",
            reply_body="比較まとめはこちら（#PR）: https://example.com/aga-guide",
        )
        reviewed_ok = self.engine.review_post(sales_with_pr)
        self.assertEqual(reviewed_ok.compliance.status, "passed")
        self.assertTrue(reviewed_ok.has_pr_disclosure)

    def test_offer_specific_ng_keyword_escalates(self) -> None:
        # 「DMMが公式推奨」は aga_dmm_online 固有NG文言（安全置換なし→即エスカレーション）
        post = _make_post(
            slot="night",
            is_sales_post=True,
            offer_ids=["aga_dmm_online"],
            body="DMMが公式推奨する予防プランです。効果には個人差あり。",
            reply_body="詳細（#PR）: https://example.com/aga-guide",
        )
        reviewed = self.engine.review_post(post)
        self.assertEqual(reviewed.compliance.status, "escalated")
        self.assertEqual(reviewed.compliance.rewrite_count, 0)
        self.assertIn("OFFER_NG_001", {v.rule_id for v in reviewed.compliance.violations})

    def test_offer_sns_disallowed_escalates_immediately(self) -> None:
        from dataclasses import replace

        orig_offer = self.cfg.offers_master.offers[0]
        blocked_offer = replace(
            orig_offer,
            sns_policy=replace(orig_offer.sns_policy, x_allowed=False),
        )
        blocked_cfg = replace(
            self.cfg,
            offers_master=replace(
                self.cfg.offers_master,
                offers=(blocked_offer,) + self.cfg.offers_master.offers[1:],
            ),
        )
        engine = ComplianceEngine(blocked_cfg)
        post = _make_post(
            slot="night",
            is_sales_post=True,
            offer_ids=[blocked_offer.offer_id],
            body="比較メモ。効果・副作用には個人差あり。",
            reply_body="比較LP（#PR）: https://example.com/aga-guide",
        )
        reviewed = engine.review_post(post)
        self.assertEqual(reviewed.compliance.status, "escalated")
        self.assertIn("OFFER_SNS_001", {v.rule_id for v in reviewed.compliance.violations})

    def test_x_body_url_auto_moved_to_reply_for_night_sales_and_removed_for_morning(self) -> None:
        night_sales = _make_post(
            slot="night",
            is_sales_post=True,
            golden_ratio_category="education_funnel_cta",
            body="AGAオンライン診療の比較はこちら https://example.com/aga-guide 効果には個人差あり。 #PR",
            reply_body="",
        )
        res_night = self.engine.review_post(night_sales)
        self.assertEqual(res_night.compliance.status, "passed")
        self.assertNotIn("https://", res_night.body)
        self.assertIn("https://example.com/aga-guide", res_night.reply_body)

        morning_post = _make_post(
            slot="morning",
            is_sales_post=False,
            golden_ratio_category="empathy_aruaru",
            body="朝の豆知識 https://example.com/tips 個人差あり。",
        )
        res_morning = self.engine.review_post(morning_post)
        self.assertEqual(res_morning.compliance.status, "passed")
        self.assertNotIn("https://", res_morning.body)

        threads_post = _make_post(
            platform="threads",
            slot="night",
            is_sales_post=False,
            golden_ratio_category="empathy_aruaru",
            body="夜に調べて気づいたこと https://example.com/aga-guide 個人差あり。",
        )
        res_threads = self.engine.review_post(threads_post)
        self.assertEqual(res_threads.compliance.status, "passed")
        self.assertNotIn("https://", res_threads.body)
        self.assertIn("プロフィール", res_threads.body)

    def test_before_after_requires_cost_duration_risk(self) -> None:
        post = _make_post(
            body="ビフォーアフターの変化を整理したメモ。詳細をチェック。",
        )
        reviewed = self.engine.review_post(post)
        self.assertEqual(reviewed.compliance.status, "passed")
        self.assertEqual(reviewed.compliance.rewrite_count, 1)
        self.assertIn("費用", reviewed.body)
        self.assertIn("期間", reviewed.body)
        self.assertIn("副作用", reviewed.body)

    def test_secret_and_pii_leak_escalated_and_redacted_before_persistence(self) -> None:
        secret_post = _make_post(
            post_id="20261206_secret_leak",
            body=f"デバッグ出力: {self.dummy_secret} を貼ってしまった。個人差あり。",
        )
        pii_post = _make_post(
            post_id="20261206_pii_leak",
            body="連絡先 090-1234-5678 と口座番号: 1234567 をメモ。個人差あり。",
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            approved_path = Path(tmpdir) / "approved_posts.json"
            escalations_path = Path(tmpdir) / "escalations.json"
            batch = self.engine.review_batch(
                [secret_post, pii_post],
                save=True,
                approved_path=approved_path,
                escalations_path=escalations_path,
            )
            self.assertEqual(len(batch.passed_posts), 0)
            self.assertEqual(len(batch.escalated_posts), 2)
            raw_esc = escalations_path.read_text(encoding="utf-8")
            self.assertNotIn(self.dummy_secret, raw_esc)
            self.assertNotIn("090-1234-5678", raw_esc)
            self.assertIn("[REDACTED_SECRET]", raw_esc)
            self.assertIn("[REDACTED_PII]", raw_esc)

    def test_batch_enforces_x_daily_sales_limit_and_writes_split_files(self) -> None:
        night_1 = _make_post(
            post_id="20261206_aga_x_night_01",
            slot="night",
            scheduled_at_jst="2026-12-06T21:30:00+09:00",
            is_sales_post=True,
            golden_ratio_category="education_funnel_cta",
            body="夜1本目の検証まとめ。費用・副作用・向き不向きには個人差あり。",
            reply_body="比較LP（#PR）: https://example.com/aga-guide",
        )
        night_2_same_day = _make_post(
            post_id="20261206_aga_x_night_02",
            slot="night",
            scheduled_at_jst="2026-12-06T22:30:00+09:00",
            is_sales_post=True,
            golden_ratio_category="education_funnel_cta",
            body="夜2本目の検証まとめ。費用・副作用・向き不向きには個人差あり。",
            reply_body="比較LP（#PR）: https://example.com/aga-guide",
        )
        morning_sales_invalid = _make_post(
            post_id="20261207_aga_x_morning_sales",
            slot="morning",
            scheduled_at_jst="2026-12-07T08:00:00+09:00",
            is_sales_post=True,
            golden_ratio_category="education_funnel_cta",
            body="朝にセールス投稿をしてしまった例。個人差あり。",
            reply_body="比較LP（#PR）: https://example.com/aga-guide",
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            approved_path = Path(tmpdir) / "approved_posts.json"
            escalations_path = Path(tmpdir) / "escalations.json"
            batch = self.engine.review_batch(
                [night_1, night_2_same_day, morning_sales_invalid],
                save=True,
                approved_path=approved_path,
                escalations_path=escalations_path,
            )
            self.assertEqual(len(batch.passed_posts), 1)
            self.assertEqual(batch.passed_posts[0].post_id, "20261206_aga_x_night_01")
            self.assertEqual(len(batch.escalated_posts), 2)

            approved_json = json.loads(approved_path.read_text(encoding="utf-8"))
            escalations_json = json.loads(escalations_path.read_text(encoding="utf-8"))
            self.assertEqual(approved_json["summary"]["passed"], 1)
            self.assertEqual(approved_json["summary"]["escalated"], 2)
            self.assertEqual(escalations_json["count"], 2)

            # SPEC 9.1 標準フォーマットの確認
            first_card = escalations_json["approval_requests"][0]["markdown_card"]
            self.assertIn("## [APPROVAL REQUEST] ESC-20261206_aga_x_night_02:", first_card)
            self.assertIn("compliance_escalation", first_card)
            self.assertTrue(escalations_json["approval_requests"][0]["auto_publish_blocked"])

            esc_rule_sets = [
                {v["rule_id"] for v in p["compliance"]["violations"]}
                for p in escalations_json["escalated_posts"]
            ]
            self.assertIn("SNS_002", esc_rule_sets[0])
            self.assertIn("SNS_003", esc_rule_sets[1])

    def test_adhoc_check_text_compliance_helper(self) -> None:
        res = check_text_compliance(
            "業界最安で絶対に生える！",
            self.cfg,
            auto_rewrite=True,
        )
        self.assertEqual(res["status"], "passed")
        self.assertEqual(res["rewrite_count"], 1)
        self.assertNotIn("業界最安", res["body"])
        self.assertNotIn("絶対に生える", res["body"])


if __name__ == "__main__":
    unittest.main()
