from pybotx import Bot, HandlerCollector, IncomingMessage

from bot.chat_registry import register_chat

collector = HandlerCollector()


def _chat_name(message: IncomingMessage) -> str | None:
    for attr_name in ("name", "title"):
        value = getattr(message.chat, attr_name, None)
        if value:
            return str(value)
    return None


@collector.command("/start", description="Запуск бота")
async def start_handler(message: IncomingMessage, bot: Bot) -> None:
    register_chat(message.chat.id, _chat_name(message))
    await bot.answer_message(
        "Бот готов принимать оповещения Zabbix.\n"
        "Этот чат добавлен в broadcast-рассылку.\n"
        "Команда /chat_id покажет UUID чата для поля Send to в Zabbix.",
        wait_callback=False,
    )


@collector.command("/chat_id", description="Показать UUID текущего чата")
async def chat_id_handler(message: IncomingMessage, bot: Bot) -> None:
    register_chat(message.chat.id, _chat_name(message))
    await bot.answer_message(
        f"Chat ID: {message.chat.id}",
        wait_callback=False,
    )
