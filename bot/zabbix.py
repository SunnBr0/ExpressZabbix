import re
from dataclasses import dataclass
from uuid import UUID

SeverityName = str

ALARM_LABEL = "ОЛЯРМ"
BROADCAST_TARGETS = {"*", "all", "broadcast", "everyone", "все"}

SEVERITY_BY_NUMBER: dict[str, SeverityName] = {
    "0": "Not classified",
    "1": "Information",
    "2": "Warning",
    "3": "Average",
    "4": "High",
    "5": "Disaster",
}


@dataclass(frozen=True)
class ChatTargets:
    chat_ids: tuple[UUID, ...] = ()
    broadcast_all: bool = False


def _normalize_key(key: object) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(key).lower()).strip("_")


def _payload_index(payload: dict[str, object]) -> dict[str, object]:
    return {_normalize_key(key): value for key, value in payload.items()}


def _looks_like_unexpanded_macro(value: str) -> bool:
    return value.startswith("{") and value.endswith("}") and "." in value


def _clean(value: object) -> str | None:
    if value is None:
        return None

    text = str(value).strip()
    if not text:
        return text
    if _looks_like_unexpanded_macro(text):
        return None
    return text


def _first(payload: dict[str, object], *names: str) -> str | None:
    indexed = _payload_index(payload)
    for name in names:
        if name in payload:
            value = _clean(payload[name])
            if value:
                return value

        value = _clean(indexed.get(_normalize_key(name)))
        if value:
            return value

    return None


def _strip_subject_prefix(value: str) -> str:
    if ":" not in value:
        return value

    prefix, rest = value.split(":", 1)
    normalized_prefix = prefix.strip().lower()
    known_prefixes = (
        "problem",
        "resolved",
        "ok",
        "recovery",
        "проблема",
        "решено",
        "восстановлено",
    )
    if normalized_prefix.startswith(known_prefixes):
        return rest.strip()

    return value


def _event_title(payload: dict[str, object]) -> str:
    title = _first(
        payload,
        "event_name",
        "problem_name",
        "trigger_name",
        "alert_subject",
        "subject",
    )
    if not title:
        return "Zabbix event"
    return _strip_subject_prefix(title)


def _event_opdata(payload: dict[str, object]) -> str | None:
    return _first(payload, "event_opdata", "opdata", "trigger_opdata")


def _event_host(payload: dict[str, object]) -> str | None:
    return _first(payload, "host_name", "host", "host_host", "host_name1")


def _event_severity(payload: dict[str, object]) -> str | None:
    raw = _first(
        payload,
        "event_severity",
        "severity",
        "trigger_severity",
        "event_nseverity",
        "priority",
    )
    if not raw:
        return None

    return SEVERITY_BY_NUMBER.get(raw, raw)


def _event_duration(payload: dict[str, object]) -> str | None:
    return _first(payload, "event_duration", "duration", "alert_duration")


def _is_resolved(payload: dict[str, object]) -> bool:
    event_value = _first(payload, "event_value", "value")
    if event_value is not None:
        normalized = event_value.strip().lower()
        if normalized in {"0", "ok", "resolved", "recovery"}:
            return True
        if normalized in {"1", "problem"}:
            return False

    recovery_time = _first(payload, "event_recovery_time", "recovery_time")
    if recovery_time and recovery_time not in {"0", "00:00:00"}:
        return True

    subject = _first(payload, "alert_subject", "subject") or ""
    lowered_subject = subject.lower()
    return lowered_subject.startswith(("resolved", "ok", "recovery", "решено"))


def _append_opdata(title: str, opdata: str | None) -> str:
    if not opdata:
        return title
    if opdata in title:
        return title
    return f"{title} - {opdata}"


def format_zabbix_message(payload: dict[str, object]) -> str:
    is_resolved = _is_resolved(payload)
    title = _event_title(payload)

    if is_resolved:
        duration = _event_duration(payload)
        if duration:
            first_line = f"✅✅✅Решено за {duration}: {title}"
        else:
            first_line = f"✅✅✅Решено: {title}"
    else:
        first_line = f"🆘🆘🆘{ALARM_LABEL}: {_append_opdata(title, _event_opdata(payload))}"

    lines = [first_line]

    host = _event_host(payload)
    if host:
        lines.append(f"Хост: {host}")

    severity = _event_severity(payload)
    if severity:
        lines.append(f"Приоритет: {severity}")

    return "\n".join(lines)


def _is_broadcast_target(value: str) -> bool:
    return value.strip().lower() in BROADCAST_TARGETS


def _split_chat_ids(raw_chat_ids: str) -> list[str]:
    return [
        item.strip()
        for item in raw_chat_ids.replace(";", ",").split(",")
        if item.strip()
    ]


def resolve_chat_targets(
    payload: dict[str, object],
) -> ChatTargets:
    raw_chat_id = _first(
        payload,
        "chat_id",
        "to",
        "send_to",
        "alert_sendto",
        "alert.sendto",
    )
    if raw_chat_id:
        raw_chat_ids = _split_chat_ids(raw_chat_id)
        if len(raw_chat_ids) == 1 and _is_broadcast_target(raw_chat_ids[0]):
            return ChatTargets(broadcast_all=True)

        if any(_is_broadcast_target(value) for value in raw_chat_ids):
            raise ValueError("Broadcast target can't be mixed with concrete chat ids.")
    else:
        raise ValueError(
            "Target chat is not configured. Send chat_id/to/send_to in "
            "the Zabbix payload."
        )

    chat_ids: list[UUID] = []
    try:
        for value in raw_chat_ids:
            chat_id = UUID(value)
            if chat_id not in chat_ids:
                chat_ids.append(chat_id)
    except ValueError as exc:
        raise ValueError(
            f"Target chat id must be a UUID, got: {raw_chat_id!r}."
        ) from exc

    return ChatTargets(chat_ids=tuple(chat_ids))


def resolve_chat_id(
    payload: dict[str, object],
) -> UUID:
    targets = resolve_chat_targets(payload)
    if targets.broadcast_all:
        raise ValueError("Broadcast target cannot be resolved to a single chat id.")
    return targets.chat_ids[0]
