"""Administrator dashboard for bookings, accounts, and trip activity."""

import tkinter as tk
from tkinter import messagebox, ttk

from app.authentication.login import hash_password
from app.database import repository as database
from app.services import booking
from app.ui import components as ui
from app.ui import profile_dialog


class AdministratorDashboard:
    def __init__(self, window, user, on_logout):
        self.window = window
        self.user = user
        self.on_logout = on_logout

    def open(self):
        return open_dashboard(self.window, self.user, self.on_logout)


def open_dashboard(window, user, on_logout):
    window.title("NepalRide | Administrator")
    window.geometry("1320x780")
    window.minsize(1080, 680)
    window.configure(bg=ui.BACKGROUND)
    ui.configure_styles(window)

    header_actions, username_label = ui.create_header(
        window, "Administrator dashboard",
        "Manage trips, accounts, and passenger/driver activity",
        user["username"],
    )
    ui.add_header_button(
        header_actions, "Profile",
        lambda: profile_dialog.open_profile(window, user, username_label),
        primary=True,
    )
    ui.add_header_button(header_actions, "Log out", on_logout)

    content = tk.Frame(window, bg=ui.BACKGROUND, padx=22, pady=18)
    content.pack(fill="both", expand=True)
    stats = ui.create_stat_cards(
        content,
        [("bookings", "All bookings", 0), ("active", "Active", 0),
         ("unassigned", "Unassigned", 0), ("drivers", "Drivers", 0),
         ("passengers", "Passengers", 0)],
    )
    tabs = ttk.Notebook(content, style="Dashboard.TNotebook")
    tabs.pack(fill="both", expand=True)
    drivers = []
    accounts = []
    bookings = {}

    booking_tab = ttk.Frame(tabs)
    tabs.add(booking_tab, text="Bookings")
    booking_card = tk.Frame(
        booking_tab, bg=ui.CARD, padx=12, pady=12,
        highlightthickness=1, highlightbackground=ui.BORDER,
    )
    booking_card.pack(fill="both", expand=True, padx=8, pady=8)
    booking_toolbar = tk.Frame(booking_card, bg=ui.CARD)
    booking_toolbar.pack(fill="x", pady=(0, 10))
    tk.Label(
        booking_toolbar, text="Assign bookings to a driver",
        bg=ui.CARD, fg=ui.NAVY, font=("Arial", 11, "bold"),
    ).pack(side="left", padx=(0, 12))
    driver_choice = ttk.Combobox(
        booking_toolbar, state="readonly", width=28,
        style="Dashboard.TCombobox",
    )
    driver_choice.pack(side="left", padx=(0, 8))

    booking_columns = (
        "passenger", "phone", "date", "time", "pickup", "dropoff", "driver", "status"
    )
    booking_labels = {
        "passenger": "Passenger", "phone": "Phone", "date": "Date",
        "time": "Time", "pickup": "Pickup", "dropoff": "Drop-off",
        "driver": "Driver", "status": "Status",
    }
    booking_area = tk.Frame(booking_card, bg=ui.CARD)
    booking_area.pack(fill="both", expand=True)
    booking_table = ttk.Treeview(
        booking_area, columns=booking_columns, show="headings", height=14,
        style="Dashboard.Treeview",
    )
    for column in booking_columns:
        booking_table.heading(column, text=booking_labels[column])
        booking_table.column(
            column,
            width=175 if column in ("pickup", "dropoff") else 115,
            minwidth=85,
        )
    booking_table.tag_configure("alternate", background="#f6f9fc")
    booking_scroll = ttk.Scrollbar(
        booking_area, orient="vertical", command=booking_table.yview
    )
    booking_table.pack(side="left", fill="both", expand=True)
    booking_scroll.pack(side="right", fill="y")
    booking_table.configure(yscrollcommand=booking_scroll.set)

    def refresh_bookings():
        nonlocal bookings
        booking_table.delete(*booking_table.get_children())
        try:
            trips = booking.get_all_bookings()
        except database.DatabaseError as error:
            messagebox.showerror("Booking refresh failed", str(error))
            return
        bookings = {trip["id"]: trip for trip in trips}
        stats["bookings"].configure(text=len(trips))
        stats["active"].configure(
            text=sum(trip["status"] == "booked" for trip in trips)
        )
        stats["unassigned"].configure(
            text=sum(
                trip["status"] == "booked"
                and trip["assigned_driver_id"] is None
                for trip in trips
            )
        )
        for index, trip in enumerate(trips):
            booking_table.insert(
                "", "end", iid=str(trip["id"]),
                values=(trip["customer_name"], trip["customer_phone"],
                        trip["booking_date"], trip["booking_time"], trip["pickup"],
                        trip["dropoff"], trip["driver_name"] or "Not assigned",
                        trip["status"].title()),
                tags=("alternate",) if index % 2 else (),
            )

    def assign_selected():
        selection = booking_table.selection()
        if not selection:
            messagebox.showwarning("Select a booking", "Choose a booking first.")
            return
        if not drivers or driver_choice.current() < 0:
            messagebox.showwarning(
                "No drivers", "Add a driver account before assigning a trip."
            )
            return
        if booking_table.item(selection[0], "values")[-1] != "Booked":
            messagebox.showwarning(
                "Cancelled booking", "A cancelled booking cannot be assigned."
            )
            return
        trip = bookings.get(int(selection[0]))
        if trip is None:
            messagebox.showwarning(
                "Booking unavailable", "Refresh the list and select a booking again."
            )
            return
        if trip["assigned_driver_id"] is not None:
            messagebox.showwarning(
                "Booking already assigned",
                "This booking already has a driver assigned.",
            )
            return
        try:
            assigned = booking.assign_driver(
                int(selection[0]), drivers[driver_choice.current()]["id"]
            )
        except (ValueError, database.DatabaseError) as error:
            messagebox.showerror("Assignment failed", str(error))
            return
        if not assigned:
            messagebox.showerror(
                "Assignment failed", "The booking could not be updated."
            )
            return
        refresh_bookings()
        messagebox.showinfo("Assignment saved", "The driver assignment was saved.")

    ui.add_header_button(
        booking_toolbar, "Assign selected booking", assign_selected, primary=True
    )
    ui.add_header_button(booking_toolbar, "Refresh", refresh_bookings)

    account_tab = ttk.Frame(tabs)
    tabs.add(account_tab, text="Accounts & activity")
    account_card = tk.Frame(
        account_tab, bg=ui.CARD, padx=12, pady=12,
        highlightthickness=1, highlightbackground=ui.BORDER,
    )
    account_card.pack(fill="both", expand=True, padx=8, pady=8)
    account_toolbar = tk.Frame(account_card, bg=ui.CARD)
    account_toolbar.pack(fill="x", pady=(0, 10))
    tk.Label(
        account_toolbar, text="Passenger and driver accounts",
        bg=ui.CARD, fg=ui.NAVY, font=("Arial", 11, "bold"),
    ).pack(side="left", padx=(0, 12))

    account_columns = ("role", "name", "username", "phone", "email")
    account_labels = {
        "role": "Role", "name": "Name", "username": "Username",
        "phone": "Phone", "email": "Email",
    }
    account_area = tk.Frame(account_card, bg=ui.CARD)
    account_area.pack(fill="both", expand=True)
    account_table = ttk.Treeview(
        account_area, columns=account_columns, show="headings", height=7,
        style="Dashboard.Treeview",
    )
    for column in account_columns:
        account_table.heading(column, text=account_labels[column])
        account_table.column(
            column, width=190 if column in ("name", "username") else 150,
            minwidth=90,
        )
    account_table.tag_configure("alternate", background="#f6f9fc")
    account_scroll = ttk.Scrollbar(
        account_area, orient="vertical", command=account_table.yview
    )
    account_table.pack(side="left", fill="both", expand=True)
    account_scroll.pack(side="right", fill="y")
    account_table.configure(yscrollcommand=account_scroll.set)

    activity_title = tk.Label(
        account_card, text="Select an account to see its trip activity.",
        bg=ui.CARD, fg=ui.NAVY, font=("Arial", 10, "bold"),
    )
    activity_title.pack(anchor="w", pady=(12, 8))
    activity_area = tk.Frame(account_card, bg=ui.CARD)
    activity_area.pack(fill="both", expand=True)
    activity_columns = ("date", "time", "activity", "pickup", "dropoff", "other", "status")
    activity_labels = {
        "date": "Date", "time": "Time", "activity": "Activity",
        "pickup": "Pickup", "dropoff": "Drop-off", "other": "Other party",
        "status": "Status",
    }
    activity_table = ttk.Treeview(
        activity_area, columns=activity_columns, show="headings", height=7,
        style="Dashboard.Treeview",
    )
    for column in activity_columns:
        activity_table.heading(column, text=activity_labels[column])
        activity_table.column(
            column,
            width=165 if column in ("pickup", "dropoff") else 115,
            minwidth=80,
        )
    activity_table.tag_configure("alternate", background="#f6f9fc")
    activity_scroll = ttk.Scrollbar(
        activity_area, orient="vertical", command=activity_table.yview
    )
    activity_table.pack(side="left", fill="both", expand=True)
    activity_scroll.pack(side="right", fill="y")
    activity_table.configure(yscrollcommand=activity_scroll.set)

    def selected_account():
        selection = account_table.selection()
        if not selection:
            return None
        account_id = int(selection[0])
        return next((row for row in accounts if row["id"] == account_id), None)

    def refresh_activity():
        activity_table.delete(*activity_table.get_children())
        account = selected_account()
        if account is None:
            activity_title.configure(
                text="Select an account to see its trip activity."
            )
            return
        role_name = "Passenger" if account["role"] == "customer" else "Driver"
        activity_title.configure(
            text="{} trip activity: {} ({})".format(
                role_name, account["name"], account["username"]
            )
        )
        try:
            trips = booking.get_account_activity(account["id"], account["role"])
        except (ValueError, database.DatabaseError) as error:
            messagebox.showerror("Activity refresh failed", str(error))
            return
        for index, trip in enumerate(trips):
            other_party = (
                trip["driver_name"] or "Not assigned"
                if account["role"] == "customer"
                else trip["customer_name"]
            )
            activity_table.insert(
                "", "end",
                values=(
                    trip["booking_date"], trip["booking_time"],
                    "Booking cancelled" if trip["status"] == "cancelled"
                    else "Trip booked",
                    trip["pickup"], trip["dropoff"], other_party,
                    trip["status"].title(),
                ),
                tags=("alternate",) if index % 2 else (),
            )

    account_table.bind("<<TreeviewSelect>>", lambda _: refresh_activity())

    def refresh_accounts(select_id=None):
        nonlocal accounts
        try:
            accounts = database.get_accounts()
        except database.DatabaseError as error:
            messagebox.showerror("Account refresh failed", str(error))
            return
        stats["drivers"].configure(
            text=sum(account["role"] == "driver" for account in accounts)
        )
        stats["passengers"].configure(
            text=sum(account["role"] == "customer" for account in accounts)
        )
        account_table.delete(*account_table.get_children())
        for index, account in enumerate(accounts):
            account_table.insert(
                "", "end", iid=str(account["id"]),
                values=(
                    "Passenger" if account["role"] == "customer" else "Driver",
                    account["name"], account["username"],
                    account["phone"] or "", account["email"] or "",
                ),
                tags=("alternate",) if index % 2 else (),
            )
        if accounts:
            target = str(select_id) if select_id is not None else str(accounts[0]["id"])
            if not account_table.exists(target):
                target = str(accounts[0]["id"])
            account_table.selection_set(target)
            account_table.focus(target)
            account_table.see(target)
        else:
            refresh_activity()

    def refresh_all():
        nonlocal drivers
        try:
            drivers = database.get_drivers()
        except database.DatabaseError as error:
            messagebox.showerror("Driver refresh failed", str(error))
            return
        driver_choice["values"] = [
            "{} ({})".format(driver["name"], driver["username"])
            for driver in drivers
        ]
        if drivers:
            driver_choice.current(0)
        else:
            driver_choice.set("")
        refresh_bookings()
        refresh_accounts()

    def create_account(role):
        dialog = tk.Toplevel(window)
        dialog.title("Create {} account".format(
            "passenger" if role == "customer" else "driver"
        ))
        dialog.transient(window)
        dialog.grab_set()
        dialog.configure(bg=ui.BACKGROUND)
        fields = {}
        labels = ["Full name", "Username"]
        labels.append("Email" if role == "customer" else "Phone")
        labels.append("Password")
        for label in labels:
            tk.Label(
                dialog, text=label, bg=ui.BACKGROUND, anchor="w",
            ).pack(fill="x", padx=18, pady=(9, 2))
            entry = tk.Entry(
                dialog, width=36,
                show="*" if label == "Password" else "",
            )
            entry.pack(fill="x", padx=18)
            fields[label] = entry

        def save():
            name = fields["Full name"].get().strip()
            username = fields["Username"].get().strip()
            detail = fields[labels[2]].get().strip()
            password = fields["Password"].get()
            if not all((name, username, detail, password)):
                messagebox.showwarning(
                    "Missing information", "Complete every field.", parent=dialog
                )
                return
            if len(username) < 3 or len(password) < 8:
                messagebox.showwarning(
                    "Invalid account",
                    "Username needs 3 characters and password needs 8.",
                    parent=dialog,
                )
                return
            password_hash, salt = hash_password(password)
            try:
                if role == "customer":
                    account_id = database.create_customer(
                        username, password_hash, salt, name, detail
                    )
                else:
                    account_id = database.create_driver(
                        username, password_hash, salt, name, detail
                    )
            except database.IntegrityError:
                messagebox.showerror(
                    "Account exists", "That username is already in use.",
                    parent=dialog,
                )
                return
            except database.DatabaseError as error:
                messagebox.showerror("Database error", str(error), parent=dialog)
                return
            dialog.destroy()
            refresh_all()
            refresh_accounts(account_id)
            messagebox.showinfo(
                "Account created", "The account can now log in.",
                parent=window,
            )

        tk.Button(
            dialog, text="Create account", command=save,
            bg=ui.ACCENT, fg="white", relief="flat", cursor="hand2",
            font=("Arial", 9, "bold"), padx=14, pady=7,
        ).pack(pady=14)

    def edit_selected_account():
        account = selected_account()
        if account is None:
            messagebox.showwarning("Select an account", "Choose an account first.")
            return
        try:
            profile = database.get_profile(account["id"], account["role"])
        except database.DatabaseError as error:
            messagebox.showerror("Account lookup failed", str(error))
            return
        if profile is None:
            messagebox.showerror("Account unavailable", "The account no longer exists.")
            refresh_accounts()
            return

        dialog = tk.Toplevel(window)
        dialog.title("Edit account")
        dialog.transient(window)
        dialog.grab_set()
        dialog.configure(bg=ui.BACKGROUND)
        fields = {}
        field_values = [("Username", profile["username"]), ("Full name", profile["name"])]
        if account["role"] == "customer":
            field_values.append(("Email", profile["email"]))
        else:
            field_values.append(("Phone", profile["phone"]))
        for label, value in field_values:
            tk.Label(
                dialog, text=label, bg=ui.BACKGROUND, anchor="w",
            ).pack(fill="x", padx=18, pady=(9, 2))
            entry = tk.Entry(dialog, width=36)
            entry.pack(fill="x", padx=18)
            entry.insert(0, value or "")
            fields[label] = entry

        def save():
            username = fields["Username"].get().strip()
            name = fields["Full name"].get().strip()
            detail = fields[field_values[2][0]].get().strip()
            if not all((username, name, detail)) or len(username) < 3:
                messagebox.showwarning(
                    "Invalid account", "Complete all fields; username needs 3 characters.",
                    parent=dialog,
                )
                return
            profile_details = (
                {"email": detail} if account["role"] == "customer"
                else {"phone": detail}
            )
            try:
                saved = database.update_profile(
                    account["id"], account["role"], username, name=name,
                    **profile_details
                )
            except database.IntegrityError:
                messagebox.showerror(
                    "Username unavailable", "That username is already in use.",
                    parent=dialog,
                )
                return
            except (ValueError, database.DatabaseError) as error:
                messagebox.showerror("Update failed", str(error), parent=dialog)
                return
            if not saved:
                messagebox.showerror(
                    "Update failed", "The account could not be updated.", parent=dialog
                )
                return
            dialog.destroy()
            refresh_accounts(account["id"])

        tk.Button(
            dialog, text="Save changes", command=save,
            bg=ui.ACCENT, fg="white", relief="flat", cursor="hand2",
            font=("Arial", 9, "bold"), padx=14, pady=7,
        ).pack(pady=14)

    def reset_selected_password():
        account = selected_account()
        if account is None:
            messagebox.showwarning("Select an account", "Choose an account first.")
            return
        dialog = tk.Toplevel(window)
        dialog.title("Reset account password")
        dialog.transient(window)
        dialog.grab_set()
        dialog.configure(bg=ui.BACKGROUND)
        entries = []
        for label in ("New password (at least 8 characters)", "Confirm password"):
            tk.Label(
                dialog, text=label, bg=ui.BACKGROUND, anchor="w",
            ).pack(fill="x", padx=18, pady=(9, 2))
            entry = tk.Entry(dialog, width=36, show="*")
            entry.pack(fill="x", padx=18)
            entries.append(entry)

        def save():
            password, confirmation = (entry.get() for entry in entries)
            if len(password) < 8:
                messagebox.showwarning(
                    "Invalid password", "Password needs at least 8 characters.",
                    parent=dialog,
                )
                return
            if password != confirmation:
                messagebox.showwarning(
                    "Password mismatch", "The passwords do not match.",
                    parent=dialog,
                )
                return
            password_hash, salt = hash_password(password)
            try:
                saved = database.reset_account_password(
                    account["id"], account["role"], password_hash, salt
                )
            except (ValueError, database.DatabaseError) as error:
                messagebox.showerror("Password reset failed", str(error), parent=dialog)
                return
            if not saved:
                messagebox.showerror(
                    "Password reset failed", "The account no longer exists.",
                    parent=dialog,
                )
                return
            dialog.destroy()
            messagebox.showinfo(
                "Password reset", "The account password has been updated.",
                parent=window,
            )

        tk.Button(
            dialog, text="Reset password", command=save,
            bg=ui.ACCENT, fg="white", relief="flat", cursor="hand2",
            font=("Arial", 9, "bold"), padx=14, pady=7,
        ).pack(pady=14)

    def delete_selected_account():
        account = selected_account()
        if account is None:
            messagebox.showwarning("Select an account", "Choose an account first.")
            return
        account_type = "passenger" if account["role"] == "customer" else "driver"
        extra = (
            " Booking history prevents deleting a passenger account."
            if account["role"] == "customer"
            else " Their assigned bookings will become unassigned."
        )
        if not messagebox.askyesno(
            "Delete account",
            "Delete {}'s {} account?{}".format(account["name"], account_type, extra),
        ):
            return
        try:
            deleted = (
                database.delete_customer(account["id"])
                if account["role"] == "customer"
                else database.delete_driver(account["id"])
            )
        except ValueError as error:
            messagebox.showwarning("Cannot delete account", str(error))
            return
        except database.DatabaseError as error:
            messagebox.showerror("Delete failed", str(error))
            return
        if not deleted:
            messagebox.showerror(
                "Delete failed", "The account could not be found."
            )
            return
        refresh_all()
        messagebox.showinfo(
            "Account deleted", "The {} account was deleted.".format(account_type)
        )

    ui.add_header_button(
        account_toolbar, "Add passenger",
        lambda: create_account("customer"),
    )
    ui.add_header_button(
        account_toolbar, "Add driver",
        lambda: create_account("driver"),
    )
    ui.add_header_button(
        account_toolbar, "Edit", edit_selected_account, primary=True
    )
    ui.add_header_button(
        account_toolbar, "Reset password", reset_selected_password
    )
    ui.add_header_button(
        account_toolbar, "Delete", delete_selected_account
    )
    ui.add_header_button(account_toolbar, "Refresh", refresh_all)

    refresh_all()
