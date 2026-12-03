"""Shared booking operations used by customer, driver, and admin screens."""

from datetime import datetime, timedelta

from app.database.connection import connect_db


BOOKING_SLOT = timedelta(hours=1)


class BookingService:
    """Class-based booking, cancellation, and driver-assignment operations."""

    def validate_trip(self, pickup, dropoff, booking_date, booking_time):
        return validate_trip(pickup, dropoff, booking_date, booking_time)

    def create(self, customer_id, pickup, dropoff, booking_date, booking_time):
        return create_booking(customer_id, pickup, dropoff, booking_date, booking_time)

    def update(self, booking_id, customer_id, pickup, dropoff, booking_date, booking_time):
        return update_booking(
            booking_id, customer_id, pickup, dropoff, booking_date, booking_time
        )

    def cancel(self, booking_id, customer_id):
        return cancel_booking(booking_id, customer_id)

    def for_customer(self, customer_id):
        return get_customer_bookings(customer_id)

    def for_driver(self, driver_id, upcoming_only=False):
        return get_driver_bookings(driver_id, upcoming_only)

    def for_account(self, account_id, role):
        return get_account_activity(account_id, role)

    def all(self):
        return get_all_bookings()

    def assign_driver(self, booking_id, driver_id):
        return assign_driver(booking_id, driver_id)


def validate_trip(pickup, dropoff, booking_date, booking_time):
    values = (pickup.strip(), dropoff.strip(), booking_date.strip(), booking_time.strip())
    if not all(values):
        raise ValueError("Complete all trip fields.")
    try:
        parsed_date = datetime.strptime(values[2], "%Y-%m-%d")
        parsed_time = datetime.strptime(values[3], "%H:%M")
        if (parsed_date.strftime("%Y-%m-%d") != values[2]
                or parsed_time.strftime("%H:%M") != values[3]):
            raise ValueError
    except ValueError as error:
        raise ValueError("Use date YYYY-MM-DD and time HH:MM (24-hour).") from error
    return values


def _trip_start(booking):
    return datetime.strptime(
        "{} {}".format(booking["booking_date"], booking["booking_time"]),
        "%Y-%m-%d %H:%M",
    )


def _has_conflict(connection, driver_id, booking_date, booking_time, exclude_id=None):
    requested_start = datetime.strptime(
        "{} {}".format(booking_date, booking_time), "%Y-%m-%d %H:%M"
    )
    requested_end = requested_start + BOOKING_SLOT
    rows = connection.execute(
        """
        SELECT id, booking_date, booking_time
        FROM bookings
        WHERE assigned_driver_id = ? AND status = 'booked'
          AND (? IS NULL OR id != ?)
        FOR UPDATE
        """,
        (driver_id, exclude_id, exclude_id),
    ).fetchall()
    for row in rows:
        existing_start = _trip_start(row)
        existing_end = existing_start + BOOKING_SLOT
        if requested_start < existing_end and existing_start < requested_end:
            return True
    return False


def create_booking(customer_id, pickup, dropoff, booking_date, booking_time):
    trip = validate_trip(pickup, dropoff, booking_date, booking_time)
    connection = connect_db()
    try:
        with connection:
            cursor = connection.execute(
                """
                INSERT INTO bookings
                    (customer_id, pickup, dropoff, booking_date, booking_time)
                VALUES (?, ?, ?, ?, ?)
                """,
                (customer_id, *trip),
            )
            return cursor.lastrowid
    finally:
        connection.close()


def update_booking(booking_id, customer_id, pickup, dropoff, booking_date, booking_time):
    trip = validate_trip(pickup, dropoff, booking_date, booking_time)
    connection = connect_db()
    try:
        connection.start_transaction()
        booking = connection.execute(
            """
            SELECT assigned_driver_id FROM bookings
            WHERE id = ? AND customer_id = ? AND status = 'booked'
            FOR UPDATE
            """,
            (booking_id, customer_id),
        ).fetchone()
        if booking is None:
            connection.rollback()
            return False
        driver_id = booking["assigned_driver_id"]
        if driver_id:
            connection.execute(
                "SELECT user_id FROM drivers WHERE user_id = ? FOR UPDATE",
                (driver_id,),
            ).fetchone()
            if _has_conflict(
                connection, driver_id, trip[2], trip[3], booking_id
            ):
                connection.rollback()
                raise ValueError(
                    "This change conflicts with the assigned driver's trip."
                )
        connection.execute(
            """
            UPDATE bookings
            SET pickup = ?, dropoff = ?, booking_date = ?, booking_time = ?
            WHERE id = ?
            """,
            (*trip, booking_id),
        )
        connection.commit()
        return True
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def cancel_booking(booking_id, customer_id):
    connection = connect_db()
    try:
        with connection:
            cursor = connection.execute(
                """
                UPDATE bookings SET status = 'cancelled'
                WHERE id = ? AND customer_id = ? AND status = 'booked'
                """,
                (booking_id, customer_id),
            )
            return cursor.rowcount == 1
    finally:
        connection.close()


