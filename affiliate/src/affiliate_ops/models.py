"""sns-affiliate-ops コアデータモデル定義.

SPEC.md セクション 2・4・7・8・9 および config/*.json のスキーマに準拠した
型安全な dataclass 群とシリアライズ補助を提供する。
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any

JST = timezone(timedelta(hours=9))


def utc_now_iso() -> str:
    """UTC 現在時刻を ISO 8601 (Z) 形式で返す."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def jst_now_iso() -> str:
    """JST (+09:00) 現在時刻を ISO 8601 形式で返す."""
    return datetime.now(JST).replace(microsecond=0).isoformat()


# ---------------------------------------------------------------------------
# 設定マスターモデル (config/strategy.json, offers_master.json, compliance_rules.json)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class PersonaConfig:
    age_min: int
    age_max: int
    gender: str
    occupations: tuple[str, ...]
    annual_income_min_jpy: int
    annual_income_max_jpy: int
    core_needs: tuple[str, ...]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PersonaConfig:
        age = data.get("age_range", {})
        income = data.get("annual_income_jpy", {})
        return cls(
            age_min=int(age.get("min", 30)),
            age_max=int(age.get("max", 45)),
            gender=str(data.get("gender", "male")),
            occupations=tuple(str(x) for x in data.get("occupations", ())),
            annual_income_min_jpy=int(income.get("min", 5000000)),
            annual_income_max_jpy=int(income.get("max", 9000000)),
            core_needs=tuple(str(x) for x in data.get("core_needs", ())),
        )


@dataclass(frozen=True)
class CharacterConfig:
    role: str
    tone_rules: dict[str, bool]
    forbidden_expressions: tuple[str, ...]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> CharacterConfig:
        return cls(
            role=str(data.get("role", "")),
            tone_rules={str(k): bool(v) for k, v in data.get("tone_rules", {}).items()},
            forbidden_expressions=tuple(str(x) for x in data.get("forbidden_expressions", ())),
        )


@dataclass(frozen=True)
class GoldenRatioCategory:
    category_id: str
    label: str
    weight: float


@dataclass(frozen=True)
class HookTypeConfig:
    hook_id: str
    name: str
    description: str
    templates: tuple[str, ...]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> HookTypeConfig:
        return cls(
            hook_id=str(data["id"]),
            name=str(data.get("name", data["id"])),
            description=str(data.get("description", "")),
            templates=tuple(str(x) for x in data.get("templates", ())),
        )


@dataclass(frozen=True)
class PlatformSlotConfig:
    slot: str
    window_jst: str
    default_time_jst: str
    themes: tuple[str, ...]
    preferred_categories: tuple[str, ...]
    allow_sales_cta: bool
    link_placement: str

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PlatformSlotConfig:
        return cls(
            slot=str(data["slot"]),
            window_jst=str(data.get("window_jst", "")),
            default_time_jst=str(data.get("default_time_jst", "12:00")),
            themes=tuple(str(x) for x in data.get("themes", ())),
            preferred_categories=tuple(str(x) for x in data.get("preferred_categories", ())),
            allow_sales_cta=bool(data.get("allow_sales_cta", False)),
            link_placement=str(data.get("link_placement", "none")),
        )


@dataclass(frozen=True)
class PlatformConfig:
    platform_id: str
    name: str
    role: str
    format_guidelines: str
    max_chars: int
    posts_per_day_min: int
    posts_per_day_max: int
    link_policy: dict[str, Any]
    schedule_jst: tuple[PlatformSlotConfig, ...]
    delivery_bridge: str = ""

    @classmethod
    def from_dict(cls, platform_id: str, data: dict[str, Any]) -> PlatformConfig:
        ppd = data.get("posts_per_day", 3)
        if isinstance(ppd, dict):
            ppd_min = int(ppd.get("min", 2))
            ppd_max = int(ppd.get("max", 3))
        else:
            ppd_min = int(ppd)
            ppd_max = int(ppd)
        return cls(
            platform_id=platform_id,
            name=str(data.get("name", platform_id)),
            role=str(data.get("role", "")),
            format_guidelines=str(data.get("format_guidelines", "")),
            max_chars=int(data.get("max_chars", 280)),
            posts_per_day_min=ppd_min,
            posts_per_day_max=ppd_max,
            link_policy=dict(data.get("link_policy", {})),
            schedule_jst=tuple(
                PlatformSlotConfig.from_dict(slot) for slot in data.get("schedule_jst", ())
            ),
            delivery_bridge=str(data.get("delivery_bridge", "")),
        )


