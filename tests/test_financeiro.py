from decimal import Decimal
from pathlib import Path
import json
import pytest

from controle_financeiro.database import FinanceRepository
from controle_financeiro.models import TransactionValidationError, parse_amount
from controle_financeiro.services import FinanceService


def test_parse_amount_formats():
    assert parse_amount("150.00") == Decimal("150.00")
    assert parse_amount("1.250,50") == Decimal("1250.50")
    assert parse_amount("R$ 89,90") == Decimal("89.90")

    with pytest.raises(TransactionValidationError):
        parse_amount("0")

    with pytest.raises(TransactionValidationError):
        parse_amount("-25.00")

    with pytest.raises(TransactionValidationError):
        parse_amount("abc")


def test_cash_flow_summary_and_filtering(tmp_path: Path):
    db_file = tmp_path / "test_financeiro.db"
    service = FinanceService(FinanceRepository(db_file))

    service.record_income(
        amount="5000.00",
        category="Salário",
        description="Salário mensal",
        occurred_on="2026-12-01",
    )
    service.record_expense(
        amount="1800.00",
        category="Moradia",
        description="Aluguel",
        occurred_on="2026-12-02",
    )
    service.record_expense(
        amount="350.50",
        category="Alimentação",
        description="Supermercado",
        occurred_on="2026-12-02",
    )
    # Transação de outro mês para testar filtro mensal
    service.record_expense(
        amount="200.00",
        category="Moradia",
        description="Conta antiga",
        occurred_on="2026-11-15",
    )

    dec_summary = service.get_summary(month="2026-12")
    assert dec_summary.total_income == Decimal("5000.00")
    assert dec_summary.total_expense == Decimal("2150.50")
    assert dec_summary.net_balance == Decimal("2849.50")
    assert dec_summary.transaction_count == 3

    moradia_items = service.list_transactions(category="moradia", month="2026-12")
    assert len(moradia_items) == 1
    assert moradia_items[0].description == "Aluguel"


def test_export_csv_and_json(tmp_path: Path):
    db_file = tmp_path / "export_test.db"
    service = FinanceService(FinanceRepository(db_file))
    service.record_income("2500.00", "Freelance", "Consultoria", "2026-12-01")
    service.record_expense("500.00", "Educação", "Livro técnico", "2026-12-02")

    csv_path = service.export_csv(tmp_path / "saida.csv")
    json_path = service.export_json(tmp_path / "saida.json")

    assert csv_path.exists()
    assert json_path.exists()

    csv_text = csv_path.read_text(encoding="utf-8")
    assert "Freelance" in csv_text
    assert "Livro técnico" in csv_text

    data = json.loads(json_path.read_text(encoding="utf-8"))
    assert data["summary"]["total_income"] == 2500.0
    assert data["summary"]["total_expense"] == 500.0
    assert data["summary"]["net_balance"] == 2000.0
