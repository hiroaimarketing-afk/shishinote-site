"""受け皿比較LP静的サイト＆note用Markdown生成 CLI (`python -m lp_generator.build`)."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from lp_generator.generator import (  # noqa: E402
        BuildSummary,
        ProfileBuildResult,
        build_all_profiles,
        build_profile,
        build_profiles,
    )
    from lp_generator.loader import (  # noqa: E402
        DEFAULT_CONFIG_DIR,
        DEFAULT_OUTPUT_DIR,
        load_generator_config,
    )
else:
    from .generator import (
        BuildSummary,
        ProfileBuildResult,
        build_all_profiles,
        build_profile,
        build_profiles,
    )
    from .loader import (
        DEFAULT_CONFIG_DIR,
        DEFAULT_OUTPUT_DIR,
        load_generator_config,
    )

__all__ = [
    "BuildSummary",
    "ProfileBuildResult",
    "build_all_profiles",
    "build_parser",
    "build_profile",
    "build_profiles",
    "main",
]


def configure_stdio() -> None:
    """Windows PowerShell 5.1 での文字化けを防ぐため UTF-8 出力へ安全に切り替える."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="受け皿比較LP静的サイト（HTML/CSS/JS）および note 用 Markdown 記事を生成します。"
    )
    target_group = parser.add_mutually_exclusive_group()
    target_group.add_argument(
        "--profile",
        action="append",
        help="生成するプロファイルID (例: aga, hair_removal, skincare_d2c)。複数指定可。",
    )
    target_group.add_argument(
        "--all",
        action="store_true",
        help="strategy.json に定義された全プロファイルを一括生成する。",
    )
    parser.add_argument(
        "--config-dir",
        type=Path,
        default=DEFAULT_CONFIG_DIR,
        help=f"設定ディレクトリ (デフォルト: {DEFAULT_CONFIG_DIR})",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help=f"出力ディレクトリ (デフォルト: {DEFAULT_OUTPUT_DIR})",
    )
    parser.add_argument(
        "--no-portal",
        action="store_true",
        help="トップポータル index.html の生成をスキップする。",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="生成結果を JSON 形式で標準出力する。",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    configure_stdio()
    args = build_parser().parse_args(argv)

    try:
        config = load_generator_config(args.config_dir)
        if args.all:
            target_profiles = list(config.available_profiles)
        elif args.profile:
            target_profiles = list(dict.fromkeys(args.profile))
        else:
            target_profiles = [config.active_profile]

        summary = build_profiles(
            target_profiles,
            config_dir=args.config_dir,
            output_dir=args.output_dir,
            generate_portal=not args.no_portal,
            strict_compliance=True,
        )
    except Exception as exc:
        print(f"[ERROR] LP生成に失敗しました: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(asdict(summary), ensure_ascii=False, indent=2))
    else:
        print(f"[OK] 比較LP・note記事生成完了 (output: {summary.output_dir})")
        for item in summary.built_profiles:
            print(
                f"  - profile={item.profile_id} ({item.offer_count}案件): "
                f"{item.html_path} / {item.markdown_path} [compliance=PASS]"
            )
        if summary.portal_html_path:
            print(f"  - portal: {summary.portal_html_path}")
        if summary.stylesheet_path:
            print(f"  - assets: {summary.stylesheet_path}, {summary.utm_script_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