@dataclass(frozen=True)
class UtmPolicyConfig:
    medium: str
    sources: dict[str, str]
    campaign_template: str
    content_template: str

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> UtmPolicyConfig:
        return cls(
            medium=str(data.get("medium", "social")),
            sources={str(k): str(v) for k, v in data.get("sources", {"x": "x", "threads": "threads"}).items()},
            campaign_template=str(data.get("campaign_template", "{profile}_{yyyymm}")),
            content_template=str(data.get("content_template", "{post_id}_{hook_type}")),
        )


@dataclass(frozen=True)
class KpiTargetsConfig:
    monthly_impressions_min: int
    monthly_impressions_max: int
    profile_visit_rate_min: float
    lp_ctr_min: float
    lp_ctr_max: float
    asp_ctr_min: float
    asp_ctr_max: float
    cvr_min: float
    cvr_max: float
    monthly_conversions_min: int
    monthly_conversions_max: int
    monthly_revenue_min_jpy: int
    monthly_revenue_max_jpy: int
    special_unit_price_negotiation_threshold_cv: int

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> KpiTargetsConfig:
        imp = data.get("monthly_impressions", {})
        pvr = data.get("profile_visit_rate", {})
        lp = data.get("lp_ctr_from_profile", {})
        asp = data.get("asp_ctr_from_lp", {})
        cvr = data.get("cvr_from_asp_click", {})
        conv = data.get("monthly_conversions", {})
        rev = data.get("monthly_revenue_jpy", {})
        return cls(
            monthly_impressions_min=int(imp.get("min", 300000)),
            monthly_impressions_max=int(imp.get("max", 500000)),
            profile_visit_rate_min=float(pvr.get("min", 0.01)),
            lp_ctr_min=float(lp.get("min", 0.10)),
            lp_ctr_max=float(lp.get("max", 0.15)),
            asp_ctr_min=float(asp.get("min", 0.20)),
            asp_ctr_max=float(asp.get("max", 0.30)),
            cvr_min=float(cvr.get("min", 0.05)),
            cvr_max=float(cvr.get("max", 0.10)),
            monthly_conversions_min=int(conv.get("min", 3)),
            monthly_conversions_max=int(conv.get("max", 20)),
            monthly_revenue_min_jpy=int(rev.get("min", 50000)),
            monthly_revenue_max_jpy=int(rev.get("max", 300000)),
            special_unit_price_negotiation_threshold_cv=int(
                data.get("special_unit_price_negotiation_threshold_cv", 10)
            ),
        )


@dataclass(frozen=True)
class ProfileConfig:
    profile_id: str
    display_name: str
    short_name: str
    lp_slug: str
    target_unit_price_min_jpy: int
    target_unit_price_max_jpy: int
    pr_disclosure_text: str
    default_hashtags: tuple[str, ...]
    main_pains: tuple[str, ...]
    comparison_axes: tuple[str, ...]
    required_disclaimers: tuple[str, ...]

    @classmethod
    def from_dict(cls, profile_id: str, data: dict[str, Any]) -> ProfileConfig:
        unit = data.get("target_unit_price_jpy", {})
        return cls(
            profile_id=str(data.get("profile_id", profile_id)),
            display_name=str(data.get("display_name", profile_id)),
            short_name=str(data.get("short_name", profile_id)),
            lp_slug=str(data.get("lp_slug", f"{profile_id}-guide")),
            target_unit_price_min_jpy=int(unit.get("min", 10000)),
            target_unit_price_max_jpy=int(unit.get("max", 25000)),
            pr_disclosure_text=str(data.get("pr_disclosure_text", "")),
            default_hashtags=tuple(str(x) for x in data.get("default_hashtags", ())),
            main_pains=tuple(str(x) for x in data.get("main_pains", ())),
            comparison_axes=tuple(str(x) for x in data.get("comparison_axes", ())),
            required_disclaimers=tuple(str(x) for x in data.get("required_disclaimers", ())),
        )


