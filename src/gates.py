"""Deterministic output verification gates for Tier 0 and LoRA adapters."""

from __future__ import annotations

import json
from typing import Any

import sqlglot
from pydantic import BaseModel, ConfigDict, ValidationError
from sqlglot import exp
from sqlglot.errors import SqlglotError

from src.telemetry import AdapterName


class GateResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    passed: bool
    reason: str | None = None


def gate_tool_call(raw_output: str, schema: type[BaseModel]) -> GateResult:
    """Validate JSON syntax and enforce a Pydantic v2 schema."""
    try:
        payload = json.loads(raw_output)
    except json.JSONDecodeError as exc:
        return GateResult(passed=False, reason=f"invalid_json:{exc.msg}")

    try:
        schema.model_validate(payload)
    except ValidationError as exc:
        first = exc.errors()[0]
        loc = ".".join(str(p) for p in first["loc"]) or "root"
        return GateResult(passed=False, reason=f"schema_error:{loc}:{first['msg']}")

    return GateResult(passed=True)


def _extract_ddl_schema(ddl: str, dialect: str) -> dict[str, set[str]]:
    """Parse CREATE TABLE DDL into {table_lower: {col_lower, ...}}."""
    tables: dict[str, set[str]] = {}
    for stmt in sqlglot.parse(ddl, read=dialect):
        if isinstance(stmt, exp.Create) and isinstance(stmt.this, exp.Schema):
            table = stmt.this.this
            if isinstance(table, exp.Table) and table.name:
                cols = {
                    col.name.lower()
                    for col in stmt.this.expressions
                    if isinstance(col, exp.ColumnDef) and col.name
                }
                tables[table.name.lower()] = cols
    return tables


def gate_sql(
    raw_output: str,
    ddl: str | None = None,
    *,
    dialect: str = "sqlite",
) -> GateResult:
    """Validate single-statement SQL AST and optional DDL table/column existence."""
    if not raw_output.strip():
        return GateResult(passed=False, reason="empty_sql")

    try:
        stmts = [s for s in sqlglot.parse(raw_output, read=dialect) if s is not None]
    except SqlglotError as exc:
        return GateResult(passed=False, reason=f"sql_syntax_error:{exc}")

    if len(stmts) != 1:
        return GateResult(passed=False, reason=f"expected_single_statement:{len(stmts)}")

    stmt = stmts[0]
    if not ddl:
        return GateResult(passed=True)

    try:
        ddl_schema = _extract_ddl_schema(ddl, dialect)
    except SqlglotError as exc:
        return GateResult(passed=False, reason=f"ddl_parse_error:{exc}")

    cte_names = {cte.alias_or_name.lower() for cte in stmt.find_all(exp.CTE) if cte.alias_or_name}
    alias_to_table: dict[str, str] = {}
    referenced_tables: set[str] = set()

    for table in stmt.find_all(exp.Table):
        name = table.name.lower()
        if not name or name in cte_names:
            continue
        if name not in ddl_schema:
            return GateResult(passed=False, reason=f"unknown_table:{name}")
        referenced_tables.add(name)
        alias = table.alias_or_name.lower()
        if alias:
            alias_to_table[alias] = name

    # shortcut: ignores SELECT aliases in ORDER BY/HAVING and column ambiguity across JOINs; tighten once Spider eval surfaces them.
    select_aliases = {
        expr.alias.lower()
        for expr in stmt.find_all(exp.Alias)
        if expr.alias
    }
    for col in stmt.find_all(exp.Column):
        col_name = col.name.lower()
        if not col_name or col_name == "*":
            continue
        if col.table:
            qualifier = col.table.lower()
            if qualifier in cte_names:
                continue
            resolved = alias_to_table.get(qualifier, qualifier)
            if resolved not in ddl_schema:
                return GateResult(passed=False, reason=f"unknown_table:{qualifier}")
            if col_name not in ddl_schema[resolved]:
                return GateResult(passed=False, reason=f"unknown_column:{qualifier}.{col_name}")
        elif col_name not in select_aliases:
            if not any(col_name in ddl_schema[t] for t in referenced_tables):
                return GateResult(passed=False, reason=f"unknown_column:{col_name}")

    return GateResult(passed=True)


def gate_cuad(raw_output: str, source_text: str) -> GateResult:
    """Validate JSON {'quotes': [...]} where every non-empty quote is verbatim in source_text."""
    try:
        payload = json.loads(raw_output)
    except json.JSONDecodeError as exc:
        return GateResult(passed=False, reason=f"invalid_json:{exc.msg}")

    if not isinstance(payload, dict) or not isinstance(payload.get("quotes"), list):
        return GateResult(passed=False, reason="expected_json_object_with_quotes_list")

    quotes = payload["quotes"]
    if not quotes:
        return GateResult(passed=False, reason="empty_quotes_list")

    for i, quote in enumerate(quotes):
        if not isinstance(quote, str) or not quote.strip():
            return GateResult(passed=False, reason=f"empty_or_non_string_quote:{i}")
        if quote not in source_text:
            return GateResult(passed=False, reason=f"quote_not_in_source:{i}")

    return GateResult(passed=True)


def run_gate(adapter: AdapterName, raw_output: str, **kwargs: Any) -> GateResult:
    """Dispatch output verification to the deterministic gate matching the adapter."""
    if adapter == "base":
        return GateResult(passed=bool(raw_output.strip()), reason=None if raw_output.strip() else "empty_output")
    if adapter == "tool_lora":
        schema = kwargs.get("schema")
        if schema is None:
            raise ValueError("tool_lora gate requires schema=BaseModel subclass")
        return gate_tool_call(raw_output, schema)
    if adapter == "sql_lora":
        return gate_sql(raw_output, ddl=kwargs.get("ddl"), dialect=kwargs.get("dialect", "sqlite"))
    if adapter == "cuad_lora":
        source_text = kwargs.get("source_text")
        if source_text is None:
            raise ValueError("cuad_lora gate requires source_text")
        return gate_cuad(raw_output, source_text)
    raise ValueError(f"Unknown adapter: {adapter!r}")
