"""sns-affiliate-ops 統合 CLI エントリーポイント (src/affiliate_ops/cli.py).

使用例 (Windows PowerShell 5.1):
  $env:PYTHONPATH="src"
  python -m affiliate_ops.cli research --profile aga
  python -m affiliate_ops.cli generate --profile aga --days 3
  python -m affiliate_ops.cli review --profile aga
  python -m affiliate_ops.cli publish --dry-run
  python -m affiliate_ops.cli muse-export --profile aga
  python -m affiliate_ops.cli analyze --profile aga
  python -m affiliate_ops.cli run-all --profile aga --dry-run --approve-demo
  python -m affiliate_ops.cli status
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from . import configure_stdio
from .approval import ApprovalEngine
from .config_loader import load_config
from .pipeline import PipelineRunner


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="affiliate_ops.cli",
        description="SNS×高単価ASPアフィリエイト自動運用基盤 統合CLI (Python 3.11標準ライブラリ完結)",
    )
    parser.add_argument("--data-dir", type=Path, default=None, help="データ入出力ディレクトリ（省略時は data/）")
    sub = parser.add_subparsers(dest="command", required=True)

    # research
    p_res = sub.add_parser("research", help="Module 1: 悩み・ペインリサーチを実行し trends_and_pains.json を生成")
    p_res.add_argument("--profile", default=None, help="プロファイルID (aga | hair_removal | skincare_d2c)")
    p_res.add_argument("--keyword", action="append", default=[], help="追加調査キーワード（複数指定可）")

    # generate
    p_gen = sub.add_parser("generate", help="Module 2: 黄金比・フック4型・X/Threads ドラフトを生成")
    p_gen.add_argument("--profile", default=None)
    p_gen.add_argument("--days", type=int, default=3)
    p_gen.add_argument("--threads-per-day", type=int, default=3, choices=[2, 3])

    # review
    p_rev = sub.add_parser("review", help="Module 3: コンプライアンス自動審査＆承認リクエスト起票")
    p_rev.add_argument("--profile", default=None)

    # approve
    p_app = sub.add_parser("approve", help="Human-Approval: 指定リクエストに approve / request_changes / reject を記録")
    p_app.add_argument("--request-id", required=True)
    p_app.add_argument("--decision", required=True, choices=["approve", "request_changes", "reject"])
    p_app.add_argument("--by", default="human-operator")
    p_app.add_argument("--comment", default="")

    # publish
    p_pub = sub.add_parser("publish", help="Module 4: 承認済み投稿の配信（X API v2 / Meta Muse × Threads）")
    p_pub.add_argument("--profile", default=None)
    p_pub.add_argument("--dry-run", action="store_true", default=True)
    p_pub.add_argument("--live", action="store_true", help="DRY_RUN を解除して実API送信（要認証環境変数）")
    p_pub.add_argument("--muse-mode", default=None, choices=["queue", "mcp", "webhook", "threads_api"])

    # muse-export
    p_muse = sub.add_parser("muse-export", help="Meta Muse 向け承認済みThreadsハンドオフキュー＋週次プロンプト出力")
    p_muse.add_argument("--profile", default=None)

    # analyze
    p_ana = sub.add_parser("analyze", help="Module 5: 週次KPIツリー集計・勝ちパターン・特単交渉ドラフト起票")
    p_ana.add_argument("--profile", default=None)

    # run-all
    p_all = sub.add_parser("run-all", help="全5モジュールを一気通貫実行（初回データ一式生成にも対応）")
    p_all.add_argument("--profile", default=None)
    p_all.add_argument("--days", type=int, default=3)
    p_all.add_argument("--threads-per-day", type=int, default=3, choices=[2, 3])
    p_all.add_argument("--dry-run", action="store_true", default=True)
    p_all.add_argument("--approve-demo", action="store_true", help="コンプラ合格済みの先頭1日分を承認して配信・Museキューまで出力")
    p_all.add_argument("--include-sample-escalation", action="store_true", help="強制エスカレーション確認用サンプル1件を含める")
    p_all.add_argument("--muse-mode", default=None, choices=["queue", "mcp", "webhook", "threads_api"])

    # status
    p_st = sub.add_parser("status", help="設定および外部連携ステータスをシークレットマスク済みで表示")
    p_st.add_argument("--profile", default=None)

    return parser


def main(argv: list[str] | None = None) -> int:
    configure_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)

    env_override: dict[str, str] | None = None
    if args.command == "publish":
        env_override = {"DRY_RUN": "false" if args.live else "true"}
    elif args.command == "run-all" and args.dry_run:
        env_override = {"DRY_RUN": "true"}

    profile = getattr(args, "profile", None)
    cfg = load_config(profile=profile, env_override=env_override)
    runner = PipelineRunner(cfg, data_dir=args.data_dir)
    output: dict[str, Any]

    try:
        if args.command == "research":
            res = runner.step_research(profile=profile, keywords=args.keyword)
            output = {
                "command": "research",
                "profile": res.profile,
                "pain_clusters": len(res.pain_clusters),
                "active_offer_ids": res.active_offer_ids,
            }
        elif args.command == "generate":
            res = runner.step_generate(
                profile=profile,
                days=args.days,
                threads_posts_per_day=args.threads_per_day,
            )
            output = {
                "command": "generate",
                "profile": res.profile,
                "platform_counts": res.platform_counts,
                "golden_ratio_summary": res.golden_ratio_summary,
            }
        elif args.command == "review":
            res = runner.step_review(profile=profile, register_approvals=True)
            output = {
                "command": "review",
                "profile": res.profile,
                "summary": res.summary,
                "escalation_count": len(res.escalated_posts),
            }
        elif args.command == "approve":
            engine = ApprovalEngine(cfg, data_dir=args.data_dir)
            updated = engine.decide(
                args.request_id,
                decision=args.decision,
                decided_by=args.by,
                comment=args.comment,
            )
            output = {
                "command": "approve",
                "request_id": updated.request_id,
                "status": updated.status,
                "auto_publish_blocked": updated.auto_publish_blocked,
            }
        elif args.command == "publish":
            res = runner.step_publish(
                muse_mode=args.muse_mode,
                force_live=bool(args.live),
                strict=False,
            )
            output = {
                "command": "publish",
                "dry_run": res.dry_run,
                "published_count": res.published_count,
                "blocked_count": res.blocked_count,
                "failed_count": res.failed_count,
            }
        elif args.command == "muse-export":
            output = {"command": "muse-export", **runner.step_muse_export(profile=profile)}
        elif args.command == "analyze":
            res = runner.step_analyze(profile=profile)
            output = {
                "command": "analyze",
                "profile": res.report_dict["profile"],
                "summary": res.report_dict["summary"],
                "negotiation_candidates": res.report_dict["special_unit_price_negotiations"],
            }
        elif args.command == "run-all":
            output = {
                "command": "run-all",
                **runner.run_all(
                    profile=profile,
                    days=args.days,
                    threads_posts_per_day=args.threads_per_day,
                    approve_for_dry_run_demo=bool(args.approve_demo),
                    include_sample_escalation=bool(args.include_sample_escalation),
                    muse_mode=args.muse_mode,
                ),
            }
        elif args.command == "status":
            output = {"command": "status", **cfg.to_safe_dict()}
        else:
            parser.error(f"未対応コマンドです: {args.command}")
            return 2
    except Exception as exc:
        print(f"[ERROR] {cfg.redact(str(exc))}", file=sys.stderr)
        return 1

    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
