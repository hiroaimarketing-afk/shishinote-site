"""Issue #4 単体テスト: 企画・ドラフト生成（黄金比・フック4型・X/Threads出し分け・コンプラ適合）."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from collections import Counter
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from affiliate_ops.compliance import ComplianceEngine  # noqa: E402
from affiliate_ops.config_loader import load_config  # noqa: E402
from affiliate_ops.draft_generator import (  # noqa: E402
    HOOK_ORDER,
    allocate_golden_ratio_categories,
    generate_drafts,
)
from affiliate_ops.models import PostDraft  # noqa: E402


class TestDraftGenerator(unittest.TestCase):
    def setUp(self) -> None:
        self.cfg = load_config(REPO_ROOT, load_dotenv=False, env_override={"DRY_RUN": "true"})
        self.compliance = ComplianceEngine(self.cfg)

    def test_golden_ratio_exact_allocation(self) -> None:
        weights = {k: v.weight for k, v in self.cfg.strategy.posting_golden_ratio.items()}
        alloc_10 = allocate_golden_ratio_categories(10, weights)
        counts_10 = Counter(alloc_10)
        self.assertEqual(counts_10["empathy_aruaru"], 3)
        self.assertEqual(counts_10["comparison_data_verification"], 3)
        self.assertEqual(counts_10["failure_loss_avoidance"], 2)
        self.assertEqual(counts_10["education_funnel_cta"], 2)

        alloc_20 = allocate_golden_ratio_categories(20, weights)
        counts_20 = Counter(alloc_20)
        self.assertEqual(counts_20["empathy_aruaru"], 6)
        self.assertEqual(counts_20["comparison_data_verification"], 6)
        self.assertEqual(counts_20["failure_loss_avoidance"], 4)
        self.assertEqual(counts_20["education_funnel_cta"], 4)

    def test_weekly_batch_golden_ratio_hooks_and_platform_rules(self) -> None:
        batch = generate_drafts(
            self.cfg,
            profile="aga",
            days=7,
            start_date=date(2026, 12, 7),
            threads_posts_per_day=3,
            save=False,
        )
        self.assertEqual(batch.platform_counts["x"], 21)
        self.assertEqual(batch.platform_counts["threads"], 21)

        # 全4種のフックが網羅されていること
        for hook_id in HOOK_ORDER:
            self.assertGreater(batch.hook_distribution[hook_id], 0)

        # 黄金比（30/30/20/20）に近いこと（±5%以内）
        for cat_id, info in batch.golden_ratio_summary.items():
            self.assertAlmostEqual(
                info["actual_ratio"],
                info["target_weight"],
                delta=0.05,
                msg=f"カテゴリ {cat_id} の配分ズレが大きい: {info}",
            )

        x_posts = [p for p in batch.posts if p.platform == "x"]
        threads_posts = [p for p in batch.posts if p.platform == "threads"]

        # X 媒体ルール厳守
        sales_by_day: Counter[str] = Counter()
        for post in x_posts:
            self.assertIn(post.hook_type, HOOK_ORDER)
            self.assertLessEqual(len(post.body), 280)
            self.assertNotIn("http://", post.body)
            self.assertNotIn("https://", post.body)
            first_line = post.body.splitlines()[0].strip()
            self.assertGreater(len(first_line), 10)
            if post.is_sales_post:
                self.assertEqual(post.slot, "night")
                sales_by_day[post.scheduled_at_jst[:10]] += 1
                self.assertIn("https://", post.reply_body)
                self.assertIn("utm_source=x", post.reply_body)
                self.assertIn("utm_medium=social", post.reply_body)
                self.assertIn("#PR", post.reply_body)
                self.assertTrue(post.has_pr_disclosure)
            else:
                self.assertEqual(post.reply_body, "")

        # X セールス投稿は1日1件上限
        self.assertGreater(sum(sales_by_day.values()), 0)
        self.assertTrue(all(cnt <= 1 for cnt in sales_by_day.values()))

        # Threads 媒体ルール厳守（会話調・短文改行・本文URL禁止・プロフ誘導）
        for post in threads_posts:
            self.assertIn(post.hook_type, HOOK_ORDER)
            self.assertLessEqual(len(post.body), 500)
            self.assertNotIn("http://", post.body)
            self.assertNotIn("https://", post.body)
            self.assertIn("\n\n", post.body)  # 短文＋改行多め構成
            self.assertIn("utm_source=threads", post.utm_url)
            if post.slot == "night":
                self.assertIn("プロフィール", post.body)
                self.assertIn("PR", post.body)

    def test_threads_two_posts_per_day_option(self) -> None:
        batch = generate_drafts(
            self.cfg,
            profile="aga",
            days=2,
            start_date=date(2026, 12, 7),
            threads_posts_per_day=2,
            save=False,
        )
        self.assertEqual(batch.platform_counts["x"], 6)
        self.assertEqual(batch.platform_counts["threads"], 4)

    def test_all_profiles_initial_drafts_pass_compliance_zero_rewrite(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            for profile_id in ("aga", "hair_removal", "skincare_d2c"):
                out_file = Path(tmpdir) / f"draft_posts_{profile_id}.json"
                batch = generate_drafts(
                    self.cfg,
                    profile=profile_id,
                    days=3,
                    start_date=date(2026, 12, 7),
                    save=True,
                    output_path=out_file,
                )
                self.assertTrue(out_file.exists())
                raw = json.loads(out_file.read_text(encoding="utf-8"))
                self.assertEqual(raw["profile"], profile_id)
                restored = [PostDraft.from_dict(p) for p in raw["posts"]]
                self.assertEqual(len(restored), 18)

                # 生成された初期ドラフトすべてが ComplianceEngine を1発通過（リライト0・エスカレーション0）
                report = self.compliance.review_batch(restored, profile=profile_id, save=False)
                self.assertEqual(
                    len(report.escalated_posts),
                    0,
                    f"profile={profile_id} でエスカレーション発生: "
                    f"{[(p.post_id, [v.rule_id for v in p.compliance.violations]) for p in report.escalated_posts]}",
                )
                self.assertEqual(len(report.passed_posts), len(restored))
                for p in report.passed_posts:
                    self.assertEqual(
                        p.compliance.rewrite_count,
                        0,
                        f"profile={profile_id} post={p.post_id} で初期ドラフトにリライト発生: {p.compliance.rewrite_history}",
                    )


if __name__ == "__main__":
    unittest.main()
