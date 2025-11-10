"""Database schema introspector and cache."""

from __future__ import annotations


class Schema:
    """Caches database schema information."""

    def __init__(self, db):
        self._db = db
        self._table_columns: dict[str, list[str]] = {}
        self._table_relations: dict[str, list[dict]] = {}
        self.refresh()

    def refresh(self):
        """Refreshes the schema from the database."""
        self._table_columns.clear()
        self._table_relations.clear()
        self._discover_tables_and_columns()
        self._discover_relationships()

    def _discover_tables_and_columns(self):
        """Discovers tables and their columns."""
        tables = self._db.execute_query("SHOW TABLES")
        for table_row in tables:
            table_name = next(iter(table_row.values()))
            columns = self._db.execute_query(f"SHOW COLUMNS FROM `{table_name}`")
            self._table_columns[table_name] = [
                col["Field"] for col in columns if "Field" in col
            ]

    def _discover_relationships(self):
        """Discovers foreign key relationships between tables."""
        query = """
            SELECT
                TABLE_NAME,
                COLUMN_NAME,
                REFERENCED_TABLE_NAME,
                REFERENCED_COLUMN_NAME
            FROM
                INFORMATION_SCHEMA.KEY_COLUMN_USAGE
            WHERE
                REFERENCED_TABLE_SCHEMA = DATABASE()
        """
        relations = self._db.execute_query(query)
        for rel in relations:
            table = rel["TABLE_NAME"]
            if table not in self._table_relations:
                self._table_relations[table] = []
            self._table_relations[table].append(rel)

    def get_tables(self) -> list[str]:
        """Returns a list of table names."""
        return list(self._table_columns.keys())

    def get_columns(self, table: str) -> list[str]:
        """Returns a list of column names for a given table."""
        return self._table_columns.get(table, [])

    def get_relations(self, table: str) -> list[dict]:
        """Returns a list of foreign key relationships for a given table."""
        return self._table_relations.get(table, [])
