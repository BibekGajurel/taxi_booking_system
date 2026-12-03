"""Copy the existing SQLite NepalRide data into an empty MySQL database."""

import sqlite3
from pathlib import Path

from app.core.config import SQLITE_DATABASE
from app.database import repository as database
from app.database.connection import connect_db


SOURCE_DATABASE = SQLITE_DATABASE
TABLE_COLUMNS = {
    "users": ("id", "username", "password_hash", "salt", "role"),
    "customers": ("user_id", "name", "address", "phone", "email"),
    "drivers": ("user_id", "name", "phone"),
    "bookings": (
        "id", "customer_id", "assigned_driver_id", "pickup", "dropoff",
        "booking_date", "booking_time", "status",
    ),
}


class MySQLMigrator:
    def __init__(self, source_database=SOURCE_DATABASE):
        self.source_database = source_database

    def migrate(self):
        if self.source_database != SOURCE_DATABASE:
            raise NotImplementedError(
                "Custom migration source paths are not supported."
            )
        return migrate()


def migrate():
    if not SOURCE_DATABASE.exists():
        raise FileNotFoundError(
            "The SQLite database was not found: {}".format(SOURCE_DATABASE)
        )

    database.initialize_database()
    source_uri = "{}?mode=ro".format(SOURCE_DATABASE.as_uri())
    with sqlite3.connect(source_uri, uri=True) as source:
        source.row_factory = sqlite3.Row
        rows = {
            table: source.execute("SELECT * FROM {}".format(table)).fetchall()
            for table in TABLE_COLUMNS
        }

    connection = connect_db()
    try:
        with connection:
            for table in TABLE_COLUMNS:
                count = connection.execute(
                    "SELECT COUNT(*) AS total FROM {}".format(table)
                ).fetchone()["total"]
                if count:
                    raise ValueError(
                        "MySQL table '{}' is not empty; migration stopped "
                        "without changing either database.".format(table)
                    )

            for table, columns in TABLE_COLUMNS.items():
                column_list = ", ".join(columns)
                placeholders = ", ".join("?" for _ in columns)
                query = "INSERT INTO {} ({}) VALUES ({})".format(
                    table, column_list, placeholders
                )
                for row in rows[table]:
                    connection.execute(query, tuple(row[column] for column in columns))
    finally:
        connection.close()

    print(
        "Migrated {} users, {} customers, {} drivers, and {} bookings. "
        "The SQLite database was not changed.".format(
            len(rows["users"]),
            len(rows["customers"]),
            len(rows["drivers"]),
            len(rows["bookings"]),
        )
    )


if __name__ == "__main__":
    MySQLMigrator().migrate()
