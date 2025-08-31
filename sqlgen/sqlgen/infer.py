from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple, Optional
import os
import re

import pandas as pd

from .sql import ColumnSchema, TableSchema, sanitize_identifier


@dataclass
class Dataset:
    tables: Dict[str, pd.DataFrame]


def read_input(input_path: str) -> Dataset:
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Input path not found: {input_path}")
    if os.path.isdir(input_path):
        tables = _read_csv_directory(input_path)
    else:
        ext = os.path.splitext(input_path)[1].lower()
        if ext in (".xls", ".xlsx"):
            tables = _read_excel_workbook(input_path)
        elif ext == ".csv":
            df = pd.read_csv(input_path)
            table_name = sanitize_identifier(os.path.splitext(os.path.basename(input_path))[0])
            tables = {table_name: df}
        else:
            raise ValueError("Unsupported input. Provide a .xlsx file, a .csv file, or a directory of CSVs.")
    # Drop completely empty tables
    tables = {t: df for t, df in tables.items() if not df.empty}
    return Dataset(tables=tables)


def _read_csv_directory(dir_path: str) -> Dict[str, pd.DataFrame]:
    result: Dict[str, pd.DataFrame] = {}
    for fname in os.listdir(dir_path):
        if not fname.lower().endswith(".csv"):
            continue
        path = os.path.join(dir_path, fname)
        table = sanitize_identifier(os.path.splitext(fname)[0])
        result[table] = pd.read_csv(path)
    if not result:
        raise ValueError("No CSV files found in directory.")
    return result


def _read_excel_workbook(xlsx_path: str) -> Dict[str, pd.DataFrame]:
    xl = pd.ExcelFile(xlsx_path)
    result: Dict[str, pd.DataFrame] = {}
    for sheet in xl.sheet_names:
        df = xl.parse(sheet)
        table = sanitize_identifier(sheet)
        result[table] = df
    return result


def infer_schemas(dataset: Dataset) -> List[TableSchema]:
    tables: List[TableSchema] = []
    table_names = set(dataset.tables.keys())

    for name, df in dataset.tables.items():
        df = _normalize_dataframe(df)
        columns: List[ColumnSchema] = []
        pk_col: Optional[str] = None

        # Infer column types and nullability
        for col in df.columns:
            series = df[col]
            dtype, nullable = _infer_postgres_type(series)
            columns.append(ColumnSchema(name=col, data_type=dtype, nullable=nullable))

        # Infer primary key
        candidates = ["id", f"{name}_id"]
        for cand in candidates:
            if cand in df.columns and df[cand].notna().all() and df[cand].is_unique:
                pk_col = cand
                break

        if pk_col:
            for c in columns:
                if c.name == pk_col:
                    c.is_primary_key = True
                    c.nullable = False
            primary_key = pk_col
        else:
            primary_key = None

        # Infer foreign keys
        foreign_keys: List[Tuple[str, str, str]] = []
        for c in columns:
            m = re.match(r"^(.*)_id$", c.name)
            if not m:
                continue
            base = m.group(1)
            # try exact, plural, singular heuristic
            possible_tables = [base, f"{base}s", f"{base}es"]
            ref_table = next((t for t in possible_tables if t in table_names), None)
            if ref_table and ref_table != name:
                c.references = (ref_table, "id")
                foreign_keys.append((c.name, ref_table, "id"))

        tables.append(TableSchema(name=name, columns=columns, primary_key=primary_key, foreign_keys=foreign_keys))

    # Order tables by dependencies (parents first)
    ordered = _topo_sort_tables(tables)
    return ordered


def _normalize_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    # Standardize column names to snake_case lowercase
    df = df.copy()
    new_cols = []
    for col in df.columns:
        safe = sanitize_identifier(str(col))
        new_cols.append(safe)
    df.columns = new_cols
    return df


def _infer_postgres_type(series: pd.Series) -> Tuple[str, bool]:
    nullable = series.isna().any()
    if pd.api.types.is_bool_dtype(series.dropna()):
        return "boolean", nullable
    if pd.api.types.is_integer_dtype(series.dropna()):
        # pick bigint if large
        try:
            max_val = series.dropna().max()
            min_val = series.dropna().min()
            if max_val > 2**31 - 1 or min_val < -(2**31):
                return "bigint", nullable
        except Exception:
            pass
        return "integer", nullable
    if pd.api.types.is_float_dtype(series.dropna()):
        return "double precision", nullable
    if pd.api.types.is_datetime64_any_dtype(series.dropna()):
        return "timestamp without time zone", nullable
    # Try parse datetimes if objects
    if pd.api.types.is_object_dtype(series):
        try:
            parsed = pd.to_datetime(series, errors="coerce", infer_datetime_format=True)
            if parsed.notna().sum() >= max(int(len(series) * 0.8), 1):
                return "timestamp without time zone", nullable
        except Exception:
            pass
    # Fallback to text
    return "text", nullable


def _topo_sort_tables(tables: List[TableSchema]) -> List[TableSchema]:
    name_to_table = {t.name: t for t in tables}
    indegree: Dict[str, int] = {t.name: 0 for t in tables}
    graph: Dict[str, List[str]] = {t.name: [] for t in tables}

    for t in tables:
        for _, ref_table, _ in t.foreign_keys:
            graph[ref_table].append(t.name)
            indegree[t.name] += 1

    # Kahn's algorithm
    queue: List[str] = [n for n, d in indegree.items() if d == 0]
    ordered: List[TableSchema] = []
    while queue:
        n = queue.pop(0)
        ordered.append(name_to_table[n])
        for m in graph[n]:
            indegree[m] -= 1
            if indegree[m] == 0:
                queue.append(m)

    # In case of cycles, append remaining in any order
    if len(ordered) != len(tables):
        remaining = [name_to_table[n] for n, d in indegree.items() if d > 0]
        ordered.extend(remaining)

    return ordered