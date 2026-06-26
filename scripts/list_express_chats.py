#!/usr/bin/env python3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bot.chat_registry import list_registered_chats


def main() -> int:
    chats = list_registered_chats()
    if not chats:
        print("No registered chats yet. Send /start or /chat_id to the bot first.")
        return 0

    for chat in chats:
        name = str(chat.get("name") or "")
        chat_id = chat["chat_id"]
        first_seen_at = str(chat.get("first_seen_at") or "")
        last_seen_at = str(chat.get("last_seen_at") or "")
        print(f"{name}\t{chat_id}\t{first_seen_at}\t{last_seen_at}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
