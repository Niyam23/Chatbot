"""Dynamic MySQL data access layer."""

from __future__ import annotations

from typing import Optional

from database import Database
from hybrid_config import HybridConfig
from query_builder import QueryBuilder
from schema import Schema


class MySQLRetriever:
    """Fetches data from MySQL using a dynamically generated query."""

    def __init__(self) -> None:
        self.db = Database(HybridConfig)
        self.schema = Schema(self.db)
        self.query_builder = QueryBuilder(self.schema)

    def query(self, question: str) -> Optional[dict]:
        """Runs a dynamically generated query against the database."""
        sql, params = self.query_builder.build_query(question)
        if not sql:
            return None

        rows = self.db.execute_query(sql, params)
        if not rows:
            return "No results found."

        summary = self._format_summary(rows)
        return {"summary": summary, "rows": rows}

    def _format_summary(self, rows: list[dict]) -> str:
        """Formats a summary of the query results."""
        if not rows:
            return "No results found."

        lines = []
        for row in rows[:5]:  # Limit summary to 5 rows
            desc = ", ".join(
                f"{key.replace('_', ' ').title()}: {value}"
                for key, value in row.items()
                if value is not None
            )
            lines.append(f"- {desc}")

        summary = "Query Results:\n" + "\n".join(lines)
        if len(rows) > 5:
            summary += f"\n(showing 5 of {len(rows)} results)"
        return summary

    def close(self) -> None:
        """Closes the database connection."""
        self.db.close()

    def __del__(self) -> None:  # pragma: no cover - defensive cleanup
        try:
            self.close()
        except Exception:
            pass
