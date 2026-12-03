# Project structure

```text
NepalRide/
├── main.py
├── requirements.txt
├── README.md
├── .env.example
├── .gitignore
├── app/
│   ├── __init__.py
│   ├── core/
│   │   ├── __init__.py
│   │   └── config.py
│   ├── database/
│   │   ├── __init__.py
│   │   ├── connection.py
│   │   ├── repository.py
│   │   └── schema.sql
│   ├── authentication/
│   │   ├── __init__.py
│   │   └── login.py
│   ├── dashboards/
│   │   ├── __init__.py
│   │   ├── admin.py
│   │   ├── customer.py
│   │   └── driver.py
│   ├── services/
│   │   ├── __init__.py
│   │   └── booking.py
│   └── ui/
│       ├── __init__.py
│       ├── components.py
│       └── profile_dialog.py
├── assets/
│   ├── images/
│   │   └── login_background.png
│   └── icons/
├── data/
│   └── nepal_ride.db (local, ignored by Git)
├── scripts/
│   ├── __init__.py
│   └── migrate_sqlite_to_mysql.py
├── docs/
│   └── project_structure.md
└── tests/
    └── test_admin_booking_flow.py
```

The login background is the existing image asset. A separate `logo.png` was
not present in the original project.
