"""Database connection handler."""

from __future__ import annotations

try:
    import mysql.connector
    from mysql.connector import Error
except ModuleNotFoundError:  # pragma: no cover - runtime fallback
    mysql = None
    Error = Exception


class Database:
    """Manages the connection to the MySQL database."""

    def __init__(self, config):
        if mysql is None:
            raise RuntimeError(
                "mysql-connector-python is required but not installed. "
                "Install it and restart the app."
            )
        try:
            print("Connecting to MySQL...")
            self.conn = mysql.connector.connect(
                host=config.MYSQL_HOST,
                port=config.MYSQL_PORT,
                user=config.MYSQL_USER,
                password=config.MYSQL_PASSWORD,
                database=config.MYSQL_DATABASE,
            )
            self.cursor = self.conn.cursor(dictionary=True)
            print("MySQL connection established.")
        except Error as exc:
            raise RuntimeError(f"Unable to connect to MySQL: {exc}") from exc

    def execute_query(self, query: str, params: tuple | None = None) -> list[dict]:
        """Executes a SQL query and returns the results."""
        try:
            self.cursor.execute(query, params or ())
            return self.cursor.fetchall()
        except Error as exc:
            print(f"MySQL error: {exc}")
            return []

    def close(self):
        """Closes the database connection."""
        if hasattr(self, "cursor") and self.cursor:
            self.cursor.close()
        if hasattr(self, "conn") and self.conn:
            self.conn.close()

    def __del__(self):  # pragma: no cover - defensive cleanup
        try:
            self.close()
        except Error:
            pass
