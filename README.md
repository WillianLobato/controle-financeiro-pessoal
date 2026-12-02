# 💰 Controle Financeiro Pessoal

Aplicação de linha de comando (**CLI**) em **Python** com persistência em **SQLite** para registro de receitas e despesas, consulta de fluxo de caixa por período/categoria e exportação de relatórios em **CSV** e **JSON**.

> **Objetivo do projeto:** Demonstrar organização de código em camadas (`models`, `database`, `services`, `cli`), uso de `Decimal` para evitar imprecisão de ponto flutuante em valores monetários, validação de entradas e testes automatizados com `pytest`.

---

## ⚙️ Funcionalidades
- **Registro de lançamentos:** receitas (`receita` / `income`) e despesas (`despesa` / `expense`) com validação de valor, categoria e data (`AAAA-MM-DD`).
- **Listagem e filtros:** consulta por tipo, categoria e mês (`AAAA-MM`).
- **Resumo financeiro:** cálculo de total de receitas, despesas, saldo líquido e consolidado por categoria.
- **Exclusão e exportação:** remoção de lançamentos por ID e exportação de dados em `CSV` ou `JSON`.

---

## 📁 Estrutura do Projeto
```text
controle-financeiro-pessoal/
├── data/
│   └── .gitkeep
├── src/
│   └── controle_financeiro/
│       ├── __init__.py
│       ├── cli.py          # Interface de linha de comando (argparse)
│       ├── database.py     # Persistência e consultas em SQLite
│       ├── models.py       # Modelos de domínio e validações (Decimal / date)
│       └── services.py     # Regras de negócio, resumos e exportação
├── tests/
│   └── test_financeiro.py
├── .gitignore
├── pyproject.toml
└── README.md
```

---

## ▶️ Como Executar Localmente

1. **Acesse a pasta do projeto:**
   ```bash
   cd controle-financeiro-pessoal
   ```

2. **Execute os comandos CLI via `PYTHONPATH=src` (Linux/macOS) ou `$env:PYTHONPATH="src"` (Windows PowerShell):**

   **Windows (PowerShell):**
   ```powershell
   $env:PYTHONPATH="src"
   python -m controle_financeiro.cli add --tipo receita --valor "5000,00" --categoria "Salário" --descricao "Salário mensal" --data "2026-12-01"
   python -m controle_financeiro.cli add --tipo despesa --valor "1200,00" --categoria "Moradia" --descricao "Aluguel" --data "2026-12-02"
   python -m controle_financeiro.cli summary --mes "2026-12"
   python -m controle_financeiro.cli list --mes "2026-12"
   python -m controle_financeiro.cli export --formato json --saida "data/resumo-2026-12.json" --mes "2026-12"
   ```

   **Linux / macOS:**
   ```bash
   PYTHONPATH=src python -m controle_financeiro.cli add --tipo receita --valor "5000.00" --categoria "Salário" --descricao "Salário mensal" --data "2026-12-01"
   PYTHONPATH=src python -m controle_financeiro.cli summary --mes "2026-12"
   ```

3. **Rodar os testes automatizados:**
   ```bash
   pytest
   ```

---

## 👤 Autor
**Willian Lobato dos Santos**
- LinkedIn: [linkedin.com/in/willianlobato](https://www.linkedin.com/in/willianlobato/)
- GitHub: [github.com/WillianLobato](https://github.com/WillianLobato)
