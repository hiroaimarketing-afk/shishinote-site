"""Meta Muse 連携用 軽量 JSON-RPC 2.0 / MCP 互換サーバー (src/affiliate_ops/publishers/muse_mcp_server.py).

Meta Muse（MCPクライアント）またはローカル連携ツールから stdio (1行1JSON) または
Python API (`handle_request`) 経由で呼び出せる軽量 MCP インターフェースを提供する。

公開ツール:
  - list_muse_queue            (alias: muse.threads.list_approved_queue)
  - get_muse_prompt_pack
  - mark_threads_published     (alias: muse.threads.publish_item)
  - ingest_threads_insights    (alias: muse.threads.report_metrics)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from .. import configure_stdio
from ..config_loader import AppConfig, load_config
from .muse_threads_bridge import MetaMuseThreadsBridge, build_mcp_tool_schema
from .x_publisher import PublishBlockedError

MCP_PROTOCOL_VERSION = "2024-11-05"

_TOOL_ALIAS_MAP: dict[str, str] = {
    "list_muse_queue": "list_muse_queue",
    "muse.threads.list_approved_queue": "list_muse_queue",
    "get_muse_prompt_pack": "get_muse_prompt_pack",
    "mark_threads_published": "mark_threads_published",
    "muse.threads.publish_item": "mark_threads_published",
    "ingest_threads_insights": "ingest_threads_insights",
    "muse.threads.report_metrics": "ingest_threads_insights",
}


class MuseMcpServer:
    """Meta Muse 向け JSON-RPC 2.0 / MCP ディスパッチャー."""

    def __init__(
        self,
        config: AppConfig,
        *,
        data_dir: Path | str | None = None,
    ) -> None:
        self.config = config
        self.bridge = MetaMuseThreadsBridge(config, data_dir=data_dir)
        self.schema = build_mcp_tool_schema()

    def _error_response(self, req_id: Any, code: int, message: str) -> dict[str, Any]:
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": code, "message": self.config.redact(message)},
        }

    def _tool_result(self, req_id: Any, payload: dict[str, Any], *, is_error: bool = False) -> dict[str, Any]:
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps(payload, ensure_ascii=False),
                    }
                ],
                "structuredContent": payload,
                "isError": is_error,
            },
        }

    def call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> tuple[dict[str, Any], bool]:
        """指定ツールを実行し (構造化結果, is_error) を返す."""
        args = arguments or {}
        canonical = _TOOL_ALIAS_MAP.get(name)
        if canonical is None:
            return {"error": f"未知のMCPツールです: {name}"}, True

        try:
            if canonical == "list_muse_queue":
                status = args.get("status")
                limit = int(args.get("limit", 20))
                items = self.bridge.list_queue(status=status, limit=limit)
                # 承認済み＆コンプラ合格済みのみ返却する安全フィルタ
                approved_items = [
                    item
                    for item in items
                    if item.get("compliance_status") == "passed"
                    and item.get("approval_status") == "approved"
                ]
                return {
                    "count": len(approved_items),
                    "bridge_mode": self.bridge.bridge_mode,
                    "items": approved_items,
                }, False

            if canonical == "get_muse_prompt_pack":
                queue_id = str(args.get("queue_id", "")).strip()
                if not queue_id:
                    return {"error": "queue_id は必須です。"}, True
                items = self.bridge.list_queue(limit=500)
                target = next((i for i in items if i.get("queue_id") == queue_id), None)
                if target is None:
                    return {"error": f"queue_id '{queue_id}' が見つかりません。"}, True
                if args.get("mark_handed"):
                    target = self.bridge.update_queue_status(
                        queue_id,
                        "handed_to_muse",
                        note="fetched via MCP get_muse_prompt_pack",
                    )
                md_content = self.bridge._render_handoff_markdown(target)
                return {
                    "queue_id": queue_id,
                    "status": target["status"],
                    "prompt_pack": target,
                    "markdown": md_content,
                }, False

            if canonical == "mark_threads_published":
                queue_id = str(args.get("queue_id", "")).strip()
                if not queue_id:
                    return {"error": "queue_id は必須です。"}, True
                updated = self.bridge.update_queue_status(
                    queue_id,
                    "published",
                    published_url=str(args.get("published_url", "")).strip(),
                    note=str(args.get("notes", "marked published via Meta Muse MCP")),
                )
                return {
                    "ok": True,
                    "queue_id": updated["queue_id"],
                    "status": updated["status"],
                    "published_url": updated.get("published_url", ""),
                    "updated_at": updated["updated_at"],
                }, False

            if canonical == "ingest_threads_insights":
                queue_id = str(args.get("queue_id", "")).strip()
                if not queue_id:
                    return {"error": "queue_id は必須です。"}, True
                if "impressions" not in args:
                    return {"error": "impressions は必須です。"}, True
                saved = self.bridge.ingest_insights(
                    queue_id=queue_id,
                    post_id=str(args.get("post_id", "")),
                    impressions=int(args["impressions"]),
                    profile_visits=int(args.get("profile_visits", 0)),
                    replies=int(args.get("replies", 0)),
                    likes=int(args.get("likes", 0)),
                    reposts=int(args.get("reposts", 0)),
                    notes=str(args.get("notes", "")),
                )
                return {"ok": True, "insight": saved}, False

        except (PublishBlockedError, KeyError, ValueError) as exc:
            return {"error": self.config.redact(str(exc))}, True

        return {"error": "予期しないディスパッチエラー"}, True

    def handle_request(self, request: dict[str, Any]) -> dict[str, Any]:
        """1件の JSON-RPC 2.0 リクエスト辞書を処理してレスポンス辞書を返す."""
        req_id = request.get("id")
        if request.get("jsonrpc") != "2.0" or not isinstance(request.get("method"), str):
            return self._error_response(req_id, -32600, "Invalid JSON-RPC 2.0 Request")

        method = request["method"]
        params = request.get("params") or {}

        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": MCP_PROTOCOL_VERSION,
                    "serverInfo": {
                        "name": self.schema["server"],
                        "version": "1.0.0",
                    },
                    "capabilities": {"tools": {"listChanged": False}},
                },
            }

        if method == "tools/list":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"tools": self.schema["tools"]},
            }

        if method == "tools/call":
            tool_name = str(params.get("name", "")).strip()
            tool_args = params.get("arguments")
            if not tool_name:
                return self._error_response(req_id, -32602, "params.name は必須です。")
            if tool_args is not None and not isinstance(tool_args, dict):
                return self._error_response(req_id, -32602, "params.arguments は object である必要があります。")
            payload, is_err = self.call_tool(tool_name, tool_args)
            return self._tool_result(req_id, payload, is_error=is_err)

        return self._error_response(req_id, -32601, f"Method not found: {method}")

    def serve_stdio(self) -> int:
        """標準入出力 (1行1JSON-RPC) で MCP リクエストを受け付ける."""
        configure_stdio()
        for raw_line in sys.stdin:
            line = raw_line.strip()
            if not line:
                continue
            try:
                req = json.loads(line)
            except json.JSONDecodeError as exc:
                resp = self._error_response(None, -32700, f"Parse error: {exc}")
            else:
                resp = self.handle_request(req)
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
        return 0


def main() -> int:
    cfg = load_config()
    return MuseMcpServer(cfg).serve_stdio()


if __name__ == "__main__":
    raise SystemExit(main())