@dataclass(frozen=True)
class StrategyConfig:
    schema_version: str
    active_profile: str
    available_profiles: tuple[str, ...]
    business_model: dict[str, Any]
    target_persona: PersonaConfig
    character: CharacterConfig
    posting_golden_ratio: dict[str, GoldenRatioCategory]
    hook_types: tuple[HookTypeConfig, ...]
    platforms: dict[str, PlatformConfig]
    utm_policy: UtmPolicyConfig
    kpi_targets_month3: KpiTargetsConfig
    profiles: dict[str, ProfileConfig]
    roadmap: tuple[dict[str, str], ...]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> StrategyConfig:
        ratio_map: dict[str, GoldenRatioCategory] = {}
        for key, val in data.get("posting_golden_ratio", {}).items():
            ratio_map[str(key)] = GoldenRatioCategory(
                category_id=str(key),
                label=str(val.get("label", key)),
                weight=float(val.get("weight", 0.0)),
            )
        weight_sum = sum(c.weight for c in ratio_map.values())
        if ratio_map and abs(weight_sum - 1.0) > 1e-6:
            raise ValueError(f"posting_golden_ratio の合計は 1.0 である必要があります (現在: {weight_sum:.4f})")

        profiles = {
            str(pid): ProfileConfig.from_dict(str(pid), pdata)
            for pid, pdata in data.get("profiles", {}).items()
        }
        active_profile = str(data.get("active_profile", "aga"))
        if active_profile not in profiles:
            raise ValueError(
                f"active_profile '{active_profile}' が profiles 定義に存在しません: {sorted(profiles.keys())}"
            )

        platforms = {
            str(pid): PlatformConfig.from_dict(str(pid), pdata)
            for pid, pdata in data.get("platforms", {}).items()
        }

        return cls(
            schema_version=str(data.get("schema_version", "1.0.0")),
            active_profile=active_profile,
            available_profiles=tuple(str(x) for x in data.get("available_profiles", tuple(profiles.keys()))),
            business_model=dict(data.get("business_model", {})),
            target_persona=PersonaConfig.from_dict(data.get("target_persona", {})),
            character=CharacterConfig.from_dict(data.get("character", {})),
            posting_golden_ratio=ratio_map,
            hook_types=tuple(HookTypeConfig.from_dict(h) for h in data.get("hook_types", ())),
            platforms=platforms,
            utm_policy=UtmPolicyConfig.from_dict(data.get("utm_policy", {})),
            kpi_targets_month3=KpiTargetsConfig.from_dict(data.get("kpi_targets_month3", {})),
            profiles=profiles,
            roadmap=tuple(dict(r) for r in data.get("roadmap", ())),
        )

    def get_profile(self, profile_id: str | None = None) -> ProfileConfig:
        key = profile_id or self.active_profile
        if key not in self.profiles:
            raise ValueError(
                f"未定義のプロファイルです: '{key}' (利用可能: {', '.join(sorted(self.profiles.keys()))})"
            )
        return self.profiles[key]

    def get_hook(self, hook_id: str) -> HookTypeConfig:
        for hook in self.hook_types:
            if hook.hook_id == hook_id:
                return hook
        raise ValueError(f"未定義のフック型です: '{hook_id}'")


@dataclass(frozen=True)
class SnsPolicy:
    x_allowed: bool
    threads_allowed: bool
    direct_link_in_post_allowed: bool
    lp_interstitial_required: bool
    pr_disclosure_required: bool
    ng_keywords: tuple[str, ...]
    required_disclaimers: tuple[str, ...]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SnsPolicy:
        return cls(
            x_allowed=bool(data.get("x_allowed", True)),
            threads_allowed=bool(data.get("threads_allowed", True)),
            direct_link_in_post_allowed=bool(data.get("direct_link_in_post_allowed", False)),
            lp_interstitial_required=bool(data.get("lp_interstitial_required", True)),
            pr_disclosure_required=bool(data.get("pr_disclosure_required", True)),
            ng_keywords=tuple(str(x) for x in data.get("ng_keywords", ())),
            required_disclaimers=tuple(str(x) for x in data.get("required_disclaimers", ())),
        )


