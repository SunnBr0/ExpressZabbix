#!/usr/bin/env python3
import json
import os
import base64
import hashlib
import hmac
import secrets
import sys
import time
import urllib.error
import urllib.request
from urllib.parse import urlparse


def env(name: str, default: str | None = None) -> str:
    value = os.getenv(name, default)
    if value is None or not value.strip():
        raise SystemExit(f"Set {name} environment variable.")
    return value.strip()


def base64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def build_botx_jwt(bot_id: str, bot_host: str, secret_key: str) -> str:
    issued_at = int(time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "iss": bot_id,
        "aud": bot_host,
        "exp": issued_at + 60,
        "nbf": issued_at,
        "jti": secrets.token_hex(12),
        "iat": issued_at,
        "version": 2,
    }

    signing_input = ".".join(
        (
            base64url(json.dumps(header, separators=(",", ":")).encode("utf-8")),
            base64url(json.dumps(payload, separators=(",", ":")).encode("utf-8")),
        )
    )
    signature = hmac.new(
        secret_key.encode("utf-8"),
        signing_input.encode("ascii"),
        hashlib.sha256,
    ).digest()

    return f"{signing_input}.{base64url(signature)}"


def main() -> int:
    base_url = env("EXPRESS_URL", "https://express.peremena.ru").rstrip("/")
    parsed_url = urlparse(base_url)
    if not parsed_url.hostname:
        raise SystemExit("EXPRESS_URL must be a full URL, for example https://express.peremena.ru.")

    raw_token = os.getenv("EXPRESS_TOKEN", "").strip()
    bot_id = os.getenv("BOT_ID", "").strip()
    bot_secret_key = os.getenv("BOT_SECRET_KEY", "").strip()
    if bot_id and bot_secret_key:
        token = build_botx_jwt(
            bot_id=bot_id,
            bot_host=parsed_url.hostname,
            secret_key=bot_secret_key,
        )
    elif raw_token:
        token = raw_token
    else:
        raise SystemExit(
            "Set BOT_ID and BOT_SECRET_KEY environment variables. "
            "EXPRESS_TOKEN is also supported for legacy static tokens."
        )

    chat_filter = os.getenv("EXPRESS_CHAT_FILTER", "").strip().lower()

    request = urllib.request.Request(
        f"{base_url}/api/v3/botx/chats/list",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        method="GET",
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            raw_body = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        print(f"HTTP {exc.code}: {body}", file=sys.stderr)
        return 1
    except urllib.error.URLError as exc:
        print(f"Request failed: {exc}", file=sys.stderr)
        return 1

    payload = json.loads(raw_body)
    if payload.get("status") != "ok":
        print(json.dumps(payload, ensure_ascii=False, indent=2), file=sys.stderr)
        return 1

    chats = payload.get("result") or []
    for chat in chats:
        name = str(chat.get("name") or "")
        chat_id = chat.get("group_chat_id")
        chat_type = chat.get("chat_type")

        if chat_filter and chat_filter not in name.lower():
            continue

        print(f"{name}\t{chat_id}\t{chat_type}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
