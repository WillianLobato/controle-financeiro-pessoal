from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Iterator

from controle_financeiro.models import Transaction

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kind TEXT NOT NULL CHECK (kind IN ('income', 'expense')),
    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
    category TEXT NOT NULL,
    description TEXT NOT NULL,
    occurred_on TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_transactions_occurred_on
    ON transactions (occurred_on);

CREATE INDEX IF NOT EXISTS idx_transactions_kind_category
    ON transactions (kind, category);
"""


class FinanceRepository:
    """Camada de persistência em SQLite para transações financeiras."""

    def __init__(self, db_path: str | Path = "data/financeiro.db") -> None:
        self.db_path = Path(db_path)
        if str(self.db_path) != ":memory:":
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _initialize_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(SCHEMA_SQL)

    @staticmethod
    def _row_to_transaction(row: sqlite3.Row) -> Transaction:
        amount = (Decimal(row["amount_cents"]) / Decimal("100")).quantize(Decimal("0.01"))
        return Transaction(
            id=int(row["id"]),
            kind=str(row["kind"]),
            amount=amount,
            category=str(row["category"]),
            description=str(row["description"]),
            occurred_on=date.fromisoformat(str(row["occurred_on"])),
        )

    def add_transaction(self, transaction: Transaction) -> Transaction:
        amount_cents = int((transaction.amount * Decimal("100")).to_integral_value())
        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO transactions (kind, amount_cents, category, description, occurred_on)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    transaction.kind,
                    amount_cents,
                    transaction.category,
                    transaction.description,
                    transaction.occurred_on.isoformat(),
                ),
            )
            new_id = int(cursor.lastrowid)
        return Transaction(
            id=new_id,
            kind=transaction.kind,
            amount=transaction.amount,
            category=transaction.category,
            description=transaction.description,
            occurred_on=transaction.occurred_on,
        )

    def list_transactions(
        self,
        kind: str | None = None,
        category: str | None = None,
        month: str | None = None,
    ) -> list[Transaction]:
        clauses: list[str] = []
        params: list[str] = []

        if kind in {"income", "expense"}:
            clauses.append("kind = ?")
            params.append(kind)
        if category and category.strip():
            clauses.append("LOWER(category) = LOWER(?)")
            params.append(" ".join(category.strip().split()))
        if month and month.strip():
            clauses.append("substr(occurred_on, 1, 7) = ?")
            params.append(month.strip())

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"""
            SELECT id, kind, amount_cents, category, description, occurred_on
            FROM transactions
            {where_sql}
            ORDER BY occurred_on DESC, id DESC
        """
        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [self._row_to_transaction(row) for row in rows]

    def delete_transaction(self, transaction_id: int) -> bool:
        with self._connect() as conn:
            cursor = conn.execute("DELETE FROM transactions WHERE id = ?", (transaction_id,))
            return cursor.rowcount > 0