@dataclass(frozen=True)
class Offer:
    offer_id: str
    genre: str
    name: str
    provider_type: str
    asp_candidates: tuple[str, ...]
    conversion_point: str
    estimated_reward_min_jpy: int
    estimated_reward_max_jpy: int
    estimated_reward_note: str
    price_placeholder: str
    consultation_fee_placeholder: str
    online_available: bool
    strengths: tuple[str, ...]
    cons_and_risks: tuple[str, ...]
    not_recommended_for: tuple[str, ...]
    sns_policy: SnsPolicy
    affiliate_url_placeholder: str
    lp_anchor: str
    status: str

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Offer:
        reward = data.get("estimated_reward_jpy", {})
        return cls(
            offer_id=str(data["offer_id"]),
            genre=str(data["genre"]),
            name=str(data["name"]),
            provider_type=str(data.get("provider_type", "")),
            asp_candidates=tuple(str(x) for x in data.get("asp_candidates", ())),
            conversion_point=str(data.get("conversion_point", "")),
            estimated_reward_min_jpy=int(reward.get("min", 0)),
            estimated_reward_max_jpy=int(reward.get("max", 0)),
            estimated_reward_note=str(reward.get("note", "")),
            price_placeholder=str(data.get("price_placeholder", "")),
            consultation_fee_placeholder=str(data.get("consultation_fee_placeholder", "")),
            online_available=bool(data.get("online_available", False)),
            strengths=tuple(str(x) for x in data.get("strengths", ())),
            cons_and_risks=tuple(str(x) for x in data.get("cons_and_risks", ())),
            not_recommended_for=tuple(str(x) for x in data.get("not_recommended_for", ())),
            sns_policy=SnsPolicy.from_dict(data.get("sns_policy", {})),
            affiliate_url_placeholder=str(data.get("affiliate_url_placeholder", "")),
            lp_anchor=str(data.get("lp_anchor", "")),
            status=str(data.get("status", "active_placeholder")),
        )


@dataclass(frozen=True)
class OffersMaster:
    schema_version: str
    pricing_notice: str
    offers: tuple[Offer, ...]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> OffersMaster:
        return cls(
            schema_version=str(data.get("schema_version", "1.0.0")),
            pricing_notice=str(data.get("pricing_notice", "")),
            offers=tuple(Offer.from_dict(item) for item in data.get("offers", ())),
        )

    def get_offers_by_genre(self, genre: str) -> list[Offer]:
        return [offer for offer in self.offers if offer.genre == genre]

    def get_offer(self, offer_id: str) -> Offer | None:
        for offer in self.offers:
            if offer.offer_id == offer_id:
                return offer
        return None


@dataclass(frozen=True)
class ComplianceRule:
    rule_id: str
    law_category: str
    name: str
    severity: str
    auto_rewritable: bool
    patterns: tuple[str, ...]
    reason: str
    replacement_guidance: str
    rewrite_map: dict[str, str]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ComplianceRule:
        return cls(
            rule_id=str(data["rule_id"]),
            law_category=str(data.get("law_category", "")),
            name=str(data.get("name", data["rule_id"])),
            severity=str(data.get("severity", "high")),
            auto_rewritable=bool(data.get("auto_rewritable", False)),
            patterns=tuple(str(p) for p in data.get("patterns", ())),
            reason=str(data.get("reason", "")),
            replacement_guidance=str(data.get("replacement_guidance", "")),
            rewrite_map={str(k): str(v) for k, v in data.get("rewrite_map", {}).items()},
        )


@dataclass(frozen=True)
class ComplianceRulesConfig:
    schema_version: str
    max_auto_rewrites: int
    escalate_severities: tuple[str, ...]
    escalate_after_max_rewrites: bool
    x_forbid_body_url: bool
    x_max_sales_posts_per_day: int
    max_emojis_per_post: int
    required_checks: dict[str, Any]
    rules: tuple[ComplianceRule, ...]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ComplianceRulesConfig:
        meta = data.get("meta", {})
        return cls(
            schema_version=str(data.get("schema_version", "1.0.0")),
            max_auto_rewrites=int(meta.get("max_auto_rewrites", 2)),
            escalate_severities=tuple(str(x) for x in meta.get("escalate_severities", ("critical",))),
            escalate_after_max_rewrites=bool(meta.get("escalate_after_max_rewrites", True)),
            x_forbid_body_url=bool(meta.get("x_forbid_body_url", True)),
            x_max_sales_posts_per_day=int(meta.get("x_max_sales_posts_per_day", 1)),
            max_emojis_per_post=int(meta.get("max_emojis_per_post", 3)),
            required_checks=dict(data.get("required_checks", {})),
            rules=tuple(ComplianceRule.from_dict(r) for r in data.get("rules", ())),
        )


