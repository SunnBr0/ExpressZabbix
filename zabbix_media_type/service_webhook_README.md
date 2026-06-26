# Zabbix -> ExpressZabbix Service

Это новый вариант без старого `express_token`.

Схема:

```text
Zabbix Webhook -> ExpressZabbix service /zabbix -> Express BotX API
```

Zabbix знает только адрес вашего сервиса и `ZABBIX_WEBHOOK_TOKEN`. Секретный ключ бота хранится в `.env` сервиса.

## 1. Запустить сервис

На сервере, который видит `https://express.peremena.ru`:

```bash
cd /home/vvoronov/Projects/ExpressZabbix
cp .env.example .env
```

В `.env`:

```env
BOT_ID=823bf79b-e0bd-57d3-8c26-69f5fe72918b
BOTX_API_URL=https://express.peremena.ru
BOT_SECRET_KEY=секретный_ключ_бота
ZABBIX_WEBHOOK_TOKEN=любой_длинный_секрет_для_zabbix
PORT_OUT=8110
```

Запуск:

```bash
docker compose up -d --build
curl http://localhost:8110/health
```

Снаружи Zabbix должен видеть URL вида:

```text
http://zabbix-bot-host:8110/zabbix
```

или через nginx/https:

```text
https://zabbix-bot-host.example.com/zabbix
```

## 2. Zabbix Media Type

Создайте media type:

```text
Имя: Express.ms Custom
Тип: Webhook
```

В поле `Скрипт` вставьте содержимое:

```text
zabbix_media_type/service_webhook.js
```

Параметры:

| Имя | Значение |
| --- | --- |
| `endpoint` | `http://zabbix-bot-host:8110/zabbix` |
| `token` | значение `ZABBIX_WEBHOOK_TOKEN` из `.env` |
| `to` | `{ALERT.SENDTO}` |
| `alert_subject` | `{ALERT.SUBJECT}` |
| `message` | `{ALERT.MESSAGE}` |
| `event_source` | `{EVENT.SOURCE}` |
| `event_update_status` | `{EVENT.UPDATE.STATUS}` |
| `event_value` | `{EVENT.VALUE}` |
| `event_name` | `{EVENT.NAME}` |
| `event_opdata` | `{EVENT.OPDATA}` |
| `event_duration` | `{EVENT.DURATION}` |
| `event_recovery_time` | `{EVENT.RECOVERY.TIME}` |
| `event_severity` | `{EVENT.SEVERITY}` |
| `event_nseverity` | `{EVENT.NSEVERITY}` |
| `host_name` | `{HOST.NAME}` |
| `HTTPProxy` | пусто |

## Отправка всем чатам бота

Чтобы не указывать конкретный UUID чата, поставьте у пользователя Zabbix в `Send to / Отправлять на`:

```text
broadcast
```

Параметр `to` в media type должен остаться `{ALERT.SENDTO}`. Сервис получит слово `broadcast`, возьмет чаты из локального реестра `data/express_chats.json` и отправит алерт каждому из них.

Чтобы чат попал в broadcast, в нем нужно один раз написать боту `/start` или `/chat_id`.

Посмотреть зарегистрированные чаты:

```bash
python3 scripts/list_express_chats.py
```

## 3. Test

В окне теста Zabbix макросы могут не раскрываться. Для теста руками поставьте:

```text
endpoint              http://zabbix-bot-host:8110/zabbix
token                 значение ZABBIX_WEBHOOK_TOKEN
to                    UUID чата Express или broadcast
event_source          0
event_update_status   0
event_value           1
event_name            Test alert from Zabbix
event_opdata          Used space > 95%
event_severity        High
event_duration        9m 36s
host_name             test-host
```

Если ответ `401 Invalid Zabbix webhook token`, не совпадает `token`.

Если ответ `400 Target chat id must be a UUID`, в `to` не UUID чата.

Если ответ `400 No target Express chats were found`, в локальном реестре еще нет чатов для broadcast.

Если ответ `500` или ошибка BotX, смотрите логи сервиса:

```bash
docker logs -f express_zabbix_bot
```
