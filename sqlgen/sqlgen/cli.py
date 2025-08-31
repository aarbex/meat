from __future__ import annotations

import argparse
import os
from typing import List

from .infer import read_input, infer_schemas
from .sql import render_ddl, render_insert_statements, sanitize_identifier


def _normalize_columns_inplace(columns: List[str]) -> List[str]:
    return [sanitize_identifier(str(c)) for c in columns]


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Excel/CSV to PostgreSQL SQL generator")
    parser.add_argument("--input", required=True, help="Caminho para .xlsx, .csv, ou pasta com CSVs")
    parser.add_argument("--output", required=True, help="Arquivo de saida .sql")
    parser.add_argument("--schema", default="public", help="Schema do PostgreSQL (default: public)")
    parser.add_argument("--no-inserts", action="store_true", help="Gerar apenas DDL (sem INSERTs)")
    parser.add_argument("--batch-size", type=int, default=1000, help="Tamanho do lote de INSERTs")

    args = parser.parse_args(argv)

    dataset = read_input(args.input)
    tables = infer_schemas(dataset)

    sql_parts: List[str] = ["BEGIN;"]
    sql_parts.append(render_ddl(args.schema, tables))

    if not args.no_inserts:
        for table in tables:
            df = dataset.tables[table.name]
            # Normalize column names to match inferred schema
            norm_cols = _normalize_columns_inplace([str(c) for c in df.columns])
            df = df.copy()
            df.columns = norm_cols
            # Ensure all columns appear in the same order as in schema
            schema_cols = [c.name for c in table.columns]
            present_cols = [c for c in schema_cols if c in df.columns]
            rows = (tuple(row) for row in df[present_cols].itertuples(index=False, name=None))
            inserts = render_insert_statements(args.schema, table.name, present_cols, rows, batch_size=args.batch_size)
            if inserts.strip():
                sql_parts.append(inserts)

    sql_parts.append("COMMIT;")

    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write("\n\n".join(sql_parts) + "\n")

    print(f"SQL gerado em: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())