#!/usr/bin/env python3
import base64
import hashlib
import hmac
import os


def env(name: str) -> str:
    value = os.getenv(name)
    if value is None or not value.strip():
        raise SystemExit(f"Set {name} environment variable.")
    return value.strip()


bot_id = env("BOT_ID")
secret_key = env("BOT_SECRET_KEY")

signature = hmac.new(
    key=secret_key.encode("utf-8"),
    msg=bot_id.encode("utf-8"),
    digestmod=hashlib.sha256,
).digest()

print(base64.b16encode(signature).decode("ascii"))

