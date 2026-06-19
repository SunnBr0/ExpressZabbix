var Express = {
    params: {},
    HTTPProxy: '',

    setParams: function (params) {
        if (typeof params !== 'object' || params === null) {
            throw 'Parameters are not an object.';
        }

        Express.params = params;

        if (typeof Express.params.express_url === 'string' && Express.params.express_url !== '') {
            Express.params.express_url = Express.params.express_url.trim();
            if (Express.params.express_url.charAt(Express.params.express_url.length - 1) !== '/') {
                Express.params.express_url += '/';
            }
        }
    },

    setProxy: function (HTTPProxy) {
        Express.HTTPProxy = HTTPProxy || '';
    },

    isEmpty: function (value) {
        return value === null || typeof value === 'undefined' || String(value).trim() === '';
    },

    isUnexpandedMacro: function (value) {
        var text = String(value).trim();
        return text.charAt(0) === '{' && text.charAt(text.length - 1) === '}' && text.indexOf('.') !== -1;
    },

    get: function (name) {
        if (Express.isEmpty(Express.params[name])) {
            return '';
        }

        if (Express.isUnexpandedMacro(Express.params[name])) {
            return '';
        }

        return String(Express.params[name]).trim();
    },

    require: function (name) {
        var value = Express.get(name);

        if (value === '') {
            throw 'Parameter "' + name + '" can\'t be empty.';
        }

        return value;
    },

    requestToken: function () {
        var request = new HttpRequest(),
            url,
            response,
            parsed;

        if (Express.get('express_token') !== '') {
            return Express.get('express_token');
        }

        url = Express.require('express_url') + 'api/v2/botx/bots/' +
            encodeURIComponent(Express.require('express_bot_id')) +
            '/token?signature=' +
            encodeURIComponent(Express.require('express_signature'));

        Zabbix.log(4, '[ Express Webhook ] Requesting bot token: ' + url);

        response = request.get(url);

        Zabbix.log(4, '[ Express Webhook ] Token response with status code ' +
            request.getStatus() + '\n' + response);

        if (request.getStatus() < 200 || request.getStatus() >= 300) {
            if (request.getStatus() === 404 && response.indexOf('bot_not_found') !== -1) {
                throw 'Token request failed: bot was not found by express_bot_id. ' +
                    'Use a ready express_token from an existing Express media type, ' +
                    'or check express_url and express_bot_id.';
            }
            throw 'Token request failed with status code ' + request.getStatus() + ': ' + response;
        }

        try {
            parsed = JSON.parse(response);
        }
        catch (error) {
            throw 'Token response is not JSON: ' + response;
        }

        if (parsed.status !== 'ok' || typeof parsed.result === 'undefined') {
            throw 'Token response is not ok: ' + response;
        }

        return parsed.result;
    },

    request: function (path, data) {
        var request = new HttpRequest(),
            url = Express.require('express_url') + path,
            response,
            parsed = {};

        request.addHeader('Content-Type: application/json');
        request.addHeader('Authorization: Bearer ' + Express.requestToken());

        if (Express.HTTPProxy !== '') {
            request.setProxy(Express.HTTPProxy);
        }

        Zabbix.log(4, '[ Express Webhook ] Sending request: ' + url + '\n' + JSON.stringify(data));

        response = request.post(url, JSON.stringify(data));

        Zabbix.log(4, '[ Express Webhook ] Received response with status code ' +
            request.getStatus() + '\n' + response);

        if (request.getStatus() < 200 || request.getStatus() >= 300) {
            throw 'Request failed with status code ' + request.getStatus() + ': ' + response;
        }

        if (response !== null && response !== '') {
            try {
                parsed = JSON.parse(response);
            }
            catch (error) {
                Zabbix.log(4, '[ Express Webhook ] Response is not JSON: ' + response);
            }
        }

        if (typeof parsed.status !== 'undefined' && parsed.status !== 'ok') {
            throw 'Express returned non-ok status: ' + response;
        }

        return parsed;
    },

    appendOpdata: function (title, opdata) {
        if (opdata === '') {
            return title;
        }

        if (title.indexOf(opdata) !== -1) {
            return title;
        }

        return title + ' - ' + opdata;
    },

    isResolved: function () {
        return Express.get('event_source') === '0' && Express.get('event_value') === '0';
    },

    isUpdate: function () {
        return Express.get('event_source') === '0' && Express.get('event_update_status') === '1';
    },

    formatMessage: function () {
        var eventName = Express.get('event_name') || Express.get('alert_subject') || 'Zabbix event',
            opdata = Express.get('event_opdata'),
            host = Express.get('host_name'),
            severity = Express.get('event_severity'),
            duration = Express.get('event_duration'),
            lines = [],
            firstLine;

        if (Express.isResolved()) {
            firstLine = '✅✅✅Решено';
            if (duration !== '') {
                firstLine += ' за ' + duration;
            }
            firstLine += ': ' + eventName;
        }
        else if (Express.isUpdate()) {
            firstLine = 'ℹ️ℹ️ℹ️Обновлено: ' + Express.appendOpdata(eventName, opdata);
        }
        else {
            firstLine = '🆘🆘🆘ОЛЯРМ: ' + Express.appendOpdata(eventName, opdata);
        }

        lines.push(firstLine);

        if (host !== '') {
            lines.push('Хост: ' + host);
        }

        if (severity !== '') {
            lines.push('Приоритет: ' + severity);
        }

        return lines.join('\n');
    },

    sendMessage: function () {
        var body = Express.formatMessage();

        Express.request('api/v4/botx/notifications/direct', {
                group_chat_id: Express.require('express_send_to'),
                notification: {
                    status: 'ok',
                    body: body
                }
            });

        return 'OK';
    }
};

try {
    var params = JSON.parse(value);

    Express.setParams(params);
    Express.setProxy(params.HTTPProxy);

    Express.require('express_url');
    Express.require('express_send_to');

    if (Express.get('express_token') === '') {
        Express.require('express_bot_id');
        Express.require('express_signature');
    }

    if (['0', '1', '2', '3'].indexOf(Express.get('event_source')) === -1) {
        throw 'Incorrect "event_source" parameter given: ' + Express.get('event_source') + '. Must be 0-3.';
    }

    if (Express.get('event_source') === '0' && ['0', '1'].indexOf(Express.get('event_value')) === -1) {
        throw 'Incorrect "event_value" parameter given: ' + Express.get('event_value') + '. Must be 0 or 1.';
    }

    if (Express.get('event_source') === '0' && ['0', '1'].indexOf(Express.get('event_update_status')) === -1) {
        throw 'Incorrect "event_update_status" parameter given: ' + Express.get('event_update_status') + '. Must be 0 or 1.';
    }

    return Express.sendMessage();
}
catch (error) {
    Zabbix.log(3, '[ Express Webhook ] ERROR: ' + error);
    throw 'Sending failed: ' + error;
}
