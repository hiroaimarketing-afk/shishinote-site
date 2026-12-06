"""X API v2 配信アダプター (src/affiliate_ops/publishers/x_publisher.py).

- Python 3.11 標準ライブラリのみで OAuth 1.0a User Context (HMAC-SHA1) / OAuth 2.0 Bearer に対応。
- エンドポイント: POST https://api.x.com/2/tweets
- ハードガードレール:
  1. compliance.status == "passed" かつ approval.status == "approved" 以外は例外で絶対拒否。
  2. 本文 (post.body) に http:// または https:// が含まれる場合はコードレベルで絶対拒否。
  3. 夜セールス投稿は Step 1 (本文ツイート) → Step 2 (reply.in_reply_to_tweet_id でUTM付きリプライ) の2段階投稿。
  4. 認証未設定または DRY_RUN=true 時は送信せず、ペイロード検証結果を返す。
  5. APIキー/トークンは一切ログ・例外・返却辞書に出力しない。
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import re
import secrets
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass, field
from typing import Any, Callable
from urllib.parse import quote

from ..compliance import ComplianceEngine
from ..config_loader import AppConfig
from ..models import PostDraft
from ..utm import build_post_utm_url, ensure_reply_has_utm

X_TWEETS_ENDPOINT = "https://api.x.com/2/tweets"
_URL_RE = re.compile(r"https?://[^\s\u3000\"'<>]+", re.IGNORECASE)

HttpOpener = Callable[[urllib.request.Request, float], tuple[int, str]]


class PublishBlockedError(RuntimeError):
    """コンプラ未合格または人間未承認の投稿配信を拒否するハードガードレール例外."""


class BodyUrlForbiddenError(ValueError):
    """X投稿本文へのURL直貼りをコードレベルで拒否する例外."""


def _pct(value: str) -> str:
    """RFC 5849 (OAuth 1.0a) 準拠のパーセントエンコード."""
    return quote(str(value), safe="-._~")


def build_oauth1_header(
    *,
    method: str,
    url: str,
    consumer_key: str,
    consumer_secret: str,
    access_token: str,
    access_token_secret: str,
    nonce: str | None = None,
    timestamp: str | None = None,
) -> str:
    """Python 標準ライブラリのみで OAuth 1.0a HMAC-SHA1 Authorization ヘッダを生成する."""
    oauth_params: dict[str, str] = {
        "oauth_consumer_key": consumer_key,
        "oauth_nonce": nonce or secrets.token_hex(16),
        "oauth_signature_method": "HMAC-SHA1",
        "oauth_timestamp": timestamp or str(int(time.time())),
        "oauth_token": access_token,
        "oauth_version": "1.0",
    }
    param_str = "&".join(f"{_pct(k)}={_pct(v)}" for k, v in sorted(oauth_params.items()))
    base_string = "&".join([method.upper(), _pct(url), _pct(param_str)])
    signing_key = f"{_pct(consumer_secret)}&{_pct(access_token_secret)}"
    digest = hmac.new(
        signing_key.encode("utf-8"),
        base_string.encode("utf-8"),
        hashlib.sha1,
    ).digest()
    oauth_params["oauth_signature"] = base64.b64encode(digest).decode("ascii")
    header_items = ", ".join(f'{_pct(k)}="{_pct(v)}"' for k, v in sorted(oauth_params.items()))
    return f"OAuth {header_items}"


def _default_http_opener(req: urllib.request.Request, timeout: float) -> tuple[int, str]:
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        status = int(getattr(resp, "status", 200))
        body = resp.read().decode("utf-8", errors="replace")
        return status, body


@dataclass
class XPublishResult:
    ok: bool
    mode: str  # dry_run | live_api | error
    post_id: str
    auth_scheme: str  # oauth1 | bearer | none
    tweet_id: str = ""
    reply_tweet_id: str = ""
    utm_url: str = ""
    payloads: list[dict[str, Any]] = field(default_factory=list)
    validation: dict[str, Any] = field(default_factory=dict)
    error: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class XPublisher:
    """X API v2 投稿アダプター（本文URL拒否・夜リプライ連結・承認ゲート厳守）."""

    def __init__(
        self,
        config: AppConfig,
        *,
        timeout_seconds: float = 20.0,
        http_opener: HttpOpener | None = None,
    ) -> None:
        self.config = config
        self.timeout_seconds = timeout_seconds
        self._http_opener = http_opener or _default_http_opener
        self._compliance = ComplianceEngine(config)

    def _detect_auth_scheme(self) -> str:
        oauth1 = all(
            bool(self.config.get_secret(k))
            for k in ("X_API_KEY", "X_API_SECRET", "X_ACCESS_TOKEN", "X_ACCESS_TOKEN_SECRET")
        )
        if oauth1:
            return "oauth1"
        if self.config.get_secret("X_BEARER_TOKEN"):
            return "bearer"
        return "none"

    def _build_auth_header(self, method: str, url: str) -> tuple[str, str]:
        scheme = self._detect_auth_scheme()
        if scheme == "oauth1":
            header = build_oauth1_header(
                method=method,
                url=url,
                consumer_key=self.config.get_secret("X_API_KEY"),
                consumer_secret=self.config.get_secret("X_API_SECRET"),
                access_token=self.config.get_secret("X_ACCESS_TOKEN"),
                access_token_secret=self.config.get_secret("X_ACCESS_TOKEN_SECRET"),
            )
            return scheme, header
        if scheme == "bearer":
            return scheme, f"Bearer {self.config.get_secret('X_BEARER_TOKEN')}"
        return "none", ""

    def validate_for_publish(self, post: PostDraft) -> dict[str, Any]:
        """配信直前のハードガードレール検証（違反時は例外送出）."""
        if post.platform != "x":
            raise ValueError(f"XPublisher は platform='x' のみ受け付けます (受信: {post.platform!r})")

        # ハードガードレール #4: コンプラ合格 AND 人間承認済みのみ許可
        if not post.is_publishable():
            raise PublishBlockedError(
                f"ハードガードレール違反: 投稿 '{post.post_id}' は配信許可条件を満たしていません "
                f"(compliance.status={post.compliance.status!r}, escalated={post.compliance.escalated}, "
                f"approval.status={post.approval.status!r})。"
            )

        # ハードガードレール: 本文URL直貼り絶対拒否
        if _URL_RE.search(post.body):
            raise BodyUrlForbiddenError(
                f"X本文へのURL直貼りは禁止されています (post_id={post.post_id})。"
                "夜セールス投稿のリプライ欄 (reply_body) のみ使用してください。"
            )

        max_chars = self.config.strategy.platforms["x"].max_chars
        if not post.body.strip():
            raise ValueError(f"投稿本文が空です (post_id={post.post_id})")
        if len(post.body) > max_chars:
            raise ValueError(
                f"X本文の文字数上限({max_chars})を超過しています: {len(post.body)}文字 (post_id={post.post_id})"
            )

        if post.is_sales_post:
            if post.slot != "night":
                raise PublishBlockedError(
                    f"Xセールス投稿は夜枠のみ許可されています (slot={post.slot!r}, post_id={post.post_id})。"
                )
            combined = f"{post.body}\n{post.reply_body}"
            if not self._compliance.has_pr_marker(combined):
                raise PublishBlockedError(
                    f"ステマ規制ガードレール違反: セールス投稿にPR表記がありません (post_id={post.post_id})。"
                )

        return {
            "body_chars": len(post.body),
            "max_chars": max_chars,
            "body_has_url": False,
            "has_reply": bool(post.reply_body.strip()) or post.is_sales_post,
            "is_sales_post": post.is_sales_post,
        }

    def _post_tweet(self, payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        _scheme, auth_header = self._build_auth_header("POST", X_TWEETS_ENDPOINT)
        req = urllib.request.Request(
            X_TWEETS_ENDPOINT,
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={
                "Content-Type": "application/json; charset=utf-8",
                "Authorization": auth_header,
            },
            method="POST",
        )
        status, text = self._http_opener(req, self.timeout_seconds)
        return status, json.loads(text)

    def publish(self, post: PostDraft, *, force_live: bool = False) -> XPublishResult:
        """承認済みX投稿を配信（夜セールス時はリプライ欄へUTMリンクを2段階連結）."""
        validation = self.validate_for_publish(post)
        auth_scheme = self._detect_auth_scheme()

        utm_url = ""
        reply_text = post.reply_body.strip()
        if post.is_sales_post or reply_text:
            utm_url = post.utm_url.strip() or build_post_utm_url(post, self.config)
            reply_text = ensure_reply_has_utm(reply_text, utm_url)

        step1_payload: dict[str, Any] = {"text": post.body}
        step2_preview: dict[str, Any] | None = (
            {
                "text": reply_text,
                "reply": {"in_reply_to_tweet_id": "<TWEET_ID_FROM_STEP_1>"},
            }
            if reply_text
            else None
        )

        # 認証未設定 または DRY_RUN 時は送信せず安全にペイロード検証結果を返す
        if auth_scheme == "none" or (self.config.dry_run and not force_live):
            dry_tweet_id = f"dry_x_{post.post_id}"
            dry_reply_id = f"dry_x_reply_{post.post_id}" if step2_preview else ""
            payloads: list[dict[str, Any]] = [
                {
                    "step": 1,
                    "endpoint": X_TWEETS_ENDPOINT,
                    "authorization": "****" if auth_scheme != "none" else "(unset)",
                    "body": step1_payload,
                }
            ]
            if step2_preview is not None:
                step2_resolved = {
                    "text": reply_text,
                    "reply": {"in_reply_to_tweet_id": dry_tweet_id},
                }
                payloads.append(
                    {
                        "step": 2,
                        "endpoint": X_TWEETS_ENDPOINT,
                        "authorization": "****" if auth_scheme != "none" else "(unset)",
                        "body": step2_resolved,
                    }
                )
            return XPublishResult(
                ok=True,
                mode="dry_run",
                post_id=post.post_id,
                auth_scheme=auth_scheme,
                tweet_id=dry_tweet_id,
                reply_tweet_id=dry_reply_id,
                utm_url=utm_url,
                payloads=payloads,
                validation=validation,
            )

        # 本番送信（Step 1: 本文 → Step 2: リプライ連結）
        executed_payloads: list[dict[str, Any]] = []
        try:
            status1, resp1 = self._post_tweet(step1_payload)
            tweet_id = str((resp1.get("data") or {}).get("id") or "")
            executed_payloads.append(
                {
                    "step": 1,
                    "endpoint": X_TWEETS_ENDPOINT,
                    "http_status": status1,
                    "authorization": "****",
                    "body": step1_payload,
                }
            )
            if not tweet_id:
                return XPublishResult(
                    ok=False,
                    mode="error",
                    post_id=post.post_id,
                    auth_scheme=auth_scheme,
                    utm_url=utm_url,
                    payloads=executed_payloads,
                    validation=validation,
                    error="X API v2 Step 1 レスポンスから tweet_id を取得できませんでした。",
                )

            reply_tweet_id = ""
            if reply_text:
                step2_payload = {
                    "text": reply_text,
                    "reply": {"in_reply_to_tweet_id": tweet_id},
                }
                status2, resp2 = self._post_tweet(step2_payload)
                reply_tweet_id = str((resp2.get("data") or {}).get("id") or "")
                executed_payloads.append(
                    {
                        "step": 2,
                        "endpoint": X_TWEETS_ENDPOINT,
                        "http_status": status2,
                        "authorization": "****",
                        "body": step2_payload,
                    }
                )

            return XPublishResult(
                ok=True,
                mode="live_api",
                post_id=post.post_id,
                auth_scheme=auth_scheme,
                tweet_id=tweet_id,
                reply_tweet_id=reply_tweet_id,
                utm_url=utm_url,
                payloads=executed_payloads,
                validation=validation,
            )
        except urllib.error.HTTPError as exc:
            err_body = ""
            try:
                err_body = exc.read().decode("utf-8", errors="replace")[:300]
            except Exception:
                pass
            return XPublishResult(
                ok=False,
                mode="error",
                post_id=post.post_id,
                auth_scheme=auth_scheme,
                utm_url=utm_url,
                payloads=executed_payloads,
                validation=validation,
                error=self.config.redact(f"X API HTTP {exc.code}: {err_body}"),
            )
        except Exception as exc:
            return XPublishResult(
                ok=False,
                mode="error",
                post_id=post.post_id,
                auth_scheme=auth_scheme,
                utm_url=utm_url,
                payloads=executed_payloads,
                validation=validation,
                error=self.config.redact(f"{type(exc).__name__}: {exc}"),
            )
