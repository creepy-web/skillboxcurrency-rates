import requests

API_URL = "https://www.cbr-xml-daily.ru/daily_json.js"


def fetch_rates() -> dict:
    """
    Возвращает словарь {код валюты: курс за 1 единицу в рублях}.
    Для рубля курс равен 1.0. При ошибке возвращает пустой словарь.
    """
    try:
        response = requests.get(API_URL, timeout=10)
        response.raise_for_status()
        data = response.json()

        rates = {"RUB": 1.0}
        for code, item in data["Valute"].items():
            # ЦБ отдаёт курс за Nominal единиц (например, за 10 японских иен)
            rates[code] = item["Value"] / item["Nominal"]
        return rates
    except (requests.RequestException, KeyError, ValueError) as e:
        print(f"Ошибка получения курсов: {e}")
        return {}