# ---------------------------------------------------------------------------
# Module 1: リサーチ出力モデル (data/trends_and_pains.json)
# ---------------------------------------------------------------------------


@dataclass
class PainCluster:
    cluster_id: str
    pain_theme: str
    target_segment: str
    search_intents: list[str]
    reader_emotions: list[str]
    common_misconceptions: list[str]
    comparison_axes: list[str]
    verification_angles: list[str]
    suggested_hooks: dict[str, str]
    recommended_offer_ids: list[str]
    compliance_notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PainCluster:
        return cls(
            cluster_id=str(data["cluster_id"]),
            pain_theme=str(data["pain_theme"]),
            target_segment=str(data.get("target_segment", "")),
            search_intents=[str(x) for x in data.get("search_intents", [])],
            reader_emotions=[str(x) for x in data.get("reader_emotions", [])],
            common_misconceptions=[str(x) for x in data.get("common_misconceptions", [])],
            comparison_axes=[str(x) for x in data.get("comparison_axes", [])],
            verification_angles=[str(x) for x in data.get("verification_angles", [])],
            suggested_hooks={str(k): str(v) for k, v in data.get("suggested_hooks", {}).items()},
            recommended_offer_ids=[str(x) for x in data.get("recommended_offer_ids", [])],
            compliance_notes=[str(x) for x in data.get("compliance_notes", [])],
        )


@dataclass
class ResearchReport:
    schema_version: str
    generated_at: str
    profile: str
    display_name: str
    generation_mode: str
    target_persona_summary: str
    keyword_seeds: list[str]
    pain_clusters: list[PainCluster]
    comparison_axes: list[str]
    common_misconceptions: list[str]
    verification_ideas: list[str]
    hook_bank: dict[str, list[str]]
    active_offer_ids: list[str]
    disclaimers: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "generated_at": self.generated_at,
            "profile": self.profile,
            "display_name": self.display_name,
            "generation_mode": self.generation_mode,
            "target_persona_summary": self.target_persona_summary,
            "keyword_seeds": list(self.keyword_seeds),
            "pain_clusters": [c.to_dict() for c in self.pain_clusters],
            "comparison_axes": list(self.comparison_axes),
            "common_misconceptions": list(self.common_misconceptions),
            "verification_ideas": list(self.verification_ideas),
            "hook_bank": {k: list(v) for k, v in self.hook_bank.items()},
            "active_offer_ids": list(self.active_offer_ids),
            "disclaimers": list(self.disclaimers),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ResearchReport:
        return cls(
            schema_version=str(data.get("schema_version", "1.0.0")),
            generated_at=str(data.get("generated_at", "")),
            profile=str(data["profile"]),
            display_name=str(data.get("display_name", data["profile"])),
            generation_mode=str(data.get("generation_mode", "offline_deterministic")),
            target_persona_summary=str(data.get("target_persona_summary", "")),
            keyword_seeds=[str(x) for x in data.get("keyword_seeds", [])],
            pain_clusters=[PainCluster.from_dict(c) for c in data.get("pain_clusters", [])],
            comparison_axes=[str(x) for x in data.get("comparison_axes", [])],
            common_misconceptions=[str(x) for x in data.get("common_misconceptions", [])],
            verification_ideas=[str(x) for x in data.get("verification_ideas", [])],
            hook_bank={str(k): [str(i) for i in v] for k, v in data.get("hook_bank", {}).items()},
            active_offer_ids=[str(x) for x in data.get("active_offer_ids", [])],
            disclaimers=[str(x) for x in data.get("disclaimers", [])],
        )


# ---------------------------------------------------------------------------
# Module 2〜5 共通データ契約 (SPEC.md 8.1 / 9.1 / 7.1)
# ---------------------------------------------------------------------------


