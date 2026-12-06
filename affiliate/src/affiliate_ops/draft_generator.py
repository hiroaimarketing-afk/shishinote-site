"""Module 2: 企画・ドラフト生成モジュール (src/affiliate_ops/draft_generator.py).

trends_and_pains.json と config/strategy.json / offers_master.json から、
投稿黄金比（共感30% / 比較データ30% / 失敗回避20% / 教育導線20%）および
冒頭フック4型（損失回避 / 具体数値 / 常識否定 / ターゲット名指し）を適用した
X（1日3本・論理/箇条書き・夜セールスのみリプライUTMリンク）および
Threads（1日2〜3本・会話調/体験談/短文改行・プロフ誘導）のドラフトを生成し
data/draft_posts.json へ保存する。
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Callable, Mapping
from urllib.parse import urlencode

from . import configure_stdio
from .config_loader import AppConfig, load_config, read_json_utf8, write_json_utf8
from .models import (
    JST,
    Offer,
    PainCluster,
    PostDraft,
    ProfileConfig,
    ResearchReport,
    utc_now_iso,
)
from .research import run_research

HOOK_ORDER: tuple[str, ...] = (
    "loss_aversion",
    "concrete_numbers",
    "myth_busting",
    "target_callout",
)


def build_utm_url(
    base_url: str,
    *,
    platform: str,
    profile_id: str,
    post_id: str,
    hook_type: str,
    yyyymm: str,
    medium: str = "social",
) -> str:
    """SPEC.md 8章準拠の UTM パラメータ付きLP URLを組み立てる."""
    clean_base = base_url.rstrip("?")
    params = {
        "utm_source": platform,
        "utm_medium": medium,
        "utm_campaign": f"{profile_id}_{yyyymm}",
        "utm_content": f"{post_id}_{hook_type}",
    }
    sep = "&" if "?" in clean_base else "?"
    return f"{clean_base}{sep}{urlencode(params)}"


def allocate_golden_ratio_categories(
    total_count: int,
    weights: Mapping[str, float],
    *,
    tie_break_offset: int = 0,
) -> list[str]:
    """最大剰余法（Hare-Niemeyer）で黄金比に最も近いカテゴリ件数配分を決定論的に算出する."""
    if total_count <= 0:
        return []
    items = [(k, max(0.0, float(v))) for k, v in weights.items()]
    weight_sum = sum(w for _, w in items)
    if weight_sum <= 0:
        raise ValueError("posting_golden_ratio の重み合計は正である必要があります。")

    exact_shares = [(k, (w / weight_sum) * total_count) for k, w in items]
    counts: dict[str, int] = {k: int(math.floor(share)) for k, share in exact_shares}
    remainder_slots = total_count - sum(counts.values())

    # 端数が大きい順に残り枠を配分（同値は tie_break_offset で決定論的に均等化）
    n_items = len(exact_shares)
    remainders = sorted(
        [
            (round(share - math.floor(share), 10), (idx - tie_break_offset) % n_items, k)
            for idx, (k, share) in enumerate(exact_shares)
        ],
        key=lambda x: (-x[0], x[1]),
    )
    for _, _, key in remainders[:remainder_slots]:
        counts[key] += 1

    allocated: list[str] = []
    for k, _ in items:
        allocated.extend([k] * counts[k])
    return allocated


def _assign_categories_to_slots(
    slots_sequence: list[str],
    category_pool: list[str],
    slot_preferences: Mapping[str, tuple[str, ...]],
) -> list[str]:
    """配分済みカテゴリプールを朝・昼・夜スロットの適性に合わせて割り当てる."""
    remaining = list(category_pool)
    assigned: list[str] = [""] * len(slots_sequence)

    # 1パス目: 各スロットの第1希望カテゴリを優先割当（特に夜の education_funnel_cta）
    for idx, slot in enumerate(slots_sequence):
        prefs = slot_preferences.get(slot, ())
        for pref in prefs:
            if pref in remaining:
                assigned[idx] = pref
                remaining.remove(pref)
                break

    # 2パス目: 未割当スロットに残余カテゴリを順番に割当
    for idx, val in enumerate(assigned):
        if not val and remaining:
            assigned[idx] = remaining.pop(0)

    return assigned


def _shorten(text: str, max_len: int) -> str:
    cleaned = text.strip()
    if len(cleaned) <= max_len:
        return cleaned
    return cleaned[: max_len - 1].rstrip("、。") + "…"


def _format_scheduled_jst(day: date, hhmm: str) -> str:
    parts = hhmm.split(":")
    hour = int(parts[0]) if len(parts) >= 1 else 12
    minute = int(parts[1]) if len(parts) >= 2 else 0
    dt = datetime(day.year, day.month, day.day, hour, minute, 0, tzinfo=JST)
    return dt.isoformat()


@dataclass
class DraftBatchResult:
    profile: str
    generated_at: str
    days: int
    start_date_jst: str
    generation_mode: str
    posts: list[PostDraft]
    golden_ratio_summary: dict[str, dict[str, Any]]
    hook_distribution: dict[str, int]
    platform_counts: dict[str, int]

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "1.0.0",
            "generated_at": self.generated_at,
            "profile": self.profile,
            "days": self.days,
            "start_date_jst": self.start_date_jst,
            "generation_mode": self.generation_mode,
            "golden_ratio_summary": self.golden_ratio_summary,
            "hook_distribution": self.hook_distribution,
            "platform_counts": self.platform_counts,
            "posts": [p.to_dict() for p in self.posts],
        }


class DraftGenerator:
    """X（論理・比較・夜リプライUTM）および Threads（会話調・体験談）ドラフト生成器."""

    def __init__(self, config: AppConfig) -> None:
        self.config = config

    def _select_hook_line(
        self,
        cluster: PainCluster,
        hook_type: str,
        profile_cfg: ProfileConfig,
        offers_count: int,
    ) -> str:
        if hook_type in cluster.suggested_hooks and cluster.suggested_hooks[hook_type].strip():
            return cluster.suggested_hooks[hook_type].strip()
        hook_cfg = self.config.strategy.get_hook(hook_type)
        template = hook_cfg.templates[0] if hook_cfg.templates else "{topic}の比較基準を整理した。"
        return template.format(topic=profile_cfg.short_name, count=max(offers_count, 3))

    def _build_x_body(
        self,
        *,
        category: str,
        hook_line: str,
        cluster: PainCluster,
        profile_cfg: ProfileConfig,
        offers: list[Offer],
        is_sales_post: bool,
    ) -> str:
        """検証オタク（30代先輩）トーンで結論ファースト・箇条書き・デメリット併記のX本文を構築."""
        axis_1 = cluster.comparison_axes[0] if cluster.comparison_axes else "総額目安（要公式確認）"
        axis_2 = (
            cluster.comparison_axes[1]
            if len(cluster.comparison_axes) > 1
            else (profile_cfg.comparison_axes[0] if profile_cfg.comparison_axes else "解約・休止条件")
        )
        miscon = (
            cluster.common_misconceptions[0]
            if cluster.common_misconceptions
            else "表面の広告価格だけで判断しやすい点"
        )
        angle = (
            cluster.verification_angles[0]
            if cluster.verification_angles
            else f"{profile_cfg.short_name}の主要条件を横並びで整理した"
        )
        first_offer = offers[0] if offers else None
        con_point = (
            _shorten(first_offer.cons_and_risks[0], 42)
            if (first_offer and first_offer.cons_and_risks)
            else "効果や副作用の出方には個人差がある点"
        )
        tag = profile_cfg.default_hashtags[0] if profile_cfg.default_hashtags else ""

        if category == "empathy_aruaru":
            lines = [
                hook_line,
                f"結論：忙しい30〜40代ほど「{axis_1}」から先に確認すると迷いが減る。",
                f"・よくある悩み：{_shorten(cluster.pain_theme, 38)}",
                f"・注意点：{_shorten(con_point, 38)}",
                f"効果・副作用には個人差があるため、まずは無料相談で医師に確認するのが現実的。 {tag}",
            ]
        elif category == "comparison_data_verification":
            lines = [
                hook_line,
                f"結論：主要{max(len(offers), 3)}社を比べるなら見る軸は3つで十分。",
                f"・確認軸1：{_shorten(axis_1, 36)}",
                f"・確認軸2：{_shorten(axis_2, 36)}",
                f"・デメリット：{_shorten(con_point, 36)}（個人差あり・最新料金は公式要確認） {tag}",
            ]
        elif category == "failure_loss_avoidance":
            lines = [
                hook_line,
                "結論：契約前の5分確認だけで余計な遠回りはかなり防げる。",
                f"・落とし穴：{_shorten(miscon, 40)}",
                f"・対策：{_shorten(angle, 40)}",
                f"・前提：副作用リスクや向き不向きには個人差あり。最新条件は公式確認必須。 {tag}",
            ]
        else:  # education_funnel_cta
            lines = [
                hook_line,
                f"結論：{_shorten(angle, 44)}",
                f"・比較軸：{_shorten(axis_1, 34)}／{_shorten(axis_2, 30)}",
                f"・注意点：{_shorten(con_point, 38)}（自由診療・効果や副作用に個人差あり）",
                "主要クリニックの料金・解約条件・合わない人の特徴をまとめた比較表はリプライ欄へ（PR）。",
            ]
            if not is_sales_post:
                lines[-1] = f"主要条件の整理とデメリット確認はプロフの比較メモに置いています（個人差あり）。 {tag}"

        body = "\n".join(lines).strip()
        max_chars = self.config.strategy.platforms["x"].max_chars
        if len(body) > max_chars:
            # 1行目（フック）と最終行（デメリット/個人差）を確実に残しつつ箇条書きを短縮
            head = lines[0]
            tail = lines[-1]
            budget = max_chars - len(head) - len(tail) - 4
            middle = _shorten("\n".join(lines[1:-1]), max(40, budget))
            body = f"{head}\n{middle}\n{tail}"
        return body

    def _build_x_reply(
        self,
        *,
        utm_url: str,
        profile_cfg: ProfileConfig,
        offers: list[Offer],
    ) -> str:
        """夜セールス投稿専用のリプライ欄テキスト（#PR表記＋UTMリンク＋公式確認注記）."""
        offer_names = "・".join(o.name.split("（", 1)[0] for o in offers[:3])
        lead = f"{offer_names} などの料金・解約条件・デメリット比較はこちら（#PR）" if offer_names else "比較まとめはこちら（#PR）"
        return (
            f"{lead}\n"
            f"{utm_url}\n"
            f"※自由診療・最新料金は公式サイト要確認。効果や副作用には個人差があるため医師へご相談ください。"
        )

    def _build_threads_body(
        self,
        *,
        slot: str,
        category: str,
        hook_line: str,
        cluster: PainCluster,
        profile_cfg: ProfileConfig,
        offers: list[Offer],
    ) -> str:
        """X素材を Threads 向けの体験談・独り言・問いかけ調・短文改行スタイルへリライト."""
        axis_1 = cluster.comparison_axes[0] if cluster.comparison_axes else "総額と解約条件"
        miscon = (
            cluster.common_misconceptions[0]
            if cluster.common_misconceptions
            else "表面価格だけで比べてしまうこと"
        )
        first_offer = offers[0] if offers else None
        con_point = (
            _shorten(first_offer.cons_and_risks[0], 48)
            if (first_offer and first_offer.cons_and_risks)
            else "向き不向きや副作用リスクがある点"
        )

        # 1行目はタグ付けされたフック型を維持しつつ自然な入りにする
        if slot == "morning":
            paragraphs = [
                hook_line,
                f"正直、自分も最初は「{_shorten(cluster.pain_theme, 36)}」でずっと後回しにしていました。",
                f"でも調べてみて一番大事だったのは、{_shorten(axis_1, 36)}を先に確認すること。",
                f"もちろん効果や副作用には個人差があるし、{con_point}みたいな注意点もある。",
                "同じ30〜40代で気になり始めた方、最初に引っかかるのって費用と副作用どっちですか？",
            ]
        elif slot == "noon":
            paragraphs = [
                hook_line,
                f"昼休みに改めて見直していたんですが、{_shorten(miscon, 44)}って意外とハマりやすいんですよね。",
                f"自分なりの基準はシンプルで「{_shorten(axis_1, 34)}」と「合わない人の条件」を先に並べるだけ。",
                "自由診療なので最新料金は公式確認が必須だし、適応は医師に相談するのが一番確実。",
                "みなさんはクリニック比較するとき、何を一番重視していますか？",
            ]
        else:  # night (プロフィール誘導・露骨なURLなし・PR明記)
            paragraphs = [
                hook_line,
                "夜にゆっくり比較表を作り直していたんですが、やっぱり「デメリット込みで納得できるか」が全てだなと。",
                f"特に見落としやすいのが「{con_point}」。",
                "効果や副作用の出方には個人差があるので、焦って契約せず無料相談で疑問を潰すのが一番ムダがないです。",
                f"主要{max(len(offers), 3)}社の料金・解約条件・合わない人の特徴を整理したメモはプロフィールのリンクに置いています（プロモーション・PRを含みます）。",
            ]

        body = "\n\n".join(paragraphs).strip()
        max_chars = self.config.strategy.platforms["threads"].max_chars
        if len(body) > max_chars:
            body = _shorten(body, max_chars)
        return body

    def generate_batch(
        self,
        *,
        profile: str | None = None,
        research_report: ResearchReport | None = None,
        days: int = 3,
        start_date: date | None = None,
        threads_posts_per_day: int = 3,
        category_weights: Mapping[str, float] | None = None,
        save: bool = True,
        output_path: Path | str | None = None,
        llm_callable: Callable[[str], str] | None = None,
    ) -> DraftBatchResult:
        """指定日数分の X (3本/日) と Threads (2〜3本/日) のドラフト一式を生成する."""
        if days < 1:
            raise ValueError("days は 1 以上を指定してください。")
        if threads_posts_per_day not in (2, 3):
            raise ValueError("threads_posts_per_day は SPEC.md に従い 2 または 3 を指定してください。")

        target_profile = self.config.get_profile(profile)
        offers = self.config.get_offers(target_profile.profile_id)
        if research_report is None:
            trends_file = self.config.data_dir / "trends_and_pains.json"
            if trends_file.exists():
                loaded = ResearchReport.from_dict(read_json_utf8(trends_file))
                if loaded.profile == target_profile.profile_id:
                    research_report = loaded
            if research_report is None:
                research_report = run_research(self.config, profile=target_profile.profile_id, save=False)

        clusters = research_report.pain_clusters
        if not clusters:
            raise ValueError("research_report.pain_clusters が空のためドラフトを生成できません。")

        base_day = start_date or datetime.now(JST).date()
        lp_base_url = self.config.get_env(
            "LP_BASE_URL",
            f"https://example.com/{target_profile.lp_slug}",
        ).strip() or f"https://example.com/{target_profile.lp_slug}"
        # プロファイル切替時に LP_BASE_URL が別プロファイルのスラッグを向いていれば対象スラッグへ補正
        if target_profile.lp_slug not in lp_base_url and "example.com" in lp_base_url:
            lp_base_url = f"https://example.com/{target_profile.lp_slug}"

        weights = (
            dict(category_weights)
            if category_weights is not None
            else {k: v.weight for k, v in self.config.strategy.posting_golden_ratio.items()}
        )

        x_cfg = self.config.strategy.platforms["x"]
        threads_cfg = self.config.strategy.platforms["threads"]
        x_slots = list(x_cfg.schedule_jst)  # morning, noon, night (3本/日)
        threads_slots = (
            [s for s in threads_cfg.schedule_jst if s.slot in ("morning", "night")]
            if threads_posts_per_day == 2
            else list(threads_cfg.schedule_jst)
        )

        # X 投稿の黄金比配分（全 X 投稿数に対して最大剰余法で厳密配分）
        total_x = days * len(x_slots)
        x_category_pool = allocate_golden_ratio_categories(total_x, weights)
        x_slot_seq = [slot.slot for _ in range(days) for slot in x_slots]
        x_prefs = {s.slot: s.preferred_categories for s in x_slots}
        x_assigned_categories = _assign_categories_to_slots(x_slot_seq, x_category_pool, x_prefs)

        # Threads 投稿の黄金比配分
        total_threads = days * len(threads_slots)
        threads_category_pool = allocate_golden_ratio_categories(
            total_threads,
            weights,
            tie_break_offset=1,
        )
        threads_slot_seq = [slot.slot for _ in range(days) for slot in threads_slots]
        threads_prefs = {
            "morning": ("empathy_aruaru", "comparison_data_verification"),
            "noon": ("comparison_data_verification", "failure_loss_avoidance"),
            "night": ("education_funnel_cta", "failure_loss_avoidance"),
        }
        threads_assigned_categories = _assign_categories_to_slots(
            threads_slot_seq,
            threads_category_pool,
            threads_prefs,
        )

        posts: list[PostDraft] = []
        x_index = 0
        threads_index = 0
        generation_mode = "offline_deterministic"

        for day_offset in range(days):
            current_day = base_day + timedelta(days=day_offset)
            day_str = current_day.strftime("%Y%m%d")
            yyyymm = current_day.strftime("%Y%m")
            daily_x_sales_emitted = False

            # --- X: 1日3本 (朝・昼・夜) ---
            for slot_cfg in x_slots:
                category = x_assigned_categories[x_index]
                hook_type = HOOK_ORDER[x_index % len(HOOK_ORDER)]
                cluster = clusters[x_index % len(clusters)]
                post_id = f"{day_str}_{target_profile.profile_id}_x_{slot_cfg.slot}_{day_offset + 1:02d}"
                scheduled_iso = _format_scheduled_jst(current_day, slot_cfg.default_time_jst)

                # 夜枠かつ1日1回上限内でセールス誘導を実施（education_funnel_cta 優先）
                is_sales_post = (
                    slot_cfg.allow_sales_cta
                    and not daily_x_sales_emitted
                    and category == "education_funnel_cta"
                )
                # 1日のみ生成などでも夜枠でLP導線を含められるよう、夜枠が教育導線でない場合でも
                # 少なくとも初日夜は1日1本上限でセールス誘導オプションを保持（黄金比に従い基本は education_funnel_cta）
                if slot_cfg.allow_sales_cta and not daily_x_sales_emitted and days == 1:
                    is_sales_post = True

                hook_line = self._select_hook_line(cluster, hook_type, target_profile, len(offers))
                related_offers = [
                    o for o in offers if o.offer_id in cluster.recommended_offer_ids
                ] or offers[:3]

                body = self._build_x_body(
                    category=category,
                    hook_line=hook_line,
                    cluster=cluster,
                    profile_cfg=target_profile,
                    offers=related_offers,
                    is_sales_post=is_sales_post,
                )

                reply_body = ""
                utm_url = ""
                has_pr = False
                post_offer_ids: list[str] = []

                if is_sales_post:
                    daily_x_sales_emitted = True
                    utm_url = build_utm_url(
                        lp_base_url,
                        platform="x",
                        profile_id=target_profile.profile_id,
                        post_id=post_id,
                        hook_type=hook_type,
                        yyyymm=yyyymm,
                        medium=self.config.strategy.utm_policy.medium,
                    )
                    reply_body = self._build_x_reply(
                        utm_url=utm_url,
                        profile_cfg=target_profile,
                        offers=related_offers,
                    )
                    has_pr = True
                    post_offer_ids = [o.offer_id for o in related_offers[:2]]

                posts.append(
                    PostDraft(
                        post_id=post_id,
                        profile=target_profile.profile_id,
                        platform="x",
                        slot=slot_cfg.slot,
                        scheduled_at_jst=scheduled_iso,
                        golden_ratio_category=category,
                        hook_type=hook_type,
                        offer_ids=post_offer_ids,
                        is_sales_post=is_sales_post,
                        body=body,
                        reply_body=reply_body,
                        has_pr_disclosure=has_pr,
                        hashtags=list(target_profile.default_hashtags[:2]),
                        source_pain_id=cluster.cluster_id,
                        utm_url=utm_url,
                    )
                )
                x_index += 1

            # --- Threads: 1日2〜3本 (会話調・体験談・短文改行・プロフ誘導) ---
            for slot_cfg in threads_slots:
                category = threads_assigned_categories[threads_index]
                hook_type = HOOK_ORDER[(threads_index + 1) % len(HOOK_ORDER)]
                cluster = clusters[threads_index % len(clusters)]
                post_id = f"{day_str}_{target_profile.profile_id}_threads_{slot_cfg.slot}_{day_offset + 1:02d}"
                scheduled_iso = _format_scheduled_jst(current_day, slot_cfg.default_time_jst)
                hook_line = self._select_hook_line(cluster, hook_type, target_profile, len(offers))
                related_offers = [
                    o for o in offers if o.offer_id in cluster.recommended_offer_ids
                ] or offers[:3]

                body = self._build_threads_body(
                    slot=slot_cfg.slot,
                    category=category,
                    hook_line=hook_line,
                    cluster=cluster,
                    profile_cfg=target_profile,
                    offers=related_offers,
                )
                # Threads はプロフ導線集約（投稿内URLなし・夜のプロフ案内時にPR明記）
                has_pr = "PR" in body
                utm_url = build_utm_url(
                    lp_base_url,
                    platform="threads",
                    profile_id=target_profile.profile_id,
                    post_id=post_id,
                    hook_type=hook_type,
                    yyyymm=yyyymm,
                    medium=self.config.strategy.utm_policy.medium,
                )

                posts.append(
                    PostDraft(
                        post_id=post_id,
                        profile=target_profile.profile_id,
                        platform="threads",
                        slot=slot_cfg.slot,
                        scheduled_at_jst=scheduled_iso,
                        golden_ratio_category=category,
                        hook_type=hook_type,
                        offer_ids=[o.offer_id for o in related_offers[:2]] if slot_cfg.slot == "night" else [],
                        is_sales_post=False,
                        body=body,
                        reply_body="",
                        has_pr_disclosure=has_pr,
                        hashtags=list(target_profile.default_hashtags[:2]),
                        source_pain_id=cluster.cluster_id,
                        utm_url=utm_url,
                    )
                )
                threads_index += 1

        # オプション: Gemini API 連携フック（指定時のみ・失敗時は安全に決定論的ドラフトを維持）
        if llm_callable is not None:
            generation_mode = self._try_polish_with_llm(posts, llm_callable)

        # 集計サマリー
        total_posts = len(posts)
        ratio_summary: dict[str, dict[str, Any]] = {}
        for cat_id, cat_cfg in self.config.strategy.posting_golden_ratio.items():
            cnt = sum(1 for p in posts if p.golden_ratio_category == cat_id)
            ratio_summary[cat_id] = {
                "label": cat_cfg.label,
                "target_weight": cat_cfg.weight,
                "count": cnt,
                "actual_ratio": round(cnt / total_posts, 4) if total_posts else 0.0,
            }

        hook_dist = {
            h: sum(1 for p in posts if p.hook_type == h)
            for h in HOOK_ORDER
        }
        platform_counts = {
            "x": sum(1 for p in posts if p.platform == "x"),
            "threads": sum(1 for p in posts if p.platform == "threads"),
        }

        result = DraftBatchResult(
            profile=target_profile.profile_id,
            generated_at=utc_now_iso(),
            days=days,
            start_date_jst=base_day.isoformat(),
            generation_mode=generation_mode,
            posts=posts,
            golden_ratio_summary=ratio_summary,
            hook_distribution=hook_dist,
            platform_counts=platform_counts,
        )

        if save:
            dest = Path(output_path) if output_path is not None else (self.config.data_dir / "draft_posts.json")
            write_json_utf8(dest, result.to_dict())

        return result

    def _try_polish_with_llm(
        self,
        posts: list[PostDraft],
        llm_callable: Callable[[str], str],
    ) -> str:
        """任意の LLM フックで表現をブラッシュアップ（URL混入や空応答時は採用せず安全維持）."""
        polished_any = False
        for post in posts:
            max_chars = self.config.strategy.platforms[post.platform].max_chars
            prompt = (
                f"媒体: {post.platform} / 枠: {post.slot} / フック型: {post.hook_type}\n"
                "薬機法・景表法・医療広告GL厳守、URL禁止、1行目のフックとデメリット/個人差の言及を維持して、"
                f"{max_chars}文字以内で自然な文面へ整えてください。\n\n{post.body}"
            )
            try:
                candidate = llm_callable(prompt).strip()
                if (
                    candidate
                    and len(candidate) <= max_chars
                    and "http://" not in candidate
                    and "https://" not in candidate
                ):
                    post.body = candidate
                    polished_any = True
            except Exception:
                return "offline_deterministic_fallback"
        return "gemini_api_polished" if polished_any else "offline_deterministic"


