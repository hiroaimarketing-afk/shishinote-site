"""config/*.json を型安全に読み込み、LP生成用のプロファイル・案件データへ整形するローダー."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG_DIR = REPO_ROOT / "config"
DEFAULT_OUTPUT_DIR = REPO_ROOT / "lp_dist"


@dataclass(frozen=True)
class ProfileSpec:
    profile_id: str
    display_name: str
    short_name: str
    lp_slug: str
    pr_disclosure_text: str
    default_hashtags: list[str]
    main_pains: list[str]
    comparison_axes: list[str]
    required_disclaimers: list[str]
    target_unit_price_min: int
    target_unit_price_max: int


@dataclass(frozen=True)
class OfferSpec:
    offer_id: str
    genre: str
    name: str
    provider_type: str
    asp_candidates: list[str]
    conversion_point: str
    estimated_reward_min: int
    estimated_reward_max: int
    estimated_reward_note: str
    price_placeholder: str
    consultation_fee_placeholder: str
    online_available: bool
    strengths: list[str]
    cons_and_risks: list[str]
    not_recommended_for: list[str]
    sns_policy: dict[str, Any]
    affiliate_url_placeholder: str
    lp_anchor: str
    status: str


@dataclass(frozen=True)
class GeneratorConfig:
    active_profile: str
    available_profiles: list[str]
    target_persona: dict[str, Any]
    character: dict[str, Any]
    utm_policy: dict[str, Any]
    pricing_notice: str
    profiles: dict[str, ProfileSpec]
    offers_by_profile: dict[str, list[OfferSpec]]
    compliance_rules: dict[str, Any]
    raw_strategy: dict[str, Any] = field(repr=False)
    raw_offers: dict[str, Any] = field(repr=False)


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"設定ファイルが見つかりません: {path}")
    with path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise ValueError(f"JSONルートはオブジェクトである必要があります: {path}")
    return data


def validate_safe_http_url(url: str, *, field_name: str = "url") -> str:
    """http/https スキームのみを許可し、javascript: 等の危険なURLを拒否する."""
    cleaned = url.strip()
    parsed = urlparse(cleaned)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError(
            f"安全でないURLが指定されました ({field_name}): http/https の絶対URLのみ許可されます"
        )
    return cleaned


def load_generator_config(config_dir: Path | None = None) -> GeneratorConfig:
    """config/strategy.json, offers_master.json, compliance_rules.json を読み込む."""
    base_dir = Path(config_dir) if config_dir is not None else DEFAULT_CONFIG_DIR
    strategy = _read_json(base_dir / "strategy.json")
    offers_doc = _read_json(base_dir / "offers_master.json")
    compliance_rules = _read_json(base_dir / "compliance_rules.json")

    available_profiles = list(strategy.get("available_profiles", []))
    active_profile = str(strategy.get("active_profile", "aga"))
    raw_profiles = strategy.get("profiles", {})

    profiles: dict[str, ProfileSpec] = {}
    for pid, pdata in raw_profiles.items():
        unit_price = pdata.get("target_unit_price_jpy", {})
        profiles[pid] = ProfileSpec(
            profile_id=str(pdata.get("profile_id", pid)),
            display_name=str(pdata["display_name"]),
            short_name=str(pdata["short_name"]),
            lp_slug=str(pdata.get("lp_slug", f"{pid}-guide")),
            pr_disclosure_text=str(pdata["pr_disclosure_text"]),
            default_hashtags=[str(x) for x in pdata.get("default_hashtags", [])],
            main_pains=[str(x) for x in pdata.get("main_pains", [])],
            comparison_axes=[str(x) for x in pdata.get("comparison_axes", [])],
            required_disclaimers=[str(x) for x in pdata.get("required_disclaimers", [])],
            target_unit_price_min=int(unit_price.get("min", 0)),
            target_unit_price_max=int(unit_price.get("max", 0)),
        )

    if active_profile not in profiles:
        raise ValueError(f"active_profile が profiles に存在しません: {active_profile}")

    if not available_profiles:
        available_profiles = list(profiles.keys())

    offers_by_profile: dict[str, list[OfferSpec]] = {pid: [] for pid in profiles}
    for item in offers_doc.get("offers", []):
        genre = str(item["genre"])
        reward = item.get("estimated_reward_jpy", {})
        safe_url = validate_safe_http_url(
            str(item["affiliate_url_placeholder"]),
            field_name=f"{item.get('offer_id', 'unknown')}.affiliate_url_placeholder",
        )
        offer = OfferSpec(
            offer_id=str(item["offer_id"]),
            genre=genre,
            name=str(item["name"]),
            provider_type=str(item.get("provider_type", "online_clinic")),
            asp_candidates=[str(x) for x in item.get("asp_candidates", [])],
            conversion_point=str(item.get("conversion_point", "")),
            estimated_reward_min=int(reward.get("min", 0)),
            estimated_reward_max=int(reward.get("max", 0)),
            estimated_reward_note=str(reward.get("note", "")),
            price_placeholder=str(item.get("price_placeholder", "")),
            consultation_fee_placeholder=str(item.get("consultation_fee_placeholder", "")),
            online_available=bool(item.get("online_available", False)),
            strengths=[str(x) for x in item.get("strengths", [])],
            cons_and_risks=[str(x) for x in item.get("cons_and_risks", [])],
            not_recommended_for=[str(x) for x in item.get("not_recommended_for", [])],
            sns_policy=dict(item.get("sns_policy", {})),
            affiliate_url_placeholder=safe_url,
            lp_anchor=str(item.get("lp_anchor", item["offer_id"])),
            status=str(item.get("status", "active_placeholder")),
        )
        offers_by_profile.setdefault(genre, []).append(offer)

    return GeneratorConfig(
        active_profile=active_profile,
        available_profiles=available_profiles,
        target_persona=dict(strategy.get("target_persona", {})),
        character=dict(strategy.get("character", {})),
        utm_policy=dict(strategy.get("utm_policy", {})),
        pricing_notice=str(offers_doc.get("pricing_notice", "")),
        profiles=profiles,
        offers_by_profile=offers_by_profile,
        compliance_rules=compliance_rules,
        raw_strategy=strategy,
        raw_offers=offers_doc,
    )
