"""Excel I/O for SpendSense seed data.

One workbook (`spendsense_seed.xlsx`) with one sheet per table:
    customers, holdings, transactions, qa_responses, products, bankers, appointments

List-valued columns (target_persona, regulatory_tags) are pipe-separated strings.
expected_return_band is split into return_min / return_max.
"""
from __future__ import annotations
from pathlib import Path
from typing import Any, Iterable
from openpyxl import Workbook, load_workbook


def _coerce(v: Any) -> Any:
    """Make a value safe to write to an Excel cell."""
    if v is None or isinstance(v, (str, int, float, bool)):
        return v
    if isinstance(v, list):
        return "|".join(str(x) for x in v)
    return str(v)


def write_xlsx(path: str | Path, tables: dict[str, list[dict]]) -> None:
    """Write the workbook. Each table becomes a sheet whose first row is the header
    (union of keys preserving first-seen order)."""
    wb = Workbook()
    wb.remove(wb.active)
    for sheet_name, rows in tables.items():
        ws = wb.create_sheet(sheet_name)
        headers: list[str] = []
        seen: set[str] = set()
        for r in rows:
            for k in r:
                if k not in seen:
                    seen.add(k)
                    headers.append(k)
        ws.append(headers)
        for r in rows:
            ws.append([_coerce(r.get(h)) for h in headers])
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)


def read_xlsx(path: str | Path) -> dict[str, list[dict]]:
    """Read every sheet into a list of dicts keyed by the header row."""
    wb = load_workbook(path, read_only=True, data_only=True)
    out: dict[str, list[dict]] = {}
    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        rows_iter = ws.iter_rows(values_only=True)
        try:
            headers = list(next(rows_iter))
        except StopIteration:
            out[sheet_name] = []
            continue
        rows: list[dict] = []
        for raw in rows_iter:
            if all(v is None for v in raw):
                continue
            rows.append({h: v for h, v in zip(headers, raw)})
        out[sheet_name] = rows
    return out


def split_pipe(v: Any) -> list[str]:
    """Decode a pipe-separated string column. None / empty → []."""
    if v is None or v == "":
        return []
    return [s for s in str(v).split("|") if s]
