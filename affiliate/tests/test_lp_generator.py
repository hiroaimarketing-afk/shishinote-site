"""受け皿比較LP静的サイトジェネレーター・コンプラ自己検査の単体・統合テスト."""

from __future__ import annotations

import copy
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from lp_generator.assets import UTM_PROPAGATION_JS, merge_utm_params, sanitize_utm_value  # noqa: E402
from lp_generator.compliance_check import audit_generated_text, extract_visible_text  # noqa: E402
from lp_generator.content_data import get_profile_editorial_content  # noqa: E402
from lp_generator.generator import build_all_profiles, build_profile  # noqa: E402
from lp_generator.loader import (  # noqa: E402
    DEFAULT_CONFIG_DIR,
    DEFAULT_OUTPUT_DIR,
    load_generator_config,
    validate_safe_http_url,
)


class _LinkCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[dict[str, str]] = []
        self.details_count = 0
        self.table_th_col = 0
        self.table_th_row = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {k: (v or "") for k, v in attrs}
        t = tag.lower()
        if t == "a":
            self.links.append(attr_map)
        elif t == "details":
            self.details_count += 1
        elif t == "th":
            scope = attr_map.get("scope", "")
            if scope == "col":
                self.table_th_col += 1
            elif scope == "row":
                self.table_th_row += 1


