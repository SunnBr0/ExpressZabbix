# Express Zabbix

В проекте есть два варианта интеграции:

1. `zabbix_media_type/service_webhook.js` - новый Zabbix Webhook, который отправляет JSON в наш сервис `/zabbix`; сервис уже пишет в Express через `pybotx`. Это основной вариант без старого `express_token`.
2. `zabbix_media_type/express_webhook.js` - прямой Zabbix -> Express webhook, если есть готовый Bearer-токен Express.

## Новый Zabbix Webhook Через Сервис

Готовый скрипт лежит тут:

```text
zabbix_media_type/service_webhook.js
```

Инструкция:

```text
zabbix_media_type/service_webhook_README.md
```

Сообщение будет таким:

```text
🆘🆘🆘ОЛЯРМ: /: Disk space is critically low (used > 95%) - Space used: 263.53 GB of 292.26 GB (95.02 %)
Хост: BZ-bytzapt-1c-pg
Приоритет: Disaster
```

или recovery:

```text
✅✅✅Решено за 9m 36s: NetBox has been restarted (uptime < 10m)
Хост: NetBox
Приоритет: High
```

## FastAPI Bot

Этот вариант оставлен как альтернатива, если Zabbix должен слать JSON на ваш сервис, а сервис уже отправляет в Express.

### Запуск

1. Скопируйте настройки:

```bash
cp .env.example .env
```

2. Заполните `.env`:

```env
BOT_ID=uuid-бота-в-express
BOTX_API_URL=https://botx-api.example.com
BOT_SECRET_KEY=secret-бота
ZABBIX_WEBHOOK_TOKEN=длинный-секрет-для-zabbix
PORT_OUT=8110
```

UUID чата или `broadcast` указывается в Zabbix в поле `Send to / Отправлять на`.

### Как отправлять всем, у кого есть бот

В сервисном варианте Zabbix не обязан знать UUID каждого чата. Поставьте у пользователя Zabbix в поле `Send to / Отправлять на`:

```text
broadcast
```

Тогда `/zabbix` возьмет чаты из локального реестра `data/express_chats.json` и отправит алерт каждому из них.

Чтобы чат попал в broadcast, в нем нужно один раз написать боту `/start` или `/chat_id`.

Посмотреть зарегистрированные чаты:

```bash
python3 scripts/list_express_chats.py
```

3. Запустите:

```bash
docker compose up -d --build
```

Проверка:

```bash
curl http://localhost:8110/health
```

### Как получить Chat ID Express

1. Добавьте бота в нужный чат Express.
2. Напишите боту команду:

```text
/chat_id
```

3. Скопируйте UUID из ответа `Chat ID: ...`.

Этот UUID можно положить в поле `Отправлять на` у пользователя Zabbix. Для рассылки всем вместо UUID используйте `broadcast`.

### Подключение в Zabbix

Создайте media type:

1. `Administration -> Media types -> Create media type`.
2. Type: `Webhook`.
3. Name: например `Express.ms Zabbix Bot`.
4. Добавьте параметры:

| Name | Value |
| --- | --- |
| `endpoint` | `https://your-bot-host.example.com/zabbix` |
| `token` | `ваш ZABBIX_WEBHOOK_TOKEN` |
| `to` | `{ALERT.SENDTO}` |
| `subject` | `{ALERT.SUBJECT}` |
| `message` | `{ALERT.MESSAGE}` |
| `event_id` | `{EVENT.ID}` |
| `event_value` | `{EVENT.VALUE}` |
| `event_name` | `{EVENT.NAME}` |
| `event_duration` | `{EVENT.DURATION}` |
| `event_recovery_time` | `{EVENT.RECOVERY.TIME}` |
| `event_severity` | `{EVENT.SEVERITY}` |
| `event_nseverity` | `{EVENT.NSEVERITY}` |
| `event_opdata` | `{EVENT.OPDATA}` |
| `host_name` | `{HOST.NAME}` |

Webhook script:

```javascript
try {
    var params = JSON.parse(value);
    var request = new HttpRequest();

    request.addHeader('Content-Type: application/json');
    request.addHeader('X-Zabbix-Webhook-Token: ' + params.token);

    var response = request.post(params.endpoint, JSON.stringify(params));
    var status = request.getStatus();

    if (status < 200 || status >= 300) {
        throw 'HTTP ' + status + ': ' + response;
    }

    return response;
}
catch (error) {
    throw 'Express webhook failed: ' + error;
}
```

Дальше:

1. У пользователя Zabbix откройте `Media`.
2. Type: `Express.ms Zabbix Bot`.
3. `Send to / Отправлять на`: UUID чата Express или `broadcast` для отправки всем чатам бота.
4. Severity отметьте как на вашем скриншоте.
5. В Actions используйте этот media type для problem и recovery operations.

### Быстрый preview без отправки в Express

```bash
curl -s http://localhost:8110/zabbix/preview \
  -H 'Content-Type: application/json' \
  -d '{
    "event_value": "1",
    "event_name": "/: Disk space is critically low (used > 95%)",
    "event_opdata": "Space used: 263.53 GB of 292.26 GB (95.02 %)",
    "host_name": "BZ-bytzapt-1c-pg",
    "event_severity": "Disaster"
  }'
```


curl http://10.10.36.35:8005/health
