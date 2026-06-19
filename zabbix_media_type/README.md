# Express.ms Zabbix Webhook

Этот вариант не требует отдельного Python-сервиса. Zabbix сам выполняет JavaScript webhook и отправляет сообщение прямо в Express.

## Media Type

Откройте:

```text
Оповещения -> Типы способов оповещений -> Создать тип способа оповещения
```

Поля:

```text
Имя: Express.ms Custom
Тип: Webhook
```

В поле `Скрипт` вставьте содержимое файла:

```text
zabbix_media_type/express_webhook.js
```

## Параметры

Добавьте параметры ровно с такими именами:

| Имя | Значение |
| --- | --- |
| `express_url` | `https://express.peremena.ru/` |
| `express_token` | готовый Bearer-токен Express; для вашего случая возьмите значение `express_token` из старого media type Express.ms |
| `express_bot_id` | ID бота Express, если `express_token` пустой |
| `express_signature` | signature бота Express, если `express_token` пустой |
| `express_send_to` | `{ALERT.SENDTO}` |
| `alert_subject` | `{ALERT.SUBJECT}` |
| `event_source` | `{EVENT.SOURCE}` |
| `event_update_status` | `{EVENT.UPDATE.STATUS}` |
| `event_value` | `{EVENT.VALUE}` |
| `event_name` | `{EVENT.NAME}` |
| `event_opdata` | `{EVENT.OPDATA}` |
| `event_duration` | `{EVENT.DURATION}` |
| `event_severity` | `{EVENT.SEVERITY}` |
| `host_name` | `{HOST.NAME}` |
| `HTTPProxy` | `{$HTTP_PROXY}` или пусто |

## Пользователь Zabbix

Сначала получите UUID чата Express. Это не `ID` бота и не `Секретный ключ`, а `group_chat_id` чата, куда добавлен бот.

Если у вас уже есть старый media type Express.ms, используйте готовый `express_token` из него. Это не секретный ключ из карточки бота. На старом скриншоте он начинался с `c309...`; именно его надо вставлять в параметр `express_token` нового media type.

В этом варианте параметры `express_bot_id` и `express_signature` можно оставить пустыми.

Проверить token можно так:

```bash
cd /home/vvoronov/Projects/ExpressZabbix
EXPRESS_TOKEN='значение параметра express_token из старого media type' \
python3 scripts/list_express_chats.py
```

Получить список чатов через API:

```bash
cd /home/vvoronov/Projects/ExpressZabbix
BOT_ID='ID бота из карточки Express' \
BOT_SECRET_KEY='Секретный ключ бота из карточки Express' \
python3 scripts/list_express_chats.py
```

Если чатов много, можно отфильтровать по названию:

```bash
BOT_ID='ID бота из карточки Express' \
BOT_SECRET_KEY='Секретный ключ бота из карточки Express' \
EXPRESS_CHAT_FILTER='zabbix' \
python3 scripts/list_express_chats.py
```

`EXPRESS_TOKEN` нужен только если у вас есть отдельный готовый Bearer-токен. Секретный ключ бота напрямую в `EXPRESS_TOKEN` подставлять не нужно: для BotX API из `BOT_ID` и `BOT_SECRET_KEY` формируется JWT.

Альтернативный вариант: можно не использовать `express_token`, а заполнить `express_bot_id` и `express_signature`. Signature вычисляется один раз:

```bash
cd /home/vvoronov/Projects/ExpressZabbix
BOT_ID='ID бота из карточки Express' \
BOT_SECRET_KEY='Секретный ключ бота из карточки Express' \
python3 scripts/build_express_signature.py
```

Результат команды вставьте в параметр `express_signature`.

Если при таком варианте появляется `bot_not_found`, значит этот Express-сервер не выдает токен для указанного `express_bot_id`. Тогда используйте готовый `express_token` из старого media type.

Если команда зависает на SSL handshake timeout, запустите ее с машины, где есть сетевой доступ до `https://express.peremena.ru` (например, с Zabbix-сервера или с рабочим VPN).

В выводе будет:

```text
Название чата    UUID чата    тип чата
```

В карточке пользователя:

```text
Пользователи -> нужный пользователь -> Оповещения -> Добавить
```

Поля:

```text
Тип: Express.ms Custom
Отправлять на: UUID чата Express
Когда активен: 1-7,00:00-24:00
```

`Отправлять на` попадет в `{ALERT.SENDTO}`, а скрипт отправит его как `group_chat_id`.

## Как будет выглядеть сообщение

Problem:

```text
🆘🆘🆘ОЛЯРМ: /: Disk space is critically low (used > 95%) - Space used: 263.53 GB of 292.26 GB (95.02 %)
Хост: BZ-bytzapt-1c-pg
Приоритет: Disaster
```

Recovery:

```text
✅✅✅Решено за 9m 36s: NetBox has been restarted (uptime < 10m)
Хост: NetBox
Приоритет: High
```