class TestLpGeneratorCore(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.config = load_generator_config(DEFAULT_CONFIG_DIR)

    def test_load_generator_config_profiles_and_offers(self) -> None:
        self.assertEqual(self.config.active_profile, "aga")
        self.assertIn("aga", self.config.profiles)
        self.assertIn("hair_removal", self.config.profiles)
        self.assertIn("skincare_d2c", self.config.profiles)
        self.assertEqual(len(self.config.offers_by_profile["aga"]), 5)
        self.assertEqual(len(self.config.offers_by_profile["hair_removal"]), 3)
        self.assertEqual(len(self.config.offers_by_profile["skincare_d2c"]), 1)

    def test_validate_safe_http_url_rejects_dangerous_schemes(self) -> None:
        self.assertEqual(
            validate_safe_http_url("https://example.com/path?a=1"),
            "https://example.com/path?a=1",
        )
        for bad in (
            "javascript:alert(1)",
            "data:text/html,<script>alert(1)</script>",
            "vbscript:msgbox(1)",
            "ftp://example.com/file",
            "/relative/only",
            "",
        ):
            with self.assertRaises(ValueError, msg=f"Should reject {bad!r}"):
                validate_safe_http_url(bad)

    def test_build_single_profile_aga_and_hair_removal_isolated(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "dist"
            summary_aga = build_profile("aga", output_dir=out_dir)
            self.assertTrue(summary_aga.compliance_passed)
            self.assertEqual(len(summary_aga.built_profiles), 1)
            self.assertTrue((out_dir / "aga" / "index.html").exists())
            self.assertTrue((out_dir / "aga" / "note_article.md").exists())
            self.assertTrue((out_dir / "index.html").exists())
            self.assertTrue((out_dir / "assets" / "styles.css").exists())
            self.assertTrue((out_dir / "assets" / "utm.js").exists())

            summary_hr = build_profile("hair_removal", output_dir=out_dir)
            self.assertTrue(summary_hr.compliance_passed)
            self.assertTrue((out_dir / "hair_removal" / "index.html").exists())
            self.assertTrue((out_dir / "hair_removal" / "note_article.md").exists())
            # ポータルHTMLが既生成の aga と hair_removal の両方へのリンクを含むこと
            portal_html = (out_dir / "index.html").read_text(encoding="utf-8")
            self.assertIn("./aga/index.html", portal_html)
            self.assertIn("./hair_removal/index.html", portal_html)

    def test_aga_lp_v2_editorial_content_and_offer_banners(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp)
            summary = build_profile("aga", output_dir=out_dir)
            self.assertTrue(summary.compliance_passed)
            html_text = (out_dir / "aga" / "index.html").read_text(encoding="utf-8")

        self.assertIn("大きく変わらない", html_text)
        self.assertNotIn("section__kicker", html_text)
        self.assertIn('<h2 class="operator-box__title">運営者について</h2>', html_text)
        for title in ("総額とコスパ", "アフターフォロー", "手続きのしやすさ"):
            self.assertIn(f'<article class="axis-card"><h3>{title}</h3>', html_text)

        self.assertEqual(html_text.count("data-banner-slot="), 5)
        for offer in self.config.offers_by_profile["aga"]:
            self.assertIn(f'data-banner-slot="{offer.offer_id}"', html_text)
        for label in ("アフターフォロー", "手続きのしやすさ"):
            self.assertEqual(html_text.count(f'<span class="spec-item__label">{label}</span>'), 5)

        self.assertIn('<a href="#practice">運営者の実践メモ</a>', html_text)
        self.assertIn('<section class="section section--alt" id="practice">', html_text)
        for title in (
            "ピルケースを2か所に常備",
            "睡眠は最低7時間を確保",
            "頭皮マッサージを欠かさない",
            "副作用（性欲減退）とどう向き合ったか",
        ):
            self.assertIn(f'<article class="practice-card"><h3>{title}</h3>', html_text)

    def test_aga_lp_v3_renders_emphasis_and_editorial_headings(self) -> None:
        profile = self.config.profiles["aga"]
        offer_count = len(self.config.offers_by_profile["aga"])
        editorial = replace(
            get_profile_editorial_content(profile, offer_count),
            hero_lead="**比較条件**と**<確認事項>**、末尾の ** はそのまま",
            criteria_title="私が比較するときに見る条件",
            criteria_desc="契約前に確認したい条件を整理します。",
            comparison_title="候補{count}社を見比べる",
            comparison_desc="各社の条件を確認できます。",
            details_title="各候補の特徴と注意点",
            faq_title="検討中によく出る疑問",
        )

        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp)
            with patch("lp_generator.html_renderer.get_profile_editorial_content", return_value=editorial):
                summary = build_profile("aga", output_dir=out_dir)
            self.assertTrue(summary.compliance_passed)
            html_text = (out_dir / "aga" / "index.html").read_text(encoding="utf-8")
            portal_html = (out_dir / "index.html").read_text(encoding="utf-8")

        self.assertNotIn("section__kicker", portal_html)
        self.assertIn(
            '<strong class="emph">比較条件</strong>と'
            '<strong class="emph">&lt;確認事項&gt;</strong>、末尾の ** はそのまま',
            html_text,
        )
        for title in (
            editorial.criteria_title,
            f"候補{offer_count}社を見比べる",
            editorial.details_title,
            editorial.faq_title,
        ):
            self.assertIn(f'<h2 class="section__title">{title}</h2>', html_text)
        for desc in (editorial.criteria_desc, editorial.comparison_desc):
            self.assertIn(f'<p class="section__desc">{desc}</p>', html_text)

    def test_build_all_profiles_isolated(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "dist_all"
            summary = build_all_profiles(output_dir=out_dir)
            self.assertTrue(summary.compliance_passed)
            self.assertEqual(len(summary.built_profiles), 3)
            for pid in ("aga", "hair_removal", "skincare_d2c"):
                self.assertTrue((out_dir / pid / "index.html").exists())
                self.assertTrue((out_dir / pid / "note_article.md").exists())

    def test_aga_lp_v5_verdict_cards_and_compare_link(self) -> None:
        profile = self.config.profiles["aga"]
        offers = self.config.offers_by_profile["aga"]
        editorial = get_profile_editorial_content(profile, len(offers))
        with tempfile.TemporaryDirectory() as tmp:
            build_profile("aga", output_dir=Path(tmp))
            html_text = (Path(tmp) / "aga" / "index.html").read_text(encoding="utf-8")

        verdict_start = '<section class="section verdict" id="verdict">'
        self.assertIn(verdict_start, html_text)
        self.assertLess(html_text.index('<section class="hero">'), html_text.index(verdict_start))
        self.assertLess(html_text.index(verdict_start), html_text.index('<nav class="toc-box"'))
        verdict = html_text.split(verdict_start, 1)[1].split("</section>", 1)[0]
        cards = re.findall(r'<article class="verdict-card">(.*?)</article>', verdict, re.S)
        self.assertEqual(len(cards), len(editorial.verdict_offer_ids))
        collector = _LinkCollector()
        collector.feed("".join(cards))
        self.assertEqual([link["data-offer-id"] for link in collector.links], editorial.verdict_offer_ids)
        for link in collector.links:
            self.assertEqual(link["data-cta-link"], "true")
            self.assertEqual(link["rel"], "noopener noreferrer sponsored")
        compare_link = f'<a href="#comparison">{escape(editorial.verdict_compare_link_text)}</a>'
        self.assertIn(escape(editorial.verdict_compare_label).replace("[[compare]]", compare_link), verdict)
        self.assertNotIn("[[compare]]", verdict)

    def test_lp_v4_toc_links_match_existing_section_headings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp)
            summary = build_all_profiles(output_dir=out_dir)
            self.assertIn("aga", [result.profile_id for result in summary.built_profiles])
            for result in summary.built_profiles:
                profile_id = result.profile_id
                with self.subTest(profile_id=profile_id):
                    html_text = (out_dir / profile_id / "index.html").read_text(encoding="utf-8")
                    after_hero = html_text.split('<section class="hero">', 1)[1].split("</section>", 1)[1]
                    before_criteria = after_hero.split('<section class="section" id="criteria">', 1)[0]
                    toc = re.search(r'<nav class="toc-box" aria-label="目次">(.*?)</nav>', before_criteria, re.S)
                    self.assertIsNotNone(toc)
                    self.assertIn('<h2 class="toc-box__title">目次</h2>', toc[1])
                    self.assertIn('<ol class="toc-box__list">', toc[1])
                    links = re.findall(r'<li><a href="#([^"]+)">([^<]+)</a></li>', toc[1])
                    section_ids = ["criteria"]
                    if profile_id == "aga":
                        section_ids = ["verdict", "criteria", "practice"]
                    section_ids.extend(("steps", "risks", "comparison", "details", "faq"))
                    self.assertEqual([section_id for section_id, _ in links], section_ids)
                    self.assertEqual(re.findall(r'<section [^>]* id="([^"]+)">', html_text), section_ids)
                    nav = html_text.split('<nav class="site-nav"', 1)[1].split("</nav>", 1)[0]
                    self.assertEqual(re.findall(r'<a href="#([^"]+)">', nav), section_ids)
                    for section_id, title in links:
                        section = html_text.split(f'id="{section_id}">', 1)[1].split("</section>", 1)[0]
                        self.assertIn(f'<h2 class="section__title">{title}</h2>', section)

    def test_lp_v4_comparison_cells_match_column_headings(self) -> None:
        profile = self.config.profiles["aga"]
        offer_count = len(self.config.offers_by_profile["aga"])
        editorial = get_profile_editorial_content(profile, offer_count)
        expected_labels = [escape(label) for label in (*editorial.table_columns, "公式サイト（PR）")]
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp)
            build_profile("aga", output_dir=out_dir)
            html_text = (out_dir / "aga" / "index.html").read_text(encoding="utf-8")

        table = html_text.split('<table class="compare-table"', 1)[1].split("</table>", 1)[0]
        headers = re.findall(r'<th scope="col"[^>]*>([^<]+)</th>', table)
        self.assertEqual(headers[1:], expected_labels)
        rows = re.findall(r'<tr[^>]*>(.*?)</tr>', table.split("<tbody", 1)[1], re.S)
        self.assertEqual(len(rows), offer_count)
        for row in rows:
            self.assertEqual(re.findall(r'<td[^>]*\bdata-label="([^"]*)"', row), expected_labels)
            self.assertEqual(len(re.findall(r"<td\b", row)), len(expected_labels))

    def test_cli_invocation_and_error_handling(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "cli_dist"
            env = os.environ.copy()
            env["PYTHONPATH"] = str(SRC_DIR)

            proc = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "lp_generator.build",
                    "--profile",
                    "aga",
                    "--output-dir",
                    str(out_dir),
                    "--json",
                ],
                cwd=str(REPO_ROOT),
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            self.assertEqual(proc.stderr.strip(), "", msg=f"Unexpected stderr/warning: {proc.stderr}")
            payload = json.loads(proc.stdout)
            self.assertTrue(payload["compliance_passed"])
            self.assertEqual(payload["built_profiles"][0]["profile_id"], "aga")

            # 未知プロファイル指定時は exit 1 で安全に失敗すること
            bad_proc = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "lp_generator.build",
                    "--profile",
                    "unknown_genre",
                    "--output-dir",
                    str(out_dir),
                ],
                cwd=str(REPO_ROOT),
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertNotEqual(bad_proc.returncode, 0)

    def test_utm_sanitization_and_existing_query_preservation(self) -> None:
        self.assertEqual(sanitize_utm_value("  x_post-01.v2  "), "x_post-01.v2")
        self.assertEqual(sanitize_utm_value("<script>alert(1)</script>"), "scriptalert1script")
        self.assertEqual(sanitize_utm_value("<>\"' "), "")

        base_url = "https://example.com/asp/click?aff_id=987&plan=basic#apply"
        merged = merge_utm_params(
            base_url,
            {
                "utm_source": "x",
                "utm_medium": "social",
                "utm_campaign": "aga_202612",
                "utm_content": "20261206_aga_x_night_01",
                "evil_param": "ignored",
            },
        )
        self.assertIn("aff_id=987", merged)
        self.assertIn("plan=basic", merged)
        self.assertIn("utm_source=x", merged)
        self.assertIn("utm_medium=social", merged)
        self.assertIn("utm_campaign=aga_202612", merged)
        self.assertIn("utm_content=20261206_aga_x_night_01", merged)
        self.assertNotIn("evil_param", merged)
        self.assertTrue(merged.endswith("#apply"))

        # 危険スキームは変換されないこと
        self.assertEqual(
            merge_utm_params("javascript:alert(1)", {"utm_source": "x"}),
            "javascript:alert(1)",
        )

    def test_html_escaping_prevents_xss_from_config_data(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            cfg_dir = tmp_root / "config"
            cfg_dir.mkdir()
            for fname in ("strategy.json", "compliance_rules.json"):
                (cfg_dir / fname).write_text(
                    (DEFAULT_CONFIG_DIR / fname).read_text(encoding="utf-8"),
                    encoding="utf-8",
                )
            offers_data = copy.deepcopy(self.config.raw_offers)
            offers_data["offers"][0]["strengths"].append('<script>alert("xss")</script>')
            (cfg_dir / "offers_master.json").write_text(
                json.dumps(offers_data, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            out_dir = tmp_root / "out"
            build_profile("aga", config_dir=cfg_dir, output_dir=out_dir)
            html_text = (out_dir / "aga" / "index.html").read_text(encoding="utf-8")
            self.assertNotIn('<script>alert("xss")</script>', html_text)
            self.assertIn("&lt;script&gt;alert(&quot;xss&quot;)&lt;/script&gt;", html_text)


class TestGeneratedLpDistComplianceAndStructure(unittest.TestCase):
    """生成済み lp_dist/ のコンプライアンス・CVR構成・UTMスクリプトを検証する."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.config = load_generator_config(DEFAULT_CONFIG_DIR)
        cls.dist_dir = DEFAULT_OUTPUT_DIR

    def test_dist_files_exist_and_pass_compliance_audit(self) -> None:
        self.assertTrue((self.dist_dir / "index.html").exists())
        self.assertTrue((self.dist_dir / "assets" / "styles.css").exists())
        self.assertTrue((self.dist_dir / "assets" / "utm.js").exists())

        portal_html = (self.dist_dir / "index.html").read_text(encoding="utf-8")
        portal_audit = audit_generated_text(
            portal_html,
            compliance_rules=self.config.compliance_rules,
            target="lp_dist/index.html",
            is_html=True,
        )
        self.assertTrue(portal_audit.passed, msg=f"Portal audit failed: {portal_audit.violations}")

        for pid in ("aga", "hair_removal", "skincare_d2c"):
            offers = self.config.offers_by_profile[pid]
            html_path = self.dist_dir / pid / "index.html"
            md_path = self.dist_dir / pid / "note_article.md"
            self.assertTrue(html_path.exists(), msg=f"Missing {html_path}")
            self.assertTrue(md_path.exists(), msg=f"Missing {md_path}")

            html_text = html_path.read_text(encoding="utf-8")
            md_text = md_path.read_text(encoding="utf-8")

            html_audit = audit_generated_text(
                html_text,
                compliance_rules=self.config.compliance_rules,
                offers=offers,
                target=str(html_path),
                is_html=True,
            )
            self.assertTrue(html_audit.passed, msg=f"HTML compliance violations in {pid}: {html_audit.violations}")

            md_audit = audit_generated_text(
                md_text,
                compliance_rules=self.config.compliance_rules,
                offers=offers,
                target=str(md_path),
                is_html=False,
            )
            self.assertTrue(md_audit.passed, msg=f"Markdown compliance violations in {pid}: {md_audit.violations}")

            # 内部運用用語（報酬単価・ASP管理画面）が読者向けLP/noteに漏れていないこと
            self.assertNotIn("ASP管理画面", html_text)
            self.assertNotIn("報酬単価", html_text)
            self.assertNotIn("ASP管理画面", md_text)
            self.assertNotIn("報酬単価", md_text)

    def test_aga_lp_contains_all_required_cvr_compliance_and_utm_elements(self) -> None:
        html_text = (self.dist_dir / "aga" / "index.html").read_text(encoding="utf-8")
        visible = extract_visible_text(html_text, is_html=True)

        # ファーストビュー最上部に明確なPR表記があること
        self.assertIn("本ページはプロモーション（PR）を含みます", visible[:500])

        # 全5案件が掲載され、デメリット・副作用・自由診療・FAQ・ステップが揃っていること
        aga_offers = self.config.offers_by_profile["aga"]
        for offer in aga_offers:
            self.assertIn(offer.name, visible)
            self.assertIn(offer.affiliate_url_placeholder, html_text)

        for required_phrase in (
            "全額返金保証",
            "プライバシー",
            "自由診療",
            "初期脱毛",
            "デメリット",
            "副作用",
            "向いていない人",
            "STEP 1",
            "STEP 4",
            "公式サイト",
            "勧誘",
            "バレずに",
        ):
            self.assertIn(required_phrase, visible, msg=f"AGA LP missing phrase: {required_phrase}")

        # リンク・テーブル・FAQのHTML構造検証
        collector = _LinkCollector()
        collector.feed(html_text)
        self.assertGreaterEqual(collector.table_th_col, 7)
        self.assertEqual(collector.table_th_row, len(aga_offers))
        self.assertGreaterEqual(collector.details_count, 5)

        cta_links = [lnk for lnk in collector.links if lnk.get("data-cta-link") == "true"]
        self.assertGreaterEqual(len(cta_links), len(aga_offers) * 2)
        for lnk in cta_links:
            self.assertTrue(lnk.get("href", "").startswith("https://"))
            self.assertEqual(lnk.get("target"), "_blank")
            rel_tokens = set(lnk.get("rel", "").split())
            self.assertTrue({"noopener", "noreferrer", "sponsored"}.issubset(rel_tokens))

        # UTM 引き継ぎ JS の存在と危険API不使用を検証
        for token in ("utm_source", "utm_medium", "utm_campaign", "utm_content", "URLSearchParams", "sanitizeUtmValue"):
            self.assertIn(token, html_text)
            self.assertIn(token, UTM_PROPAGATION_JS)
        for forbidden_js in ("innerHTML", "document.write", "eval("):
            self.assertNotIn(forbidden_js, UTM_PROPAGATION_JS)

    def test_note_markdown_structure_aga_and_hair_removal(self) -> None:
        for pid in ("aga", "hair_removal"):
            md_text = (self.dist_dir / pid / "note_article.md").read_text(encoding="utf-8")
            self.assertIn("プロモーション（PR）を含みます", md_text[:400])
            self.assertIn("| クリニック / サービス |", md_text)
            self.assertIn("## よくある不安 FAQ", md_text)
            self.assertIn("#PR", md_text)
            for offer in self.config.offers_by_profile[pid]:
                self.assertIn(offer.name, md_text)


class TestComplianceSelfAuditDetection(unittest.TestCase):
    """コンプラ自己監査モジュールがNG表現・PR欠落・シークレットを確実に検知することを検証."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.config = load_generator_config(DEFAULT_CONFIG_DIR)

    def test_detects_yakuji_keihyo_medad_tone_defam_violations(self) -> None:
        base_ok = "本ページはプロモーション（PR）を含みます。デメリット・副作用・個人差・公式サイト確認が必要です。"
        cases = [
            ("YAKUJI_001", "絶対に生える発毛治療です。"),
            ("YAKUJI_002", "副作用ゼロで安心です。"),
            ("KEIHYO_001", "業界最安のクリニックです。"),
            ("MEDAD_002", "あなたはAGAです。今すぐ処方。"),
            ("TONE_001", "今すぐやらないと人生終了します。"),
            ("DEFAM_001", "詐欺クリニックに注意。"),
        ]
        for expected_rule, bad_snippet in cases:
            res = audit_generated_text(
                f"{base_ok}\n{bad_snippet}",
                compliance_rules=self.config.compliance_rules,
                target=f"case_{expected_rule}",
            )
            self.assertFalse(res.passed, msg=f"{expected_rule} should fail")
            rule_ids = {v.rule_id for v in res.violations}
            self.assertIn(expected_rule, rule_ids, msg=f"Expected {expected_rule} in {rule_ids}")

    def test_detects_missing_pr_disclosure_and_secret_leak(self) -> None:
        no_pr = "デメリット・副作用・個人差・公式サイト確認が必要です。"
        res_pr = audit_generated_text(no_pr, compliance_rules=self.config.compliance_rules)
        self.assertFalse(res_pr.passed)
        self.assertIn("STEALTH_001", {v.rule_id for v in res_pr.violations})

        fake_google_key = "AIza" + "A" * 35
        with_secret = (
            "本ページはプロモーション（PR）を含みます。デメリット・副作用・個人差あり。"
            f" KEY={fake_google_key}"
        )
        res_sec = audit_generated_text(with_secret, compliance_rules=self.config.compliance_rules)
        self.assertFalse(res_sec.passed)
        self.assertIn("SECRET_GOOGLE_API_KEY", {v.rule_id for v in res_sec.violations})

    def test_strict_build_aborts_when_offer_contains_ng_expression(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            cfg_dir = tmp_root / "config"
            cfg_dir.mkdir()
            for fname in ("strategy.json", "compliance_rules.json"):
                (cfg_dir / fname).write_text(
                    (DEFAULT_CONFIG_DIR / fname).read_text(encoding="utf-8"),
                    encoding="utf-8",
                )
            offers_data = copy.deepcopy(self.config.raw_offers)
            offers_data["offers"][0]["strengths"].append("絶対に生える業界最安プラン")
            (cfg_dir / "offers_master.json").write_text(
                json.dumps(offers_data, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            out_dir = tmp_root / "out"
            with self.assertRaises(RuntimeError):
                build_profile("aga", config_dir=cfg_dir, output_dir=out_dir, strict_compliance=True)
            self.assertFalse((out_dir / "aga" / "index.html").exists())


class TestPhase1LaunchKit(unittest.TestCase):
    """Issue #9: docs/phase1_launch/ 一式のコンプラ・シークレット非漏洩・設定整合性を検証."""

    EXPECTED_FILES = (
        "README.md",
        "01_approval_requests_phase1.md",
        "02_asp_registration_pack.md",
        "03_sns_profiles_and_pinned_posts.md",
        "04_offer_application_templates.md",
        "05_meta_muse_threads_guide.md",
        "06_x_gemini_api_setup.md",
    )

    @classmethod
    def setUpClass(cls) -> None:
        cls.config = load_generator_config(DEFAULT_CONFIG_DIR)
        cls.kit_dir = REPO_ROOT / "docs" / "phase1_launch"
        cls.all_offers = [
            offer
            for offer_list in cls.config.offers_by_profile.values()
            for offer in offer_list
        ]

    def test_all_launch_kit_files_exist_and_pass_compliance_and_secret_audit(self) -> None:
        self.assertTrue(self.kit_dir.is_dir(), msg=f"Missing {self.kit_dir}")
        for filename in self.EXPECTED_FILES:
            path = self.kit_dir / filename
            self.assertTrue(path.exists(), msg=f"Missing Phase 1 launch kit doc: {filename}")
            text = path.read_text(encoding="utf-8")
            self.assertGreater(len(text.strip()), 500, msg=f"Doc too short: {filename}")

            audit = audit_generated_text(
                text,
                compliance_rules=self.config.compliance_rules,
                offers=self.all_offers,
                target=str(path),
                is_html=False,
                require_pr_disclosure=True,
                require_cons_and_disclaimers=True,
            )
            self.assertTrue(
                audit.passed,
                msg=f"Compliance/Secret audit failed for {filename}: {audit.violations}",
            )

    def test_01_approval_requests_follow_spec_30sec_schema(self) -> None:
        text = (self.kit_dir / "01_approval_requests_phase1.md").read_text(encoding="utf-8")
        self.assertGreaterEqual(text.count("## [APPROVAL REQUEST]"), 5)
        for field in (
            "**対象ジャンル / 媒体**",
            "**種別**",
            "**1行要約**",
            "**コンプライアンス検査**",
            "**デメリット・PR表記確認**",
            "**想定インパクト / リスク**",
            "**承認後のアクション**",
            "`[Approve]` / `[Request Changes]` / `[Reject]`",
        ):
            self.assertIn(field, text, msg=f"Missing approval schema field: {field}")

    def test_02_asp_registration_covers_all_primary_asps_and_human_guardrails(self) -> None:
        text = (self.kit_dir / "02_asp_registration_pack.md").read_text(encoding="utf-8")
        for asp in self.config.raw_strategy["business_model"]["primary_asps"]:
            self.assertIn(asp, text, msg=f"Missing ASP in 02_asp_registration_pack.md: {asp}")
        for guardrail_word in ("銀行口座", "二段階認証", "利用規約", "人間"):
            self.assertIn(guardrail_word, text)

    def test_03_sns_profiles_have_3_patterns_within_char_limits_and_pr_disclosure(self) -> None:
        import re

        text = (self.kit_dir / "03_sns_profiles_and_pinned_posts.md").read_text(encoding="utf-8")
        for label in (
            "### X プロフィール案 A",
            "### X プロフィール案 B",
            "### X プロフィール案 C",
            "### X 固定ポスト案 A",
            "### X 固定ポスト案 B",
            "### X 固定ポスト案 C",
            "### Threads プロフィール案 A",
            "### Threads プロフィール案 B",
            "### Threads プロフィール案 C",
            "### Threads 固定ポスト案 A",
            "### Threads 固定ポスト案 B",
            "### Threads 固定ポスト案 C",
        ):
            self.assertIn(label, text, msg=f"Missing section {label}")

        # 各プロフィール案（コードブロック）の文字数制限とPR表記を検証
        x_blocks = re.findall(
            r"### X プロフィール案 [A-C][^\n]*\n```text\n(.*?)\n```",
            text,
            flags=re.DOTALL,
        )
        self.assertEqual(len(x_blocks), 3)
        for idx, block in enumerate(x_blocks, start=1):
            body = block.strip()
            self.assertLessEqual(len(body), 160, msg=f"X profile #{idx} exceeds 160 chars ({len(body)})")
            self.assertIn("プロモーション（PR）を含みます", body)

        threads_blocks = re.findall(
            r"### Threads プロフィール案 [A-C][^\n]*\n```text\n(.*?)\n```",
            text,
            flags=re.DOTALL,
        )
        self.assertEqual(len(threads_blocks), 3)
        for idx, block in enumerate(threads_blocks, start=1):
            body = block.strip()
            self.assertLessEqual(len(body), 150, msg=f"Threads profile #{idx} exceeds 150 chars ({len(body)})")
            self.assertIn("プロモーション（PR）を含みます", body)

    def test_04_offer_application_covers_top5_aga_offers_and_templates(self) -> None:
        text = (self.kit_dir / "04_offer_application_templates.md").read_text(encoding="utf-8")
        for offer in self.config.offers_by_profile["aga"]:
            self.assertIn(offer.offer_id, text)
            self.assertIn(offer.name, text)
        for offer in self.config.offers_by_profile["hair_removal"]:
            self.assertIn(offer.offer_id, text)
        self.assertIn("テンプレート A", text)
        self.assertIn("テンプレート B", text)
        self.assertIn("テンプレート C", text)

    def test_05_meta_muse_and_06_x_gemini_match_env_example(self) -> None:
        env_example_text = (REPO_ROOT / ".env.example").read_text(encoding="utf-8")
        muse_text = (self.kit_dir / "05_meta_muse_threads_guide.md").read_text(encoding="utf-8")
        api_text = (self.kit_dir / "06_x_gemini_api_setup.md").read_text(encoding="utf-8")

        for token in (
            "Metaアカウントセンター",
            "META_MUSE_BRIDGE_MODE",
            "META_MUSE_WEBHOOK_URL",
            "META_MUSE_WEBHOOK_SECRET",
            "META_MUSE_MCP_ENDPOINT",
            "THREADS_ACCESS_TOKEN",
            "THREADS_USER_ID",
            "graph.threads.net/v1.0/{user_id}/threads",
            "threads_publish",
            "X-Muse-Signature",
            "handed_to_muse",
            "list_muse_queue",
        ):
            self.assertIn(token, muse_text, msg=f"Missing Meta Muse token: {token}")

        for env_key in (
            "DRY_RUN",
            "GEMINI_API_KEY",
            "GEMINI_MODEL",
            "X_API_KEY",
            "X_API_SECRET",
            "X_ACCESS_TOKEN",
            "X_ACCESS_TOKEN_SECRET",
            "X_BEARER_TOKEN",
            "X_CLIENT_ID",
            "X_CLIENT_SECRET",
        ):
            self.assertIn(f"{env_key}=", env_example_text)
            self.assertIn(env_key, api_text, msg=f"Missing env key in 06_x_gemini_api_setup.md: {env_key}")

        for token in (
            "Copy-Item .env.example .env",
            "Read and write",
            "x-goog-api-key",
            "reply.in_reply_to_tweet_id",
            "DRY_RUN=false",
            "原則不要",
            "Antigravity CLI",
            "cd C:\\Users\\hiro0\\.gemini\\antigravity\\scratch\\sns-affiliate-ops",
        ):
            self.assertIn(token, api_text, msg=f"Missing API setup token: {token}")

        # Issue #16: Antigravity CLI × Meta Muse 一本化（X ＋ Threads 両対応）要件の検証
        readme_text = (self.kit_dir / "README.md").read_text(encoding="utf-8")
        approvals_text = (self.kit_dir / "01_approval_requests_phase1.md").read_text(encoding="utf-8")
        for token in ("Antigravity CLI", "Meta Muse", "cd C:\\Users\\hiro0\\.gemini\\antigravity\\scratch\\sns-affiliate-ops"):
            self.assertIn(token, readme_text, msg=f"Missing unified token in README.md: {token}")
        self.assertIn("Antigravity CLI", approvals_text)
        self.assertIn("Meta Muse", approvals_text)
        for token in (
            "Antigravity CLI",
            "X 用 Meta Muse 実行プロンプト",
            "Threads 用 Meta Muse 実行プロンプト",
            "reply_body",
            "cd C:\\Users\\hiro0\\.gemini\\antigravity\\scratch\\sns-affiliate-ops",
        ):
            self.assertIn(token, muse_text, msg=f"Missing unified Meta Muse token: {token}")


if __name__ == "__main__":
    unittest.main()
