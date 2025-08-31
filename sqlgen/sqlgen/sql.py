from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Iterable
import math


@dataclass
class ColumnSchema:
    name: str
    data_type: str
    nullable: bool
    is_primary_key: bool = False
    references: Optional[Tuple[str, str]] = None  # (ref_table, ref_column)


@dataclass
class TableSchema:
    name: str
    columns: List[ColumnSchema]
    primary_key: Optional[str] = None
    foreign_keys: List[Tuple[str, str, str]] = field(default_factory=list)  # (col, ref_table, ref_col)


def sanitize_identifier(name: str) -> str:
    safe = name.strip().lower().replace(" ", "_")
    safe = "".join(ch if (ch.isalnum() or ch == "_") else "_" for ch in safe)
    if safe and safe[0].isdigit():
        safe = f"t_{safe}"
    return safe


def render_ddl(schema_name: str, tables: List[TableSchema]) -> str:
    parts: List[str] = [f"CREATE SCHEMA IF NOT EXISTS {sanitize_identifier(schema_name)};"]
    for table in tables:
        parts.append(render_create_table(schema_name, table))
    return "\n\n".join(parts)


def render_create_table(schema_name: str, table: TableSchema) -> str:
    lines: List[str] = []
    col_defs: List[str] = []
    for col in table.columns:
        null_sql = "NULL" if col.nullable and not col.is_primary_key else "NOT NULL"
        col_defs.append(f"    {sanitize_identifier(col.name)} {col.data_type} {null_sql}")
    if table.primary_key:
        col_defs.append(f"    PRIMARY KEY ({sanitize_identifier(table.primary_key)})")
    for col_name, ref_table, ref_col in table.foreign_keys:
        col_defs.append(
            "    FOREIGN KEY ({} ) REFERENCES {}.{}({})".format(
                sanitize_identifier(col_name),
                sanitize_identifier(schema_name),
                sanitize_identifier(ref_table),
                sanitize_identifier(ref_col),
            )
        )
    lines.append(
        "CREATE TABLE IF NOT EXISTS {}.{} (\n{}\n);".format(
            sanitize_identifier(schema_name),
            sanitize_identifier(table.name),
            ",\n".join(col_defs),
        )
    )
    return "\n".join(lines)


def escape_literal(value) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, (int, float)) and not (isinstance(value, float) and (math.isnan(value) or math.isinf(value))):
        return str(value)
    # Dates and datetimes: use ISO format where possible
    try:
        import pandas as pd  # lazy import for typing flexibility
        if isinstance(value, (pd.Timestamp,)):
            return "'{}'".format(value.isoformat(sep=" ", timespec="seconds"))
    except Exception:
        pass
    # Fallback: string
    s = str(value)
    s = s.replace("'", "''")
    return f"'{s}'"


def render_insert_statements(
    schema_name: str,
    table_name: str,
    columns: List[str],
    rows: Iterable[Iterable],
    batch_size: int = 1000,
) -> str:
    col_list = ", ".join(sanitize_identifier(c) for c in columns)
    statements: List[str] = []
    batch: List[str] = []

    def flush():
        if not batch:
            return
        statements.append(
            f"INSERT INTO {sanitize_identifier(schema_name)}.{sanitize_identifier(table_name)} ({col_list}) VALUES\n" + ",\n".join(batch) + ";"
        )
        batch.clear()

    count = 0
    for row in rows:
        values = ", ".join(escape_literal(v) for v in row)
        batch.append(f"  ({values})")
        count += 1
        if count % batch_size == 0:
            flush()
    flush()
    return "\n".join(statements)