import json
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from uuid import UUID

REGISTRY_PATH = Path("data/express_chats.json")
_lock = Lock()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _load_unlocked() -> dict[str, dict[str, object]]:
    if not REGISTRY_PATH.exists():
        return {}

    payload = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        return {}

    chats = payload.get("chats") or {}
    if not isinstance(chats, dict):
        return {}

    return {
        str(chat_id): chat
        for chat_id, chat in chats.items()
        if isinstance(chat, dict)
    }


def _save_unlocked(chats: dict[str, dict[str, object]]) -> None:
    REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)
    REGISTRY_PATH.write_text(
        json.dumps({"chats": chats}, ensure_ascii=False, indent=2, sort_keys=True),
        encoding="utf-8",
    )


def register_chat(chat_id: UUID, name: str | None = None) -> None:
    now = _now()
    key = str(chat_id)

    with _lock:
        chats = _load_unlocked()
        chat = chats.get(key, {})
        chat.setdefault("first_seen_at", now)
        chat["last_seen_at"] = now
        if name:
            chat["name"] = name
        chats[key] = chat
        _save_unlocked(chats)


def list_registered_chat_ids() -> tuple[UUID, ...]:
    with _lock:
        chats = _load_unlocked()

    chat_ids: list[UUID] = []
    for raw_chat_id in chats:
        try:
            chat_ids.append(UUID(raw_chat_id))
        except ValueError:
            continue

    return tuple(chat_ids)


def list_registered_chats() -> list[dict[str, object]]:
    with _lock:
        chats = _load_unlocked()

    return [
        {"chat_id": chat_id, **chat}
        for chat_id, chat in sorted(chats.items())
    ]
