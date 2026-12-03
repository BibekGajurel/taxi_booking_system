import unittest
from unittest.mock import Mock, patch

from app.database import repository as database
from app.services import booking


class Result:
    def __init__(self, row=None, rows=None, rowcount=0):
        self.row = row
        self.rows = rows or []
        self.rowcount = rowcount

    def fetchone(self):
        return self.row

    def fetchall(self):
        return self.rows


class BookingAssignmentTests(unittest.TestCase):
    def test_assignment_does_not_replace_an_existing_driver(self):
        connection = Mock()
        connection.execute.return_value = Result(
            row={"assigned_driver_id": 41}
        )

        with patch("app.services.booking.connect_db", return_value=connection):
            assigned = booking.assign_driver(8, 52)

        self.assertFalse(assigned)
        connection.rollback.assert_called_once()
        connection.commit.assert_not_called()
        self.assertEqual(connection.execute.call_count, 1)

    def test_assignment_sets_driver_for_unassigned_booking(self):
        connection = Mock()
        connection.execute.side_effect = [
            Result(row={
                "booking_date": "2026-12-10",
                "booking_time": "12:00",
                "assigned_driver_id": None,
            }),
            Result(row={"user_id": 52}),
            Result(rows=[]),
            Result(rowcount=1),
        ]

        with patch("app.services.booking.connect_db", return_value=connection):
            assigned = booking.assign_driver(8, 52)

        self.assertTrue(assigned)
        connection.commit.assert_called_once()
        connection.rollback.assert_not_called()

    def test_driver_activity_filters_to_assigned_bookings(self):
        connection = Mock()
        connection.execute.return_value = Result(rows=[])

        with patch("app.services.booking.connect_db", return_value=connection):
            booking.get_account_activity(52, "driver")

        query, parameters = connection.execute.call_args.args
        self.assertIn("WHERE b.assigned_driver_id = ?", query)
        self.assertEqual(parameters, (52,))

    def test_activity_rejects_non_passenger_and_driver_roles(self):
        with self.assertRaises(ValueError):
            booking.get_account_activity(10, "administrator")


class PassengerDeletionTests(unittest.TestCase):
    def test_passenger_with_booking_history_cannot_be_deleted(self):
        connection = Mock()
        connection.execute.side_effect = [
            Result(row={"id": 10}),
            Result(row={"total": 1}),
        ]

        with patch(
            "app.database.repository.connect_db", return_value=connection
        ):
            with self.assertRaisesRegex(ValueError, "booking history"):
                database.delete_customer(10)

        connection.rollback.assert_called_once()
        connection.commit.assert_not_called()


if __name__ == "__main__":
    unittest.main()
