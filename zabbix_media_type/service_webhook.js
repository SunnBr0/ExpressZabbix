try {
    var params = JSON.parse(value),
        request = new HttpRequest(),
        response,
        status;

    if (!params.endpoint || params.endpoint.trim() === '') {
        throw 'Parameter "endpoint" can\'t be empty.';
    }

    if (!params.token || params.token.trim() === '') {
        throw 'Parameter "token" can\'t be empty.';
    }

    request.addHeader('Content-Type: application/json');
    request.addHeader('X-Zabbix-Webhook-Token: ' + params.token);

    if (params.HTTPProxy && params.HTTPProxy.trim() !== '') {
        request.setProxy(params.HTTPProxy);
    }

    Zabbix.log(4, '[ Express Zabbix Bot ] Sending request: ' + params.endpoint +
        '\n' + JSON.stringify(params));

    response = request.post(params.endpoint, JSON.stringify(params));
    status = request.getStatus();

    Zabbix.log(4, '[ Express Zabbix Bot ] Received response with status code ' +
        status + '\n' + response);

    if (status < 200 || status >= 300) {
        throw 'HTTP ' + status + ': ' + response;
    }

    return response;
}
catch (error) {
    Zabbix.log(3, '[ Express Zabbix Bot ] ERROR: ' + error);
    throw 'Sending failed: ' + error;
}