def get_customer_bookings(customer_id):
    connection = connect_db()
    try:
        return connection.execute(
            """
            SELECT b.*, d.name AS driver_name
            FROM bookings b
            LEFT JOIN drivers d ON d.user_id = b.assigned_driver_id
            WHERE b.customer_id = ?
            ORDER BY b.booking_date DESC, b.booking_time DESC, b.id DESC
            """,
            (customer_id,),
        ).fetchall()
    finally:
        connection.close()


def get_driver_bookings(driver_id, upcoming_only=False):
    connection = connect_db()
    try:
        query = """
            SELECT b.*, c.name AS customer_name, c.phone AS customer_phone
            FROM bookings b
            JOIN customers c ON c.user_id = b.customer_id
            WHERE b.assigned_driver_id = ? AND b.status = 'booked'
        """
        parameters = [driver_id]
        if upcoming_only:
            query += " AND CONCAT(b.booking_date, ' ', b.booking_time) >= ?"
            parameters.append(datetime.now().strftime("%Y-%m-%d %H:%M"))
        query += " ORDER BY b.booking_date, b.booking_time"
        return connection.execute(query, parameters).fetchall()
    finally:
        connection.close()


def get_account_activity(account_id, role):
    if role == "customer":
        account_filter = "b.customer_id = ?"
    elif role == "driver":
        account_filter = "b.assigned_driver_id = ?"
    else:
        raise ValueError("Activity is available for passenger and driver accounts.")

    connection = connect_db()
    try:
        return connection.execute(
            """
            SELECT b.*, c.name AS customer_name, c.phone AS customer_phone,
                   d.name AS driver_name
            FROM bookings b
            JOIN customers c ON c.user_id = b.customer_id
            LEFT JOIN drivers d ON d.user_id = b.assigned_driver_id
            WHERE {}
            ORDER BY b.booking_date DESC, b.booking_time DESC, b.id DESC
            """.format(account_filter),
            (account_id,),
        ).fetchall()
    finally:
        connection.close()


def get_all_bookings():
    connection = connect_db()
    try:
        return connection.execute(
            """
            SELECT b.*, c.name AS customer_name, c.phone AS customer_phone,
                   d.name AS driver_name
            FROM bookings b
            JOIN customers c ON c.user_id = b.customer_id
            LEFT JOIN drivers d ON d.user_id = b.assigned_driver_id
            ORDER BY b.booking_date DESC, b.booking_time DESC, b.id DESC
            """
        ).fetchall()
    finally:
        connection.close()


def assign_driver(booking_id, driver_id):
    connection = connect_db()
    try:
        connection.start_transaction()
        booking = connection.execute(
            """
            SELECT booking_date, booking_time, assigned_driver_id
            FROM bookings
            WHERE id = ? AND status = 'booked'
            FOR UPDATE
            """,
            (booking_id,),
        ).fetchone()
        if booking is None or booking["assigned_driver_id"] is not None:
            connection.rollback()
            return False
        driver = connection.execute(
            "SELECT user_id FROM drivers WHERE user_id = ? FOR UPDATE",
            (driver_id,),
        ).fetchone()
        if driver is None:
            connection.rollback()
            return False
        if _has_conflict(
            connection, driver_id, booking["booking_date"], booking["booking_time"],
            booking_id,
        ):
            connection.rollback()
            raise ValueError("That driver already has a trip during this one-hour slot.")
        cursor = connection.execute(
            """
            UPDATE bookings SET assigned_driver_id = ?
            WHERE id = ? AND status = 'booked'
              AND assigned_driver_id IS NULL
            """,
            (driver_id, booking_id),
        )
        connection.commit()
        return cursor.rowcount == 1
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