def generate_drafts(
    config: AppConfig,
    *,
    profile: str | None = None,
    research_report: ResearchReport | None = None,
    days: int = 3,
    start_date: date | None = None,
    threads_posts_per_day: int = 3,
    category_weights: Mapping[str, float] | None = None,
    save: bool = True,
    output_path: Path | str | None = None,
    llm_callable: Callable[[str], str] | None = None,
) -> DraftBatchResult:
    """DraftGenerator の関数ラッパー."""
    return DraftGenerator(config).generate_batch(
        profile=profile,
        research_report=research_report,
        days=days,
        start_date=start_date,
        threads_posts_per_day=threads_posts_per_day,
        category_weights=category_weights,
        save=save,
        output_path=output_path,
        llm_callable=llm_callable,
    )


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Module 2: 企画・ドラフト生成 (draft_posts.json 生成)")
    parser.add_argument("--profile", default=None, help="プロファイルID (aga | hair_removal | skincare_d2c)")
    parser.add_argument("--days", type=int, default=3, help="生成日数 (デフォルト: 3)")
    parser.add_argument(
        "--threads-per-day",
        type=int,
        default=3,
        choices=[2, 3],
        help="Threads 1日あたり投稿数 (2 または 3)",
    )
    parser.add_argument("--output", default=None, help="出力先JSONパス（省略時は data/draft_posts.json）")
    return parser


def main(argv: list[str] | None = None) -> int:
    configure_stdio()
    args = _build_parser().parse_args(argv)
    config = load_config(profile=args.profile)
    batch = generate_drafts(
        config,
        profile=args.profile,
        days=args.days,
        threads_posts_per_day=args.threads_per_day,
        output_path=args.output,
        save=True,
    )
    print(
        json.dumps(
            {
                "status": "ok",
                "profile": batch.profile,
                "days": batch.days,
                "platform_counts": batch.platform_counts,
                "hook_distribution": batch.hook_distribution,
                "golden_ratio_summary": batch.golden_ratio_summary,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