@dataclass
class ComplianceViolation:
    rule_id: str
    law_category: str
    severity: str
    matched_text: str
    field_name: str
    reason: str
    replacement_guidance: str
    auto_rewritable: bool
    offer_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ComplianceViolation:
        return cls(
            rule_id=str(data["rule_id"]),
            law_category=str(data.get("law_category", "")),
            severity=str(data.get("severity", "high")),
            matched_text=str(data.get("matched_text", "")),
            field_name=str(data.get("field_name", "body")),
            reason=str(data.get("reason", "")),
            replacement_guidance=str(data.get("replacement_guidance", "")),
            auto_rewritable=bool(data.get("auto_rewritable", False)),
            offer_id=data.get("offer_id"),
        )


@dataclass
class ComplianceResult:
    status: str = "pending"  # pending | passed | escalated
    rewrite_count: int = 0
    violations: list[ComplianceViolation] = field(default_factory=list)
    escalated: bool = False
    escalation_reason: str = ""
    original_body: str = ""
    original_reply_body: str = ""
    rewrite_history: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "rewrite_count": self.rewrite_count,
            "violations": [v.to_dict() for v in self.violations],
            "escalated": self.escalated,
            "escalation_reason": self.escalation_reason,
            "original_body": self.original_body,
            "original_reply_body": self.original_reply_body,
            "rewrite_history": list(self.rewrite_history),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ComplianceResult:
        return cls(
            status=str(data.get("status", "pending")),
            rewrite_count=int(data.get("rewrite_count", 0)),
            violations=[ComplianceViolation.from_dict(v) for v in data.get("violations", [])],
            escalated=bool(data.get("escalated", False)),
            escalation_reason=str(data.get("escalation_reason", "")),
            original_body=str(data.get("original_body", "")),
            original_reply_body=str(data.get("original_reply_body", "")),
            rewrite_history=list(data.get("rewrite_history", [])),
        )


@dataclass
class ApprovalState:
    status: str = "pending"  # pending | approved | changes_requested | rejected
    request_id: str | None = None
    decided_by: str | None = None
    decided_at: str | None = None
    comment: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ApprovalState:
        return cls(
            status=str(data.get("status", "pending")),
            request_id=data.get("request_id"),
            decided_by=data.get("decided_by"),
            decided_at=data.get("decided_at"),
            comment=str(data.get("comment", "")),
        )


