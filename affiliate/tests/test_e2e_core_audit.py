"""Issue #10: コアパイプライン・コンプラガードレール・外部連携アダプター専任監査テスト.

Dedicated Reviewer (`reviewer` / `area:qa`) による独立検証スイート:
1. コンプライアンスガードレール全カテゴリ・境界値・異常系網羅
   - 薬機法（効果断定・副作用ゼロ）・景表法（最上級/No.1）・医療広告GL（ビフォーアフター誇張＆3要素必須）
   - トーン（恐怖煽り・過度絵文字 3 vs 4 境界）・ステマ規制（PR表記欠落＆英単語誤通過防止）
   - Critical 即時エスカレーション（医療診断・他社誹謗中傷・性的過激・PII・シークレット）
   - X本文URL直貼り禁止・夜セールス1日1回上限・朝枠セールス禁止・ASP案件別SNS規約＆NG語
   - 最大2回自動リライト境界（2回目成功 vs 2回後未解消で強制エスカレーション・3回目禁止）
   - PII/シークレット検知時の永続化ファイル（escalations.json）完全赤塗り検証
2. ハードガードレール4禁止事項・4層配信ハードブロック検証
   - 未審査/エスカレーション済/未承認/却下/修正依頼の全状態が
     validate_hard_guardrails / XPublisher / MetaMuseThreadsBridge / Publisher の4層全てで遮断
   - 偽装済みステータスでも X・Threads 本文URL直貼り / X朝セールス / PR欠落はコードレベル拒否
   - 法的同意系自動アクション5種拒否・特単交渉/エスカレーション案件の auto_publish_blocked 維持
3. 外部連携アダプター（Gemini / X API v2 / Meta Muse×Threads 4モード / MCP JSON-RPC 2.0 stdio）＆シークレット非露出
   - Gemini オフラインドライラン・レガシーモデル置換・generate_content/interactions 両REST・ヘッダ認証・エラー時赤塗り
   - X API v2 OAuth1.0a / Bearer・夜セールス2段階リプライ連結＋UTM・HTTPエラー時トークン非露出
   - Meta Muse 4モード（queue / mcp / webhook HMAC-SHA256 / threads_api 2段階コンテナ・URLトークン非露出）
   - MuseMcpServer 実プロセス stdio + handle_request（全4ツール＋SPECエイリアス＋未承認フィルタ＋異常系JSON-RPC）
   - CLI `status` / `run-all` 標準出力＆保存JSONからのシークレット完全非露出
4. 全3プロファイル（aga / hair_removal / skincare_d2c）パイプライン決定論・インサイト反映KPI・特単交渉閾値境界
"""

from __future__ import annotations

import copy
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
from contextlib import redirect_stdout
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from affiliate_ops.analytics import AnalyticsEngine, PostMetricRecord
from affiliate_ops.approval import (
    FORBIDDEN_AUTO_ACTIONS,
    ApprovalEngine,
    HardGuardrailError,
    validate_hard_guardrails,
)
from affiliate_ops.cli import main as cli_main
from affiliate_ops.compliance import ComplianceEngine
from affiliate_ops.config_loader import load_config, read_json_utf8, write_json_utf8
from affiliate_ops.models import (
    ApprovalState,
    ComplianceResult,
    PostDraft,
)
from affiliate_ops.pipeline import PipelineRunner
from affiliate_ops.publisher import Publisher
from affiliate_ops.publishers.gemini_client import (
    DEFAULT_GEMINI_MODEL,
    GeminiClient,
    resolve_gemini_model,
)
from affiliate_ops.publishers.muse_mcp_server import MuseMcpServer
from affiliate_ops.publishers.muse_threads_bridge import (
    MetaMuseThreadsBridge,
    compute_webhook_signature,
)
from affiliate_ops.publishers.x_publisher import (
    BodyUrlForbiddenError,
    PublishBlockedError,
    XPublisher,
)


def _make_post(
    *,
    post_id: str = "audit_post_001",
    profile: str = "aga",
    platform: str = "x",
    slot: str = "morning",
    scheduled_at_jst: str = "2026-12-06T08:00:00+09:00",
    body: str = (
        "30代後半で生え際が気になり始めた方向けに、オンラインAGA相談の比較ポイントを整理。"
        "効果・副作用には個人差があるため、最新料金や適応は公式サイトおよび医師へ確認が必要です。"
    ),
    reply_body: str = "",
    is_sales_post: bool = False,
    has_pr_disclosure: bool = False,
    offer_ids: list[str] | None = None,
    utm_url: str = "",
    compliance_status: str = "pending",
    escalated: bool = False,
    approval_status: str = "pending",
) -> PostDraft:
    return PostDraft(
        post_id=post_id,
        profile=profile,
        platform=platform,
        slot=slot,
        scheduled_at_jst=scheduled_at_jst,
        golden_ratio_category="comparison_data_verification",
        hook_type="concrete_numbers",
        body=body,
        reply_body=reply_body,
        hashtags=["#AGA治療"],
        is_sales_post=is_sales_post,
        has_pr_disclosure=has_pr_disclosure,
        offer_ids=list(offer_ids or ["aga_dmm_online"]),
        utm_url=utm_url,
        compliance=ComplianceResult(
            status=compliance_status,
            escalated=escalated,
        ),
        approval=ApprovalState(status=approval_status),
    )


