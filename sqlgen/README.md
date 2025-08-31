# SQLGen: Excel/CSV to PostgreSQL SQL

Ferramenta em Python para ler planilhas Excel (.xlsx) ou arquivos CSV e gerar um script SQL para PostgreSQL contendo CREATE TABLE com chaves prim ́rias/estrangeiras e INSERTs com os dados.

## Requisitos

- Python 3.9+
- Pacotes: veja `sqlgen/requirements.txt`

## Instala 7e3o r 1e1pida

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r sqlgen/requirements.txt
```

## Uso

- A partir de um arquivo Excel:

```bash
python sqlgen/excel_to_postgres_sql.py --input caminho/arquivo.xlsx --output out.sql --schema public
```

- A partir de uma pasta com CSVs (cada CSV vira uma tabela):

```bash
python sqlgen/excel_to_postgres_sql.py --input caminho/para/pasta_csvs --output out.sql --schema public
```

- A partir de um  fanico CSV:

```bash
python sqlgen/excel_to_postgres_sql.py --input caminho/tabela.csv --output out.sql
```

## Heur ́edsticas de infer 7eancia

- Tipos: integer/bigint, double precision, boolean, timestamp, text
- PK: coluna `id` fanica e n 7e3o nula, ou `<tabela>_id` fanica
- FK: coluna `<outra>_id` referenciando tabela `outra` (ou `outras`)
- Ordem de cria 7e3o e inser 7e3o respeita depend 7eancias entre tabelas

## Amostras

A pasta `sqlgen/samples` cont 9em CSVs de exemplo (`users.csv`, `orders.csv`). Gere SQL com:

```bash
python sqlgen/excel_to_postgres_sql.py --input sqlgen/samples --output sample.sql
```