@dataclass
class PostDraft:
    post_id: str
    profile: str
    platform: str  # "x" | "threads"
    slot: str  # "morning" | "noon" | "night"
    scheduled_at_jst: str
    golden_ratio_category: str
    hook_type: str
    offer_ids: list[str]
    is_sales_post: bool
    body: str
    reply_body: str = ""
    has_pr_disclosure: bool = False
    hashtags: list[str] = field(default_factory=list)
    source_pain_id: str = ""
    utm_url: str = ""
    compliance: ComplianceResult = field(default_factory=ComplianceResult)
    approval: ApprovalState = field(default_factory=ApprovalState)

    def is_publishable(self) -> bool:
        """ハードガードレール#4: コンプラ合格かつ人間承認済みのみ公開許可."""
        return (
            self.compliance.status == "passed"
            and not self.compliance.escalated
            and self.approval.status == "approved"
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "post_id": self.post_id,
            "profile": self.profile,
            "platform": self.platform,
            "slot": self.slot,
            "scheduled_at_jst": self.scheduled_at_jst,
            "golden_ratio_category": self.golden_ratio_category,
            "hook_type": self.hook_type,
            "offer_ids": list(self.offer_ids),
            "is_sales_post": self.is_sales_post,
            "body": self.body,
            "reply_body": self.reply_body,
            "has_pr_disclosure": self.has_pr_disclosure,
            "hashtags": list(self.hashtags),
            "source_pain_id": self.source_pain_id,
            "utm_url": self.utm_url,
            "compliance": self.compliance.to_dict(),
            "approval": self.approval.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PostDraft:
        return cls(
            post_id=str(data["post_id"]),
            profile=str(data["profile"]),
            platform=str(data["platform"]),
            slot=str(data["slot"]),
            scheduled_at_jst=str(data.get("scheduled_at_jst", "")),
            golden_ratio_category=str(data.get("golden_ratio_category", "")),
            hook_type=str(data.get("hook_type", "")),
            offer_ids=[str(x) for x in data.get("offer_ids", [])],
            is_sales_post=bool(data.get("is_sales_post", False)),
            body=str(data.get("body", "")),
            reply_body=str(data.get("reply_body", "")),
            has_pr_disclosure=bool(data.get("has_pr_disclosure", False)),
            hashtags=[str(x) for x in data.get("hashtags", [])],
            source_pain_id=str(data.get("source_pain_id", "")),
            utm_url=str(data.get("utm_url", "")),
            compliance=ComplianceResult.from_dict(data.get("compliance", {})),
            approval=ApprovalState.from_dict(data.get("approval", {})),
        )


@dataclass
class ApprovalRequest:
    request_id: str
    task_id: str
    title: str
    phase: str
    profile: str
    platform: str
    request_type: str  # post_publish | lp_release | asp_negotiation | compliance_escalation
    one_line_summary: str
    recommended_action: str
    compliance_summary: str
    compliance_status: str
    cons_and_pr_check: str
    expected_impact_and_risk: str
    action_after_approval: str
    copyable_artifact: str = ""
    human_guide: str = ""
    related_post_id: str | None = None
    auto_publish_blocked: bool = False
    status: str = "pending"  # pending | approved | changes_requested | rejected
    created_at: str = field(default_factory=utc_now_iso)
    decided_at: str | None = None
    decided_by: str | None = None
    comment: str = ""
    markdown_card: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ApprovalRequest:
        return cls(
            request_id=str(data["request_id"]),
            task_id=str(data.get("task_id", data["request_id"])),
            title=str(data.get("title", "")),
            phase=str(data.get("phase", "Phase 2")),
            profile=str(data.get("profile", "aga")),
            platform=str(data.get("platform", "x")),
            request_type=str(data.get("request_type", "post_publish")),
            one_line_summary=str(data.get("one_line_summary", "")),
            recommended_action=str(data.get("recommended_action", "")),
            compliance_summary=str(data.get("compliance_summary", "")),
            compliance_status=str(data.get("compliance_status", "pending")),
            cons_and_pr_check=str(data.get("cons_and_pr_check", "")),
            expected_impact_and_risk=str(data.get("expected_impact_and_risk", "")),
            action_after_approval=str(data.get("action_after_approval", "")),
            copyable_artifact=str(data.get("copyable_artifact", "")),
            human_guide=str(data.get("human_guide", "")),
            related_post_id=data.get("related_post_id"),
            auto_publish_blocked=bool(data.get("auto_publish_blocked", False)),
            status=str(data.get("status", "pending")),
            created_at=str(data.get("created_at", utc_now_iso())),
            decided_at=data.get("decided_at"),
            decided_by=data.get("decided_by"),
            comment=str(data.get("comment", "")),
            markdown_card=str(data.get("markdown_card", "")),
        )


@dataclass
class MuseQueueItem:
    queue_id: str
    post_id: str
    profile: str
    scheduled_at_jst: str
    muse_instruction_prompt: str
    threads_body: str
    hashtags: list[str]
    compliance_badge: str
    utm_profile_note: str
    status: str = "queued"  # queued | handed_to_muse | dispatched | published | failed
    bridge_mode: str = "queue"
    created_at: str = field(default_factory=utc_now_iso)
    updated_at: str = field(default_factory=utc_now_iso)
    published_url: str = ""
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> MuseQueueItem:
        return cls(
            queue_id=str(data["queue_id"]),
            post_id=str(data["post_id"]),
            profile=str(data.get("profile", "aga")),
            scheduled_at_jst=str(data.get("scheduled_at_jst", "")),
            muse_instruction_prompt=str(data.get("muse_instruction_prompt", "")),
            threads_body=str(data.get("threads_body", "")),
            hashtags=[str(x) for x in data.get("hashtags", [])],
            compliance_badge=str(data.get("compliance_badge", "PASS")),
            utm_profile_note=str(data.get("utm_profile_note", "")),
            status=str(data.get("status", "queued")),
            bridge_mode=str(data.get("bridge_mode", "queue")),
            created_at=str(data.get("created_at", utc_now_iso())),
            updated_at=str(data.get("updated_at", utc_now_iso())),
            published_url=str(data.get("published_url", "")),
            notes=str(data.get("notes", "")),
        )
