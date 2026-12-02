from __future__ import annotations

import argparse
import sys
from decimal import Decimal

from controle_financeiro.database import FinanceRepository
from controle_financeiro.models import TransactionValidationError
from controle_financeiro.services import FinanceService


def format_brl(value: Decimal) -> str:
    """Formata Decimal no padrão monetário brasileiro (ex.: R$ 1.250,00)."""
    quantized = value.quantize(Decimal("0.01"))
    sign = "-" if quantized < Decimal("0") else ""
    abs_str = f"{abs(quantized):,.2f}"
    # Troca separadores para formato pt-BR
    pt_br = abs_str.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{sign}R$ {pt_br}"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="financas",
        description="Controle Financeiro Pessoal em linha de comando (Python + SQLite).",
    )
    parser.add_argument(
        "--db",
        default="data/financeiro.db",
        help="Caminho do arquivo SQLite (padrão: data/financeiro.db).",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    # Subcomando: add
    add_parser = subparsers.add_parser("add", help="Registra uma receita ou despesa.")
    add_parser.add_argument(
        "--tipo",
        required=True,
        choices=["receita", "despesa", "income", "expense"],
        help="Tipo do lançamento: receita/income ou despesa/expense.",
    )
    add_parser.add_argument(
        "--valor",
        required=True,
        help="Valor da transação (ex.: 150.00 ou '1.250,50').",
    )
    add_parser.add_argument(
        "--categoria",
        required=True,
        help="Categoria do lançamento (ex.: Moradia, Alimentação, Salário).",
    )
    add_parser.add_argument(
        "--descricao",
        required=True,
        help="Descrição curta do lançamento.",
    )
    add_parser.add_argument(
        "--data",
        default=None,
        help="Data no formato AAAA-MM-DD (padrão: data de hoje).",
    )

    # Subcomando: list
    list_parser = subparsers.add_parser("list", help="Lista transações registradas.")
    list_parser.add_argument(
        "--tipo",
        default=None,
        choices=["receita", "despesa", "income", "expense"],
        help="Filtra por tipo.",
    )
    list_parser.add_argument(
        "--categoria",
        default=None,
        help="Filtra por categoria.",
    )
    list_parser.add_argument(
        "--mes",
        default=None,
        help="Filtra por mês no formato AAAA-MM (ex.: 2026-12).",
    )

    # Subcomando: summary
    summary_parser = subparsers.add_parser("summary", help="Exibe resumo de receitas, despesas e saldo.")
    summary_parser.add_argument(
        "--mes",
        default=None,
        help="Filtra resumo por mês no formato AAAA-MM (ex.: 2026-12).",
    )

    # Subcomando: delete
    delete_parser = subparsers.add_parser("delete", help="Remove um lançamento pelo ID.")
    delete_parser.add_argument("--id", type=int, required=True, help="ID da transação.")

    # Subcomando: export
    export_parser = subparsers.add_parser("export", help="Exporta dados para CSV ou JSON.")
    export_parser.add_argument(
        "--formato",
        required=True,
        choices=["csv", "json"],
        help="Formato de exportação: csv ou json.",
    )
    export_parser.add_argument(
        "--saida",
        required=True,
        help="Caminho do arquivo de saída (ex.: data/relatorio.csv).",
    )
    export_parser.add_argument(
        "--mes",
        default=None,
        help="Filtra exportação por mês AAAA-MM.",
    )

    return parser


def _normalize_cli_kind(raw_kind: str | None) -> str | None:
    if raw_kind is None:
        return None
    mapping = {
        "receita": "income",
        "income": "income",
        "despesa": "expense",
        "expense": "expense",
    }
    return mapping.get(raw_kind.lower())


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    repo = FinanceRepository(db_path=args.db)
    service = FinanceService(repository=repo)

    try:
        if args.command == "add":
            kind = _normalize_cli_kind(args.tipo)
            if kind == "income":
                tx = service.record_income(
                    amount=args.valor,
                    category=args.categoria,
                    description=args.descricao,
                    occurred_on=args.data,
                )
                label = "Receita"
            else:
                tx = service.record_expense(
                    amount=args.valor,
                    category=args.categoria,
                    description=args.descricao,
                    occurred_on=args.data,
                )
                label = "Despesa"
            print(
                f"[OK] {label} #{tx.id} registrada em {tx.occurred_on}: "
                f"{format_brl(tx.amount)} | {tx.category} | {tx.description}"
            )
            return 0

        if args.command == "list":
            kind = _normalize_cli_kind(args.tipo)
            items = service.list_transactions(kind=kind, category=args.categoria, month=args.mes)
            if not items:
                print("Nenhuma transação encontrada para os filtros informados.")
                return 0
            print(f"{'ID':<4} {'Data':<10} {'Tipo':<8} {'Categoria':<18} {'Valor':>14}  Descrição")
            print("-" * 82)
            for tx in items:
                tipo_str = "Receita" if tx.kind == "income" else "Despesa"
                print(
                    f"{tx.id:<4} {tx.occurred_on.isoformat():<10} {tipo_str:<8} "
                    f"{tx.category:<18} {format_brl(tx.amount):>14}  {tx.description}"
                )
            return 0

        if args.command == "summary":
            summary = service.get_summary(month=args.mes)
            periodo = summary.month_filter or "Todos os períodos"
            print(f"=== Resumo Financeiro ({periodo}) ===")
            print(f"Total de Receitas : {format_brl(summary.total_income)}")
            print(f"Total de Despesas : {format_brl(summary.total_expense)}")
            print(f"Saldo Líquido     : {format_brl(summary.net_balance)}")
            print(f"Lançamentos       : {summary.transaction_count}")
            if summary.by_category:
                print("\nPor categoria:")
                print(f"{'Categoria':<20} {'Receitas':>14} {'Despesas':>14} {'Saldo':>14}")
                print("-" * 66)
                for cat in summary.by_category:
                    print(
                        f"{cat.category:<20} {format_brl(cat.income_total):>14} "
                        f"{format_brl(cat.expense_total):>14} {format_brl(cat.net_total):>14}"
                    )
            return 0

        if args.command == "delete":
            removed = service.remove_transaction(args.id)
            if removed:
                print(f"[OK] Transação #{args.id} removida.")
            else:
                print(f"[INFO] Nenhuma transação encontrada com o ID #{args.id}.")
            return 0

        if args.command == "export":
            if args.formato == "csv":
                out = service.export_csv(args.saida, month=args.mes)
            else:
                out = service.export_json(args.saida, month=args.mes)
            print(f"[OK] Relatório exportado para: {out}")
            return 0

    except TransactionValidationError as exc:
        print(f"[ERRO DE VALIDAÇÃO] {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
