import os
from dataclasses import dataclass
from urllib.parse import urlparse
from uuid import UUID

from dotenv import load_dotenv

load_dotenv()


def _require_env(name: str) -> str:
    value = os.getenv(name)
    if value is None or not value.strip():
        raise RuntimeError(
            f"Missing required environment variable: {name}. "
            "Set it in .env or pass it to the container environment."
        )
    return value.strip()


def _optional_env(name: str) -> str | None:
    value = os.getenv(name)
    if value is None or not value.strip():
        return None
    return value.strip()


def _parse_uuid(name: str) -> UUID:
    value = _require_env(name)
    try:
        return UUID(value)
    except ValueError as exc:
        raise RuntimeError(
            f"Environment variable {name} must be a valid UUID, got: {value!r}."
        ) from exc


def _parse_optional_uuid(name: str) -> UUID | None:
    value = _optional_env(name)
    if value is None:
        return None
    try:
        return UUID(value)
    except ValueError as exc:
        raise RuntimeError(
            f"Environment variable {name} must be a valid UUID, got: {value!r}."
        ) from exc


def _parse_url(name: str) -> str:
    value = _require_env(name)
    parsed = urlparse(value)
    if not parsed.scheme or not parsed.netloc:
        raise RuntimeError(
            f"Environment variable {name} must be a full URL, got: {value!r}."
        )
    return value


@dataclass(frozen=True)
class Settings:
    bot_id: UUID
    botx_api_url: str
    bot_secret_key: str
    default_chat_id: UUID | None
    zabbix_webhook_token: str | None


settings = Settings(
    bot_id=_parse_uuid("BOT_ID"),
    botx_api_url=_parse_url("BOTX_API_URL"),
    bot_secret_key=_require_env("BOT_SECRET_KEY"),
    default_chat_id=_parse_optional_uuid("EXPRESS_DEFAULT_CHAT_ID"),
    zabbix_webhook_token=_optional_env("ZABBIX_WEBHOOK_TOKEN"),
)

