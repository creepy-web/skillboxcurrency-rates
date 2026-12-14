from unittest.mock import MagicMock, patch

import pytest

from main import CurrencyConverterApp


def make_app():
    """Создаёт подставной объект приложения без окна tkinter."""
    app = MagicMock()
    app.loan_var.get.return_value = "1000000"
    app.loan_time_var.get.return_value = "12"
    app.annual_interest_var.get.return_value = "12"
    app.target_var.get.return_value = "USD"
    app.monthly_payment = None
    return app


# calculate_loan


def test_calculate_loan_success():
    app = make_app()
    CurrencyConverterApp.calculate_loan(app)
    # Ожидаемый платёж для 1 000 000 ₽ на 12 месяцев под 12% годовых: около 88 848.7 ₽
    assert app.monthly_payment == pytest.approx(88848.7, abs=0.5)
    app.log.assert_called_with("Кредит рассчитан")


def test_calculate_loan_invalid_loan_amount():
    app = make_app()
    app.loan_var.get.return_value = "0"
    CurrencyConverterApp.calculate_loan(app)
    assert app.monthly_payment is None
    app.log.assert_called_with("Сумма кредита должна быть больше 0")


def test_calculate_loan_non_numeric_input():
    app = make_app()
    app.loan_var.get.return_value = "abc"
    CurrencyConverterApp.calculate_loan(app)
    assert app.monthly_payment is None
    app.log.assert_called_with("Ошибка: введите числа в поля ввода")


# convert


def test_convert_success():
    app = make_app()
    app.monthly_payment = 90000.0
    with patch("main.get_saved_rate", return_value=90.0):
        CurrencyConverterApp.convert(app)
    text = app.result_label.config.call_args.kwargs["text"]
    assert "1 000.00 USD" in text


def test_convert_none_rate():
    app = make_app()
    app.monthly_payment = 90000.0
    with patch("main.get_saved_rate", return_value=None):
        CurrencyConverterApp.convert(app)
    app.log.assert_called_with("Курс USD не найден, обновите курсы")


def test_convert_exception():
    app = make_app()
    app.monthly_payment = 90000.0
    with patch("main.get_saved_rate", side_effect=Exception("сбой")):
        CurrencyConverterApp.convert(app)
    app.log.assert_called_with("Ошибка конвертации: сбой")


# update_db


def test_update_db_success():
    app = make_app()
    app.target_var.get.return_value = ""
    rates = {"RUB": 1.0, "USD": 90.0, "EUR": 98.0}
    with patch("main.fetch_rates", return_value=rates), patch("main.save_rate") as save:
        CurrencyConverterApp.update_db(app)
    assert save.call_count == 3
    app.target_entry.__setitem__.assert_called_with("values", ["USD", "EUR"])
    app.target_var.set.assert_called_with("USD")


def test_update_db_empty_rates():
    app = make_app()
    with patch("main.fetch_rates", return_value={}), patch("main.save_rate") as save:
        CurrencyConverterApp.update_db(app)
    save.assert_not_called()
    app.log.assert_called_with("Не удалось получить курсы валют")
