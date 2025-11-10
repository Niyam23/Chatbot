"""Builds SQL queries from natural language questions."""

from __future__ import annotations

import re


class QueryBuilder:
    """Dynamically builds SQL queries."""

    def __init__(self, schema):
        self._schema = schema
        self._table_tokens: dict[str, set[str]] = {}
        self._column_tokens: dict[str, dict[str, set[str]]] = {}
        self._prepare_tokens()

    def _prepare_tokens(self):
        """Prepares tokens for matching tables and columns."""
        for table in self._schema.get_tables():
            self._table_tokens[table] = self._tokenize(table)
            self._column_tokens[table] = {}
            for column in self._schema.get_columns(table):
                self._column_tokens[table][column] = self._tokenize(column)

    @staticmethod
    def _tokenize(text: str) -> set[str]:
        """Simple tokenizer that splits by space and underscores."""
        return set(re.split(r"[_\s]+", text.lower()))

    def build_query(self, question: str) -> tuple[str, tuple | None]:
        """Builds a SQL query from a question."""
        q_tokens = self._tokenize(question)
        matched_tables = self._match_tables(q_tokens)

        if not matched_tables:
            return "SELECT 'No relevant table found' AS result", None

        # For simplicity, we'll focus on the most likely table.
        primary_table = matched_tables[0]
        matched_columns = self._match_columns(primary_table, q_tokens)

        select_clause = ", ".join(f"`{col}`" for col in matched_columns) or "*"
        sql = f"SELECT {select_clause} FROM `{primary_table}`"

        # Simple WHERE clause logic (can be expanded).
        value = self._extract_value(question)
        if value and matched_columns:
            sql += f" WHERE `{matched_columns[0]}` LIKE %s"
            return sql, (f"%{value}%",)

        return sql + " LIMIT 10", None

    def _match_tables(self, q_tokens: set[str]) -> list[str]:
        """Finds tables that match the question tokens."""
        scores = {}
        for table, t_tokens in self._table_tokens.items():
            scores[table] = len(q_tokens.intersection(t_tokens))
        return sorted(scores, key=scores.get, reverse=True)

    def _match_columns(self, table: str, q_tokens: set[str]) -> list[str]:
        """Finds columns in a table that match the question tokens."""
        scores = {}
        for column, c_tokens in self._column_tokens[table].items():
            scores[column] = len(q_tokens.intersection(c_tokens))
        return sorted(
            [col for col, score in scores.items() if score > 0],
            key=scores.get,
            reverse=True,
        )

    @staticmethod
    def _extract_value(question: str) -> str | None:
        """Extracts a potential value from the question."""
        match = re.search(r"['\"]([^'\"]+)['\"]", question)
        if match:
            return match.group(1)
        return None
