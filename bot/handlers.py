from pybotx import Bot, HandlerCollector, IncomingMessage

collector = HandlerCollector()


@collector.command("/start", description="Запуск бота")
async def start_handler(message: IncomingMessage, bot: Bot) -> None:
    await bot.answer_message(
        "Бот готов принимать оповещения Zabbix.\n"
        "Добавьте его в нужный чат и отправьте /chat_id, "
        "чтобы получить UUID чата для поля Send to в Zabbix.",
        wait_callback=False,
    )


@collector.command("/chat_id", description="Показать UUID текущего чата")
async def chat_id_handler(message: IncomingMessage, bot: Bot) -> None:
    await bot.answer_message(
        f"Chat ID: {message.chat.id}",
        wait_callback=False,
    )

