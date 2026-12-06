"""Module 5: KPI分析・改善ループ・ASP特単交渉メール自動起票 (src/affiliate_ops/analytics.py).

- 週次KPIツリー（インプ→プロフ遷移率→LP遷移率→ASPクリック率→CVR→発生報酬）を
  SPEC.md 10.1 / config/strategy.json の3ヶ月目目標レンジと対比集計し data/kpi_report.json へ出力。
- フック4型 × 黄金比カテゴリ別の勝ちパターンを抽出し、翌週の配分ウェイト調整案および
  プロンプトフィードバックを生成。
- 発生/承認CV件数が special_unit_price_negotiation_threshold_cv（既定10件）以上の案件について、
  ASP特別単価（特単）交渉メールドラフトを data/negotiation_drafts.md へ自動起票し、
  Human-Approval 承認キューへ登録する（対外自動送信は絶対に行わない）。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .approval import ApprovalEngine
from .config_loader import AppConfig, read_json_utf8, write_json_utf8
from .models import ApprovalRequest, Offer, PostDraft, utc_now_iso

_HOOK_LABELS: dict[str, str] = {
    "loss_aversion": "損失回避型",
    "concrete_numbers": "具体数値・比較型",
    "myth_busting": "常識否定型",
    "target_callout": "ターゲット名指し型",
}


@dataclass
class PostMetricRecord:
    post_id: str
    platform: str
    hook_type: str
    golden_ratio_category: str
    offer_ids: list[str]
    impressions: int
    profile_visits: int
    lp_visits: int
    asp_clicks: int
    conversions: int
    revenue_jpy: int


def build_seed_metrics_for_posts(
    posts: list[PostDraft],
    config: AppConfig,
    *,
    profile: str | None = None,
) -> tuple[list[PostMetricRecord], dict[str, int]]:
    """初回デモ・ドライラン検証用に SPEC.md 10.1 目標レンジと整合した決定論的週次KPIシードを構築する."""
    target_profile = config.get_profile(profile)
    offers = config.get_offers(target_profile.profile_id)
    avg_reward = (
        int((offers[0].estimated_reward_min_jpy + offers[0].estimated_reward_max_jpy) / 2)
        if offers
        else 17000
    )

    # フック型ごとの現実的な反応傾向（3ヶ月目目標 300k〜500k imp/月・12CV/月・20万円前後レンジと整合）
    hook_multipliers: dict[str, tuple[int, float, float]] = {
        "loss_aversion": (6200, 0.0142, 0.138),
        "concrete_numbers": (5600, 0.0128, 0.126),
        "target_callout": (4500, 0.0110, 0.112),
        "myth_busting": (3700, 0.0086, 0.095),
    }

    records: list[PostMetricRecord] = []
    offer_cv_totals: dict[str, int] = {o.offer_id: 0 for o in offers}
    lead_offer_id = offers[0].offer_id if offers else ""
    cv_budget_remaining = 4  # 週4CV × 4週 = 月16CV（目標3〜20件内 & 主力案件12CVで特単交渉閾値10件に自然到達）

    for idx, post in enumerate(posts):
        base_imp, pvr, lp_rate = hook_multipliers.get(post.hook_type, (4500, 0.011, 0.11))
        platform_factor = 1.12 if post.platform == "threads" else 1.0
        impressions = int(base_imp * platform_factor)
        profile_visits = max(1, int(round(impressions * pvr)))
        lp_visits = max(1, int(round(profile_visits * lp_rate)))
        asp_rate = 0.28 if (post.is_sales_post or post.slot == "night") else 0.22
        asp_clicks = max(1, int(round(lp_visits * asp_rate)))

        conversions = 0
        if cv_budget_remaining > 0 and (post.is_sales_post or post.slot == "night" or idx % 4 == 0):
            conversions = 1
            cv_budget_remaining -= 1
        revenue_jpy = conversions * avg_reward

        assigned_offers = list(post.offer_ids) if post.offer_ids else ([lead_offer_id] if lead_offer_id else [])
        if conversions > 0 and lead_offer_id:
            # 主力案件へ優先計上（3件=月12CV→特単交渉起票、残りは副案件へ）
            target_oid = (
                lead_offer_id
                if offer_cv_totals.get(lead_offer_id, 0) < 3
                else (assigned_offers[0] if assigned_offers else lead_offer_id)
            )
            offer_cv_totals[target_oid] = offer_cv_totals.get(target_oid, 0) + conversions

        records.append(
            PostMetricRecord(
                post_id=post.post_id,
                platform=post.platform,
                hook_type=post.hook_type,
                golden_ratio_category=post.golden_ratio_category,
                offer_ids=assigned_offers,
                impressions=impressions,
                profile_visits=profile_visits,
                lp_visits=lp_visits,
                asp_clicks=asp_clicks,
                conversions=conversions,
                revenue_jpy=revenue_jpy,
            )
        )

    monthly_offer_cv = {oid: cnt * 4 for oid, cnt in offer_cv_totals.items()}
    return records, monthly_offer_cv


def render_negotiation_email_draft(
    offer: Offer,
    *,
    monthly_cv: int,
    profile_display_name: str,
    approval_rate_estimate: float = 0.85,
) -> str:
    """CV基準達成案件の ASP 特別単価（特単）交渉メールドラフトを生成する."""
    target_asp = offer.asp_candidates[0] if offer.asp_candidates else "ご担当者様"
    requested_unit = offer.estimated_reward_max_jpy or (offer.estimated_reward_min_jpy + 5000)
    return "\n".join(
        [
            f"### 案件: {offer.name} (`{offer.offer_id}`)",
            f"- **想定送信先ASP**: {target_asp}（候補: {', '.join(offer.asp_candidates)}）",
            f"- **直近月間CV実績（目安）**: `{monthly_cv}件/月`（想定承認率: `{int(approval_rate_estimate * 100)}%`）",
            f"- **希望特別単価目安**: `{requested_unit:,}円/件`（通常レンジ目安: {offer.estimated_reward_min_jpy:,}〜{offer.estimated_reward_max_jpy:,}円）",
            "- **送信前チェック**: **自動送信は行われません。必ず人間がASP管理画面の実績と照合し手動送付してください。**",
            "",
            "```text",
            f"件名: 【特別単価のご相談】{offer.name} の掲載強化および単価見直しのお願い",
            "",
            f"{target_asp} ご担当者様",
            "",
            "いつも大変お世話になっております。",
            f"30〜45歳男性向けに「{profile_display_name}」の比較・検証メディア（X / Threads / 比較LP）を運営しております。",
            "",
            f"現在、貴社経由で掲載中の「{offer.name}」につきまして、",
            f"直近の月間発生件数が {monthly_cv}件 規模まで伸長しており、",
            "薬機法・景品表示法・医療広告ガイドラインおよびステマ規制（PR表記・デメリット併記）を徹底したうえで、",
            "検討意欲の高い30〜40代ビジネス層からの質の高い送客を維持できております。",
            "",
            "今後、比較LPのファーストビュー強化および夜枠の検証コンテンツ投下を増やし、",
            f"月間 {max(monthly_cv + 5, 15)}〜{max(monthly_cv * 2, 25)}件 規模への拡大を計画しております。",
            f"つきましては、成果報酬単価につきまして {requested_unit:,}円 規模での特別単価をご検討いただけますでしょうか。",
            "",
            "※ご希望に応じて、直近の流入チャネル内訳・UTM計測サマリー・掲載LP URLをご共有可能です。",
            "お忙しいところ恐れ入りますが、ご検討のほどよろしくお願い申し上げます。",
            "```",
            "",
        ]
    )


@dataclass
class AnalyticsReportResult:
    report_dict: dict[str, Any]
    negotiation_drafts_markdown: str
    negotiation_requests: list[ApprovalRequest] = field(default_factory=list)


class AnalyticsEngine:
    """Module 5: 週次KPIツリー集計・勝ちパターン抽出・改善提案・特単交渉起票."""

    def __init__(
        self,
        config: AppConfig,
        *,
        data_dir: Path | str | None = None,
        approval_engine: ApprovalEngine | None = None,
    ) -> None:
        self.config = config
        self.data_dir = Path(data_dir).resolve() if data_dir is not None else config.data_dir
        self.approval_engine = approval_engine or ApprovalEngine(config, data_dir=self.data_dir)
        self.kpi_report_path = self.data_dir / "kpi_report.json"
        self.negotiation_drafts_path = self.data_dir / "negotiation_drafts.md"

    def _merge_threads_insights(self, records: list[PostMetricRecord]) -> list[PostMetricRecord]:
        """data/threads_insights.json（Meta Muse MCP 経由取込分）があれば実績を上書き統合する."""
        insights_file = self.data_dir / "threads_insights.json"
        if not insights_file.exists():
            return records
        raw = read_json_utf8(insights_file)
        entries = raw.get("insights", []) if isinstance(raw, dict) else []
        by_post_id = {str(e.get("post_id", "")): e for e in entries if isinstance(e, dict)}
        for rec in records:
            ins = by_post_id.get(rec.post_id)
            if ins is not None:
                rec.impressions = int(ins.get("impressions", rec.impressions))
                rec.profile_visits = int(ins.get("profile_visits", rec.profile_visits))
        return records

    def _diagnose_funnel(self, summary: dict[str, Any]) -> list[dict[str, Any]]:
        targets = self.config.strategy.kpi_targets_month3
        checks = [
            (
                "monthly_impressions",
                "月間インプレッション（4週換算）",
                summary["monthly_impressions"],
                targets.monthly_impressions_min,
                "X 1日3本＋Threads 1日3本の継続投稿と、勝ちフック型の横展開で露出を拡大する。",
            ),
            (
                "profile_visit_rate",
                "プロフィール遷移率",
                summary["profile_visit_rate"],
                targets.profile_visit_rate_min,
                "冒頭1行目のフック（損失回避・具体数値）を強化し、プロフィール文の専門性とPR表記の誠実さを磨く。",
            ),
            (
                "lp_ctr_from_profile",
                "LP遷移率（プロフ→LP）",
                summary["lp_ctr_from_profile"],
                targets.lp_ctr_min,
                "固定ポストと夜セールス枠リプライの比較表メリット訴求・導線文言を改善する。",
            ),
            (
                "asp_ctr_from_lp",
                "ASPクリック率（LP→ASP）",
                summary["asp_ctr_from_lp"],
                targets.asp_ctr_min,
                "比較LPのファーストビュー比較表・デメリット併記・CTAボタン配置を見直す。",
            ),
            (
                "cvr_from_asp_click",
                "CVR（ASPクリック→成約）",
                summary["cvr_from_asp_click"],
                targets.cvr_min,
                "LP上で診察料・配送料・解約条件・副作用の事前不安を解消し、ミスマッチ送客を減らす。",
            ),
        ]
        diagnostics: list[dict[str, Any]] = []
        for key, label, actual, target_min, action in checks:
            ratio = (actual / target_min) if target_min > 0 else 0.0
            status = "on_track" if ratio >= 1.0 else ("warning" if ratio >= 0.7 else "bottleneck")
            diagnostics.append(
                {
                    "metric": key,
                    "label": label,
                    "actual": actual,
                    "target_min": target_min,
                    "achievement_pct": round(ratio * 100.0, 1),
                    "status": status,
                    "recommended_action": action,
                }
            )
        return diagnostics

    def _compute_recommended_weights(
        self,
        category_perf: list[dict[str, Any]],
    ) -> dict[str, float]:
        """実績に基づき黄金比ウェイトを微調整（合計1.00厳守・各カテゴリ最低0.15維持）."""
        base_weights = {k: v.weight for k, v in self.config.strategy.posting_golden_ratio.items()}
        if not category_perf:
            return base_weights

        ranked = sorted(
            category_perf,
            key=lambda x: (x["conversions"], x["profile_visit_rate"], x["impressions"]),
            reverse=True,
        )
        adjusted = dict(base_weights)
        if len(ranked) >= 2:
            top_cat = ranked[0]["category"]
            bottom_cat = ranked[-1]["category"]
            if top_cat != bottom_cat and adjusted.get(bottom_cat, 0.0) >= 0.20:
                adjusted[top_cat] = round(adjusted[top_cat] + 0.05, 4)
                adjusted[bottom_cat] = round(adjusted[bottom_cat] - 0.05, 4)

        # 合計を厳密に 1.00 へ丸め調整
        total = sum(adjusted.values())
        if total > 0 and abs(total - 1.0) > 1e-6:
            first_key = next(iter(adjusted))
            adjusted[first_key] = round(adjusted[first_key] + (1.0 - total), 4)
        return adjusted

    def run_analysis(
        self,
        *,
        profile: str | None = None,
        posts: list[PostDraft] | None = None,
        post_metrics: list[PostMetricRecord] | None = None,
        offer_monthly_conversions: dict[str, int] | None = None,
        weekly_to_monthly_factor: int = 4,
        save: bool = True,
        register_negotiation_approvals: bool = True,
    ) -> AnalyticsReportResult:
        """週次KPI集計・勝ちパターン抽出・改善フィードバック・特単交渉起票を実行する."""
        target_profile = self.config.get_profile(profile)
        offers = self.config.get_offers(target_profile.profile_id)
        targets = self.config.strategy.kpi_targets_month3

        data_source = "observed"
        if post_metrics is None:
            data_source = "seed_simulation"
            source_posts = posts or []
            if not source_posts and (self.data_dir / "approved_posts.json").exists():
                raw_posts = read_json_utf8(self.data_dir / "approved_posts.json")
                source_posts = [PostDraft.from_dict(p) for p in raw_posts.get("posts", [])]
            post_metrics, derived_offer_cv = build_seed_metrics_for_posts(
                source_posts,
                self.config,
                profile=target_profile.profile_id,
            )
            if offer_monthly_conversions is None:
                offer_monthly_conversions = derived_offer_cv

        post_metrics = self._merge_threads_insights(list(post_metrics))

        # 全体ファネル集計
        weekly_imp = sum(m.impressions for m in post_metrics)
        weekly_prof = sum(m.profile_visits for m in post_metrics)
        weekly_lp = sum(m.lp_visits for m in post_metrics)
        weekly_asp = sum(m.asp_clicks for m in post_metrics)
        weekly_cv = sum(m.conversions for m in post_metrics)
        weekly_rev = sum(m.revenue_jpy for m in post_metrics)

        monthly_imp = weekly_imp * weekly_to_monthly_factor
        monthly_prof = weekly_prof * weekly_to_monthly_factor
        monthly_lp = weekly_lp * weekly_to_monthly_factor
        monthly_asp = weekly_asp * weekly_to_monthly_factor
        monthly_cv = weekly_cv * weekly_to_monthly_factor
        monthly_rev = weekly_rev * weekly_to_monthly_factor

        profile_visit_rate = round(weekly_prof / weekly_imp, 4) if weekly_imp > 0 else 0.0
        lp_ctr = round(weekly_lp / weekly_prof, 4) if weekly_prof > 0 else 0.0
        asp_ctr = round(weekly_asp / weekly_lp, 4) if weekly_lp > 0 else 0.0
        cvr = round(weekly_cv / weekly_asp, 4) if weekly_asp > 0 else 0.0

        summary = {
            "weekly_impressions": weekly_imp,
            "monthly_impressions": monthly_imp,
            "impressions": monthly_imp,
            "profile_visits": monthly_prof,
            "lp_visits": monthly_lp,
            "asp_clicks": monthly_asp,
            "weekly_conversions": weekly_cv,
            "monthly_conversions": monthly_cv,
            "conversions": monthly_cv,
            "weekly_revenue_jpy": weekly_rev,
            "monthly_revenue_jpy": monthly_rev,
            "revenue_jpy": monthly_rev,
            "profile_visit_rate": profile_visit_rate,
            "lp_ctr_from_profile": lp_ctr,
            "asp_ctr_from_lp": asp_ctr,
            "cvr_from_asp_click": cvr,
        }

        # フック4型別集計
        hook_buckets: dict[str, list[PostMetricRecord]] = {h: [] for h in _HOOK_LABELS}
        for m in post_metrics:
            hook_buckets.setdefault(m.hook_type, []).append(m)

        hook_performance: list[dict[str, Any]] = []
        for hook_id, bucket in hook_buckets.items():
            imp = sum(b.impressions for b in bucket)
            prof = sum(b.profile_visits for b in bucket)
            lp = sum(b.lp_visits for b in bucket)
            cv = sum(b.conversions for b in bucket)
            pvr = round(prof / imp, 4) if imp > 0 else 0.0
            status = (
                "winner"
                if pvr >= 0.013
                else ("strong" if pvr >= 0.011 else ("baseline" if pvr >= 0.010 else "improve"))
            )
            hook_performance.append(
                {
                    "hook_type": hook_id,
                    "label": _HOOK_LABELS.get(hook_id, hook_id),
                    "post_count": len(bucket),
                    "impressions": imp,
                    "profile_visits": prof,
                    "lp_visits": lp,
                    "conversions": cv,
                    "profile_visit_rate": pvr,
                    "status": status,
                }
            )
        hook_performance.sort(key=lambda x: (x["profile_visit_rate"], x["impressions"]), reverse=True)

        # 黄金比カテゴリ別集計
        cat_buckets: dict[str, list[PostMetricRecord]] = {
            k: [] for k in self.config.strategy.posting_golden_ratio
        }
        for m in post_metrics:
            cat_buckets.setdefault(m.golden_ratio_category, []).append(m)

        category_performance: list[dict[str, Any]] = []
        for cat_id, bucket in cat_buckets.items():
            imp = sum(b.impressions for b in bucket)
            prof = sum(b.profile_visits for b in bucket)
            cv = sum(b.conversions for b in bucket)
            pvr = round(prof / imp, 4) if imp > 0 else 0.0
            cat_cfg = self.config.strategy.posting_golden_ratio.get(cat_id)
            category_performance.append(
                {
                    "category": cat_id,
                    "label": cat_cfg.label if cat_cfg else cat_id,
                    "post_count": len(bucket),
                    "impressions": imp,
                    "profile_visits": prof,
                    "conversions": cv,
                    "profile_visit_rate": pvr,
                }
            )

        # 勝ちパターン抽出 (hook × category)
        pair_buckets: dict[tuple[str, str], list[PostMetricRecord]] = {}
        for m in post_metrics:
            pair_buckets.setdefault((m.hook_type, m.golden_ratio_category), []).append(m)
        winning_patterns: list[dict[str, Any]] = []
        for (h_id, c_id), bucket in pair_buckets.items():
            imp = sum(b.impressions for b in bucket)
            prof = sum(b.profile_visits for b in bucket)
            cv = sum(b.conversions for b in bucket)
            pvr = round(prof / imp, 4) if imp > 0 else 0.0
            winning_patterns.append(
                {
                    "hook_type": h_id,
                    "hook_label": _HOOK_LABELS.get(h_id, h_id),
                    "category": c_id,
                    "impressions": imp,
                    "profile_visit_rate": pvr,
                    "conversions": cv,
                }
            )
        winning_patterns.sort(key=lambda x: (x["conversions"], x["profile_visit_rate"], x["impressions"]), reverse=True)
        top_winners = winning_patterns[:3]

        funnel_diagnostics = self._diagnose_funnel(summary)
        recommended_weights = self._compute_recommended_weights(category_performance)

        top_hook = hook_performance[0] if hook_performance else None
        weak_hook = hook_performance[-1] if hook_performance else None
        bottlenecks = [d for d in funnel_diagnostics if d["status"] != "on_track"]

        next_week_feedback = [
            (
                f"最優秀フック「{top_hook['label']}」(プロフ遷移率 {top_hook['profile_visit_rate']*100:.2f}%) を"
                "夜セールス枠および昼比較枠の1行目に優先採用する。"
            )
            if top_hook
            else "フック4型の均等検証を継続する。",
            (
                f"反応が弱い「{weak_hook['label']}」(プロフ遷移率 {weak_hook['profile_visit_rate']*100:.2f}%) は"
                "具体数値や30〜40代の具体シーンを組み合わせて再検証する。"
            )
            if weak_hook
            else "",
            *(f"ボトルネック改善[{b['label']}]: {b['recommended_action']}" for b in bottlenecks[:2]),
            "引き続き薬機法・景表法・ステマ規制（PR表記・デメリット/副作用/個人差併記）を100%遵守する。",
        ]
        next_week_feedback = [line for line in next_week_feedback if line]

        # 特単交渉（ASP特別単価）起票チェック
        threshold_cv = targets.special_unit_price_negotiation_threshold_cv
        offer_cv_map = dict(offer_monthly_conversions or {})
        if not offer_cv_map:
            for m in post_metrics:
                for oid in m.offer_ids:
                    offer_cv_map[oid] = offer_cv_map.get(oid, 0) + (m.conversions * weekly_to_monthly_factor)

        negotiation_candidates: list[dict[str, Any]] = []
        negotiation_sections: list[str] = [
            f"# ASP 特別単価（特単）交渉メールドラフト ({target_profile.display_name})",
            "",
            f"- **生成日時 (UTC)**: `{utc_now_iso()}`",
            f"- **起票基準（月間CV閾値）**: `{threshold_cv}件/月 以上`",
            "- **重要ガードレール**: 対外メールの自動送信は禁止されています。必ず人間がASP管理画面実績と照合し承認後に手動送信してください。",
            "",
        ]
        negotiation_requests: list[ApprovalRequest] = []

        for offer in offers:
            cv_count = int(offer_cv_map.get(offer.offer_id, 0))
            if cv_count >= threshold_cv:
                draft_md = render_negotiation_email_draft(
                    offer,
                    monthly_cv=cv_count,
                    profile_display_name=target_profile.display_name,
                )
                negotiation_sections.append(draft_md)
                negotiation_candidates.append(
                    {
                        "offer_id": offer.offer_id,
                        "offer_name": offer.name,
                        "asp_candidates": list(offer.asp_candidates),
                        "monthly_cv": cv_count,
                        "threshold_cv": threshold_cv,
                        "requested_reward_jpy": offer.estimated_reward_max_jpy,
                        "status": "drafted_pending_human_approval",
                    }
                )
                req = self.approval_engine.create_negotiation_request(
                    offer,
                    monthly_cv=cv_count,
                    draft_markdown=draft_md,
                    seq=len(negotiation_requests) + 1,
                )
                negotiation_requests.append(req)

        if not negotiation_candidates:
            negotiation_sections.append(
                f"現時点で月間CV閾値（{threshold_cv}件/月）に到達した案件はありません。引き続きCVR改善を継続してください。\n"
            )

        negotiation_markdown = "\n".join(negotiation_sections)

        report_dict: dict[str, Any] = {
            "schema_version": "1.0.0",
            "generated_at": utc_now_iso(),
            "profile": target_profile.profile_id,
            "display_name": target_profile.display_name,
            "data_source": data_source,
            "analyzed_posts_count": len(post_metrics),
            "summary": summary,
            "targets_month3": {
                "monthly_impressions": {
                    "min": targets.monthly_impressions_min,
                    "max": targets.monthly_impressions_max,
                },
                "profile_visit_rate_min": targets.profile_visit_rate_min,
                "lp_ctr_from_profile": {"min": targets.lp_ctr_min, "max": targets.lp_ctr_max},
                "asp_ctr_from_lp": {"min": targets.asp_ctr_min, "max": targets.asp_ctr_max},
                "cvr_from_asp_click": {"min": targets.cvr_min, "max": targets.cvr_max},
                "monthly_conversions": {
                    "min": targets.monthly_conversions_min,
                    "max": targets.monthly_conversions_max,
                },
                "monthly_revenue_jpy": {
                    "min": targets.monthly_revenue_min_jpy,
                    "max": targets.monthly_revenue_max_jpy,
                },
                "special_unit_price_negotiation_threshold_cv": threshold_cv,
            },
            "funnel_diagnostics": funnel_diagnostics,
            "hook_performance": hook_performance,
            "category_performance": category_performance,
            "winning_patterns": top_winners,
            "recommended_golden_ratio_weights": recommended_weights,
            "next_week_prompt_feedback": next_week_feedback,
            "special_unit_price_negotiations": negotiation_candidates,
        }

        if save:
            write_json_utf8(self.kpi_report_path, report_dict)
            self.negotiation_drafts_path.parent.mkdir(parents=True, exist_ok=True)
            tmp_md = self.negotiation_drafts_path.with_suffix(".md.tmp")
            tmp_md.write_text(negotiation_markdown, encoding="utf-8", newline="\n")
            tmp_md.replace(self.negotiation_drafts_path)

            if register_negotiation_approvals and negotiation_requests:
                self.approval_engine.upsert_requests(negotiation_requests)

        return AnalyticsReportResult(
            report_dict=report_dict,
            negotiation_drafts_markdown=negotiation_markdown,
            negotiation_requests=negotiation_requests,
        )
