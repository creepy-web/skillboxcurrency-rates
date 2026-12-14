from unittest.mock import MagicMock, patch

import pytest
import requests

import api


def make_response(data):
    response = MagicMock()
    response.json.return_value = data
    return response


SAMPLE_DATA = {
    "Valute": {
        "USD": {"Value": 90.0, "Nominal": 1},
        "JPY": {"Value": 60.0, "Nominal": 10},
    }
}


def test_fetch_rates_success():
    with patch("api.requests.get", return_value=make_response(SAMPLE_DATA)):
        rates = api.fetch_rates()
    assert rates["RUB"] == 1.0
    assert rates["USD"] == pytest.approx(90.0)
    assert rates["JPY"] == pytest.approx(6.0)


def test_fetch_rates_success_without_success_field():
    data = {"Valute": {"EUR": {"Value": 98.0, "Nominal": 1}}}
    with patch("api.requests.get", return_value=make_response(data)):
        rates = api.fetch_rates()
    assert rates == {"RUB": 1.0, "EUR": 98.0}


def test_fetch_rates_http_error(capsys):
    response = make_response(SAMPLE_DATA)
    response.raise_for_status.side_effect = requests.HTTPError("500")
    with patch("api.requests.get", return_value=response):
        assert api.fetch_rates() == {}
    assert "Ошибка получения курсов" in capsys.readouterr().out


def test_fetch_rates_connection_error(capsys):
    with patch("api.requests.get", side_effect=requests.ConnectionError("нет сети")):
        assert api.fetch_rates() == {}
    assert "Ошибка получения курсов" in capsys.readouterr().out


def test_fetch_rates_timeout_error(capsys):
    with patch("api.requests.get", side_effect=requests.Timeout("таймаут")):
        assert api.fetch_rates() == {}
    assert "Ошибка получения курсов" in capsys.readouterr().out


def test_fetch_rates_empty_valute():
    with patch("api.requests.get", return_value=make_response({"Valute": {}})):
        assert api.fetch_rates() == {"RUB": 1.0}


def test_fetch_rates_malformed_json(capsys):
    response = MagicMock()
    response.json.side_effect = ValueError("неверный JSON")
    with patch("api.requests.get", return_value=response):
        assert api.fetch_rates() == {}
    assert "Ошибка получения курсов" in capsys.readouterr().out


def test_fetch_rates_ssl_error(capsys):
    with patch(
        "api.requests.get", side_effect=requests.exceptions.SSLError("ошибка SSL")
    ):
        assert api.fetch_rates() == {}
    assert "Ошибка получения курсов" in capsys.readouterr().out
