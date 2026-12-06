"""UTM パラメータ生成・検証・パースユーティリティ (src/affiliate_ops/utm.py).

SPEC.md 8章準拠:
  ?utm_source={x|threads}&utm_medium=social&utm_campaign={profile}_{yyyymm}&utm_content={post_id}_{hook_type}
"""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from .config_loader import AppConfig
from .models import PostDraft

ALLOWED_SCHEMES = frozenset({"http", "https"})
ALLOWED_UTM_SOURCES = frozenset({"x", "threads"})
_SAFE_TOKEN_RE = re.compile(r"^[A-Za-z0-9._\-]{1,128}$")


def sanitize_utm_value(value: str, fallback: str = "default") -> str:
    """UTM パラメータ値から危険文字・空白を除去して安全なトークンへ正規化する."""
    cleaned = re.sub(r"[^A-Za-z0-9._\-]+", "_", (value or "").strip()).strip("_")
    return cleaned[:128] if cleaned else fallback


def build_utm_url(
    base_url: str,
    *,
    source: str,
    medium: str = "social",
    campaign: str,
    content: str,
    term: str | None = None,
) -> str:
    """既存クエリ・フラグメントを保持したまま安全な UTM パラメータ付きURLを生成する."""
    raw = (base_url or "").strip()
    parts = urlsplit(raw)
    if parts.scheme.lower() not in ALLOWED_SCHEMES or not parts.netloc:
        raise ValueError(f"UTM付与対象のURLスキームまたはホストが不正です: {base_url!r}")

    clean_source = sanitize_utm_value(source.lower(), "x")
    clean_medium = sanitize_utm_value(medium.lower(), "social")
    clean_campaign = sanitize_utm_value(campaign, "campaign")
    clean_content = sanitize_utm_value(content, "post")

    existing = [
        (k, v)
        for k, v in parse_qsl(parts.query, keep_blank_values=False)
        if not k.lower().startswith("utm_")
    ]
    utm_pairs: list[tuple[str, str]] = [
        ("utm_source", clean_source),
        ("utm_medium", clean_medium),
        ("utm_campaign", clean_campaign),
        ("utm_content", clean_content),
    ]
    if term:
        utm_pairs.append(("utm_term", sanitize_utm_value(term)))

    new_query = urlencode(existing + utm_pairs)
    return urlunsplit((parts.scheme, parts.netloc, parts.path, new_query, parts.fragment))


def build_post_utm_url(
    post: PostDraft,
    config: AppConfig,
    *,
    base_url: str | None = None,
) -> str:
    """PostDraft と AppConfig の utm_policy から統一フォーマットの UTM URL を構築する."""
    profile_cfg = config.get_profile(post.profile)
    target_base = (
        (base_url or "").strip()
        or config.get_env("LP_BASE_URL", "").strip()
        or f"https://example.com/{profile_cfg.lp_slug}"
    )
    if profile_cfg.lp_slug not in target_base and "example.com" in target_base:
        target_base = f"https://example.com/{profile_cfg.lp_slug}"

    utm_policy = config.strategy.utm_policy
    source = utm_policy.sources.get(post.platform, post.platform)
    yyyymm = (post.scheduled_at_jst[:7].replace("-", "") if len(post.scheduled_at_jst) >= 7 else "202612")
    campaign = utm_policy.campaign_template.format(profile=post.profile, yyyymm=yyyymm)
    content = utm_policy.content_template.format(post_id=post.post_id, hook_type=post.hook_type)
    return build_utm_url(
        target_base,
        source=source,
        medium=utm_policy.medium,
        campaign=campaign,
        content=content,
    )


def parse_utm_params(url: str) -> dict[str, str]:
    """URL から utm_* クエリパラメータを抽出する."""
    parts = urlsplit((url or "").strip())
    return {
        k: v
        for k, v in parse_qsl(parts.query, keep_blank_values=False)
        if k.lower().startswith("utm_")
    }


def validate_utm_url(url: str) -> tuple[bool, list[str]]:
    """UTM URL が SPEC.md 8章の計測仕様を満たしているか検証する."""
    errors: list[str] = []
    parts = urlsplit((url or "").strip())
    if parts.scheme.lower() not in ALLOWED_SCHEMES:
        errors.append(f"許可されていないURLスキームです: {parts.scheme!r}")
    if not parts.netloc:
        errors.append("URLにホスト名が含まれていません。")

    params = parse_utm_params(url)
    for req in ("utm_source", "utm_medium", "utm_campaign", "utm_content"):
        val = params.get(req, "")
        if not val:
            errors.append(f"必須パラメータ {req} が欠落しています。")
        elif not _SAFE_TOKEN_RE.match(val):
            errors.append(f"パラメータ {req} に不正文字が含まれています: {val!r}")

    src = params.get("utm_source", "")
    if src and src not in ALLOWED_UTM_SOURCES:
        errors.append(f"utm_source は x または threads である必要があります (現在: {src!r})")

    return len(errors) == 0, errors


def ensure_reply_has_utm(reply_body: str, utm_url: str) -> str:
    """リプライ文中のプレースホルダー/未UTMリンクを安全に UTM 付き URL へ統一する."""
    url_re = re.compile(r"https?://[^\s\u3000\"'<>]+", re.IGNORECASE)
    if not reply_body.strip():
        return f"比較まとめはこちら（#PR）\n{utm_url}"
    match = url_re.search(reply_body)
    if match:
        existing_url = match.group(0)
        valid, _ = validate_utm_url(existing_url)
        if valid:
            return reply_body
        return url_re.sub(utm_url, reply_body, count=1)
    return f"{reply_body.rstrip()}\n{utm_url}"


def summarize_utm_url(url: str) -> dict[str, Any]:
    """ログ・レポート向けに URL と抽出した UTM パラメータを構造化する."""
    valid, errors = validate_utm_url(url)
    return {
        "url": url,
        "valid": valid,
        "errors": errors,
        "params": parse_utm_params(url),
    }
