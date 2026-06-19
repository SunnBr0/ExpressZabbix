import logging
import secrets
from http import HTTPStatus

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
from bot.settings import settings
from bot.zabbix import format_zabbix_message, resolve_chat_id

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
        chat_id = resolve_chat_id(payload, settings.default_chat_id)
    except ValueError as exc:
        raise HTTPException(status_code=HTTPStatus.BAD_REQUEST, detail=str(exc)) from exc

    message = format_zabbix_message(payload)
    logger.info("Sending Zabbix alert to Express chat %s", chat_id)

    sync_id = await bot.send_message(
        bot_id=settings.bot_id,
        chat_id=chat_id,
        body=message,
        wait_callback=False,
        markup_auto_adjust=True,
        send_push=True,
    )

    return JSONResponse({"status": "ok", "sync_id": str(sync_id)})


@app.post("/zabbix/preview")
async def zabbix_preview_handler(request: Request) -> dict[str, str]:
    payload = await request.json()
    if not isinstance(payload, dict):
        raise HTTPException(
            status_code=HTTPStatus.BAD_REQUEST,
            detail="Zabbix payload must be a JSON object.",
        )
    return {"message": format_zabbix_message(payload)}

