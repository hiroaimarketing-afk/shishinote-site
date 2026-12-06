"""Issue #2 単体テスト: コアモデル・設定ローダー・シークレット保護・リサーチモジュール."""

from __future__ import annotations

import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from affiliate_ops.config_loader import (  # noqa: E402
    load_config,
    load_dotenv_file,
    mask_secret,
    redact_secrets,
)
from affiliate_ops.models import (  # noqa: E402
    ApprovalState,
    ComplianceResult,
    PostDraft,
    ResearchReport,
)
from affiliate_ops.research import run_research  # noqa: E402


class TestConfigLoaderAndSecurity(unittest.TestCase):
    def test_load_default_aga_profile(self) -> None:
        cfg = load_config(REPO_ROOT, load_dotenv=False, env_override={"DRY_RUN": "true"})
        self.assertEqual(cfg.active_profile_id, "aga")
        self.assertTrue(cfg.dry_run)
        self.assertEqual(cfg.get_active_profile().profile_id, "aga")
        self.assertFalse(cfg.strategy.business_model.get("allow_amazon_rakuten_merchandise"))

        aga_offers = cfg.get_offers("aga")
        self.assertEqual(len(aga_offers), 5)
        self.assertTrue(all(o.genre == "aga" for o in aga_offers))
        self.assertIn("aga_dmm_online", [o.offer_id for o in aga_offers])

    def test_profile_switching_hair_removal_and_skincare(self) -> None:
        cfg_hr = load_config(REPO_ROOT, profile="hair_removal", load_dotenv=False)
        self.assertEqual(cfg_hr.active_profile_id, "hair_removal")
        hr_offers = cfg_hr.get_offers()
        self.assertEqual(len(hr_offers), 3)
        self.assertTrue(all(o.genre == "hair_removal" for o in hr_offers))

        cfg_sc = load_config(
            REPO_ROOT,
            load_dotenv=False,
            env_override={"ACTIVE_PROFILE": "skincare_d2c"},
        )
        self.assertEqual(cfg_sc.active_profile_id, "skincare_d2c")
        self.assertEqual(len(cfg_sc.get_offers()), 1)

        with self.assertRaises(ValueError):
            load_config(REPO_ROOT, profile="unknown_genre", load_dotenv=False)

    def test_dotenv_parsing_and_secret_never_exposed(self) -> None:
        dummy_gemini = "AIzaSyTestDummySecretKey1234567890ABCD"
        dummy_x = "X_SUPER_SECRET_TOKEN_VALUE_999888777"
        dummy_threads = "THREADS_LIVE_SECRET_ABCDE123456"

        with tempfile.TemporaryDirectory() as tmpdir:
            env_file = Path(tmpdir) / ".env"
            env_file.write_text(
                "\n".join(
                    [
                        "# comment line",
                        f'GEMINI_API_KEY="{dummy_gemini}"',
                        f"export X_ACCESS_TOKEN='{dummy_x}'",
                        f"THREADS_ACCESS_TOKEN={dummy_threads} # inline comment",
                        "DRY_RUN=false",
                    ]
                ),
                encoding="utf-8",
            )
            parsed = load_dotenv_file(env_file)
            self.assertEqual(parsed["GEMINI_API_KEY"], dummy_gemini)
            self.assertEqual(parsed["X_ACCESS_TOKEN"], dummy_x)
            self.assertEqual(parsed["THREADS_ACCESS_TOKEN"], dummy_threads)

        cfg = load_config(
            REPO_ROOT,
            load_dotenv=False,
            env_override={
                "GEMINI_API_KEY": dummy_gemini,
                "X_ACCESS_TOKEN": dummy_x,
                "THREADS_ACCESS_TOKEN": dummy_threads,
                "THREADS_USER_ID": "12345678",
                "DRY_RUN": "true",
            },
        )
        self.assertEqual(mask_secret(dummy_gemini), "****")
        self.assertEqual(mask_secret(""), "(unset)")

        serialized = json.dumps(cfg.to_safe_dict(), ensure_ascii=False)
        repr_text = repr(cfg)
        for secret in (dummy_gemini, dummy_x, dummy_threads):
            self.assertNotIn(secret, serialized)
            self.assertNotIn(secret[:8], serialized)
            self.assertNotIn(secret[-6:], serialized)
            self.assertNotIn(secret, repr_text)

        status = cfg.get_integration_status()
        self.assertTrue(status["gemini"]["configured"])
        self.assertEqual(status["gemini"]["api_key_status"], "****")
        self.assertTrue(status["meta_muse_threads"]["threads_api_configured"])

        leaked = f"error calling API with {dummy_gemini} and Bearer abcdefghijklmnop"
        redacted = cfg.redact(leaked)
        self.assertNotIn(dummy_gemini, redacted)
        self.assertNotIn("abcdefghijklmnop", redacted)
        self.assertIn("[REDACTED]", redacted)

        # Standalone redact_secrets pattern check
        self.assertNotIn("sk-1234567890abcdef1234", redact_secrets("key=sk-1234567890abcdef1234"))


