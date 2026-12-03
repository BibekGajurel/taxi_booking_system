# NepalRide Taxi Booking System

## Setup and run

1. Install the dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

2. In MySQL Workbench, open and execute `app/database/schema.sql` against your
   local MySQL Server. Workbench is the client; the MySQL Server service must
   be running.
3. Create a local app user in Workbench and grant it access to the database.
   Choose your own password:

   ```sql
   CREATE USER 'nepal_ride_app'@'127.0.0.1'
       IDENTIFIED BY 'choose-a-strong-password';
   GRANT ALL PRIVILEGES ON nepal_ride.*
       TO 'nepal_ride_app'@'127.0.0.1';
   ```

4. Copy `.env.example` to `.env` and set `MYSQL_PASSWORD` to your chosen
   password. `.env` is ignored by Git and should not be shared.
5. If `data/nepal_ride.db` contains SQLite records to migrate, run:

   ```powershell
   python -m scripts.migrate_sqlite_to_mysql
   ```

   The migration stops if any target table already contains rows and never
   modifies the SQLite source file.
6. Start the application:

   ```powershell
   python main.py
   ```

The login screen uses `assets/images/login_background.png` when it is
available, and opens without it. The local SQLite database is ignored by Git.

Create the first administrator from the login screen by selecting
**Administrator** and **SIGN UP**. The first administrator chooses their own
username and password. This bootstrap action is disabled once an administrator
exists. Drivers and passengers can register themselves.

Administrators can manage accounts, review bookings, and assign active bookings
to drivers. A passenger with booking history cannot be deleted, preserving trip
history; deleting a driver leaves their bookings unassigned. Assignments are
transactional and reject overlapping one-hour driver time slots.

## Project layout

See [docs/project_structure.md](docs/project_structure.md) for the complete
directory tree. Application code is grouped under `app/` by responsibility:

- `app/core/config.py` centralizes project paths and loads the root `.env`.
- `app/database/` contains MySQL connection code, repository operations, and
  the schema.
- `app/authentication/`, `app/dashboards/`, and `app/ui/` contain login,
  role-specific screens, and shared UI.
- `app/services/booking.py` handles booking validation and trip operations.
- `scripts/` contains the SQLite-to-MySQL migration command.
- `data/` is the location for local, Git-ignored SQLite data.
- `assets/images/` contains the login background. No separate logo image was
  present in the original project.

## Tests

Run the test suite from the project root:

```powershell
python -m unittest discover -s tests -v
```
