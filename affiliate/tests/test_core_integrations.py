"""Issue #5 単体・結合テスト: UTM / Gemini API / X API v2 / Meta Muse×Threads / MCP / Publisher."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from urllib.parse import parse_qs

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from affiliate_ops.config_loader import load_config  # noqa: E402
from affiliate_ops.models import ApprovalState, ComplianceResult, PostDraft  # noqa: E402
from affiliate_ops.publisher import Publisher  # noqa: E402
from affiliate_ops.publishers.gemini_client import (  # noqa: E402
    DEFAULT_GEMINI_MODEL,
    GeminiClient,
)
from affiliate_ops.publishers.muse_mcp_server import MuseMcpServer  # noqa: E402
from affiliate_ops.publishers.muse_threads_bridge import (  # noqa: E402
    MetaMuseThreadsBridge,
    compute_webhook_signature,
)
from affiliate_ops.publishers.x_publisher import (  # noqa: E402
    BodyUrlForbiddenError,
    PublishBlockedError,
    XPublisher,
    build_oauth1_header,
)
from affiliate_ops.utm import (  # noqa: E402
    build_post_utm_url,
    build_utm_url,
    parse_utm_params,
    validate_utm_url,
)


def _approved_x_post(**overrides: object) -> PostDraft:
    data: dict[str, object] = {
        "post_id": "20261206_aga_x_night_01",
        "profile": "aga",
        "platform": "x",
        "slot": "night",
        "scheduled_at_jst": "2026-12-06T22:00:00+09:00",
        "golden_ratio_category": "education_funnel_cta",
        "hook_type": "loss_aversion",
        "offer_ids": ["aga_dmm_online"],
        "is_sales_post": True,
        "body": "オンラインAGAの料金と解約条件を整理した。効果や副作用には個人差あり。比較表はリプライ欄へ（PR）。",
        "reply_body": "詳細比較はこちら（#PR）: https://example.com/aga-guide",
        "has_pr_disclosure": True,
        "compliance": ComplianceResult(status="passed", rewrite_count=0, escalated=False),
        "approval": ApprovalState(status="approved", request_id="APR-001", decided_by="owner"),
    }
    data.update(overrides)
    return PostDraft(**data)  # type: ignore[arg-type]


def _approved_threads_post(**overrides: object) -> PostDraft:
    data: dict[str, object] = {
        "post_id": "20261206_aga_threads_night_01",
        "profile": "aga",
        "platform": "threads",
        "slot": "night",
        "scheduled_at_jst": "2026-12-06T21:45:00+09:00",
        "golden_ratio_category": "education_funnel_cta",
        "hook_type": "concrete_numbers",
        "offer_ids": ["aga_dmm_online"],
        "is_sales_post": False,
        "body": (
            "主要5社のオンラインAGAを比べてみて感じたこと。\n\n"
            "月額表示だけでなく配送料と解約条件を先に見るのが一番大事。\n\n"
            "効果や副作用には個人差があるので無料相談で医師へ確認が確実。詳細はプロフ欄（PR含みます）。"
        ),
        "reply_body": "",
        "has_pr_disclosure": True,
        "hashtags": ["#AGA治療", "#オンライン診療"],
        "compliance": ComplianceResult(status="passed", rewrite_count=0, escalated=False),
        "approval": ApprovalState(status="approved", request_id="APR-002", decided_by="owner"),
    }
    data.update(overrides)
    return PostDraft(**data)  # type: ignore[arg-type]


class TestUtmModule(unittest.TestCase):
    def test_build_parse_and_validate_utm_url(self) -> None:
        url = build_utm_url(
            "https://example.com/aga-guide?ref=top#compare",
            source="x",
            medium="social",
            campaign="aga_202612",
            content="post01_loss_aversion",
        )
        self.assertIn("ref=top", url)
        self.assertTrue(url.endswith("#compare"))
        params = parse_utm_params(url)
        self.assertEqual(params["utm_source"], "x")
        self.assertEqual(params["utm_medium"], "social")
        self.assertEqual(params["utm_campaign"], "aga_202612")
        self.assertEqual(params["utm_content"], "post01_loss_aversion")
        ok, errs = validate_utm_url(url)
        self.assertTrue(ok, errs)

        with self.assertRaises(ValueError):
            build_utm_url("javascript:alert(1)", source="x", campaign="c", content="d")

    def test_build_post_utm_url(self) -> None:
        cfg = load_config(REPO_ROOT, load_dotenv=False)
        post = _approved_threads_post()
        url = build_post_utm_url(post, cfg)
        ok, errs = validate_utm_url(url)
        self.assertTrue(ok, errs)
        self.assertIn("utm_source=threads", url)


class TestGeminiClient(unittest.TestCase):
    def test_offline_dry_run_and_deprecated_model_substitution(self) -> None:
        cfg = load_config(
            REPO_ROOT,
            load_dotenv=False,
            env_override={"GEMINI_API_KEY": "", "GEMINI_MODEL": "gemini-2.5-flash", "DRY_RUN": "true"},
        )
        client = GeminiClient(cfg)
        self.assertEqual(client.model, DEFAULT_GEMINI_MODEL)
        self.assertIn("gemini-2.5-flash", client.deprecation_note)

        res = client.generate_text("AGA比較の注意点を3点に要約して")
        self.assertTrue(res.ok)
        self.assertEqual(res.mode, "offline_dry_run")
        self.assertIn("DRY-RUN", res.text)
        self.assertEqual(res.request_preview["headers"]["x-goog-api-key"], "(unset)")

    def test_live_rest_header_auth_and_secret_never_leaked_on_error(self) -> None:
        dummy_key = "AIzaSyLiveGeminiSecretTestKey0987654321"
        cfg = load_config(
            REPO_ROOT,
            load_dotenv=False,
            env_override={"GEMINI_API_KEY": dummy_key, "GEMINI_MODEL": "gemini-4-hydrogen", "DRY_RUN": "false"},
        )
        captured: list[dict] = []

        def fake_opener(req, _timeout):
            captured.append({"url": req.full_url, "headers": dict(req.header_items())})
            return 200, json.dumps(
                {"candidates": [{"content": {"parts": [{"text": "結論：公式料金と副作用確認が重要です。"}]}}]},
                ensure_ascii=False,
            )

        client = GeminiClient(cfg, http_opener=fake_opener)
        res = client.generate_text("テストプロンプト")
        self.assertTrue(res.ok)
        self.assertEqual(res.mode, "rest_generate_content")
        self.assertIn("結論", res.text)
        self.assertNotIn(dummy_key, captured[0]["url"])  # URLクエリ露出禁止
        # urllib normalizes header names on Request.header_items()
        headers_lower = {k.lower(): v for k, v in captured[0]["headers"].items()}
        self.assertEqual(headers_lower.get("x-goog-api-key"), dummy_key)
        self.assertNotIn(dummy_key, json.dumps(res.to_dict(), ensure_ascii=False))

        # エラー時にもAPIキーが絶対に漏洩しないこと
        def failing_opener(_req, _timeout):
            raise RuntimeError(f"upstream rejected key {dummy_key}")

        client_err = GeminiClient(cfg, api_style="interactions", http_opener=failing_opener)
        err_res = client_err.generate_text("失敗テスト")
        self.assertFalse(err_res.ok)
        self.assertEqual(err_res.mode, "error_fallback")
        dumped = json.dumps(err_res.to_dict(), ensure_ascii=False)
        self.assertNotIn(dummy_key, dumped)
        self.assertIn("[REDACTED]", err_res.error)


class TestXPublisher(unittest.TestCase):
    def setUp(self) -> None:
        self.x_secret = "X_TOP_SECRET_CREDENTIAL_555444333"
        self.cfg = load_config(
            REPO_ROOT,
            load_dotenv=False,
            env_override={
                "DRY_RUN": "true",
                "X_API_KEY": "ck_test_111",
                "X_API_SECRET": self.x_secret,
                "X_ACCESS_TOKEN": "at_test_222",
                "X_ACCESS_TOKEN_SECRET": "ats_test_333",
            },
        )

    def test_oauth1_header_generation(self) -> None:
        header = build_oauth1_header(
            method="POST",
            url="https://api.x.com/2/tweets",
            consumer_key="ck",
            consumer_secret="cs",
            access_token="at",
            access_token_secret="ats",
            nonce="fixednonce123",
            timestamp="1700000000",
        )
        self.assertTrue(header.startswith("OAuth "))
        self.assertIn('oauth_signature_method="HMAC-SHA1"', header)
        self.assertIn('oauth_signature="', header)

    def test_guardrails_block_unapproved_escalated_and_body_url(self) -> None:
        pub = XPublisher(self.cfg)

        # 未承認
        unapproved = _approved_x_post(approval=ApprovalState(status="pending"))
        with self.assertRaises(PublishBlockedError):
            pub.publish(unapproved)

        # エスカレーション済み（仮に承認されていても絶対拒否）
        escalated = _approved_x_post(compliance=ComplianceResult(status="escalated", escalated=True))
        with self.assertRaises(PublishBlockedError):
            pub.publish(escalated)

        # 本文へのURL直貼り（コードレベルで絶対拒否）
        body_url = _approved_x_post(body="本文にURL https://example.com/ng を貼った。個人差あり。 #PR")
        with self.assertRaises(BodyUrlForbiddenError):
            pub.publish(body_url)

        # 朝枠でのセールス投稿禁止
        morning_sales = _approved_x_post(slot="morning", is_sales_post=True)
        with self.assertRaises(PublishBlockedError):
            pub.publish(morning_sales)

    def test_dry_run_and_live_two_step_reply_chaining(self) -> None:
        # 1. Dry-run 2段階ペイロード検証
        pub_dry = XPublisher(self.cfg)
        res_dry = pub_dry.publish(_approved_x_post())
        self.assertTrue(res_dry.ok)
        self.assertEqual(res_dry.mode, "dry_run")
        self.assertEqual(len(res_dry.payloads), 2)
        self.assertNotIn("https://", res_dry.payloads[0]["body"]["text"])
        self.assertEqual(
            res_dry.payloads[1]["body"]["reply"]["in_reply_to_tweet_id"],
            res_dry.tweet_id,
        )
        self.assertIn("utm_source=x", res_dry.payloads[1]["body"]["text"])
        self.assertNotIn(self.x_secret, json.dumps(res_dry.to_dict(), ensure_ascii=False))

        # 2. Live API (モック HTTP) 2段階リプライ連結検証
        live_cfg = load_config(
            REPO_ROOT,
            load_dotenv=False,
            env_override={
                "DRY_RUN": "false",
                "X_API_KEY": "ck_test_111",
                "X_API_SECRET": self.x_secret,
                "X_ACCESS_TOKEN": "at_test_222",
                "X_ACCESS_TOKEN_SECRET": "ats_test_333",
            },
        )
        sent_bodies: list[dict] = []

        def fake_x_opener(req, _timeout):
            body = json.loads(req.data.decode("utf-8"))
            sent_bodies.append(body)
            if len(sent_bodies) == 1:
                return 201, json.dumps({"data": {"id": "tweet_9001"}})
            return 201, json.dumps({"data": {"id": "tweet_9002_reply"}})

        pub_live = XPublisher(live_cfg, http_opener=fake_x_opener)
        res_live = pub_live.publish(_approved_x_post())
        self.assertTrue(res_live.ok)
        self.assertEqual(res_live.mode, "live_api")
        self.assertEqual(res_live.tweet_id, "tweet_9001")
        self.assertEqual(res_live.reply_tweet_id, "tweet_9002_reply")
        self.assertEqual(sent_bodies[1]["reply"]["in_reply_to_tweet_id"], "tweet_9001")
        self.assertNotIn(self.x_secret, json.dumps(res_live.to_dict(), ensure_ascii=False))


class TestMetaMuseThreadsBridgeAndMcp(unittest.TestCase):
    def test_queue_handoff_files_status_lifecycle_and_mcp_server(self) -> None:
        cfg = load_config(
            REPO_ROOT,
            load_dotenv=False,
            env_override={"DRY_RUN": "true", "META_MUSE_BRIDGE_MODE": "queue"},
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            data_dir = Path(tmpdir)
            bridge = MetaMuseThreadsBridge(cfg, data_dir=data_dir)

            # 未承認は絶対拒否
            with self.assertRaises(PublishBlockedError):
                bridge.dispatch(_approved_threads_post(approval=ApprovalState(status="pending")))

            # 本文URL直貼り拒否
            with self.assertRaises(BodyUrlForbiddenError):
                bridge.dispatch(_approved_threads_post(body="詳細 https://example.com/ng 個人差あり。"))

            # Queue ハンドオフ生成（JSON + Markdown + muse_queue.json）
            res = bridge.dispatch(_approved_threads_post())
            self.assertTrue(res.ok)
            self.assertEqual(res.bridge_mode, "queue")
            self.assertEqual(res.status, "queued")
            self.assertTrue(Path(res.handoff_json_path).exists())
            self.assertTrue(Path(res.handoff_md_path).exists())
            self.assertTrue(Path(res.queue_index_path).exists())
            md_text = Path(res.handoff_md_path).read_text(encoding="utf-8")
            self.assertIn("Meta Muse Handoff Package", md_text)
            self.assertIn("週次インサイト分析プロンプト", md_text)

            # MCP サーバー JSON-RPC 2.0 疎通（全4ツール＋エイリアス）
            mcp = MuseMcpServer(cfg, data_dir=data_dir)
            init_resp = mcp.handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
            self.assertIn("serverInfo", init_resp["result"])

            list_tools = mcp.handle_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
            tool_names = [t["name"] for t in list_tools["result"]["tools"]]
            self.assertEqual(
                tool_names,
                [
                    "list_muse_queue",
                    "get_muse_prompt_pack",
                    "mark_threads_published",
                    "ingest_threads_insights",
                ],
            )

            q_resp = mcp.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {"name": "list_muse_queue", "arguments": {"status": "queued"}},
                }
            )
            self.assertEqual(q_resp["result"]["structuredContent"]["count"], 1)

            pack_resp = mcp.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 4,
                    "method": "tools/call",
                    "params": {
                        "name": "get_muse_prompt_pack",
                        "arguments": {"queue_id": res.queue_id, "mark_handed": True},
                    },
                }
            )
            self.assertEqual(pack_resp["result"]["structuredContent"]["status"], "handed_to_muse")

            pub_resp = mcp.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 5,
                    "method": "tools/call",
                    "params": {
                        "name": "mark_threads_published",
                        "arguments": {
                            "queue_id": res.queue_id,
                            "published_url": "https://www.threads.net/@demo/post/12345",
                        },
                    },
                }
            )
            self.assertEqual(pub_resp["result"]["structuredContent"]["status"], "published")

            # 危険スキームURL拒否
            bad_url_resp = mcp.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 6,
                    "method": "tools/call",
                    "params": {
                        "name": "mark_threads_published",
                        "arguments": {
                            "queue_id": res.queue_id,
                            "published_url": "javascript:alert(1)",
                        },
                    },
                }
            )
            self.assertTrue(bad_url_resp["result"]["isError"])

            # インサイト取り込み（SPECエイリアス経由）
            ins_resp = mcp.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 7,
                    "method": "tools/call",
                    "params": {
                        "name": "muse.threads.report_metrics",
                        "arguments": {
                            "queue_id": res.queue_id,
                            "impressions": 4200,
                            "profile_visits": 68,
                            "replies": 11,
                        },
                    },
                }
            )
            self.assertFalse(ins_resp["result"]["isError"])
            self.assertTrue((data_dir / "threads_insights.json").exists())

    def test_webhook_hmac_signature_and_threads_api_two_step_container(self) -> None:
        webhook_secret = "MUSE_WEBHOOK_HMAC_SECRET_999000"
        threads_token = "THREADS_SECRET_ACCESS_TOKEN_777888"
        cfg = load_config(
            REPO_ROOT,
            load_dotenv=False,
            env_override={
                "DRY_RUN": "false",
                "META_MUSE_BRIDGE_MODE": "webhook",
                "META_MUSE_WEBHOOK_URL": "https://muse.example.invalid/webhook",
                "META_MUSE_WEBHOOK_SECRET": webhook_secret,
                "THREADS_ACCESS_TOKEN": threads_token,
                "THREADS_USER_ID": "99887766",
            },
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            # 1. Webhook HMAC 署名検証
            webhook_calls: list[dict] = []

            def fake_webhook(req, _timeout):
                headers_lower = {k.lower(): v for k, v in req.header_items()}
                webhook_calls.append({"headers": headers_lower, "raw": req.data})
                return 200, '{"ok": true}'

            bridge_wh = MetaMuseThreadsBridge(cfg, data_dir=tmpdir, http_opener=fake_webhook)
            wh_res = bridge_wh.dispatch(_approved_threads_post(), mode="webhook")
            self.assertTrue(wh_res.ok)
            self.assertEqual(wh_res.execution_mode, "live_webhook")
            self.assertEqual(wh_res.status, "dispatched")
            expected_sig = compute_webhook_signature(webhook_secret, webhook_calls[0]["raw"])
            self.assertEqual(webhook_calls[0]["headers"]["x-muse-signature"], expected_sig)
            self.assertNotIn(webhook_secret, json.dumps(wh_res.to_dict(), ensure_ascii=False))

            # 2. Threads 公式API 2段階コンテナ検証（トークンはURLクエリに出さない）
            api_calls: list[dict] = []

            def fake_threads_api(req, _timeout):
                form = parse_qs(req.data.decode("utf-8"))
                api_calls.append({"url": req.full_url, "form": form})
                if req.full_url.endswith("/threads"):
                    return 200, json.dumps({"id": "container_501"})
                return 200, json.dumps({"id": "thread_pub_901"})

            bridge_api = MetaMuseThreadsBridge(cfg, data_dir=tmpdir, http_opener=fake_threads_api)
            api_res = bridge_api.dispatch(_approved_threads_post(), mode="threads_api")
            self.assertTrue(api_res.ok)
            self.assertEqual(api_res.execution_mode, "live_threads_api")
            self.assertEqual(api_res.container_id, "container_501")
            self.assertEqual(api_res.published_thread_id, "thread_pub_901")
            self.assertEqual(api_res.status, "published")
            self.assertEqual(len(api_calls), 2)
            self.assertNotIn(threads_token, api_calls[0]["url"])
            self.assertNotIn(threads_token, api_calls[1]["url"])
            self.assertEqual(api_calls[0]["form"]["media_type"], ["TEXT"])
            self.assertEqual(api_calls[1]["form"]["creation_id"], ["container_501"])
            self.assertNotIn(threads_token, json.dumps(api_res.to_dict(), ensure_ascii=False))


class TestUnifiedPublisher(unittest.TestCase):
    def test_publish_batch_blocks_unapproved_and_logs_safely(self) -> None:
        cfg = load_config(REPO_ROOT, load_dotenv=False, env_override={"DRY_RUN": "true"})
        with tempfile.TemporaryDirectory() as tmpdir:
            data_dir = Path(tmpdir)
            publisher = Publisher(cfg, data_dir=data_dir)

            posts = [
                _approved_x_post(),
                _approved_threads_post(),
                _approved_x_post(post_id="blocked_unapproved", approval=ApprovalState(status="pending")),
                _approved_threads_post(
                    post_id="blocked_escalated",
                    compliance=ComplianceResult(status="escalated", escalated=True),
                ),
            ]
            batch = publisher.publish_batch(posts, strict=False, save_log=True)
            self.assertEqual(batch.published_count, 2)
            self.assertEqual(batch.blocked_count, 2)
            self.assertEqual(batch.failed_count, 0)
            self.assertTrue((data_dir / "publish_log.json").exists())
            self.assertTrue((data_dir / "muse_queue.json").exists())

            # strict=True の場合は未承認投稿で即 PublishBlockedError
            with self.assertRaises(PublishBlockedError):
                publisher.publish_batch([posts[2]], strict=True, save_log=False)


if __name__ == "__main__":
    unittest.main()
