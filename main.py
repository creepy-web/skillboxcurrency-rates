import tkinter as tk
from datetime import datetime
from tkinter import ttk

from api import fetch_rates
from db import get_saved_rate, init_db, save_rate


def fmt(value: float) -> str:
    """Форматирует число с пробелами между разрядами и двумя знаками после запятой."""
    return f"{value:,.2f}".replace(",", " ")


class CurrencyConverterApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Калькулятор кредита и конвертер валют")
        self.geometry("520x640")
        self.resizable(False, False)

        self.loan_var = tk.StringVar()
        self.loan_time_var = tk.StringVar()
        self.annual_interest_var = tk.StringVar()
        self.base_var = tk.StringVar(value="RUB")
        self.target_var = tk.StringVar()

        self.monthly_payment = None
        self.rates = {}

        self.create_widgets()
        init_db()
        self.update_db()

    def create_widgets(self):
        main = ttk.Frame(self, padding=10)
        main.pack(fill="both", expand=True)
        main.columnconfigure(1, weight=1)

        # Блок кредита
        ttk.Label(main, text="Сумма кредита (₽):").grid(
            row=0, column=0, sticky="w", pady=3
        )
        ttk.Entry(main, textvariable=self.loan_var).grid(
            row=0, column=1, sticky="ew", pady=3
        )

        ttk.Label(main, text="Срок (месяцев):").grid(
            row=1, column=0, sticky="w", pady=3
        )
        ttk.Entry(main, textvariable=self.loan_time_var).grid(
            row=1, column=1, sticky="ew", pady=3
        )

        ttk.Label(main, text="Процентная ставка (% годовых):").grid(
            row=2, column=0, sticky="w", pady=3
        )
        ttk.Entry(main, textvariable=self.annual_interest_var).grid(
            row=2, column=1, sticky="ew", pady=3
        )

        ttk.Button(main, text="Рассчитать кредит", command=self.calculate_loan).grid(
            row=3, column=0, columnspan=2, pady=8
        )

        self.monthly_label = ttk.Label(main, text="Ежемесячный платёж: —")
        self.monthly_label.grid(row=4, column=0, columnspan=2, sticky="w")
        self.loan_sum_label = ttk.Label(main, text="Сумма всех платежей: —")
        self.loan_sum_label.grid(row=5, column=0, columnspan=2, sticky="w")
        self.interest_label = ttk.Label(main, text="Переплата: —")
        self.interest_label.grid(row=6, column=0, columnspan=2, sticky="w")

        ttk.Separator(main).grid(row=7, column=0, columnspan=2, sticky="ew", pady=10)

        # Блок конвертации
        ttk.Label(main, text="Начальная валюта:").grid(
            row=8, column=0, sticky="w", pady=3
        )
        ttk.Label(main, textvariable=self.base_var).grid(
            row=8, column=1, sticky="w", pady=3
        )

        ttk.Label(main, text="Конвертировать в:").grid(
            row=9, column=0, sticky="w", pady=3
        )
        self.target_entry = ttk.Combobox(
            main, textvariable=self.target_var, state="readonly"
        )
        self.target_entry.grid(row=9, column=1, sticky="ew", pady=3)

        ttk.Button(main, text="Конвертировать платёж", command=self.convert).grid(
            row=10, column=0, columnspan=2, pady=8
        )
        self.result_label = ttk.Label(main, text="Результат: —")
        self.result_label.grid(row=11, column=0, columnspan=2, sticky="w")

        ttk.Button(main, text="Обновить курсы", command=self.update_db).grid(
            row=12, column=0, columnspan=2, pady=8
        )

        # Лог
        ttk.Label(main, text="Лог действий:").grid(
            row=13, column=0, columnspan=2, sticky="w"
        )
        self.log_text = tk.Text(main, height=8, state="disabled")
        self.log_text.grid(row=14, column=0, columnspan=2, sticky="nsew", pady=3)
        main.rowconfigure(14, weight=1)

    def log(self, message: str):
        """Выводит сообщение с временем в лог."""
        now = datetime.now().strftime("%H:%M:%S")
        self.log_text.config(state="normal")
        self.log_text.insert("end", f"[{now}] {message}\n")
        self.log_text.see("end")
        self.log_text.config(state="disabled")

    def is_loan_invalid(self, value: float, message: str) -> bool:
        """Возвращает True, если значение не больше 0, и пишет сообщение в лог."""
        if value <= 0:
            self.log(message)
            return True
        return False

    def calculate_loan(self):
        try:
            loan = float(self.loan_var.get().replace(",", "."))
            months = int(self.loan_time_var.get())
            rate = float(self.annual_interest_var.get().replace(",", "."))
        except ValueError:
            self.log("Ошибка: введите числа в поля ввода")
            return

        if self.is_loan_invalid(loan, "Сумма кредита должна быть больше 0"):
            return
        if self.is_loan_invalid(months, "Срок кредита должен быть больше 0"):
            return
        if self.is_loan_invalid(rate, "Процентная ставка должна быть больше 0"):
            return

        # Аннуитетный платёж
        monthly_rate = rate / 100 / 12
        if monthly_rate == 0:
            payment = loan / months
        else:
            k = (1 + monthly_rate) ** months
            payment = loan * monthly_rate * k / (k - 1)

        total = payment * months
        overpayment = total - loan

        self.monthly_payment = payment
        self.monthly_label.config(text=f"Ежемесячный платёж: {fmt(payment)} ₽")
        self.loan_sum_label.config(text=f"Сумма всех платежей: {fmt(total)} ₽")
        self.interest_label.config(text=f"Переплата: {fmt(overpayment)} ₽")
        self.log("Кредит рассчитан")

    def convert(self):
        if self.monthly_payment is None:
            self.log("Сначала рассчитайте кредит")
            return

        target = self.target_var.get()
        if not target:
            self.log("Выберите валюту для конвертации")
            return

        try:
            rate = get_saved_rate(target)  # рублей за 1 единицу валюты
            if not rate or rate <= 0:
                self.log(f"Курс {target} не найден, обновите курсы")
                return

            result = self.monthly_payment / rate
            self.result_label.config(text=f"Ежемесячный платёж: {fmt(result)} {target}")
            self.log(f"Платёж переведён в {target}")
        except Exception as e:
            self.log(f"Ошибка конвертации: {e}")

    def update_db(self):
        rates = fetch_rates()
        if not rates:
            self.log("Не удалось получить курсы валют")
            return

        try:
            for i, (code, rate) in enumerate(rates.items(), start=1):
                save_rate(i, code, rate)
        except Exception as e:
            self.log(f"Ошибка записи в БД: {e}")
            return

        self.rates = rates
        currencies = [code for code in rates if code != "RUB"]
        self.target_entry["values"] = currencies
        if not self.target_var.get() and currencies:
            self.target_var.set(currencies[0])
        self.log(f"Курсы обновлены, доступно валют: {len(currencies)}")


if __name__ == "__main__":
    app = CurrencyConverterApp()
    app.mainloop()