class TestCoreModels(unittest.TestCase):
    def test_post_draft_is_publishable_hard_guardrail(self) -> None:
        base = PostDraft(
            post_id="20261206_aga_x_night_01",
            profile="aga",
            platform="x",
            slot="night",
            scheduled_at_jst="2026-12-06T22:00:00+09:00",
            golden_ratio_category="education_funnel_cta",
            hook_type="loss_aversion",
            offer_ids=["aga_dmm_online"],
            is_sales_post=True,
            body="結論から言うと、料金と解約条件の確認が重要です。効果には個人差があります。",
            reply_body="詳細比較はこちら（#PR）: https://example.com/aga-guide",
            has_pr_disclosure=True,
            compliance=ComplianceResult(status="pending"),
            approval=ApprovalState(status="pending"),
        )
        self.assertFalse(base.is_publishable())

        # コンプラ合格だけでは公開不可（人間承認必須）
        base.compliance.status = "passed"
        self.assertFalse(base.is_publishable())

        # 人間承認されてもエスカレーションフラグが残っていれば公開不可
        base.approval.status = "approved"
        base.compliance.escalated = True
        self.assertFalse(base.is_publishable())

        # 両条件を完全に満たした場合のみ公開許可
        base.compliance.escalated = False
        self.assertTrue(base.is_publishable())

        restored = PostDraft.from_dict(base.to_dict())
        self.assertEqual(restored.post_id, base.post_id)
        self.assertTrue(restored.is_publishable())


class TestResearchModule(unittest.TestCase):
    def setUp(self) -> None:
        self.cfg = load_config(REPO_ROOT, load_dotenv=False, env_override={"DRY_RUN": "true"})

    def test_offline_research_all_profiles_and_compliance_clean(self) -> None:
        compiled_rules = [
            (rule.rule_id, re.compile(pattern))
            for rule in self.cfg.compliance_rules.rules
            for pattern in rule.patterns
        ]
        expected_hooks = {"loss_aversion", "concrete_numbers", "myth_busting", "target_callout"}

        with tempfile.TemporaryDirectory() as tmpdir:
            for profile_id in ("aga", "hair_removal", "skincare_d2c"):
                out_file = Path(tmpdir) / f"trends_{profile_id}.json"
                report = run_research(self.cfg, profile=profile_id, output_path=out_file, save=True)
                self.assertTrue(out_file.exists())

                loaded = ResearchReport.from_dict(json.loads(out_file.read_text(encoding="utf-8")))
                self.assertEqual(loaded.profile, profile_id)
                self.assertEqual(loaded.generation_mode, "offline_deterministic")
                self.assertGreaterEqual(len(loaded.pain_clusters), 2)
                self.assertGreater(len(loaded.comparison_axes), 0)
                self.assertGreater(len(loaded.common_misconceptions), 0)
                self.assertGreater(len(loaded.verification_ideas), 0)
                self.assertEqual(set(loaded.hook_bank.keys()), expected_hooks)
                for hook_id in expected_hooks:
                    self.assertGreater(len(loaded.hook_bank[hook_id]), 0)

                # リサーチ出力JSON全体（注記含む）に薬機法/景表法NGパターンが一切混入していないことを検証
                dump_text = json.dumps(loaded.to_dict(), ensure_ascii=False)
                for rule_id, regex in compiled_rules:
                    self.assertIsNone(
                        regex.search(dump_text),
                        f"profile={profile_id} の出力に {rule_id} NG表現が混入",
                    )
                self.assertIn("個人差", dump_text)

    def test_custom_keywords_and_llm_hook_with_fallback(self) -> None:
        def fake_llm(_prompt: str) -> str:
            return json.dumps(
                {
                    "verification_ideas": ["オンライン診療の当日キャンセル規約と再予約手順の比較"],
                    "common_misconceptions": ["オンライン診療は問診票だけで医師と話せないという誤解"],
                },
                ensure_ascii=False,
            )

        report = run_research(
            self.cfg,
            profile="aga",
            keywords=["AGA 初期脱毛 乗り越え方"],
            save=False,
            llm_callable=fake_llm,
        )
        self.assertEqual(report.generation_mode, "gemini_api_enriched")
        self.assertIn("AGA 初期脱毛 乗り越え方", report.keyword_seeds)
        self.assertTrue(any(c.cluster_id == "aga_pain_custom_01" for c in report.pain_clusters))
        self.assertIn("オンライン診療の当日キャンセル規約と再予約手順の比較", report.verification_ideas)

        # LLM失敗時も例外で落とさず安全にフォールバック
        def failing_llm(_prompt: str) -> str:
            raise RuntimeError("network unreachable")

        fallback_report = run_research(
            self.cfg,
            profile="aga",
            save=False,
            llm_callable=failing_llm,
        )
        self.assertEqual(fallback_report.generation_mode, "offline_deterministic_fallback")
        self.assertGreaterEqual(len(fallback_report.pain_clusters), 5)


if __name__ == "__main__":
    unittest.main()
