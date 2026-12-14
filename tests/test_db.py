import sqlite3
from unittest.mock import MagicMock, patch

import pytest

import db


@pytest.fixture
def test_db(tmp_path, monkeypatch):
    """Создаёт отдельную тестовую базу во временной папке."""
    path = tmp_path / "test_rates.db"
    monkeypatch.setattr(db, "DB_NAME", str(path))
    db.init_db()
    return path


def read_rows(path):
    with sqlite3.connect(path) as conn:
        return conn.execute(
            "SELECT id, currency, rate, fetched_at FROM rates"
        ).fetchall()


def test_init_db_creates_table(test_db):
    with sqlite3.connect(test_db) as conn:
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
    assert ("rates",) in tables


def test_save_rate_new_record(test_db):
    db.save_rate(1, "USD", 90.5)
    rows = read_rows(test_db)
    assert len(rows) == 1
    assert rows[0][1:3] == ("USD", 90.5)


def test_save_rate_update_existing(test_db):
    db.save_rate(1, "USD", 90.5)
    db.save_rate(1, "EUR", 98.7)
    rows = read_rows(test_db)
    assert len(rows) == 1
    assert rows[0][1:3] == ("EUR", 98.7)


def test_save_rate_date_format(test_db):
    db.save_rate(1, "USD", 90.5)
    fetched_at = read_rows(test_db)[0][3]
    assert len(fetched_at) == 19
    assert fetched_at[4] == "-" and fetched_at[10] == " " and fetched_at[13] == ":"


def test_save_rate_multiple_currencies(test_db):
    db.save_rate(1, "USD", 90.5)
    db.save_rate(2, "EUR", 98.7)
    db.save_rate(3, "JPY", 0.6)
    currencies = sorted(row[1] for row in read_rows(test_db))
    assert currencies == ["EUR", "JPY", "USD"]


@pytest.mark.parametrize("rate", [0.0, 0.0001, 1.0, 999999.99])
def test_save_rate_edge_cases(test_db, rate):
    db.save_rate(1, "USD", rate)
    assert read_rows(test_db)[0][2] == pytest.approx(rate)


def test_save_rate_database_connection_error(capsys):
    with patch(
        "db.sqlite3.connect", side_effect=sqlite3.OperationalError("нет соединения")
    ):
        db.save_rate(1, "USD", 90.5)
    assert "Ошибка сохранения курса" in capsys.readouterr().out


def test_save_rate_commit_error(test_db, capsys):
    mock_conn = MagicMock()
    mock_conn.__enter__.return_value = mock_conn
    mock_conn.__exit__.side_effect = sqlite3.Error("ошибка коммита")
    with patch("db.sqlite3.connect", return_value=mock_conn):
        db.save_rate(1, "USD", 90.5)
    assert "Ошибка сохранения курса" in capsys.readouterr().out


@pytest.mark.parametrize(
    "record_id, currency, rate",
    [(1, "USD", 90.5), (2, "EUR", 98), (3, "JPY", 0.6)],
)
def test_save_rate_parameter_types(test_db, record_id, currency, rate):
    db.save_rate(record_id, currency, rate)
    row = read_rows(test_db)[0]
    assert row[0] == record_id
    assert row[1] == currency
    assert isinstance(row[2], float)


def test_save_rate_sql_injection_protection(test_db):
    malicious = "USD'; DROP TABLE rates; --"
    db.save_rate(1, malicious, 90.5)
    rows = read_rows(test_db)
    assert rows[0][1] == malicious


def test_get_saved_rate_success(test_db):
    db.save_rate(1, "USD", 90.5)
    assert db.get_saved_rate("USD") == pytest.approx(90.5)


def test_get_saved_rate_default_currency(test_db):
    db.save_rate(1, "RUB", 1.0)
    assert db.get_saved_rate("RUB") == 1.0


def test_get_saved_rate_nonexistent_currency(test_db):
    db.save_rate(1, "USD", 90.5)
    assert db.get_saved_rate("XYZ") == 0.0


def test_get_saved_rate_empty_database(test_db):
    assert db.get_saved_rate("USD") == 0.0


def test_get_saved_rate_multiple_currencies(test_db):
    db.save_rate(1, "USD", 90.5)
    db.save_rate(2, "EUR", 98.7)
    assert db.get_saved_rate("USD") == pytest.approx(90.5)
    assert db.get_saved_rate("EUR") == pytest.approx(98.7)


def test_get_saved_rate_case_sensitivity(test_db):
    db.save_rate(1, "USD", 90.5)
    assert db.get_saved_rate("usd") == 0.0


def test_get_saved_rate_sql_injection_protection(test_db):
    db.save_rate(1, "USD", 90.5)
    assert db.get_saved_rate("USD' OR '1'='1") == 0.0


def test_get_saved_rate_database_connection_error(capsys):
    with patch(
        "db.sqlite3.connect", side_effect=sqlite3.OperationalError("нет соединения")
    ):
        assert db.get_saved_rate("USD") == 0.0
    assert "Ошибка чтения курса" in capsys.readouterr().out
