from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path

from controle_financeiro.database import FinanceRepository
from controle_financeiro.models import Transaction, TransactionValidationError


@dataclass(frozen=True)
class CategorySummary:
    category: str
    income_total: Decimal
    expense_total: Decimal
    net_total: Decimal
    transaction_count: int


@dataclass(frozen=True)
class CashFlowSummary:
    month_filter: str | None
    total_income: Decimal
    total_expense: Decimal
    net_balance: Decimal
    transaction_count: int
    by_category: list[CategorySummary]


class FinanceService:
    """Regras de negócio, cálculos de fluxo de caixa e exportação de dados."""

    def __init__(self, repository: FinanceRepository) -> None:
        self.repository = repository

    def record_income(
        self,
        amount: str | int | float | Decimal,
        category: str,
        description: str,
        occurred_on: str | date | None = None,
    ) -> Transaction:
        tx = Transaction(
            kind="income",
            amount=amount,
            category=category,
            description=description,
            occurred_on=occurred_on or date.today(),
        )
        return self.repository.add_transaction(tx)

    def record_expense(
        self,
        amount: str | int | float | Decimal,
        category: str,
        description: str,
        occurred_on: str | date | None = None,
    ) -> Transaction:
        tx = Transaction(
            kind="expense",
            amount=amount,
            category=category,
            description=description,
            occurred_on=occurred_on or date.today(),
        )
        return self.repository.add_transaction(tx)

    def list_transactions(
        self,
        kind: str | None = None,
        category: str | None = None,
        month: str | None = None,
    ) -> list[Transaction]:
        if kind is not None and kind.strip().lower() not in {"income", "expense"}:
            raise TransactionValidationError("Filtro de tipo inválido. Use 'income' ou 'expense'.")
        normalized_kind = kind.strip().lower() if kind else None
        return self.repository.list_transactions(
            kind=normalized_kind,
            category=category,
            month=month,
        )

    def remove_transaction(self, transaction_id: int) -> bool:
        if transaction_id <= 0:
            raise TransactionValidationError("O ID do lançamento deve ser um número positivo.")
        return self.repository.delete_transaction(transaction_id)

    def get_summary(self, month: str | None = None) -> CashFlowSummary:
        transactions = self.repository.list_transactions(month=month)
        total_income = Decimal("0.00")
        total_expense = Decimal("0.00")

        grouped: dict[str, dict[str, Decimal | int]] = {}

        for tx in transactions:
            bucket = grouped.setdefault(
                tx.category,
                {
                    "income": Decimal("0.00"),
                    "expense": Decimal("0.00"),
                    "count": 0,
                },
            )
            bucket["count"] = int(bucket["count"]) + 1
            if tx.kind == "income":
                total_income += tx.amount
                bucket["income"] = Decimal(bucket["income"]) + tx.amount
            else:
                total_expense += tx.amount
                bucket["expense"] = Decimal(bucket["expense"]) + tx.amount

        categories_summary: list[CategorySummary] = []
        for cat_name, data in sorted(grouped.items(), key=lambda item: item[0]):
            inc = Decimal(data["income"]).quantize(Decimal("0.01"))
            exp = Decimal(data["expense"]).quantize(Decimal("0.01"))
            categories_summary.append(
                CategorySummary(
                    category=cat_name,
                    income_total=inc,
                    expense_total=exp,
                    net_total=(inc - exp).quantize(Decimal("0.01")),
                    transaction_count=int(data["count"]),
                )
            )

        return CashFlowSummary(
            month_filter=month,
            total_income=total_income.quantize(Decimal("0.01")),
            total_expense=total_expense.quantize(Decimal("0.01")),
            net_balance=(total_income - total_expense).quantize(Decimal("0.01")),
            transaction_count=len(transactions),
            by_category=categories_summary,
        )

    def export_csv(self, output_path: str | Path, month: str | None = None) -> Path:
        target = Path(output_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        transactions = self.list_transactions(month=month)

        fieldnames = ["id", "kind", "type_label", "amount", "category", "description", "occurred_on"]
        with target.open("w", newline="", encoding="utf-8") as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            for tx in transactions:
                writer.writerow(tx.to_dict())
        return target

    def export_json(self, output_path: str | Path, month: str | None = None) -> Path:
        target = Path(output_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        summary = self.get_summary(month=month)
        transactions = self.list_transactions(month=month)

        payload = {
            "month_filter": summary.month_filter,
            "summary": {
                "total_income": float(summary.total_income),
                "total_expense": float(summary.total_expense),
                "net_balance": float(summary.net_balance),
                "transaction_count": summary.transaction_count,
            },
            "by_category": [
                {
                    "category": item.category,
                    "income_total": float(item.income_total),
                    "expense_total": float(item.expense_total),
                    "net_total": float(item.net_total),
                    "transaction_count": item.transaction_count,
                }
                for item in summary.by_category
            ],
            "transactions": [tx.to_dict() for tx in transactions],
        }
        target.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        return target
