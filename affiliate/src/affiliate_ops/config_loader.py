"""設定マスター (config/*.json) と .env ローダーおよびシークレット保護ユーティリティ.

ハードガードレール #3（シークレット平文出力禁止）を機械的に担保するため、
APIキー・トークン類は AppConfig の repr や safe_dict に一切露出させず、
常にマスク／赤塗り（redact）経由でのみ扱う。
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Mapping

from .models import (
    ComplianceRulesConfig,
    Offer,
    OffersMaster,
    ProfileConfig,
    StrategyConfig,
)

DEFAULT_REPO_ROOT = Path(__file__).resolve().parents[2]

SECRET_ENV_KEYS: frozenset[str] = frozenset(
    {
        "GEMINI_API_KEY",
        "X_API_KEY",
        "X_API_SECRET",
        "X_ACCESS_TOKEN",
        "X_ACCESS_TOKEN_SECRET",
        "X_BEARER_TOKEN",
        "X_CLIENT_ID",
        "X_CLIENT_SECRET",
        "META_MUSE_WEBHOOK_SECRET",
        "THREADS_ACCESS_TOKEN",
        "THREADS_APP_SECRET",
    }
)

_SECRET_KEY_PATTERN = re.compile(
    r"(API_KEY|SECRET|TOKEN|PASSWORD|PASSWD|CREDENTIAL|PRIVATE_KEY|COOKIE|AUTH)",
    re.IGNORECASE,
)

# 一般的なシークレット書式（Google API Key, Bearer token, OpenAI風, PEM等）の自動検出用
_SECRET_VALUE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"AIza[0-9A-Za-z_\-]{20,}"),
    re.compile(r"sk-[0-9A-Za-z_\-]{16,}"),
    re.compile(r"ghp_[0-9A-Za-z]{20,}"),
    re.compile(r"Bearer\s+[0-9A-Za-z_\-\.=]{12,}", re.IGNORECASE),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
)


def is_secret_key(key: str) -> bool:
    """環境変数名がシークレット対象か判定する."""
    upper = key.strip().upper()
    return upper in SECRET_ENV_KEYS or bool(_SECRET_KEY_PATTERN.search(upper))


def mask_secret(value: str | None) -> str:
    """シークレット値を先頭・末尾文字すら露出しない完全マスク文字列に変換する."""
    if value is None or not str(value).strip():
        return "(unset)"
    return "****"


def redact_secrets(text: str, extra_secrets: Iterable[str] = ()) -> str:
    """文字列中の既知シークレット実値および典型シークレットパターンを [REDACTED] へ置換する."""
    if not text:
        return text
    sanitized = text
    for secret in extra_secrets:
        token = str(secret).strip()
        if len(token) >= 6:
            sanitized = sanitized.replace(token, "[REDACTED]")
    for pattern in _SECRET_VALUE_PATTERNS:
        sanitized = pattern.sub("[REDACTED]", sanitized)
    return sanitized


def parse_bool_env(value: str | None, default: bool = True) -> bool:
    if value is None or not str(value).strip():
        return default
    lowered = str(value).strip().lower()
    if lowered in ("1", "true", "yes", "on"):
        return True
    if lowered in ("0", "false", "no", "off"):
        return False
    return default


def load_dotenv_file(env_path: Path) -> dict[str, str]:
    """Python 標準ライブラリのみで .env ファイルを安全に読み込む."""
    result: dict[str, str] = {}
    if not env_path.exists() or not env_path.is_file():
        return result

    raw_text = env_path.read_text(encoding="utf-8")
    for line in raw_text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("export "):
            stripped = stripped[len("export ") :].strip()
        if "=" not in stripped:
            continue
        key, raw_val = stripped.split("=", 1)
        key = key.strip()
        if not key:
            continue
        val = raw_val.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
            val = val[1:-1]
        elif " #" in val:
            val = val.split(" #", 1)[0].rstrip()
        result[key] = val
    return result


def read_json_utf8(path: Path) -> Any:
    """UTF-8 で JSON ファイルを読み込む."""
    return json.loads(path.read_text(encoding="utf-8"))


def write_json_utf8(path: Path, payload: Any) -> Path:
    """UTF-8 / LF / ensure_ascii=False / 原子置換で安全に JSON を書き出す."""
    path.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    tmp_path.write_text(serialized, encoding="utf-8", newline="\n")
    tmp_path.replace(path)
    return path


@dataclass
class AppConfig:
    """統合アプリケーション設定（シークレットは非公開マップに隔離）."""

    repo_root: Path
    config_dir: Path
    data_dir: Path
    strategy: StrategyConfig
    offers_master: OffersMaster
    compliance_rules: ComplianceRulesConfig
    active_profile_id: str
    dry_run: bool = True
    _env: dict[str, str] = field(default_factory=dict, repr=False)

    def __repr__(self) -> str:
        return (
            f"AppConfig(active_profile_id={self.active_profile_id!r}, "
            f"dry_run={self.dry_run!r}, repo_root={str(self.repo_root)!r})"
        )

    def get_active_profile(self) -> ProfileConfig:
        return self.strategy.get_profile(self.active_profile_id)

    def get_profile(self, profile_id: str | None = None) -> ProfileConfig:
        return self.strategy.get_profile(profile_id or self.active_profile_id)

    def get_offers(self, profile_id: str | None = None) -> list[Offer]:
        target = profile_id or self.active_profile_id
        # 未知プロファイル指定時は即座に ValueError で検出する
        self.strategy.get_profile(target)
        return self.offers_master.get_offers_by_genre(target)

    def get_env(self, key: str, default: str = "") -> str:
        return self._env.get(key, default)

    def get_secret(self, key: str) -> str:
        return self._env.get(key, "").strip()

    def known_secret_values(self) -> list[str]:
        """ログ/例外赤塗り用に現在設定されているシークレット実値一覧を返す."""
        values: list[str] = []
        for k, v in self._env.items():
            if is_secret_key(k) and v.strip():
                values.append(v.strip())
        return values

    def redact(self, text: str) -> str:
        """テキストから設定済みシークレット実値をすべて除去する."""
        return redact_secrets(text, extra_secrets=self.known_secret_values())

    def get_integration_status(self) -> dict[str, Any]:
        """外部連携の接続設定有無のみを安全に返す（シークレット実値は一切含めない）."""
        gemini_ready = bool(self.get_secret("GEMINI_API_KEY"))
        x_oauth1_ready = all(
            bool(self.get_secret(k))
            for k in ("X_API_KEY", "X_API_SECRET", "X_ACCESS_TOKEN", "X_ACCESS_TOKEN_SECRET")
        )
        x_bearer_ready = bool(self.get_secret("X_BEARER_TOKEN"))
        muse_mode = self.get_env("META_MUSE_BRIDGE_MODE", "queue").strip().lower() or "queue"
        threads_api_ready = bool(self.get_secret("THREADS_ACCESS_TOKEN")) and bool(
            self.get_env("THREADS_USER_ID", "").strip()
        )
        webhook_ready = bool(self.get_env("META_MUSE_WEBHOOK_URL", "").strip())

        return {
            "dry_run": self.dry_run,
            "active_profile": self.active_profile_id,
            "gemini": {
                "configured": gemini_ready,
                "model": self.get_env("GEMINI_MODEL", "gemini-2.5-flash") or "gemini-2.5-flash",
                "mode": "live_api" if (gemini_ready and not self.dry_run) else "offline_dry_run",
                "api_key_status": mask_secret(self.get_secret("GEMINI_API_KEY")),
            },
            "x_api_v2": {
                "configured": x_oauth1_ready or x_bearer_ready,
                "oauth1_configured": x_oauth1_ready,
                "bearer_configured": x_bearer_ready,
                "mode": "live_api" if ((x_oauth1_ready or x_bearer_ready) and not self.dry_run) else "dry_run",
                "credentials_status": {
                    "X_API_KEY": mask_secret(self.get_secret("X_API_KEY")),
                    "X_API_SECRET": mask_secret(self.get_secret("X_API_SECRET")),
                    "X_ACCESS_TOKEN": mask_secret(self.get_secret("X_ACCESS_TOKEN")),
                    "X_ACCESS_TOKEN_SECRET": mask_secret(self.get_secret("X_ACCESS_TOKEN_SECRET")),
                    "X_BEARER_TOKEN": mask_secret(self.get_secret("X_BEARER_TOKEN")),
                },
            },
            "meta_muse_threads": {
                "bridge_mode": muse_mode,
                "webhook_configured": webhook_ready,
                "webhook_secret_status": mask_secret(self.get_secret("META_MUSE_WEBHOOK_SECRET")),
                "threads_api_configured": threads_api_ready,
                "threads_access_token_status": mask_secret(self.get_secret("THREADS_ACCESS_TOKEN")),
                "mode": (
                    "live_threads_api"
                    if (muse_mode == "threads_api" and threads_api_ready and not self.dry_run)
                    else f"meta_muse_{muse_mode}"
                ),
            },
        }

    def to_safe_dict(self) -> dict[str, Any]:
        """シークレットを完全に除外した設定サマリーを返す."""
        profile = self.get_active_profile()
        offers = self.get_offers(profile.profile_id)
        return {
            "active_profile": profile.profile_id,
            "profile_display_name": profile.display_name,
            "available_profiles": list(self.strategy.available_profiles),
            "active_offer_ids": [o.offer_id for o in offers],
            "lp_base_url": self.get_env("LP_BASE_URL", f"https://example.com/{profile.lp_slug}"),
            "integrations": self.get_integration_status(),
        }


def load_config(
    base_dir: Path | str | None = None,
    *,
    profile: str | None = None,
    env_override: Mapping[str, str] | None = None,
    load_dotenv: bool = True,
) -> AppConfig:
    """config/*.json および .env / 環境変数を読み込み型安全な AppConfig を返す."""
    repo_root = Path(base_dir).resolve() if base_dir is not None else DEFAULT_REPO_ROOT
    config_dir = repo_root / "config"
    data_dir = repo_root / "data"

    strategy_path = config_dir / "strategy.json"
    offers_path = config_dir / "offers_master.json"
    compliance_path = config_dir / "compliance_rules.json"

    for required_path in (strategy_path, offers_path, compliance_path):
        if not required_path.exists():
            raise FileNotFoundError(f"必須設定ファイルが見つかりません: {required_path}")

    strategy = StrategyConfig.from_dict(read_json_utf8(strategy_path))
    offers_master = OffersMaster.from_dict(read_json_utf8(offers_path))
    compliance_rules = ComplianceRulesConfig.from_dict(read_json_utf8(compliance_path))

    merged_env: dict[str, str] = {}
    if load_dotenv:
        merged_env.update(load_dotenv_file(repo_root / ".env"))
    # OS 環境変数は .env より優先（空文字でない値を反映）
    for k, v in os.environ.items():
        if v != "":
            merged_env[k] = v
    if env_override is not None:
        for k, v in env_override.items():
            merged_env[str(k)] = str(v)

    resolved_profile = (
        (profile.strip() if profile else "")
        or merged_env.get("ACTIVE_PROFILE", "").strip()
        or strategy.active_profile
    )
    # プロファイル存在検証
    strategy.get_profile(resolved_profile)

    dry_run = parse_bool_env(merged_env.get("DRY_RUN"), default=True)

    return AppConfig(
        repo_root=repo_root,
        config_dir=config_dir,
        data_dir=data_dir,
        strategy=strategy,
        offers_master=offers_master,
        compliance_rules=compliance_rules,
        active_profile_id=resolved_profile,
        dry_run=dry_run,
        _env=merged_env,
    )
