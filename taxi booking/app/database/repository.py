"""Account and profile persistence operations for NepalRide."""

from app.core.config import SCHEMA_PATH
from app.database.connection import (
    DatabaseError,
    IntegrityError,
    connect_db,
)


class DatabaseRepository:
    """Class-based access to account and profile persistence."""

    def initialize(self):
        return initialize_database()

    def authenticate(self, username, role):
        return authenticate(username, role)

    def administrator_exists(self):
        return administrator_exists()

    def create_customer(self, username, password_hash, salt, name, email):
        return create_customer(username, password_hash, salt, name, email)

    def create_driver(self, username, password_hash, salt, name, phone):
        return create_driver(username, password_hash, salt, name, phone)

    def create_initial_administrator(self, username, password_hash, salt):
        return create_initial_administrator(username, password_hash, salt)

    def get_profile(self, user_id, role):
        return get_profile(user_id, role)

    def update_profile(self, user_id, role, username, name=None, email=None, phone=None):
        return update_profile(user_id, role, username, name, email, phone)

    def get_drivers(self):
        return get_drivers()

    def get_accounts(self):
        return get_accounts()

    def delete_driver(self, driver_id):
        return delete_driver(driver_id)

    def delete_customer(self, customer_id):
        return delete_customer(customer_id)

    def reset_account_password(self, user_id, role, password_hash, salt):
        return reset_account_password(user_id, role, password_hash, salt)


def initialize_database():
    """Create missing tables from the schema shared with MySQL Workbench."""
    connection = connect_db()
    try:
        statements = SCHEMA_PATH.read_text(encoding="utf-8").split(";")
        for statement in statements:
            statement = statement.strip()
            if not statement:
                continue
            upper_statement = statement.upper()
            if upper_statement.startswith(("CREATE DATABASE", "USE ")):
                continue
            connection.execute(statement)
    finally:
        connection.close()


def _insert_user(connection, username, password_hash, salt, role):
    cursor = connection.execute(
        """
        INSERT INTO users (username, password_hash, salt, role)
        VALUES (?, ?, ?, ?)
        """,
        (username, password_hash, salt, role),
    )
    return cursor.lastrowid


def create_customer(username, password_hash, salt, name, email):
    connection = connect_db()
    try:
        with connection:
            user_id = _insert_user(
                connection, username, password_hash, salt, "customer"
            )
            connection.execute(
                """
                INSERT INTO customers (user_id, name, address, phone, email)
                VALUES (?, ?, ?, ?, ?)
                """,
                (user_id, name, "", "", email),
            )
        return user_id
    finally:
        connection.close()


def create_driver(username, password_hash, salt, name, phone):
    connection = connect_db()
    try:
        with connection:
            user_id = _insert_user(
                connection, username, password_hash, salt, "driver"
            )
            connection.execute(
                "INSERT INTO drivers (user_id, name, phone) VALUES (?, ?, ?)",
                (user_id, name, phone),
            )
        return user_id
    finally:
        connection.close()


def delete_driver(driver_id):
    """Delete a driver and leave their bookings unassigned."""
    connection = connect_db()
    try:
        with connection:
            driver = connection.execute(
                "SELECT 1 FROM users WHERE id = ? AND role = 'driver'",
                (driver_id,),
            ).fetchone()
            if driver is None:
                return False
            connection.execute(
                "UPDATE bookings SET assigned_driver_id = NULL "
                "WHERE assigned_driver_id = ?",
                (driver_id,),
            )
            cursor = connection.execute(
                "DELETE FROM users WHERE id = ? AND role = 'driver'",
                (driver_id,),
            )
            return cursor.rowcount == 1
    finally:
        connection.close()


