"""Human-Approval Web 管理ダッシュボード HTTP サーバー（Python 3.11 標準ライブラリ完結）.

起動例:
  $env:PYTHONPATH="src"; python -m web_dashboard.server --host 127.0.0.1 --port 8765
  python -m src.web_dashboard.server --host 127.0.0.1 --port 8765
  python src/web_dashboard/server.py --host 127.0.0.1 --port 8765
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import sys
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Mapping
from urllib.parse import parse_qs, unquote, urlsplit

# 直接スクリプト実行時にも src パッケージ解決を可能にする
if __package__ in (None, ""):
    _src_dir = str(Path(__file__).resolve().parents[1])
    if _src_dir not in sys.path:
        sys.path.insert(0, _src_dir)
    from web_dashboard.store import ALLOWED_LP_EXTENSIONS, DashboardStore, utc_now_iso  # type: ignore[no-redef]
else:
    from .store import ALLOWED_LP_EXTENSIONS, DashboardStore, utc_now_iso


STATIC_DIR = Path(__file__).resolve().parent / "static"
MAX_JSON_BODY_BYTES = 1_048_576  # 1 MiB

MIME_OVERRIDES: dict[str, str] = {
    ".html": "text/html; charset=utf-8",
    ".htm": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".mjs": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".md": "text/markdown; charset=utf-8",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
}

STRICT_CSP = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "frame-ancestors 'self'"
)

LP_PREVIEW_CSP = (
    "default-src 'self'; "
    "script-src 'self' 'unsafe-inline'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "frame-ancestors 'self'"
)


def _configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def _contains_traversal_attack(raw_path: str) -> bool:
    """生のURLパスおよびデコード後のパストラバーサル・ドットファイル探索を厳格に検出する."""
    candidates = [raw_path, unquote(raw_path), unquote(unquote(raw_path))]
    for text in candidates:
        if "\x00" in text:
            return True
        if "\\" in text:
            return True
        parts = text.split("/")
        for part in parts:
            if part == ".." or part.startswith("."):
                return True
            if ":" in part:
                return True
    return False


def _resolve_safe_file(
    base_dir: Path,
    raw_rel: str,
    *,
    allowed_extensions: set[str] | None = None,
) -> tuple[Path | None, int]:
    """base_dir 配下の通常ファイルのみを安全に解決する。逸脱は 403、不在は 404 を返す."""
    if not raw_rel or _contains_traversal_attack(raw_rel):
        return None, HTTPStatus.FORBIDDEN

    decoded = unquote(raw_rel).lstrip("/")
    if not decoded:
        return None, HTTPStatus.FORBIDDEN

    segments = [seg for seg in decoded.split("/") if seg]
    if not segments or any(seg in (".", "..") or seg.startswith(".") for seg in segments):
        return None, HTTPStatus.FORBIDDEN

    resolved_base = base_dir.resolve()
    try:
        candidate = (resolved_base.joinpath(*segments)).resolve()
    except (OSError, ValueError):
        return None, HTTPStatus.FORBIDDEN

    if not candidate.is_relative_to(resolved_base):
        return None, HTTPStatus.FORBIDDEN

    if allowed_extensions is not None and candidate.suffix.lower() not in allowed_extensions:
        return None, HTTPStatus.FORBIDDEN

    if not candidate.exists() or not candidate.is_file():
        return None, HTTPStatus.NOT_FOUND

    return candidate, HTTPStatus.OK


class DashboardHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(
        self,
        server_address: tuple[str, int],
        store: DashboardStore,
        *,
        static_dir: Path = STATIC_DIR,
        quiet: bool = False,
    ) -> None:
        self.store = store
        self.static_dir = static_dir.resolve()
        self.quiet = quiet
        super().__init__(server_address, DashboardRequestHandler)


class DashboardRequestHandler(BaseHTTPRequestHandler):
    server: DashboardHTTPServer  # type: ignore[assignment]
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        if self.server.quiet:
            return
        sys.stderr.write(f"[dashboard] {self.address_string()} - {format % args}\n")

    def _send_security_headers(self, *, is_api: bool = False, is_lp: bool = False) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "SAMEORIGIN")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", LP_PREVIEW_CSP if is_lp else STRICT_CSP)
        if is_api:
            self.send_header("Cache-Control", "no-store")
        else:
            self.send_header("Cache-Control", "no-cache")

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = (json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self._send_security_headers(is_api=True)
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, path: Path, *, is_lp: bool = False) -> None:
        ext = path.suffix.lower()
        content_type = MIME_OVERRIDES.get(ext)
        if not content_type:
            guessed, _ = mimetypes.guess_type(str(path))
            content_type = guessed or "application/octet-stream"
        data = path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self._send_security_headers(is_api=False, is_lp=is_lp)
        self.end_headers()
        self.wfile.write(data)

    def _read_json_body(self) -> tuple[dict[str, Any] | None, tuple[int, dict[str, Any]] | None]:
        raw_len = self.headers.get("Content-Length")
        if raw_len is None:
            return {}, None
        try:
            content_len = int(raw_len)
        except ValueError:
            return None, (400, {"error": "invalid_content_length", "message": "Content-Length が不正です。"})
        if content_len < 0:
            return None, (400, {"error": "invalid_content_length", "message": "Content-Length が負の値です。"})
        if content_len > MAX_JSON_BODY_BYTES:
            return None, (413, {"error": "payload_too_large", "message": "リクエストボディが大きすぎます。"})
        if content_len == 0:
            return {}, None

        raw_bytes = self.rfile.read(content_len)
        try:
            parsed = json.loads(raw_bytes.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return None, (400, {"error": "invalid_json", "message": "JSON の解析に失敗しました。"})
        if not isinstance(parsed, dict):
            return None, (400, {"error": "invalid_json_object", "message": "JSON オブジェクトを送信してください。"})
        return parsed, None

    # ------------------------------------------------------------------
    # GET ルーティング
    # ------------------------------------------------------------------
    def do_GET(self) -> None:  # noqa: N802
        parsed = urlsplit(self.path)
        raw_path = parsed.path
        query = parse_qs(parsed.query)

        # 最優先: ルート全域でのパストラバーサル・ドットファイル探索を 403 拒否
        if _contains_traversal_attack(raw_path):
            self._send_json(
                HTTPStatus.FORBIDDEN,
                {"error": "forbidden_path", "message": "不正なパスアクセスは禁止されています。"},
            )
            return

        # 静的フロントエンド
        if raw_path in ("/", "/index.html"):
            index_file = self.server.static_dir / "index.html"
            if not index_file.exists():
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "index_missing", "message": "index.html が見つかりません。"})
                return
            self._send_file(index_file)
            return

        if raw_path.startswith("/static/"):
            rel = raw_path[len("/static/") :]
            target, code = _resolve_safe_file(self.server.static_dir, rel)
            if target is None:
                self._send_json(code, {"error": "static_access_error", "message": "静的ファイルを取得できません。"})
                return
            self._send_file(target)
            return

        # 比較LPプレビュー配信 (lp_dist/ または site/)
        if raw_path in ("/lp", "/lp/"):
            lp_root = self.server.store.get_lp_root()
            if lp_root is None:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "lp_not_generated", "message": "比較LPがまだ生成されていません。"})
                return
            idx = lp_root / "index.html"
            if idx.exists() and idx.is_file():
                self._send_file(idx, is_lp=True)
            else:
                self._send_json(HTTPStatus.OK, self.server.store.list_lp_previews())
            return

        if raw_path.startswith("/lp/"):
            lp_root = self.server.store.get_lp_root()
            if lp_root is None:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "lp_not_generated", "message": "比較LPがまだ生成されていません。"})
                return
            rel = raw_path[len("/lp/") :]
            target, code = _resolve_safe_file(lp_root, rel, allowed_extensions=ALLOWED_LP_EXTENSIONS)
            if target is None:
                self._send_json(code, {"error": "lp_access_error", "message": "LPプレビューファイルを取得できません。"})
                return
            self._send_file(target, is_lp=True)
            return

        # REST API
        if raw_path == "/api/health":
            self._send_json(
                HTTPStatus.OK,
                {
                    "status": "ok",
                    "service": "sns-affiliate-ops-dashboard",
                    "active_profile": self.server.store.get_active_profile(),
                    "dry_run": self.server.store.is_dry_run(),
                    "timestamp": utc_now_iso(),
                },
            )
            return

        if raw_path == "/api/overview":
            self._send_json(HTTPStatus.OK, self.server.store.get_overview())
            return

        if raw_path == "/api/approvals":
            status_filter = (query.get("status") or [None])[0]
            platform_filter = (query.get("platform") or [None])[0]
            self._send_json(
                HTTPStatus.OK,
                self.server.store.get_approvals(
                    status_filter=status_filter,
                    platform_filter=platform_filter,
                ),
            )
            return

        if raw_path == "/api/compliance/monitor":
            self._send_json(HTTPStatus.OK, self.server.store.get_compliance_monitor())
            return

        if raw_path == "/api/muse/queue":
            self._send_json(HTTPStatus.OK, self.server.store.get_muse_queue())
            return

        if raw_path == "/api/muse/mcp-schema":
            data = self.server.store.get_muse_queue()
            self._send_json(HTTPStatus.OK, data["mcp_tool_schema"])
            return

        if raw_path == "/api/kpi":
            mode = (query.get("mode") or ["auto"])[0]
            self._send_json(HTTPStatus.OK, self.server.store.get_kpi_dashboard(preview_mode=mode))
            return

        if raw_path == "/api/integrations/status":
            self._send_json(HTTPStatus.OK, self.server.store.get_integrations_status())
            return

        if raw_path == "/api/issues":
            self._send_json(HTTPStatus.OK, self.server.store.get_issues())
            return

        if raw_path == "/api/lp":
            self._send_json(HTTPStatus.OK, self.server.store.list_lp_previews())
            return

        self._send_json(
            HTTPStatus.NOT_FOUND,
            {"error": "not_found", "message": f"エンドポイント '{raw_path}' は存在しません。"},
        )

    # ------------------------------------------------------------------
    # POST ルーティング
    # ------------------------------------------------------------------
    def do_POST(self) -> None:  # noqa: N802
        parsed = urlsplit(self.path)
        raw_path = parsed.path

        if _contains_traversal_attack(raw_path):
            self._send_json(
                HTTPStatus.FORBIDDEN,
                {"error": "forbidden_path", "message": "不正なパスアクセスは禁止されています。"},
            )
            return

        body, err = self._read_json_body()
        if err is not None:
            self._send_json(err[0], err[1])
            return
        assert body is not None

        # POST /api/approvals/{id}/decision
        if raw_path.startswith("/api/approvals/") and raw_path.endswith("/decision"):
            middle = raw_path[len("/api/approvals/") : -len("/decision")]
            approval_id = unquote(middle).strip("/")
            if not approval_id or "/" in approval_id:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "invalid_id", "message": "承認IDが不正です。"})
                return
            code, payload = self.server.store.decide_approval(
                approval_id,
                decision=str(body.get("decision", "")),
                reason=str(body.get("reason", body.get("comment", ""))),
                decided_by=str(body.get("decided_by", "human-operator")),
                acknowledge_risk=bool(body.get("acknowledge_risk", False)),
            )
            self._send_json(code, payload)
            return

        # POST /api/compliance/check
        if raw_path == "/api/compliance/check":
            text = body.get("text")
            if not isinstance(text, str) or not text.strip():
                self._send_json(
                    HTTPStatus.BAD_REQUEST,
                    {"error": "text_required", "message": "審査対象の text を入力してください。"},
                )
                return
            offer_ids = body.get("offer_ids")
            if not isinstance(offer_ids, list):
                offer_ids = []
            result = self.server.store.check_compliance_text(
                text=text,
                platform=str(body.get("platform", "x")),
                is_sales_post=bool(body.get("is_sales_post", False)),
                reply_body=str(body.get("reply_body", "")),
                offer_ids=[str(o) for o in offer_ids],
                auto_rewrite=bool(body.get("auto_rewrite", True)),
            )
            self._send_json(HTTPStatus.OK, result)
            return

        # POST /api/muse/queue/{id}/status
        if raw_path.startswith("/api/muse/queue/") and raw_path.endswith("/status"):
            middle = raw_path[len("/api/muse/queue/") : -len("/status")]
            queue_id = unquote(middle).strip("/")
            if not queue_id or "/" in queue_id:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "invalid_id", "message": "キューIDが不正です。"})
                return
            code, payload = self.server.store.update_muse_queue_status(
                queue_id,
                status=str(body.get("status", "")),
                note=str(body.get("note", "")),
            )
            self._send_json(code, payload)
            return

        self._send_json(
            HTTPStatus.NOT_FOUND,
            {"error": "not_found", "message": f"POST エンドポイント '{raw_path}' は存在しません。"},
        )


def create_server(
    *,
    host: str = "127.0.0.1",
    port: int = 8765,
    repo_root: Path | str | None = None,
    env: Mapping[str, str] | None = None,
    quiet: bool = False,
) -> DashboardHTTPServer:
    store = DashboardStore(repo_root=repo_root, env=env)
    return DashboardHTTPServer((host, port), store=store, static_dir=STATIC_DIR, quiet=quiet)


def build_parser() -> argparse.ArgumentParser:
    default_host = os.environ.get("DASHBOARD_HOST", "127.0.0.1")
    try:
        default_port = int(os.environ.get("DASHBOARD_PORT", "8765"))
    except ValueError:
        default_port = 8765

    parser = argparse.ArgumentParser(
        description="sns-affiliate-ops Human-Approval Web 管理ダッシュボードサーバーを起動します。"
    )
    parser.add_argument("--host", default=default_host, help=f"バインドホスト (デフォルト: {default_host})")
    parser.add_argument("--port", type=int, default=default_port, help=f"バインドポート (デフォルト: {default_port})")
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=None,
        help="リポジトリルートパス（未指定時は自動解決）",
    )
    parser.add_argument("--quiet", action="store_true", help="アクセスログ出力を抑制する")
    return parser


def main(argv: list[str] | None = None) -> int:
    _configure_stdio()
    args = build_parser().parse_args(argv)
    httpd = create_server(
        host=args.host,
        port=args.port,
        repo_root=args.repo_root,
        quiet=args.quiet,
    )
    bound_host, bound_port = httpd.server_address[:2]
    print(
        f"[sns-affiliate-ops] Human-Approval ダッシュボード起動: http://{bound_host}:{bound_port}/ "
        f"(profile={httpd.store.get_active_profile()}, dry_run={httpd.store.is_dry_run()}, "
        f"muse_mode={httpd.store.get_bridge_mode()})",
        flush=True,
    )
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n[sns-affiliate-ops] ダッシュボードを停止しました。", flush=True)
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
