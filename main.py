import asyncio
import logging
import secrets
from http import HTTPStatus
from uuid import UUID

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pybotx import build_command_accepted_response

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

from bot.core import bot
from bot.chat_registry import list_registered_chat_ids
from bot.settings import settings
from bot.zabbix import format_zabbix_message, resolve_chat_targets

app = FastAPI(title="Express Zabbix Bot")


@app.on_event("startup")
async def startup() -> None:
    await bot.startup()


@app.on_event("shutdown")
async def shutdown() -> None:
    await bot.shutdown()


@app.get("/health")
async def health_handler() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/command")
async def command_handler(request: Request) -> JSONResponse:
    bot.async_execute_raw_bot_command(
        await request.json(),
        request_headers=request.headers,
    )
    return JSONResponse(
        build_command_accepted_response(),
        status_code=HTTPStatus.ACCEPTED,
    )


@app.get("/status")
async def status_handler(request: Request) -> JSONResponse:
    status = await bot.raw_get_status(
        dict(request.query_params),
        request_headers=request.headers,
    )
    return JSONResponse(status)


@app.post("/notification/callback")
async def callback_handler(request: Request) -> JSONResponse:
    await bot.set_raw_botx_method_result(
        await request.json(),
        verify_request=False,
    )
    return JSONResponse(
        build_command_accepted_response(),
        status_code=HTTPStatus.ACCEPTED,
    )


def _verify_zabbix_token(request: Request, payload: dict[str, object]) -> None:
    expected_token = settings.zabbix_webhook_token
    if not expected_token:
        return

    received_token = (
        request.headers.get("x-zabbix-webhook-token")
        or str(payload.get("token") or payload.get("webhook_token") or "")
    )
    if not secrets.compare_digest(expected_token, received_token):
        raise HTTPException(
            status_code=HTTPStatus.UNAUTHORIZED,
            detail="Invalid Zabbix webhook token.",
        )


async def _send_zabbix_message(chat_id: UUID, message: str) -> object:
    return await bot.send_message(
        bot_id=settings.bot_id,
        chat_id=chat_id,
        body=message,
        wait_callback=False,
        markup_auto_adjust=True,
        send_push=True,
    )


async def _send_zabbix_message_safely(
    chat_id: UUID,
    message: str,
) -> tuple[UUID, object | Exception]:
    try:
        sync_id = await _send_zabbix_message(chat_id, message)
    except Exception as exc:
        return chat_id, exc
    return chat_id, sync_id


@app.post("/zabbix")
async def zabbix_handler(request: Request) -> JSONResponse:
    payload = await request.json()
    if not isinstance(payload, dict):
        raise HTTPException(
            status_code=HTTPStatus.BAD_REQUEST,
            detail="Zabbix payload must be a JSON object.",
        )

    _verify_zabbix_token(request, payload)

    try:
        targets = resolve_chat_targets(payload)
    except ValueError as exc:
        raise HTTPException(status_code=HTTPStatus.BAD_REQUEST, detail=str(exc)) from exc

    message = format_zabbix_message(payload)
    if targets.broadcast_all:
        chat_ids = list_registered_chat_ids()
    else:
        chat_ids = targets.chat_ids

    if not chat_ids:
        raise HTTPException(
            status_code=HTTPStatus.BAD_REQUEST,
            detail="No target Express chats were found.",
        )

    logger.info(
        "Sending Zabbix alert to %s Express chat(s): %s",
        len(chat_ids),
        ", ".join(str(chat_id) for chat_id in chat_ids),
    )

    results = await asyncio.gather(
        *(
            _send_zabbix_message_safely(chat_id, message)
            for chat_id in chat_ids
        )
    )

    sync_ids: list[dict[str, str]] = []
    failures: list[dict[str, str]] = []
    for chat_id, result in results:
        if isinstance(result, Exception):
            logger.error(
                "Failed to send Zabbix alert to Express chat %s: %s",
                chat_id,
                result,
            )
            failures.append({"chat_id": str(chat_id), "error": str(result)})
        else:
            sync_ids.append({"chat_id": str(chat_id), "sync_id": str(result)})

    if failures and not sync_ids:
        raise HTTPException(
            status_code=HTTPStatus.BAD_GATEWAY,
            detail={
                "message": "Failed to send Zabbix alert to all target Express chats.",
                "failures": failures,
            },
        )

    response: dict[str, object] = {
        "status": "partial" if failures else "ok",
        "broadcast": targets.broadcast_all,
        "sent": len(sync_ids),
        "failed": len(failures),
        "sync_ids": sync_ids,
    }
    if failures:
        response["failures"] = failures
    if len(sync_ids) == 1:
        response["sync_id"] = sync_ids[0]["sync_id"]

    return JSONResponse(response)


@app.post("/zabbix/preview")
async def zabbix_preview_handler(request: Request) -> dict[str, str]:
    payload = await request.json()
    if not isinstance(payload, dict):
        raise HTTPException(
            status_code=HTTPStatus.BAD_REQUEST,
            detail="Zabbix payload must be a JSON object.",
        )
    return {"message": format_zabbix_message(payload)}