def delete_customer(customer_id):
    """Delete a passenger account only when it has no booking history."""
    connection = connect_db()
    try:
        connection.start_transaction()
        customer = connection.execute(
            "SELECT id FROM users WHERE id = ? AND role = 'customer' FOR UPDATE",
            (customer_id,),
        ).fetchone()
        if customer is None:
            connection.rollback()
            return False
        booking_count = connection.execute(
            "SELECT COUNT(*) AS total FROM bookings WHERE customer_id = ?",
            (customer_id,),
        ).fetchone()["total"]
        if booking_count:
            raise ValueError(
                "This passenger has booking history and cannot be deleted."
            )
        cursor = connection.execute(
            "DELETE FROM users WHERE id = ? AND role = 'customer'",
            (customer_id,),
        )
        connection.commit()
        return cursor.rowcount == 1
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def create_initial_administrator(username, password_hash, salt):
    """Create the first administrator only, with the supplied credentials."""
    connection = connect_db()
    try:
        connection.start_transaction()
        existing = connection.execute(
            "SELECT 1 FROM users WHERE role = 'administrator' "
            "LIMIT 1 FOR UPDATE"
        ).fetchone()
        if existing:
            connection.rollback()
            return False
        _insert_user(connection, username, password_hash, salt, "administrator")
        connection.commit()
        return True
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def administrator_exists():
    connection = connect_db()
    try:
        return connection.execute(
            "SELECT 1 FROM users WHERE role = 'administrator' LIMIT 1"
        ).fetchone() is not None
    finally:
        connection.close()


def authenticate(username, role):
    connection = connect_db()
    try:
        return connection.execute(
            """
            SELECT id, username, password_hash, salt, role
            FROM users WHERE username = ? AND role = ?
            """,
            (username, role),
        ).fetchone()
    finally:
        connection.close()


def get_profile(user_id, role):
    profile_queries = {
        "customer": """
            SELECT u.username, u.role, c.name, c.email
            FROM users u JOIN customers c ON c.user_id = u.id
            WHERE u.id = ? AND u.role = ?
        """,
        "driver": """
            SELECT u.username, u.role, d.name, d.phone
            FROM users u JOIN drivers d ON d.user_id = u.id
            WHERE u.id = ? AND u.role = ?
        """,
        "administrator": """
            SELECT username, role FROM users
            WHERE id = ? AND role = ?
        """,
    }
    if role not in profile_queries:
        raise ValueError("Invalid account role.")
    connection = connect_db()
    try:
        return connection.execute(
            profile_queries[role], (user_id, role)
        ).fetchone()
    finally:
        connection.close()


def update_profile(user_id, role, username, name=None, email=None, phone=None):
    if len(username.strip()) < 3:
        raise ValueError("Username needs at least 3 characters.")
    if role not in ("customer", "driver", "administrator"):
        raise ValueError("Invalid account role.")
    if role == "customer" and (not name or not email):
        raise ValueError("Customer name and email are required.")
    if role == "driver" and (not name or not phone):
        raise ValueError("Driver name and phone number are required.")

    connection = connect_db()
    try:
        with connection:
            account = connection.execute(
                "SELECT id FROM users WHERE id = ? AND role = ? FOR UPDATE",
                (user_id, role),
            ).fetchone()
            if account is None:
                return False
            connection.execute(
                "UPDATE users SET username = ? WHERE id = ?",
                (username, user_id),
            )
            if role == "customer":
                connection.execute(
                    "UPDATE customers SET name = ?, email = ? WHERE user_id = ?",
                    (name, email, user_id),
                )
            elif role == "driver":
                connection.execute(
                    "UPDATE drivers SET name = ?, phone = ? WHERE user_id = ?",
                    (name, phone, user_id),
                )
        return True
    finally:
        connection.close()


def get_drivers():
    connection = connect_db()
    try:
        return connection.execute(
            """
            SELECT users.id, users.username, drivers.name
            FROM users JOIN drivers ON drivers.user_id = users.id
            ORDER BY drivers.name
            """
        ).fetchall()
    finally:
        connection.close()


def get_accounts():
    connection = connect_db()
    try:
        return connection.execute(
            """
            SELECT u.id, u.username, u.role,
                   COALESCE(c.name, d.name) AS name,
                   COALESCE(c.phone, d.phone) AS phone,
                   c.email
            FROM users u
            LEFT JOIN customers c ON c.user_id = u.id
            LEFT JOIN drivers d ON d.user_id = u.id
            WHERE u.role IN ('customer', 'driver')
            ORDER BY u.role, name, u.username
            """
        ).fetchall()
    finally:
        connection.close()


def reset_account_password(user_id, role, password_hash, salt):
    if role not in ("customer", "driver"):
        raise ValueError("Only passenger and driver passwords can be reset.")
    connection = connect_db()
    try:
        with connection:
            cursor = connection.execute(
                """
                UPDATE users SET password_hash = ?, salt = ?
                WHERE id = ? AND role = ?
                """,
                (password_hash, salt, user_id, role),
            )
            return cursor.rowcount == 1
    finally:
        connection.close()
