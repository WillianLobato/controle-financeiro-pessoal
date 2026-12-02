from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation


class TransactionValidationError(ValueError):
    """Erro levantado quando os dados de uma transação são inválidos."""


def parse_amount(raw_value: str | int | float | Decimal) -> Decimal:
    """Converte valores numéricos ou em texto (ex.: '1.250,50' ou '1250.50') em Decimal."""
    if isinstance(raw_value, Decimal):
        amount = raw_value
    elif isinstance(raw_value, (int, float)):
        amount = Decimal(str(raw_value))
    elif isinstance(raw_value, str):
        cleaned = raw_value.strip().replace("R$", "").replace(" ", "")
        if not cleaned:
            raise TransactionValidationError("O valor não pode ficar vazio.")
        # Suporta formato brasileiro (1.234,56) e padrão internacional (1234.56)
        if "," in cleaned and "." in cleaned:
            if cleaned.rfind(",") > cleaned.rfind("."):
                cleaned = cleaned.replace(".", "").replace(",", ".")
            else:
                cleaned = cleaned.replace(",", "")
        elif "," in cleaned:
            cleaned = cleaned.replace(",", ".")
        try:
            amount = Decimal(cleaned)
        except InvalidOperation as exc:
            raise TransactionValidationError(f"Valor inválido: '{raw_value}'.") from exc
    else:
        raise TransactionValidationError("Tipo de valor não suportado.")

    if not amount.is_finite() or amount <= Decimal("0"):
        raise TransactionValidationError("O valor deve ser maior que zero.")

    return amount.quantize(Decimal("0.01"))


def parse_iso_date(raw_date: str | date) -> date:
    """Valida e converte uma data YYYY-MM-DD em objeto datetime.date."""
    if isinstance(raw_date, date):
        return raw_date
    if not isinstance(raw_date, str):
        raise TransactionValidationError("Data inválida.")
    cleaned = raw_date.strip()
    try:
        return date.fromisoformat(cleaned)
    except ValueError as exc:
        raise TransactionValidationError(
            f"Data inválida '{raw_date}'. Use o formato AAAA-MM-DD (ex.: 2026-12-02)."
        ) from exc


@dataclass(frozen=True)
class Transaction:
    """Representa um lançamento financeiro (receita ou despesa)."""

    kind: str  # "income" ou "expense"
    amount: Decimal
    category: str
    description: str
    occurred_on: date
    id: int | None = None

    def __post_init__(self) -> None:
        normalized_kind = self.kind.strip().lower()
        if normalized_kind not in {"income", "expense"}:
            raise TransactionValidationError(
                "Tipo inválido. Use 'income' (receita) ou 'expense' (despesa)."
            )
        object.__setattr__(self, "kind", normalized_kind)

        normalized_amount = parse_amount(self.amount)
        object.__setattr__(self, "amount", normalized_amount)

        normalized_category = " ".join(self.category.strip().split()).title()
        if not normalized_category:
            raise TransactionValidationError("A categoria não pode ficar vazia.")
        object.__setattr__(self, "category", normalized_category)

        normalized_description = " ".join(self.description.strip().split())
        if not normalized_description:
            raise TransactionValidationError("A descrição não pode ficar vazia.")
        object.__setattr__(self, "description", normalized_description)

        parsed_date = parse_iso_date(self.occurred_on)
        object.__setattr__(self, "occurred_on", parsed_date)

    @property
    def signed_amount(self) -> Decimal:
        """Retorna valor positivo para receita e negativo para despesa."""
        return self.amount if self.kind == "income" else -self.amount

    def to_dict(self) -> dict[str, str | float | int | None]:
        return {
            "id": self.id,
            "kind": self.kind,
            "type_label": "Receita" if self.kind == "income" else "Despesa",
            "amount": float(self.amount),
            "category": self.category,
            "description": self.description,
            "occurred_on": self.occurred_on.isoformat(),
        }
