"""Module 4: 配信・UTM計測統括モジュール (src/affiliate_ops/publisher.py).

- すべての承認済み投稿に対して UTM パラメータを自動付与・検証する。
- ハードガードレール #4:
  compliance.status == "passed" かつ not compliance.escalated かつ approval.status == "approved"
  でない投稿は、いかなる経路でも外部配信せず PublishBlockedError / ハードブロックする。
- X 投稿は XPublisher (X API v2)、Threads 投稿は MetaMuseThreadsBridge (Meta Muse / Threads API) へルーティング。
- 実行履歴を data/publish_log.json へ保存（全シークレットは赤塗り保護）。
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from .config_loader import AppConfig, write_json_utf8
from .models import PostDraft, utc_now_iso
from .publishers.muse_threads_bridge import MetaMuseThreadsBridge
from .publishers.x_publisher import BodyUrlForbiddenError, PublishBlockedError, XPublisher
from .utm import build_post_utm_url, ensure_reply_has_utm, validate_utm_url


@dataclass
class PublishBatchResult:
    executed_at: str
    dry_run: bool
    published_count: int
    blocked_count: int
    failed_count: int
    entries: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class Publisher:
    """UTM付与・承認ゲート・X/Meta Muse×Threads 配信統括."""

    def __init__(
        self,
        config: AppConfig,
        *,
        x_publisher: XPublisher | None = None,
        muse_bridge: MetaMuseThreadsBridge | None = None,
        data_dir: Path | str | None = None,
    ) -> None:
        self.config = config
        self.data_dir = Path(data_dir).resolve() if data_dir is not None else config.data_dir
        self.x_publisher = x_publisher or XPublisher(config)
        self.muse_bridge = muse_bridge or MetaMuseThreadsBridge(config, data_dir=self.data_dir)

    def _prepare_utm(self, post: PostDraft) -> str:
        utm_url = post.utm_url.strip() or build_post_utm_url(post, self.config)
        valid, errors = validate_utm_url(utm_url)
        if not valid:
            # 既存URLが壊れている場合はポリシーに従い再生成
            utm_url = build_post_utm_url(post, self.config)
            valid, errors = validate_utm_url(utm_url)
            if not valid:
                raise ValueError(f"UTM URL 検証失敗: {', '.join(errors)}")
        post.utm_url = utm_url
        if post.platform == "x" and (post.is_sales_post or post.reply_body.strip()):
            post.reply_body = ensure_reply_has_utm(post.reply_body, utm_url)
        return utm_url

    def publish_post(
        self,
        post: PostDraft,
        *,
        muse_mode: str | None = None,
        force_live: bool = False,
    ) -> dict[str, Any]:
        """投稿1件を配信する（未承認・コンプラ未合格は必ず PublishBlockedError を送出）."""
        if not post.is_publishable():
            raise PublishBlockedError(
                f"ハードガードレール #4 違反: 投稿 '{post.post_id}' は配信禁止です "
                f"(compliance.status={post.compliance.status!r}, escalated={post.compliance.escalated}, "
                f"approval.status={post.approval.status!r})。"
            )

        utm_url = self._prepare_utm(post)
        if post.platform == "x":
            res = self.x_publisher.publish(post, force_live=force_live)
            return {
                "post_id": post.post_id,
                "platform": "x",
                "profile": post.profile,
                "status": "published" if res.ok else "failed",
                "mode": res.mode,
                "utm_url": res.utm_url or utm_url,
                "result": res.to_dict(),
                "executed_at": utc_now_iso(),
            }

        if post.platform == "threads":
            res = self.muse_bridge.dispatch(post, mode=muse_mode, force_live=force_live)
            return {
                "post_id": post.post_id,
                "platform": "threads",
                "profile": post.profile,
                "status": res.status if res.ok else "failed",
                "mode": f"meta_muse_{res.bridge_mode}:{res.execution_mode}",
                "utm_url": utm_url,
                "result": res.to_dict(),
                "executed_at": utc_now_iso(),
            }

        raise ValueError(f"未対応プラットフォームです: {post.platform!r}")

    def publish_batch(
        self,
        posts: list[PostDraft],
        *,
        strict: bool = False,
        muse_mode: str | None = None,
        force_live: bool = False,
        save_log: bool = True,
        log_path: Path | str | None = None,
    ) -> PublishBatchResult:
        """複数投稿を一括配信（strict=True で未承認時に即例外、strict=False で安全ブロック記録）."""
        entries: list[dict[str, Any]] = []
        published_count = 0
        blocked_count = 0
        failed_count = 0

        for post in posts:
            try:
                entry = self.publish_post(post, muse_mode=muse_mode, force_live=force_live)
                entries.append(entry)
                if entry["status"] != "failed":
                    published_count += 1
                else:
                    failed_count += 1
            except (PublishBlockedError, BodyUrlForbiddenError) as exc:
                if strict:
                    raise
                blocked_count += 1
                entries.append(
                    {
                        "post_id": post.post_id,
                        "platform": post.platform,
                        "profile": post.profile,
                        "status": "blocked",
                        "mode": "guardrail_blocked",
                        "utm_url": "",
                        "error": self.config.redact(str(exc)),
                        "executed_at": utc_now_iso(),
                    }
                )
            except Exception as exc:
                if strict:
                    raise
                failed_count += 1
                entries.append(
                    {
                        "post_id": post.post_id,
                        "platform": post.platform,
                        "profile": post.profile,
                        "status": "failed",
                        "mode": "error",
                        "utm_url": "",
                        "error": self.config.redact(f"{type(exc).__name__}: {exc}"),
                        "executed_at": utc_now_iso(),
                    }
                )

        batch_result = PublishBatchResult(
            executed_at=utc_now_iso(),
            dry_run=self.config.dry_run and not force_live,
            published_count=published_count,
            blocked_count=blocked_count,
            failed_count=failed_count,
            entries=entries,
        )

        if save_log:
            dest = Path(log_path) if log_path is not None else (self.data_dir / "publish_log.json")
            write_json_utf8(
                dest,
                {
                    "schema_version": "1.0.0",
                    **batch_result.to_dict(),
                },
            )

        return batch_result