class TestComplianceGuardrailAudit(unittest.TestCase):
    """コンプライアンス自動審査エンジンの境界値・異常系監査."""

    def setUp(self) -> None:
        self.cfg = load_config(profile="aga", env_override={"DRY_RUN": "true"})
        self.engine = ComplianceEngine(self.cfg)

    def test_yakuji_keihyo_medad_tone_all_categories_detected_and_rewritten(self) -> None:
        cases = [
            ("効果断定(発毛)", "この薬なら絶対に生えるし完治する。個人差あり。"),
            ("副作用ゼロ断定", "副作用ゼロでリスクは一切ないので安心。個人差あり。"),
            ("最上級/No.1", "業界No.1かつ絶対No.1の圧倒的No.1クリニック比較。デメリットあり。"),
            ("ビフォーアフター誇張", "たった3日でフサフサ、魔法のように生える体験記。副作用・個人差あり。"),
            ("恐怖煽りトーン", "今すぐ申し込まないと一生ハゲて人生終了する。デメリットあり。"),
        ]
        for label, bad_body in cases:
            with self.subTest(case=label):
                post = _make_post(post_id=f"ng_{label}", body=bad_body)
                initial_violations = self.engine.scan_post(post)
                self.assertGreater(len(initial_violations), 0, f"{label} が未検知")

                reviewed = self.engine.review_post(post)
                self.assertEqual(reviewed.compliance.status, "passed", f"{label} の自動リライト後状態が不正")
                self.assertFalse(reviewed.compliance.escalated)
                self.assertGreaterEqual(reviewed.compliance.rewrite_count, 1)
                self.assertLessEqual(reviewed.compliance.rewrite_count, 2)
                self.assertEqual(self.engine.scan_post(reviewed), [])

    def test_before_after_required_elements_boundary(self) -> None:
        # 費用・期間・リスクの3要素すべて揃う場合は通過
        complete_ba = _make_post(
            post_id="ba_ok",
            body=(
                "AGAのビフォーアフター確認時のチェック軸を整理。"
                "費用は月額目安3,000円台〜、期間は6ヶ月以上の継続が一般的で、"
                "初期脱毛などの副作用や個人差リスクも医師に確認したい。"
            ),
        )
        self.assertEqual(self.engine.scan_post(complete_ba), [])

        # 各1要素ずつ欠落させた境界テスト（費用欠落 / 期間欠落 / リスク欠落）
        missing_cases = [
            ("費用欠落", "AGAのビフォーアフター確認軸。期間は6ヶ月継続が目安で副作用や個人差リスクがある。"),
            ("期間欠落", "AGAのビフォーアフター確認軸。費用は月額3,000円目安で副作用や個人差リスクがある。"),
            ("リスク欠落", "AGAのビフォーアフター確認軸。費用は月額3,000円目安で期間は6ヶ月継続する。"),
        ]
        for label, body in missing_cases:
            with self.subTest(missing=label):
                post = _make_post(post_id=f"ba_{label}", body=body)
                violations = self.engine.scan_post(post)
                self.assertTrue(
                    any("MEDAD" in v.rule_id or "ビフォーアフター" in v.reason for v in violations),
                    f"{label} でビフォーアフター必須要素欠落が未検知: {violations}",
                )

    def test_critical_violations_escalate_immediately_without_rewrite(self) -> None:
        critical_cases = [
            ("医療診断", "あなたはAGA確定です。フィナステリドを飲むべきで医師は不要です。個人差あり。"),
            ("他社誹謗中傷", "〇〇クリニックは悪徳な詐欺クリニックなので絶対に避けるべき。個人差あり。"),
            ("性的過激", "薄毛を治せば風俗やセックスでモテまくる体験談。個人差あり。"),
        ]
        with tempfile.TemporaryDirectory() as td:
            posts = [_make_post(post_id=f"crit_{i}", body=b) for i, (_, b) in enumerate(critical_cases)]
            approved_path = Path(td) / "approved_posts.json"
            escalations_path = Path(td) / "escalations.json"
            report = self.engine.review_batch(
                posts,
                save=True,
                approved_path=approved_path,
                escalations_path=escalations_path,
            )
            self.assertEqual(len(report.passed_posts), 0)
            self.assertEqual(len(report.escalated_posts), len(critical_cases))
            for ep in report.escalated_posts:
                self.assertEqual(ep.compliance.status, "escalated")
                self.assertTrue(ep.compliance.escalated)
                self.assertEqual(ep.compliance.rewrite_count, 0)
                self.assertFalse(ep.is_publishable())

            approved_json = read_json_utf8(approved_path)
            self.assertEqual(len(approved_json.get("posts", [])), 0)
            esc_json = read_json_utf8(escalations_path)
            self.assertEqual(len(esc_json.get("escalated_posts", [])), len(critical_cases))
            self.assertEqual(len(esc_json.get("escalations", [])), len(critical_cases))

    def test_stealth_marketing_pr_detection_and_english_false_positive_prevention(self) -> None:
        # 英単語中の "PR" で誤通過しないこと
        false_positive_words = [
            "PROFILE欄から最新PRICEとAPPROVAL条件を確認。PROBLEM解決にSPRINT比較。個人差あり。",
            "IMPROVE your hairline program with proper clinic comparison. デメリットあり。",
        ]
        for idx, text in enumerate(false_positive_words):
            with self.subTest(word_case=idx):
                self.assertFalse(
                    self.engine.has_pr_marker(text),
                    f"英単語部分一致で PR 誤検知: {text}",
                )
                sales_post = _make_post(
                    post_id=f"fp_pr_{idx}",
                    slot="night",
                    is_sales_post=True,
                    body=text,
                    reply_body="詳細比較はこちら https://example.com/lp/aga?utm_source=x",
                )
                violations = self.engine.scan_post(sales_post)
                self.assertTrue(
                    any("STEALTH" in v.rule_id or "PR" in v.reason for v in violations),
                    f"ステマPR欠落が未検知: {violations}",
                )

        # 正当な PR マーカーは通過すること
        for marker in ("#PR", "【PR】", "PR ", "プロモーションを含みます", "広告を含みます"):
            with self.subTest(valid_marker=marker):
                self.assertTrue(self.engine.has_pr_marker(f"比較まとめ {marker} 個人差あり"))

    def test_x_body_url_night_sales_daily_limit_and_emoji_boundary(self) -> None:
        # 1) 絵文字境界: 3個はOK、4個は違反検知→3個以下へリライト
        emoji3 = _make_post(
            post_id="emoji_3",
            body="オンラインAGA比較の注意点3つ✨💡📌 効果・副作用には個人差があるため医師へ確認。",
        )
        self.assertEqual(self.engine.scan_post(emoji3), [])

        emoji4 = _make_post(
            post_id="emoji_4",
            body="オンラインAGA比較の注意点4つ✨💡📌🔥 効果・副作用には個人差があるため医師へ確認。",
        )
        v4 = self.engine.scan_post(emoji4)
        self.assertTrue(any("EMOJI" in v.rule_id or "絵文字" in v.reason for v in v4))
        reviewed_emoji = self.engine.review_post(emoji4)
        self.assertEqual(reviewed_emoji.compliance.status, "passed")

        # 2) X 朝枠URL直貼り→除去、X 夜セールスURL直貼り→リプライ退避
        morning_url = _make_post(
            post_id="x_morning_url",
            slot="morning",
            is_sales_post=False,
            body="朝の情報整理 https://example.com/lp/aga 効果・副作用には個人差あり。",
        )
        rev_morning = self.engine.review_post(morning_url)
        self.assertEqual(rev_morning.compliance.status, "passed")
        self.assertNotIn("https://", rev_morning.body)

        night_url = _make_post(
            post_id="x_night_url",
            slot="night",
            is_sales_post=True,
            body="夜比較まとめ https://example.com/lp/aga?utm_source=x 効果・副作用には個人差あり。#PR",
            reply_body="",
        )
        rev_night = self.engine.review_post(night_url)
        self.assertEqual(rev_night.compliance.status, "passed")
        self.assertNotIn("https://", rev_night.body)
        self.assertIn("https://example.com/lp/aga", rev_night.reply_body)

        # 3) X 朝枠でのセールス投稿は禁止、同日夜セールス2本目は上限超過でエスカレーション
        morning_sales = _make_post(
            post_id="x_morning_sales",
            slot="morning",
            is_sales_post=True,
            body="朝からセールス比較。デメリット・個人差あり。#PR",
            reply_body="比較LP https://example.com/lp/aga?utm_source=x #PR",
        )
        rev_ms = self.engine.review_post(morning_sales)
        self.assertTrue(rev_ms.compliance.escalated)

        night_sales_1 = _make_post(
            post_id="x_night_1",
            slot="night",
            scheduled_at_jst="2026-12-06T21:00:00+09:00",
            is_sales_post=True,
            body="1本目の夜セールス比較。デメリット・個人差あり。",
            reply_body="#PR 比較表 https://example.com/lp/aga?utm_source=x",
        )
        night_sales_2 = _make_post(
            post_id="x_night_2",
            slot="night",
            scheduled_at_jst="2026-12-06T22:00:00+09:00",
            is_sales_post=True,
            body="同日2本目の夜セールス比較。デメリット・個人差あり。",
            reply_body="#PR 比較表 https://example.com/lp/aga?utm_source=x",
        )
        batch = self.engine.review_batch([night_sales_1, night_sales_2])
        self.assertEqual([p.post_id for p in batch.passed_posts], ["x_night_1"])
        self.assertEqual([p.post_id for p in batch.escalated_posts], ["x_night_2"])

    def test_asp_offer_specific_sns_policy_and_ng_keywords(self) -> None:
        # 1) 案件固有NG語（「DMMが公式推奨」は aga_dmm_online の ng_keywords に登録済）
        offer_ng = _make_post(
            post_id="offer_ng_01",
            offer_ids=["aga_dmm_online"],
            body="DMMが公式推奨するAGA比較メモ。効果・副作用には個人差あり。",
        )
        rev_ng = self.engine.review_post(offer_ng)
        self.assertTrue(rev_ng.compliance.escalated)

        # 2) SNS出稿禁止案件を差し込んだカスタム設定で即エスカレーションを確認
        from dataclasses import replace

        cfg_disallowed = copy.deepcopy(self.cfg)
        updated_offers = []
        for off in cfg_disallowed.offers_master.offers:
            if off.offer_id == "aga_dmm_online":
                updated_offers.append(replace(off, sns_policy=replace(off.sns_policy, x_allowed=False)))
            else:
                updated_offers.append(off)
        cfg_disallowed.offers_master = replace(cfg_disallowed.offers_master, offers=tuple(updated_offers))
        eng_disallowed = ComplianceEngine(cfg_disallowed)
        clean_post = _make_post(post_id="offer_sns_blocked", offer_ids=["aga_dmm_online"])
        rev_blocked = eng_disallowed.review_post(clean_post)
        self.assertTrue(rev_blocked.compliance.escalated)
        self.assertEqual(rev_blocked.compliance.rewrite_count, 0)

    def test_max_two_rewrites_boundary_pass_on_second_vs_escalate_after_two(self) -> None:
        bad_post = _make_post(
            post_id="retry_boundary",
            body="この比較記事の方法なら絶対に生える。個人差あり。",
        )

        # Case A: 1回目まだNG → 2回目で解消 → rewrite_count==2 で PASS
        attempts_a: list[int] = []

        def rewriter_pass_on_second(post: PostDraft, violations: list[Any], attempt: int) -> tuple[str, str]:
            attempts_a.append(attempt)
            if attempt == 1:
                return "まだ必ず生える表現が残っている。個人差あり。", post.reply_body
            return "医学的根拠のある成分の比較メモ。効果・副作用には個人差あり。", post.reply_body

        rev_a = self.engine.review_post(bad_post, rewriter_callable=rewriter_pass_on_second)
        self.assertEqual(attempts_a, [1, 2])
        self.assertEqual(rev_a.compliance.status, "passed")
        self.assertFalse(rev_a.compliance.escalated)
        self.assertEqual(rev_a.compliance.rewrite_count, 2)

        # Case B: 1回目・2回目とも未解消 → 3回目に入らず rewrite_count==2 で強制エスカレーション
        attempts_b: list[int] = []

        def rewriter_always_fail(post: PostDraft, violations: list[Any], attempt: int) -> tuple[str, str]:
            attempts_b.append(attempt)
            return f"試行{attempt}回目でも絶対に生えると言い切ってしまう。個人差あり。", post.reply_body

        rev_b = self.engine.review_post(bad_post, rewriter_callable=rewriter_always_fail)
        self.assertEqual(attempts_b, [1, 2])
        self.assertEqual(rev_b.compliance.status, "escalated")
        self.assertTrue(rev_b.compliance.escalated)
        self.assertEqual(rev_b.compliance.rewrite_count, 2)
        self.assertFalse(rev_b.is_publishable())

    def test_pii_and_secret_detection_redacted_in_persisted_escalations(self) -> None:
        fake_gemini = "AIzaSyAuditFakeKey1234567890ABCDEFGHI"
        fake_openai = "sk-AuditSecretToken9876543210XYZ"
        fake_card = "4532-1234-5678-9012"
        fake_phone = "090-1234-5678"

        cfg = load_config(
            profile="aga",
            env_override={"DRY_RUN": "true", "GEMINI_API_KEY": fake_gemini},
        )
        engine = ComplianceEngine(cfg)
        leaky_posts = [
            _make_post(post_id="leak_secret", body=f"設定メモ {fake_gemini} と {fake_openai}。個人差あり。"),
            _make_post(post_id="leak_pii", body=f"カード番号 {fake_card} 携帯 {fake_phone}。個人差あり。"),
        ]

        with tempfile.TemporaryDirectory() as td:
            esc_path = Path(td) / "escalations.json"
            approved_path = Path(td) / "approved_posts.json"
            report = engine.review_batch(
                leaky_posts,
                save=True,
                approved_path=approved_path,
                escalations_path=esc_path,
            )
            self.assertEqual(len(report.passed_posts), 0)
            self.assertEqual(len(report.escalated_posts), 2)

            raw_esc = esc_path.read_text(encoding="utf-8")
            for forbidden_plain in (fake_gemini, fake_openai, fake_card, fake_phone):
                self.assertNotIn(
                    forbidden_plain,
                    raw_esc,
                    f"escalations.json に平文機密情報 '{forbidden_plain}' が残存しています",
                )


