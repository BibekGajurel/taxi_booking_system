"""MySQL connection configuration and connection helpers."""

import os

import mysql.connector

from app.core.config import ENV_FILE


DatabaseError = mysql.connector.Error
IntegrityError = mysql.connector.IntegrityError


class DatabaseConfigurationError(RuntimeError):
    """Raised when required MySQL connection settings are missing or invalid."""


class ExecutionResult:
    def __init__(self, lastrowid, rowcount):
        self.lastrowid = lastrowid
        self.rowcount = rowcount


class DatabaseConnection:
    """Provide dictionary rows and SQLite-style execute calls for MySQL."""

    def __init__(self, connection):
        self._connection = connection

    def execute(self, query, parameters=()):
        cursor = self._connection.cursor(dictionary=True)
        cursor.execute(query.replace("?", "%s"), parameters)
        if not cursor.with_rows:
            result = ExecutionResult(cursor.lastrowid, cursor.rowcount)
            cursor.close()
            return result
        return cursor

    def start_transaction(self):
        self._connection.start_transaction()

    def commit(self):
        self._connection.commit()

    def rollback(self):
        self._connection.rollback()

    def close(self):
        self._connection.close()

    def __enter__(self):
        return self

    def __exit__(self, error_type, error, traceback):
        del error, traceback
        if error_type is None:
            self.commit()
        else:
            self.rollback()
        return False


def connect_db():
    """Open a dictionary-row MySQL connection using local environment settings."""
    user = os.getenv("MYSQL_USER")
    password = os.getenv("MYSQL_PASSWORD")
    if not user or password is None:
        raise DatabaseConfigurationError(
            "Set MYSQL_USER and MYSQL_PASSWORD in the local .env file. "
            "See .env.example."
        )
    try:
        port = int(os.getenv("MYSQL_PORT", "3306"))
    except ValueError as error:
        raise DatabaseConfigurationError(
            "MYSQL_PORT must be a valid port number."
        ) from error

    connection = mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "127.0.0.1"),
        port=port,
        user=user,
        password=password,
        database=os.getenv("MYSQL_DATABASE", "nepal_ride"),
        charset="utf8mb4",
    )
    return DatabaseConnection(connection)
