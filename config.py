"""加载并校验环境变量配置。"""

import os
from dataclasses import dataclass

from dotenv import load_dotenv

DEFAULT_TIMEOUT = 180.0


class ConfigError(Exception):
    """环境变量缺失或配置无效。"""


@dataclass(frozen=True)
class Config:
    api_key: str
    base_url: str
    model: str
    timeout: float


def load_config() -> Config:
    load_dotenv()
    api_key = os.getenv("API_KEY", "").strip()
    model = os.getenv("MODEL", "").strip()
    _require(api_key=api_key, model=model)
    return Config(
        api_key=api_key,
        base_url=os.getenv("BASE_URL", "").strip(),
        model=model,
        timeout=_read_timeout(),
    )


def _require(api_key: str, model: str) -> None:
    missing = [
        name
        for name, value in (("API_KEY", api_key), ("MODEL", model))
        if not value
    ]
    if missing:
        raise ConfigError(f"缺少环境变量: {', '.join(missing)}（请检查 .env）")


def _read_timeout() -> float:
    raw = os.getenv("TIMEOUT", "").strip()
    if not raw:
        return DEFAULT_TIMEOUT
    try:
        timeout = float(raw)
    except ValueError:
        timeout = 0
    if timeout <= 0:
        raise ConfigError(f"TIMEOUT 配置无效: {raw!r}（应为正数秒数，如 180）")
    return timeout
