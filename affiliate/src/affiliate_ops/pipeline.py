"""全5モジュール統合パイプラインランナー (src/affiliate_ops/pipeline.py).

Module 1 (リサーチ) → Module 2 (企画・ドラフト生成) → Module 3 (コンプラ自動審査) →
Human-Approval 承認キュー → Module 4 (配信・Meta Muse キュー出力) → Module 5 (KPI分析・特単交渉)
を一気通貫またはステップ単位で安全に実行する。
"""

from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path
from typing import Any

from . import configure_stdio
from .analytics import AnalyticsEngine, AnalyticsReportResult, PostMetricRecord
from .approval import ApprovalEngine
from .compliance import BatchComplianceReport, ComplianceEngine
from .config_loader import AppConfig, load_config, read_json_utf8
from .draft_generator import DraftBatchResult, generate_drafts
from .models import PostDraft, ResearchReport, utc_now_iso
from .publisher import PublishBatchResult, Publisher
from .publishers.muse_threads_bridge import (
    MetaMuseThreadsBridge,
    build_brainstorm_prompt,
    build_weekly_insight_prompt,
)
from .research import run_research


class PipelineRunner:
    """5モジュール統合パイプライン."""

    def __init__(self, config: AppConfig, *, data_dir: Path | str | None = None) -> None:
        self.config = config
        self.data_dir = Path(data_dir).resolve() if data_dir is not None else config.data_dir
        self.compliance = ComplianceEngine(config)
        self.approval = ApprovalEngine(config, data_dir=self.data_dir)
        self.muse_bridge = MetaMuseThreadsBridge(config, data_dir=self.data_dir)
        self.publisher = Publisher(config, muse_bridge=self.muse_bridge, data_dir=self.data_dir)
        self.analytics = AnalyticsEngine(config, data_dir=self.data_dir, approval_engine=self.approval)

    def step_research(
        self,
        *,
        profile: str | None = None,
        keywords: list[str] | None = None,
    ) -> ResearchReport:
        return run_research(
            self.config,
            profile=profile,
            keywords=keywords,
            output_path=self.data_dir / "trends_and_pains.json",
            save=True,
        )

    def step_generate(
        self,
        *,
        profile: str | None = None,
        days: int = 3,
        start_date: date | None = None,
        threads_posts_per_day: int = 3,
        research_report: ResearchReport | None = None,
    ) -> DraftBatchResult:
        return generate_drafts(
            self.config,
            profile=profile,
            research_report=research_report,
            days=days,
            start_date=start_date,
            threads_posts_per_day=threads_posts_per_day,
            save=True,
            output_path=self.data_dir / "draft_posts.json",
        )

    def step_review(
        self,
        *,
        profile: str | None = None,
        posts: list[PostDraft] | None = None,
        register_approvals: bool = True,
    ) -> BatchComplianceReport:
        if posts is None:
            draft_path = self.data_dir / "draft_posts.json"
            if not draft_path.exists():
                raise FileNotFoundError(f"ドラフトファイルが見つかりません: {draft_path}")
            raw = read_json_utf8(draft_path)
            posts = [PostDraft.from_dict(p) for p in raw.get("posts", [])]

        batch = self.compliance.review_batch(
            posts,
            profile=profile,
            save=True,
            approved_path=self.data_dir / "approved_posts.json",
            escalations_path=self.data_dir / "escalations.json",
        )

        if register_approvals:
            esc_req_by_post_id = {
                r.related_post_id: r
                for r in batch.escalation_requests
                if r.related_post_id
            }
            reqs = []
            passed_seq = 0
            for p in batch.all_posts:
                esc_req = esc_req_by_post_id.get(p.post_id)
                if esc_req is not None:
                    # escalations.json と同一の request_id を再利用して 1対1 統一（二重カード防止）
                    esc_req.auto_publish_blocked = True
                    esc_req.compliance_status = "escalated"
                    p.approval.request_id = esc_req.request_id
                    reqs.append(esc_req)
                else:
                    passed_seq += 1
                    reqs.append(self.approval.create_post_request(p, seq=passed_seq))
            self.approval.upsert_requests(reqs)
            # request_id 付与済みの状態を approved_posts.json にも反映
            from .config_loader import write_json_utf8

            write_json_utf8(
                self.data_dir / "approved_posts.json",
                {
                    "schema_version": "1.0.0",
                    "profile": batch.profile,
                    "reviewed_at": batch.reviewed_at,
                    "summary": batch.summary,
                    "posts": [p.to_dict() for p in batch.passed_posts],
                },
            )
        return batch

    def step_publish(
        self,
        *,
        posts: list[PostDraft] | None = None,
        muse_mode: str | None = None,
        force_live: bool = False,
        strict: bool = False,
    ) -> PublishBatchResult:
        if posts is None:
            approved_path = self.data_dir / "approved_posts.json"
            if not approved_path.exists():
                raise FileNotFoundError(f"審査済み投稿ファイルが見つかりません: {approved_path}")
            raw = read_json_utf8(approved_path)
            posts = [PostDraft.from_dict(p) for p in raw.get("posts", [])]

        # 最新の Human-Approval 判断を適用（未承認はハードブロック）
        self.approval.apply_decisions_to_posts(posts)
        return self.publisher.publish_batch(
            posts,
            strict=strict,
            muse_mode=muse_mode,
            force_live=force_live,
            save_log=True,
            log_path=self.data_dir / "publish_log.json",
        )

    def step_muse_export(
        self,
        *,
        profile: str | None = None,
        posts: list[PostDraft] | None = None,
    ) -> dict[str, Any]:
        """承認済み Threads 投稿を Meta Muse ハンドオフキュー＋週次プロンプトパックとして出力する."""
        target_profile = self.config.get_profile(profile)
        if posts is None:
            approved_path = self.data_dir / "approved_posts.json"
            if approved_path.exists():
                raw = read_json_utf8(approved_path)
                posts = [PostDraft.from_dict(p) for p in raw.get("posts", [])]
            else:
                posts = []

        self.approval.apply_decisions_to_posts(posts)
        threads_posts = [p for p in posts if p.platform == "threads" and p.is_publishable()]
        exported: list[dict[str, Any]] = []
        for post in threads_posts:
            res = self.muse_bridge.dispatch(post, mode="queue")
            exported.append(res.to_dict())

        # 週次インサイト分析＆壁打ちプロンプトパックも出力
        kpi_summary: dict[str, Any] | None = None
        kpi_file = self.data_dir / "kpi_report.json"
        if kpi_file.exists():
            kpi_summary = read_json_utf8(kpi_file).get("summary")

        weekly_md_path = self.data_dir / "muse_queue" / "weekly_prompts.md"
        weekly_md_path.parent.mkdir(parents=True, exist_ok=True)
        weekly_content = "\n\n---\n\n".join(
            [
                f"# Meta Muse 週次運用プロンプトパック ({target_profile.display_name})",
                build_weekly_insight_prompt(target_profile.display_name, kpi_summary),
                build_brainstorm_prompt(target_profile.display_name, list(target_profile.main_pains)),
            ]
        ) + "\n"
        tmp = weekly_md_path.with_suffix(".md.tmp")
        tmp.write_text(weekly_content, encoding="utf-8", newline="\n")
        tmp.replace(weekly_md_path)

        return {
            "profile": target_profile.profile_id,
            "exported_count": len(exported),
            "queue_index_path": str(self.muse_bridge.queue_index_path),
            "weekly_prompts_path": str(weekly_md_path),
            "items": exported,
        }

    def step_analyze(
        self,
        *,
        profile: str | None = None,
        posts: list[PostDraft] | None = None,
        post_metrics: list[PostMetricRecord] | None = None,
        offer_monthly_conversions: dict[str, int] | None = None,
    ) -> AnalyticsReportResult:
        return self.analytics.run_analysis(
            profile=profile,
            posts=posts,
            post_metrics=post_metrics,
            offer_monthly_conversions=offer_monthly_conversions,
            save=True,
            register_negotiation_approvals=True,
        )

    def run_all(
        self,
        *,
        profile: str | None = None,
        days: int = 3,
        start_date: date | None = None,
        threads_posts_per_day: int = 3,
        approve_for_dry_run_demo: bool = False,
        demo_approver: str = "owner-demo",
        include_sample_escalation: bool = False,
        muse_mode: str | None = None,
    ) -> dict[str, Any]:
        """Module 1 → 2 → 3 → 承認キュー → (承認後) 4 → Meta Muse 出力 → 5 を一気通貫実行する."""
        target_profile = self.config.get_profile(profile).profile_id

        research_report = self.step_research(profile=target_profile)
        draft_batch = self.step_generate(
            profile=target_profile,
            days=days,
            start_date=start_date,
            threads_posts_per_day=threads_posts_per_day,
            research_report=research_report,
        )

        review_inputs = list(draft_batch.posts)
        if include_sample_escalation:
            # ダッシュボード確認・監査用にコンプラ自動ブロックの実例を1件混ぜる（公開は絶対されない）
            review_inputs.append(
                PostDraft(
                    post_id=f"{draft_batch.start_date_jst.replace('-', '')}_{target_profile}_x_escalated_sample",
                    profile=target_profile,
                    platform="x",
                    slot="night",
                    scheduled_at_jst=f"{draft_batch.start_date_jst}T23:00:00+09:00",
                    golden_ratio_category="education_funnel_cta",
                    hook_type="loss_aversion",
                    offer_ids=research_report.active_offer_ids[:1],
                    is_sales_post=True,
                    body="あなたはAGA確定なのでフィナステリドを飲むべきです。",
                    reply_body="詳細ページ: https://example.com/aga-guide",
                    has_pr_disclosure=False,
                )
            )

        compliance_report = self.step_review(
            profile=target_profile,
            posts=review_inputs,
            register_approvals=True,
        )

        # デモ/テスト用明示指定時のみ、コンプラ合格済みの一部投稿を承認（エスカレーションは絶対に承認しない）
        approved_demo_ids: list[str] = []
        if approve_for_dry_run_demo:
            pending_reqs = self.approval.list_requests(status="pending", request_type="post_publish")
            # デモ表示では承認済み＋承認待ちの両方がUIに見えるよう先頭6件（X3本+Threads3本=1日分）を承認
            for req in pending_reqs[:6]:
                if req.compliance_status == "passed" and not req.auto_publish_blocked:
                    self.approval.decide(
                        req.request_id,
                        decision="approve",
                        decided_by=demo_approver,
                        comment="初回ドライラン検証のため承認（コンプラPASS・PR/デメリット確認済）",
                    )
                    approved_demo_ids.append(req.request_id)

        publish_report = self.step_publish(
            posts=list(compliance_report.all_posts),
            muse_mode=muse_mode,
            force_live=False,
            strict=False,
        )
        muse_export = self.step_muse_export(
            profile=target_profile,
            posts=list(compliance_report.passed_posts),
        )
        analytics_res = self.step_analyze(
            profile=target_profile,
            posts=list(compliance_report.passed_posts),
        )

        return {
            "status": "ok",
            "executed_at": utc_now_iso(),
            "profile": target_profile,
            "dry_run": self.config.dry_run,
            "research": {
                "pain_clusters": len(research_report.pain_clusters),
                "active_offers": len(research_report.active_offer_ids),
            },
            "drafts": {
                "total": len(draft_batch.posts),
                "platform_counts": draft_batch.platform_counts,
            },
            "compliance": compliance_report.summary,
            "approvals": {
                "total_requests": len(self.approval.list_requests()),
                "demo_approved_ids": approved_demo_ids,
            },
            "publish": {
                "published_count": publish_report.published_count,
                "blocked_count": publish_report.blocked_count,
                "failed_count": publish_report.failed_count,
            },
            "muse_export": {
                "exported_count": muse_export["exported_count"],
                "weekly_prompts_path": muse_export["weekly_prompts_path"],
            },
            "analytics": {
                "monthly_impressions": analytics_res.report_dict["summary"]["monthly_impressions"],
                "monthly_conversions": analytics_res.report_dict["summary"]["monthly_conversions"],
                "monthly_revenue_jpy": analytics_res.report_dict["summary"]["monthly_revenue_jpy"],
                "negotiation_candidates": len(
                    analytics_res.report_dict["special_unit_price_negotiations"]
                ),
            },
        }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="sns-affiliate-ops 統合パイプライン (Module 1→2→3→Approval→4→5)"
    )
    parser.add_argument("--profile", default=None, help="プロファイルID (aga | hair_removal | skincare_d2c)")
    parser.add_argument("--days", type=int, default=3, help="生成日数 (デフォルト: 3)")
    parser.add_argument("--dry-run", action="store_true", default=True, help="ドライラン実行（デフォルト有効）")
    parser.add_argument(
        "--approve-demo",
        action="store_true",
        help="コンプラ合格済みの先頭1日分を検証用承認し、配信＆Meta Museキューまで確認する",
    )
    parser.add_argument(
        "--include-sample-escalation",
        action="store_true",
        help="コンプラ強制ブロック検証用のエスカレーションサンプル1件を含める",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    configure_stdio()
    args = _build_parser().parse_args(argv)
    cfg = load_config(profile=args.profile, env_override={"DRY_RUN": "true"} if args.dry_run else None)
    runner = PipelineRunner(cfg)
    result = runner.run_all(
        profile=args.profile,
        days=args.days,
        approve_for_dry_run_demo=args.approve_demo,
        include_sample_escalation=args.include_sample_escalation,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
