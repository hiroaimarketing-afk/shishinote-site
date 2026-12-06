"""Gemini API クライアント (src/affiliate_ops/publishers/gemini_client.py).

- Python 3.11 標準ライブラリ (urllib.request) による REST API 接続を標準実装。
- `google-genai` SDK が利用可能な環境ではオプションで Interactions API 経由でも実行可能。
- 環境変数 `GEMINI_API_KEY` 未設定または `DRY_RUN=true` 時はネットワーク送信せず、
  決定論的なオフラインドライラン (`mode="offline_dry_run"`) へ安全にフォールバックする。
- APIキーは HTTP ヘッダ (`x-goog-api-key`) のみで送信し、URLクエリ・ログ・例外・出力JSONに
  絶対に平文出力しない（ハードガードレール #3）。
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass, field
from typing import Any, Callable

from ..config_loader import AppConfig, mask_secret

DEFAULT_GEMINI_MODEL = "gemini-4-hydrogen"
_DEPRECATED_MODEL_PREFIXES: tuple[str, ...] = ("gemini-2.5", "gemini-2.0", "gemini-1.5", "gemini-1.0")

HttpOpener = Callable[[urllib.request.Request, float], tuple[int, str]]


def resolve_gemini_model(raw_model: str | None, *, substitute_deprecated: bool = True) -> tuple[str, str]:
    """モデル名を正規化し、レガシー指定時は現行推奨モデルへ置換・注記する."""
    candidate = (raw_model or "").strip()
    if not candidate:
        return DEFAULT_GEMINI_MODEL, ""
    lowered = candidate.lower()
    if substitute_deprecated and any(lowered.startswith(prefix) for prefix in _DEPRECATED_MODEL_PREFIXES):
        note = (
            f"指定モデル '{candidate}' はレガシー世代のため、現行推奨モデル "
            f"'{DEFAULT_GEMINI_MODEL}' へ自動置換しました。"
        )
        return DEFAULT_GEMINI_MODEL, note
    return candidate, ""


def _default_http_opener(req: urllib.request.Request, timeout: float) -> tuple[int, str]:
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        status = int(getattr(resp, "status", 200))
        body = resp.read().decode("utf-8", errors="replace")
        return status, body


@dataclass
class GeminiResponse:
    ok: bool
    mode: str  # offline_dry_run | rest_generate_content | rest_interactions | sdk_interactions | error_fallback
    model: str
    text: str
    deprecation_note: str = ""
    http_status: int | None = None
    request_preview: dict[str, Any] = field(default_factory=dict)
    error: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class GeminiClient:
    """Gemini REST / Optional SDK クライアント（シークレット保護＋決定論的ドライラン対応）."""

    def __init__(
        self,
        config: AppConfig,
        *,
        model: str | None = None,
        api_style: str = "generate_content",  # generate_content | interactions
        substitute_deprecated: bool = True,
        timeout_seconds: float = 30.0,
        http_opener: HttpOpener | None = None,
    ) -> None:
        self.config = config
        raw_model = model or config.get_env("GEMINI_MODEL", "")
        self.model, self.deprecation_note = resolve_gemini_model(
            raw_model,
            substitute_deprecated=substitute_deprecated,
        )
        if api_style not in ("generate_content", "interactions"):
            raise ValueError(f"api_style は generate_content または interactions のみ対応: {api_style!r}")
        self.api_style = api_style
        self.timeout_seconds = timeout_seconds
        self._http_opener = http_opener or _default_http_opener

    @property
    def is_configured(self) -> bool:
        return bool(self.config.get_secret("GEMINI_API_KEY"))

    def _build_rest_request(
        self,
        prompt: str,
        *,
        system_instruction: str = "",
        temperature: float = 0.3,
    ) -> tuple[str, dict[str, Any]]:
        if self.api_style == "interactions":
            endpoint = "https://generativelanguage.googleapis.com/v1/interactions"
            payload: dict[str, Any] = {
                "model": self.model,
                "input": prompt,
            }
            if system_instruction:
                payload["system_instruction"] = system_instruction
            return endpoint, payload

        endpoint = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent"
        )
        payload = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": temperature},
        }
        if system_instruction:
            payload["systemInstruction"] = {"parts": [{"text": system_instruction}]}
        return endpoint, payload

    def _extract_text_from_rest(self, data: dict[str, Any]) -> str:
        # Interactions API レスポンス解析
        if isinstance(data.get("output_text"), str):
            return data["output_text"]
        if isinstance(data.get("steps"), list):
            parts: list[str] = []
            for step in data["steps"]:
                if isinstance(step, dict) and step.get("type") == "model_output":
                    for block in step.get("content", []):
                        if isinstance(block, dict) and isinstance(block.get("text"), str):
                            parts.append(block["text"])
            if parts:
                return "\n".join(parts)

        # generateContent API レスポンス解析
        candidates = data.get("candidates")
        if isinstance(candidates, list) and candidates:
            content = candidates[0].get("content", {})
            text_parts = [
                str(p.get("text", ""))
                for p in content.get("parts", [])
                if isinstance(p, dict) and p.get("text")
            ]
            if text_parts:
                return "\n".join(text_parts)
        return ""

    def _deterministic_dry_run_text(self, prompt: str) -> str:
        """APIキー未設定またはDRY_RUN時の安全・決定論的応答."""
        clean_prompt = self.config.redact(prompt).strip()
        first_line = clean_prompt.splitlines()[0] if clean_prompt else ""
        return (
            f"[DRY-RUN:{self.model}] {first_line[:120]}\n"
            "※効果・副作用には個人差があるため、最新料金や適応は公式サイトおよび医師へご確認ください。"
        )

    def _try_sdk_generate(self, prompt: str, system_instruction: str, api_key: str) -> GeminiResponse | None:
        """google-genai SDK が導入されている場合のみ任意で利用する."""
        try:
            from google import genai  # type: ignore[import-not-found]
        except ImportError:
            return None

        try:
            client = genai.Client(api_key=api_key)
            kwargs: dict[str, Any] = {"model": self.model, "input": prompt}
            if system_instruction:
                kwargs["system_instruction"] = system_instruction
            interaction = client.interactions.create(**kwargs)
            text = str(getattr(interaction, "output_text", "") or "").strip()
            return GeminiResponse(
                ok=True,
                mode="sdk_interactions",
                model=self.model,
                text=self.config.redact(text),
                deprecation_note=self.deprecation_note,
                http_status=200,
                request_preview={
                    "transport": "google-genai-sdk",
                    "model": self.model,
                    "api_key": mask_secret(api_key),
                },
            )
        except Exception as exc:
            return GeminiResponse(
                ok=False,
                mode="error_fallback",
                model=self.model,
                text=self._deterministic_dry_run_text(prompt),
                deprecation_note=self.deprecation_note,
                error=self.config.redact(f"SDK呼び出し失敗: {type(exc).__name__}: {exc}"),
            )

    def generate_text(
        self,
        prompt: str,
        *,
        system_instruction: str = "",
        temperature: float = 0.3,
        prefer_sdk: bool = False,
        force_live: bool = False,
    ) -> GeminiResponse:
        """テキスト生成を実行（未設定/DRY_RUN時はオフラインドライラン・シークレット非露出）."""
        api_key = self.config.get_secret("GEMINI_API_KEY")
        endpoint, payload = self._build_rest_request(
            prompt,
            system_instruction=system_instruction,
            temperature=temperature,
        )
        # プレビュー・ログにはマスク済みヘッダのみ保持（URLにキーを絶対含めない）
        safe_preview = {
            "endpoint": endpoint,
            "headers": {
                "Content-Type": "application/json",
                "x-goog-api-key": mask_secret(api_key),
            },
            "model": self.model,
            "api_style": self.api_style,
            "payload_summary": {
                "prompt_chars": len(prompt),
                "has_system_instruction": bool(system_instruction),
            },
        }

        if not api_key or (self.config.dry_run and not force_live):
            return GeminiResponse(
                ok=True,
                mode="offline_dry_run",
                model=self.model,
                text=self._deterministic_dry_run_text(prompt),
                deprecation_note=self.deprecation_note,
                http_status=None,
                request_preview=safe_preview,
            )

        if prefer_sdk:
            sdk_res = self._try_sdk_generate(prompt, system_instruction, api_key)
            if sdk_res is not None and sdk_res.ok:
                return sdk_res

        raw_body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            endpoint,
            data=raw_body,
            headers={
                "Content-Type": "application/json; charset=utf-8",
                "x-goog-api-key": api_key,
            },
            method="POST",
        )

        try:
            status_code, resp_text = self._http_opener(req, self.timeout_seconds)
            parsed = json.loads(resp_text)
            output_text = self._extract_text_from_rest(parsed)
            return GeminiResponse(
                ok=bool(output_text),
                mode="rest_interactions" if self.api_style == "interactions" else "rest_generate_content",
                model=self.model,
                text=self.config.redact(output_text),
                deprecation_note=self.deprecation_note,
                http_status=status_code,
                request_preview=safe_preview,
                error="" if output_text else "Gemini API レスポンスからテキストを抽出できませんでした。",
            )
        except urllib.error.HTTPError as exc:
            err_body = ""
            try:
                err_body = exc.read().decode("utf-8", errors="replace")[:300]
            except Exception:
                pass
            return GeminiResponse(
                ok=False,
                mode="error_fallback",
                model=self.model,
                text=self._deterministic_dry_run_text(prompt),
                deprecation_note=self.deprecation_note,
                http_status=int(getattr(exc, "code", 0)) or None,
                request_preview=safe_preview,
                error=self.config.redact(f"HTTP {exc.code}: {err_body}"),
            )
        except Exception as exc:
            return GeminiResponse(
                ok=False,
                mode="error_fallback",
                model=self.model,
                text=self._deterministic_dry_run_text(prompt),
                deprecation_note=self.deprecation_note,
                http_status=None,
                request_preview=safe_preview,
                error=self.config.redact(f"{type(exc).__name__}: {exc}"),
            )

    def as_callable(self, *, system_instruction: str = "") -> Callable[[str], str]:
        """research.py / draft_generator.py の llm_callable フックへそのまま渡せる関数を返す."""

        def _call(prompt: str) -> str:
            res = self.generate_text(prompt, system_instruction=system_instruction)
            return res.text

        return _call