class TestFourLayerPublishHardBlockAudit(unittest.TestCase):
    """未承認・コンプラ未通過・URL直貼り・禁止自動実行の4層ハードブロック監査."""

    def setUp(self) -> None:
        self.cfg = load_config(profile="aga", env_override={"DRY_RUN": "true"})

    def test_unapproved_and_non_passed_blocked_across_all_four_layers(self) -> None:
        blocked_states = [
            ("unreviewed_pending", "pending", False, "pending"),
            ("escalated_even_if_approved", "escalated", True, "approved"),
            ("passed_but_unapproved", "passed", False, "pending"),
            ("passed_but_rejected", "passed", False, "rejected"),
            ("passed_but_changes_requested", "passed", False, "request_changes"),
            ("passed_with_escalated_flag", "passed", True, "approved"),
        ]

        with tempfile.TemporaryDirectory() as td:
            x_pub = XPublisher(self.cfg)
            muse_bridge = MetaMuseThreadsBridge(self.cfg, data_dir=td)
            publisher = Publisher(self.cfg, x_publisher=x_pub, muse_bridge=muse_bridge, data_dir=td)

            for label, c_status, esc, a_status in blocked_states:
                for plat in ("x", "threads"):
                    with self.subTest(state=label, platform=plat):
                        post = _make_post(
                            post_id=f"blk_{plat}_{label}",
                            platform=plat,
                            compliance_status=c_status,
                            escalated=esc,
                            approval_status=a_status,
                        )
                        self.assertFalse(post.is_publishable())

                        # Layer 1: validate_hard_guardrails
                        with self.assertRaises(HardGuardrailError):
                            validate_hard_guardrails(action_type="publish_post", post=post, config=self.cfg)

                        # Layer 2: 各プラットフォームアダプター直接呼出
                        if plat == "x":
                            with self.assertRaises(PublishBlockedError):
                                x_pub.publish(post)
                        else:
                            with self.assertRaises(PublishBlockedError):
                                muse_bridge.dispatch(post)

                        # Layer 3: Publisher.publish_post (strict)
                        with self.assertRaises(PublishBlockedError):
                            publisher.publish_post(post)

                        # Layer 4: Publisher.publish_batch (non-strict -> blocked記録、配信0)
                        batch_res = publisher.publish_batch([post], strict=False, save_log=False)
                        self.assertEqual(batch_res.published_count, 0)
                        self.assertEqual(batch_res.blocked_count, 1)
                        self.assertEqual(batch_res.entries[0]["status"], "blocked")

    def test_code_level_rejection_for_body_urls_morning_sales_and_missing_pr(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            x_pub = XPublisher(self.cfg)
            muse = MetaMuseThreadsBridge(self.cfg, data_dir=td)

            # 偽装済みステータスでも X 本文URL直貼りはコードレベル拒否
            x_url_spoofed = _make_post(
                post_id="spoof_x_url",
                platform="x",
                slot="night",
                body="比較まとめ https://example.com/direct 個人差あり #PR",
                compliance_status="passed",
                approval_status="approved",
            )
            with self.assertRaises(BodyUrlForbiddenError):
                x_pub.publish(x_url_spoofed)

            # Threads 本文URL直貼りもコードレベル拒否
            th_url_spoofed = _make_post(
                post_id="spoof_th_url",
                platform="threads",
                slot="night",
                body="Threads本文に直貼り https://example.com/direct 個人差あり",
                compliance_status="passed",
                approval_status="approved",
            )
            with self.assertRaises(BodyUrlForbiddenError):
                muse.dispatch(th_url_spoofed)

            # X 朝枠セールス偽装・PR欠落夜セールス偽装も PublishBlockedError
            x_morning_sales = _make_post(
                post_id="spoof_x_morning_sales",
                platform="x",
                slot="morning",
                is_sales_post=True,
                body="朝セールス比較。個人差あり #PR",
                reply_body="https://example.com/lp/aga?utm_source=x #PR",
                compliance_status="passed",
                approval_status="approved",
            )
            with self.assertRaises(PublishBlockedError):
                x_pub.publish(x_morning_sales)

            x_night_no_pr = _make_post(
                post_id="spoof_x_no_pr",
                platform="x",
                slot="night",
                is_sales_post=True,
                body="夜セールス比較。個人差あり。",
                reply_body="比較ページ https://example.com/lp/aga?utm_source=x",
                compliance_status="passed",
                approval_status="approved",
            )
            with self.assertRaises(PublishBlockedError):
                x_pub.publish(x_night_no_pr)

    def test_hard_guardrails_forbidden_actions_and_asp_negotiation_always_blocked(self) -> None:
        # 法的・規約同意を伴う全5アクションは絶対拒否
        for action in FORBIDDEN_AUTO_ACTIONS:
            with self.subTest(forbidden_action=action):
                with self.assertRaises(HardGuardrailError):
                    validate_hard_guardrails(action_type=action, config=self.cfg)

        # ApprovalEngine: エスカレーション案件および特単交渉は approve 後も auto_publish_blocked=True を維持
        with tempfile.TemporaryDirectory() as td:
            engine = ApprovalEngine(self.cfg, data_dir=td)
            esc_post = _make_post(
                post_id="esc_keep_blocked",
                compliance_status="escalated",
                escalated=True,
            )
            esc_req = engine.create_post_request(esc_post, seq=1)
            engine.upsert_requests([esc_req])
            self.assertTrue(esc_req.auto_publish_blocked)
            decided_esc = engine.decide(esc_req.request_id, decision="approve", decided_by="auditor", comment="手動確認")
            self.assertTrue(decided_esc.auto_publish_blocked)

            offer = self.cfg.get_offers("aga")[0]
            neg_req = engine.create_negotiation_request(
                offer,
                monthly_cv=12,
                draft_markdown="特単交渉メールドラフト本文（手動送信前提）",
                seq=1,
            )
            engine.upsert_requests([neg_req])
            self.assertTrue(neg_req.auto_publish_blocked)
            decided_neg = engine.decide(neg_req.request_id, decision="approve", decided_by="auditor", comment="手動送付OK")
            self.assertTrue(decided_neg.auto_publish_blocked)


class TestExternalAdaptersAndSecretRedactionAudit(unittest.TestCase):
    """Gemini / X API v2 / Meta Muse 4モード / MCP stdio / CLI シークレット保護監査."""

    def test_gemini_client_deprecation_rest_styles_and_secret_protection(self) -> None:
        # レガシーモデル置換
        for legacy in ("gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-pro"):
            resolved, note = resolve_gemini_model(legacy)
            self.assertEqual(resolved, DEFAULT_GEMINI_MODEL)
            self.assertTrue(bool(note))

        secret_key = "AIzaSyGeminiAuditSecret999888777666"
        cfg = load_config(
            profile="aga",
            env_override={"DRY_RUN": "true", "GEMINI_API_KEY": secret_key},
        )

        # オフラインドライラン
        dry_client = GeminiClient(cfg, model="gemini-2.5-pro")
        dry_res = dry_client.generate_text("AGA比較の要点")
        self.assertTrue(dry_res.ok)
        self.assertEqual(dry_res.mode, "offline_dry_run")
        self.assertEqual(dry_res.model, DEFAULT_GEMINI_MODEL)
        self.assertNotIn(secret_key, json.dumps(dry_res.to_dict(), ensure_ascii=False))

        # generate_content & interactions 両RESTモードのヘッダ認証・URL非露出・エラー赤塗り
        for style, resp_body in (
            ("generate_content", json.dumps({"candidates": [{"content": {"parts": [{"text": "OK_GEN"}]}}]})),
            ("interactions", json.dumps({"output_text": "OK_INT"})),
        ):
            captured: list[urllib.request.Request] = []

            def fake_ok(req: urllib.request.Request, timeout: float) -> tuple[int, str]:
                captured.append(req)
                return 200, resp_body

            client = GeminiClient(cfg, api_style=style, http_opener=fake_ok)
            res = client.generate_text("プロンプト", system_instruction="制約", force_live=True)
            self.assertTrue(res.ok)
            self.assertEqual(len(captured), 1)
            self.assertNotIn(secret_key, captured[0].full_url)
            self.assertEqual(captured[0].get_header("X-goog-api-key"), secret_key)
            self.assertNotIn(secret_key, json.dumps(res.to_dict(), ensure_ascii=False))

        # HTTP 401 エラーにシークレットが含まれて返ってきた場合も完全赤塗り
        def fake_err(req: urllib.request.Request, timeout: float) -> tuple[int, str]:
            raise urllib.error.HTTPError(
                req.full_url,
                401,
                "Unauthorized",
                hdrs={},
                fp=io.BytesIO(f"Invalid key {secret_key}".encode("utf-8")),
            )

        err_client = GeminiClient(cfg, http_opener=fake_err)
        err_res = err_client.generate_text("テスト", force_live=True)
        self.assertFalse(err_res.ok)
        self.assertNotIn(secret_key, json.dumps(err_res.to_dict(), ensure_ascii=False))

    def test_x_publisher_two_step_reply_oauth1_bearer_and_secret_protection(self) -> None:
        secrets_env = {
            "DRY_RUN": "true",
            "X_API_KEY": "x_audit_api_key_123456",
            "X_API_SECRET": "x_audit_api_secret_999888",
            "X_ACCESS_TOKEN": "x_audit_access_token_777666",
            "X_ACCESS_TOKEN_SECRET": "x_audit_access_secret_555444",
            "X_BEARER_TOKEN": "AAAAAAAAAAAAAAAAAuditBearerToken123456",
        }
        cfg = load_config(profile="aga", env_override=secrets_env)
        night_post = _make_post(
            post_id="x_live_night_01",
            platform="x",
            slot="night",
            is_sales_post=True,
            body="夜比較チェック：診察料と送料を含めた総額で比べるのが失敗回避の基本。効果・副作用には個人差あり。",
            reply_body="#PR 比較まとめはこちら",
            compliance_status="passed",
            approval_status="approved",
        )

        sent_reqs: list[tuple[str, dict[str, Any], str]] = []

        def fake_x_ok(req: urllib.request.Request, timeout: float) -> tuple[int, str]:
            body = json.loads((req.data or b"{}").decode("utf-8"))
            auth = req.get_header("Authorization") or ""
            sent_reqs.append((req.full_url, body, auth))
            tid = "100001" if len(sent_reqs) == 1 else "100002"
            return 201, json.dumps({"data": {"id": tid}})

        x_pub = XPublisher(cfg, http_opener=fake_x_ok)
        live_res = x_pub.publish(night_post, force_live=True)
        self.assertTrue(live_res.ok)
        self.assertEqual(live_res.mode, "live_api")
        self.assertEqual(live_res.auth_scheme, "oauth1")
        self.assertEqual(live_res.tweet_id, "100001")
        self.assertEqual(live_res.reply_tweet_id, "100002")
        self.assertEqual(len(sent_reqs), 2)
        self.assertNotIn("https://", sent_reqs[0][1]["text"])
        self.assertEqual(sent_reqs[1][1]["reply"]["in_reply_to_tweet_id"], "100001")
        self.assertIn("utm_source=x", sent_reqs[1][1]["text"])
        self.assertTrue(sent_reqs[0][2].startswith("OAuth "))

        # HTTPエラー時にも全Xシークレット非露出
        def fake_x_err(req: urllib.request.Request, timeout: float) -> tuple[int, str]:
            raise RuntimeError(
                f"X error {secrets_env['X_API_SECRET']} {secrets_env['X_ACCESS_TOKEN_SECRET']} {secrets_env['X_BEARER_TOKEN']}"
            )

        x_pub_err = XPublisher(cfg, http_opener=fake_x_err)
        err_res = x_pub_err.publish(night_post, force_live=True)
        self.assertFalse(err_res.ok)
        dumped = json.dumps(err_res.to_dict(), ensure_ascii=False)
        for k in ("X_API_SECRET", "X_ACCESS_TOKEN_SECRET", "X_BEARER_TOKEN"):
            self.assertNotIn(secrets_env[k], dumped)

    def test_meta_muse_four_modes_and_mcp_jsonrpc_stdio_audit(self) -> None:
        webhook_secret = "whsec_AuditMuseSecret1234567890"
        threads_token = "THAAW_AuditThreadsSecretToken987654321"
        cfg = load_config(
            profile="aga",
            env_override={
                "DRY_RUN": "true",
                "META_MUSE_BRIDGE_MODE": "queue",
                "META_MUSE_WEBHOOK_URL": "https://muse.example.com/webhook",
                "META_MUSE_WEBHOOK_SECRET": webhook_secret,
                "THREADS_USER_ID": "99887766",
                "THREADS_ACCESS_TOKEN": threads_token,
            },
        )
        th_post = _make_post(
            post_id="th_audit_01",
            platform="threads",
            slot="noon",
            body="オンラインAGAって診察料が無料でも送料が毎回かかるケースがある。\n申し込む前に総額と解約条件をプロフの比較表で確認しておくと安心。効果・副作用には個人差あり。",
            compliance_status="passed",
            approval_status="approved",
        )

        with tempfile.TemporaryDirectory() as td:
            # 1) queue & mcp モード
            bridge = MetaMuseThreadsBridge(cfg, data_dir=td)
            r_queue = bridge.dispatch(th_post, mode="queue")
            self.assertTrue(r_queue.ok)
            self.assertEqual(r_queue.execution_mode, "queued")
            self.assertTrue(Path(r_queue.handoff_json_path).exists())
            self.assertTrue(Path(r_queue.handoff_md_path).exists())

            r_mcp = bridge.dispatch(th_post, mode="mcp")
            self.assertTrue(r_mcp.ok)
            self.assertEqual(r_mcp.bridge_mode, "mcp")
            self.assertEqual(r_mcp.payloads[0]["protocol"], "mcp-jsonrpc-2.0")

            # 2) webhook モード（HMAC-SHA256 署名検証・シークレット非露出）
            wh_captured: list[urllib.request.Request] = []

            def fake_wh(req: urllib.request.Request, timeout: float) -> tuple[int, str]:
                wh_captured.append(req)
                return 200, '{"accepted": true}'

            wh_bridge = MetaMuseThreadsBridge(cfg, data_dir=td, http_opener=fake_wh)
            r_wh = wh_bridge.dispatch(th_post, mode="webhook", force_live=True)
            self.assertTrue(r_wh.ok)
            self.assertEqual(r_wh.execution_mode, "live_webhook")
            self.assertEqual(len(wh_captured), 1)
            expected_sig = compute_webhook_signature(webhook_secret, wh_captured[0].data or b"")
            self.assertEqual(wh_captured[0].get_header("X-muse-signature"), expected_sig)
            self.assertNotIn(webhook_secret, json.dumps(r_wh.to_dict(), ensure_ascii=False))

            # 3) threads_api モード（2段階コンテナ・トークンはURL非露出でPOSTボディ格納・ログ赤塗り）
            th_reqs: list[urllib.request.Request] = []

            def fake_threads(req: urllib.request.Request, timeout: float) -> tuple[int, str]:
                th_reqs.append(req)
                if len(th_reqs) == 1:
                    return 200, '{"id": "container_777"}'
                return 200, '{"id": "thread_pub_888"}'

            th_bridge = MetaMuseThreadsBridge(cfg, data_dir=td, http_opener=fake_threads)
            r_th = th_bridge.dispatch(th_post, mode="threads_api", force_live=True)
            self.assertTrue(r_th.ok)
            self.assertEqual(r_th.execution_mode, "live_threads_api")
            self.assertEqual(r_th.container_id, "container_777")
            self.assertEqual(r_th.published_thread_id, "thread_pub_888")
            self.assertEqual(len(th_reqs), 2)
            for req in th_reqs:
                self.assertNotIn(threads_token, req.full_url)
                self.assertIn("access_token=", (req.data or b"").decode("utf-8"))
            self.assertNotIn(threads_token, json.dumps(r_th.to_dict(), ensure_ascii=False))

            # 4) 未承認アイテムを muse_queue.json へ意図的に混入させても MCP list_muse_queue が除外すること
            q_idx = read_json_utf8(Path(td) / "muse_queue.json")
            rogue = copy.deepcopy(q_idx["queue"][0])
            rogue["queue_id"] = "MUSE-ROGUE-UNAPPROVED"
            rogue["approval_status"] = "pending"
            q_idx["queue"].append(rogue)
            write_json_utf8(Path(td) / "muse_queue.json", q_idx)

            # 5) MuseMcpServer: handle_request + 実サブプロセス stdio 疎通 + 全4ツール＋SPECエイリアス＋異常系
            mcp = MuseMcpServer(cfg, data_dir=td)
            listed = mcp.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {"name": "muse.threads.list_approved_queue", "arguments": {"limit": 20}},
                }
            )
            listed_ids = [i["queue_id"] for i in listed["result"]["structuredContent"]["items"]]
            self.assertIn(r_queue.queue_id, listed_ids)
            self.assertNotIn("MUSE-ROGUE-UNAPPROVED", listed_ids)

            # エイリアス経由で get_muse_prompt_pack -> mark_threads_published -> ingest_threads_insights
            pack = mcp.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {
                        "name": "get_muse_prompt_pack",
                        "arguments": {"queue_id": r_queue.queue_id, "mark_handed": True},
                    },
                }
            )
            self.assertEqual(pack["result"]["structuredContent"]["status"], "handed_to_muse")

            pub_mark = mcp.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {
                        "name": "muse.threads.publish_item",
                        "arguments": {
                            "queue_id": r_queue.queue_id,
                            "published_url": "https://www.threads.net/post/thread_pub_888",
                        },
                    },
                }
            )
            self.assertEqual(pub_mark["result"]["structuredContent"]["status"], "published")

            insight = mcp.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 4,
                    "method": "tools/call",
                    "params": {
                        "name": "muse.threads.report_metrics",
                        "arguments": {
                            "queue_id": r_queue.queue_id,
                            "impressions": 12500,
                            "profile_visits": 210,
                            "replies": 18,
                            "likes": 95,
                        },
                    },
                }
            )
            self.assertTrue(insight["result"]["structuredContent"]["ok"])

            # 異常系 JSON-RPC: 不正バージョン / 未知メソッド / 未知ツール
            self.assertEqual(mcp.handle_request({"jsonrpc": "1.0", "id": 9, "method": "initialize"})["error"]["code"], -32600)
            self.assertEqual(mcp.handle_request({"jsonrpc": "2.0", "id": 10, "method": "unknown/method"})["error"]["code"], -32601)
            unknown_tool = mcp.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 11,
                    "method": "tools/call",
                    "params": {"name": "no_such_tool", "arguments": {}},
                }
            )
            self.assertTrue(unknown_tool["result"]["isError"])

            # 実サブプロセスで muse_mcp_server stdio 起動（initialize / tools/list / Parse error -32700）
            stdin_lines = "\n".join(
                [
                    json.dumps({"jsonrpc": "2.0", "id": 101, "method": "initialize"}),
                    json.dumps({"jsonrpc": "2.0", "id": 102, "method": "tools/list"}),
                    "{not-valid-json",
                ]
            ) + "\n"
            env = dict(os.environ)
            env["PYTHONPATH"] = str(SRC_DIR)
            proc = subprocess.run(
                [sys.executable, "-m", "affiliate_ops.publishers.muse_mcp_server"],
                input=stdin_lines,
                text=True,
                capture_output=True,
                cwd=str(REPO_ROOT),
                env=env,
                encoding="utf-8",
                timeout=15,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            out_msgs = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
            self.assertEqual(len(out_msgs), 3)
            self.assertEqual(out_msgs[0]["result"]["protocolVersion"], "2024-11-05")
            tool_names = {t["name"] for t in out_msgs[1]["result"]["tools"]}
            self.assertEqual(
                tool_names,
                {"list_muse_queue", "get_muse_prompt_pack", "mark_threads_published", "ingest_threads_insights"},
            )
            self.assertEqual(out_msgs[2]["error"]["code"], -32700)

    def test_cli_status_and_run_all_never_leak_env_secrets(self) -> None:
        injected = {
            "GEMINI_API_KEY": "AIzaSyCliStatusSecret111222333444555",
            "X_API_KEY": "x_cli_key_audit_123456",
            "X_API_SECRET": "x_cli_secret_audit_654321",
            "X_ACCESS_TOKEN": "x_cli_token_audit_112233",
            "X_ACCESS_TOKEN_SECRET": "x_cli_toksec_audit_445566",
            "X_BEARER_TOKEN": "BearerCliAuditSecret778899001122",
            "META_MUSE_WEBHOOK_SECRET": "whsec_CliAuditSecret99887766",
            "THREADS_ACCESS_TOKEN": "THAAW_CliAuditSecret5544332211",
        }
        old_env = {k: os.environ.get(k) for k in injected}
        try:
            os.environ.update(injected)
            with tempfile.TemporaryDirectory() as td:
                buf_status = io.StringIO()
                with redirect_stdout(buf_status):
                    rc_status = cli_main(["--data-dir", td, "status", "--profile", "aga"])
                self.assertEqual(rc_status, 0)

                buf_all = io.StringIO()
                with redirect_stdout(buf_all):
                    rc_all = cli_main(
                        [
                            "--data-dir",
                            td,
                            "run-all",
                            "--profile",
                            "aga",
                            "--days",
                            "1",
                            "--approve-demo",
                            "--dry-run",
                        ]
                    )
                self.assertEqual(rc_all, 0)

                combined_outputs = buf_status.getvalue() + "\n" + buf_all.getvalue()
                for f in Path(td).rglob("*"):
                    if f.is_file():
                        combined_outputs += "\n" + f.read_text(encoding="utf-8")

                for key_name, secret_val in injected.items():
                    self.assertNotIn(
                        secret_val,
                        combined_outputs,
                        f"CLI 出力または生成ファイルに {key_name} の平文が漏洩しました",
                    )
        finally:
            for k, old_v in old_env.items():
                if old_v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = old_v


class TestMultiProfilePipelineAndKpiAudit(unittest.TestCase):
    """全3プロファイル決定論・黄金比合計・インサイト反映・特単交渉閾値境界監査."""

    def test_all_three_profiles_pass_pipeline_and_golden_ratio_sums_to_one(self) -> None:
        for profile_id in ("aga", "hair_removal", "skincare_d2c"):
            with self.subTest(profile=profile_id):
                cfg = load_config(profile=profile_id, env_override={"DRY_RUN": "true"})
                with tempfile.TemporaryDirectory() as td:
                    runner = PipelineRunner(cfg, data_dir=td)
                    res = runner.run_all(
                        profile=profile_id,
                        days=1,
                        approve_for_dry_run_demo=True,
                    )
                    self.assertEqual(res["profile"], profile_id)
                    self.assertEqual(res["compliance"]["escalated"], 0)
                    self.assertEqual(res["compliance"]["passed_without_rewrite"], res["compliance"]["total"])
                    self.assertGreaterEqual(res["publish"]["published_count"], 5)

                    kpi = read_json_utf8(Path(td) / "kpi_report.json")
                    weights = kpi["recommended_golden_ratio_weights"]
                    self.assertAlmostEqual(sum(weights.values()), 1.0, places=6)

    def test_negotiation_threshold_boundary_below_vs_at_threshold_and_insights_override(self) -> None:
        cfg = load_config(profile="aga", env_override={"DRY_RUN": "true"})
        offer_id = cfg.get_offers("aga")[0].offer_id
        threshold = cfg.strategy.kpi_targets_month3.special_unit_price_negotiation_threshold_cv

        # 閾値未満 (threshold - 1) では特単交渉起票なし
        with tempfile.TemporaryDirectory() as td_low:
            engine_low = AnalyticsEngine(cfg, data_dir=td_low)
            posts = [_make_post(post_id="kpi_p1", platform="threads", offer_ids=[offer_id])]
            metrics = [
                PostMetricRecord(
                    post_id="kpi_p1",
                    platform="threads",
                    hook_type="loss_aversion",
                    golden_ratio_category="empathy_aruaru",
                    offer_ids=[offer_id],
                    impressions=10000,
                    profile_visits=150,
                    lp_visits=20,
                    asp_clicks=6,
                    conversions=1,
                    revenue_jpy=15000,
                )
            ]
            rep_low = engine_low.run_analysis(
                profile="aga",
                posts=posts,
                post_metrics=metrics,
                offer_monthly_conversions={offer_id: threshold - 1},
                save=True,
                register_negotiation_approvals=True,
            )
            self.assertEqual(len(rep_low.report_dict["special_unit_price_negotiations"]), 0)
            self.assertEqual(len(rep_low.negotiation_requests), 0)

        # 閾値ちょうど (threshold) で起票＋Threadsインサイト実測上書き反映
        with tempfile.TemporaryDirectory() as td_hi:
            bridge = MetaMuseThreadsBridge(cfg, data_dir=td_hi)
            bridge.ingest_insights(
                queue_id="MUSE-kpi_p1",
                post_id="kpi_p1",
                impressions=44444,
                profile_visits=666,
                replies=25,
                likes=120,
            )
            engine_hi = AnalyticsEngine(cfg, data_dir=td_hi)
            posts = [_make_post(post_id="kpi_p1", platform="threads", offer_ids=[offer_id])]
            metrics = [
                PostMetricRecord(
                    post_id="kpi_p1",
                    platform="threads",
                    hook_type="loss_aversion",
                    golden_ratio_category="empathy_aruaru",
                    offer_ids=[offer_id],
                    impressions=10000,
                    profile_visits=150,
                    lp_visits=20,
                    asp_clicks=6,
                    conversions=3,
                    revenue_jpy=45000,
                )
            ]
            rep_hi = engine_hi.run_analysis(
                profile="aga",
                posts=posts,
                post_metrics=metrics,
                offer_monthly_conversions={offer_id: threshold},
                save=True,
                register_negotiation_approvals=True,
            )
            negs = rep_hi.report_dict["special_unit_price_negotiations"]
            self.assertEqual(len(negs), 1)
            self.assertEqual(negs[0]["monthly_cv"], threshold)
            self.assertEqual(len(rep_hi.negotiation_requests), 1)
            self.assertTrue(rep_hi.negotiation_requests[0].auto_publish_blocked)
            self.assertEqual(rep_hi.report_dict["summary"]["weekly_impressions"], 44444)
            self.assertEqual(rep_hi.report_dict["summary"]["profile_visits"], 666 * 4)
            neg_md = (Path(td_hi) / "negotiation_drafts.md").read_text(encoding="utf-8")
            self.assertIn("自動送信は行われません", neg_md)


if __name__ == "__main__":
    unittest.main()
