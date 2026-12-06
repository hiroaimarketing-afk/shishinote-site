"""受け皿比較LP静的サイト＆note用Markdown生成エンジン."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from .assets import STYLES_CSS, UTM_PROPAGATION_JS
from .compliance_check import ComplianceAuditResult, audit_generated_text
from .html_renderer import render_portal_index_html, render_profile_lp_html
from .loader import DEFAULT_OUTPUT_DIR, GeneratorConfig, load_generator_config
from .markdown_renderer import render_note_markdown


@dataclass
class ProfileBuildResult:
    profile_id: str
    offer_count: int
    html_path: str
    markdown_path: str
    html_audit_passed: bool
    markdown_audit_passed: bool


@dataclass
class BuildSummary:
    output_dir: str
    built_profiles: list[ProfileBuildResult] = field(default_factory=list)
    portal_html_path: str | None = None
    stylesheet_path: str | None = None
    utm_script_path: str | None = None
    compliance_passed: bool = True
    violations: list[dict[str, str]] = field(default_factory=list)


def _write_utf8(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


def _collect_violation_dicts(result: ComplianceAuditResult) -> list[dict[str, str]]:
    return [
        {
            "target": result.target,
            "rule_id": v.rule_id,
            "law_category": v.law_category,
            "severity": v.severity,
            "matched_text": v.matched_text,
            "reason": v.reason,
        }
        for v in result.violations
    ]


def _write_shared_assets(output_dir: Path) -> tuple[Path, Path]:
    assets_dir = output_dir / "assets"
    css_path = assets_dir / "styles.css"
    js_path = assets_dir / "utm.js"
    _write_utf8(css_path, STYLES_CSS)
    _write_utf8(js_path, UTM_PROPAGATION_JS)
    return css_path, js_path


def _discover_existing_built_profiles(
    config: GeneratorConfig,
    output_dir: Path,
    newly_built: list[str],
) -> list[str]:
    ordered: list[str] = []
    for pid in config.available_profiles:
        if pid in newly_built or (output_dir / pid / "index.html").exists():
            ordered.append(pid)
    for pid in newly_built:
        if pid not in ordered:
            ordered.append(pid)
    return ordered


def build_profiles(
    profile_ids: list[str],
    *,
    config_dir: Path | None = None,
    output_dir: Path | None = None,
    generate_portal: bool = True,
    strict_compliance: bool = True,
) -> BuildSummary:
    """指定プロファイル群の比較LP HTML・note Markdown・共通アセット・ポータルを生成する."""
    config = load_generator_config(config_dir)
    out_dir = Path(output_dir) if output_dir is not None else DEFAULT_OUTPUT_DIR

    for pid in profile_ids:
        if pid not in config.profiles:
            known = ", ".join(config.available_profiles)
            raise ValueError(f"未定義のプロファイルです: {pid!r}（利用可能: {known}）")

    css_path, js_path = _write_shared_assets(out_dir)
    summary = BuildSummary(
        output_dir=str(out_dir),
        stylesheet_path=str(css_path),
        utm_script_path=str(js_path),
    )

    for pid in profile_ids:
        profile = config.profiles[pid]
        offers = config.offers_by_profile.get(pid, [])
        if not offers:
            raise ValueError(f"プロファイル {pid!r} に対応する案件が offers_master.json に存在しません。")

        html_content = render_profile_lp_html(config, profile, offers)
        md_content = render_note_markdown(config, profile, offers)

        html_audit = audit_generated_text(
            html_content,
            compliance_rules=config.compliance_rules,
            offers=offers,
            target=f"{pid}/index.html",
            is_html=True,
        )
        md_audit = audit_generated_text(
            md_content,
            compliance_rules=config.compliance_rules,
            offers=offers,
            target=f"{pid}/note_article.md",
            is_html=False,
        )

        if not html_audit.passed:
            summary.compliance_passed = False
            summary.violations.extend(_collect_violation_dicts(html_audit))
        if not md_audit.passed:
            summary.compliance_passed = False
            summary.violations.extend(_collect_violation_dicts(md_audit))

        html_path = out_dir / pid / "index.html"
        md_path = out_dir / pid / "note_article.md"

        if strict_compliance and (not html_audit.passed or not md_audit.passed):
            raise RuntimeError(
                f"コンプライアンス自己検査に失敗したため出力を中断しました ({pid}): {summary.violations}"
            )

        _write_utf8(html_path, html_content)
        _write_utf8(md_path, md_content)

        summary.built_profiles.append(
            ProfileBuildResult(
                profile_id=pid,
                offer_count=len(offers),
                html_path=str(html_path),
                markdown_path=str(md_path),
                html_audit_passed=html_audit.passed,
                markdown_audit_passed=md_audit.passed,
            )
        )

    if generate_portal:
        portal_profiles = _discover_existing_built_profiles(config, out_dir, profile_ids)
        portal_html = render_portal_index_html(config, portal_profiles)
        portal_audit = audit_generated_text(
            portal_html,
            compliance_rules=config.compliance_rules,
            offers=(),
            target="index.html",
            is_html=True,
        )
        if not portal_audit.passed:
            summary.compliance_passed = False
            summary.violations.extend(_collect_violation_dicts(portal_audit))
            if strict_compliance:
                raise RuntimeError(
                    f"ポータルHTMLのコンプライアンス自己検査に失敗しました: {summary.violations}"
                )
        portal_path = out_dir / "index.html"
        _write_utf8(portal_path, portal_html)
        summary.portal_html_path = str(portal_path)

    return summary


def build_profile(
    profile_id: str,
    *,
    config_dir: Path | None = None,
    output_dir: Path | None = None,
    generate_portal: bool = True,
    strict_compliance: bool = True,
) -> BuildSummary:
    """単一プロファイルの比較LP・note記事を生成する."""
    return build_profiles(
        [profile_id],
        config_dir=config_dir,
        output_dir=output_dir,
        generate_portal=generate_portal,
        strict_compliance=strict_compliance,
    )


def build_all_profiles(
    *,
    config_dir: Path | None = None,
    output_dir: Path | None = None,
    strict_compliance: bool = True,
) -> BuildSummary:
    """config/strategy.json の available_profiles 全件を生成する."""
    config = load_generator_config(config_dir)
    return build_profiles(
        list(config.available_profiles),
        config_dir=config_dir,
        output_dir=output_dir,
        generate_portal=True,
        strict_compliance=strict_compliance,
    )
