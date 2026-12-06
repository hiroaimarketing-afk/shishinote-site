"""受け皿比較LP静的サイト＆note用Markdownジェネレーターパッケージ."""

from __future__ import annotations

from .compliance_check import ComplianceAuditResult, audit_generated_text
from .generator import (
    BuildSummary,
    ProfileBuildResult,
    build_all_profiles,
    build_profile,
    build_profiles,
)
from .loader import GeneratorConfig, OfferSpec, ProfileSpec, load_generator_config

__all__ = [
    "BuildSummary",
    "ComplianceAuditResult",
    "GeneratorConfig",
    "OfferSpec",
    "ProfileBuildResult",
    "ProfileSpec",
    "audit_generated_text",
    "build_all_profiles",
    "build_profile",
    "build_profiles",
    "load_generator_config",
]
