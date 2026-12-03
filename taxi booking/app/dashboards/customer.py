"""Passenger dashboard and trip-management dialogs."""

import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk

from app.database import repository as database
from app.services import booking
from app.ui import components as ui
from app.ui import profile_dialog


class CustomerDashboard:
    def __init__(self, window, user, on_logout):
        self.window = window
        self.user = user
        self.on_logout = on_logout

    def open(self):
        return open_dashboard(self.window, self.user, self.on_logout)


def _show_error(error):
    messagebox.showerror("NepalRide", str(error))


def open_dashboard(window, user, on_logout):
    window.title("NepalRide | Passenger")
    window.geometry("1120x700")
    window.minsize(980, 620)
    window.configure(bg=ui.BACKGROUND)
    ui.configure_styles(window)

    header_actions, username_label = ui.create_header(
        window, "My trips", "Manage bookings and travel plans",
        user["username"],
    )
    ui.add_header_button(
        header_actions, "Profile",
        lambda: profile_dialog.open_profile(window, user, username_label),
    )
    ui.add_header_button(
        header_actions, "Book a taxi",
        lambda: booking_dialog(), primary=True,
    )
    ui.add_header_button(header_actions, "Log out", on_logout)

    content = tk.Frame(
        window, bg=ui.BACKGROUND, padx=22, pady=18,
    )
    content.pack(fill="both", expand=True)
    stats = ui.create_stat_cards(
        content,
        [("active", "Active bookings", 0), ("cancelled", "Cancelled", 0),
         ("total", "All trips", 0)],
    )
    actions = tk.Frame(content, bg=ui.BACKGROUND)
    actions.pack(fill="x", pady=(0, 12))
    table_card = tk.Frame(
        content, bg=ui.CARD, padx=12, pady=12,
        highlightthickness=1, highlightbackground=ui.BORDER,
    )
    table_card.pack(fill="both", expand=True)
    tk.Label(
        table_card, text="Booking history", bg=ui.CARD, fg=ui.NAVY,
        font=("Arial", 12, "bold"),
    ).pack(anchor="w", padx=4, pady=(0, 10))

    columns = ("date", "time", "pickup", "dropoff", "driver", "status")
    table_area = tk.Frame(table_card, bg=ui.CARD)
    table_area.pack(fill="both", expand=True)
    table = ttk.Treeview(
        table_area, columns=columns, show="headings", height=14,
        style="Dashboard.Treeview",
    )
    headings = {
        "date": "Date", "time": "Time", "pickup": "Pickup",
        "dropoff": "Drop-off", "driver": "Assigned driver", "status": "Status",
    }
    widths = {"date": 110, "time": 75, "pickup": 190, "dropoff": 190,
              "driver": 180, "status": 100}
    for column in columns:
        table.heading(column, text=headings[column])
        table.column(column, width=widths[column], anchor="w")
    table.tag_configure("alternate", background="#f6f9fc")
    table.pack(side="left", fill="both", expand=True)
    scrollbar = ttk.Scrollbar(table_area, orient="vertical", command=table.yview)
    scrollbar.pack(side="right", fill="y")
    table.configure(yscrollcommand=scrollbar.set)

    def refresh():
        table.delete(*table.get_children())
        try:
            rows = booking.get_customer_bookings(user["id"])
        except database.DatabaseError as error:
            _show_error(error)
            return
        stats["active"].configure(
            text=sum(row["status"] == "booked" for row in rows)
        )
        stats["cancelled"].configure(
            text=sum(row["status"] == "cancelled" for row in rows)
        )
        stats["total"].configure(text=len(rows))
        for index, row in enumerate(rows):
            table.insert(
                "", "end", iid=str(row["id"]),
                values=(row["booking_date"], row["booking_time"], row["pickup"],
                        row["dropoff"], row["driver_name"] or "Not assigned",
                        row["status"].title()),
                tags=("alternate",) if index % 2 else (),
            )

    def booking_dialog(existing=None):
        dialog = tk.Toplevel(window)
        dialog.title("Update trip" if existing else "Book a taxi")
        dialog.transient(window)
        dialog.grab_set()
        dialog.configure(bg=ui.BACKGROUND)
        dialog.resizable(False, False)
        dialog.geometry("490x500")
        form = tk.Frame(
            dialog, bg=ui.CARD, padx=24, pady=20,
            highlightthickness=1, highlightbackground=ui.BORDER,
        )
        form.pack(fill="both", expand=True, padx=18, pady=18)
        tk.Label(
            form,
            text="Update trip" if existing else "Book a taxi",
            bg=ui.CARD, fg=ui.NAVY, font=("Arial", 18, "bold"),
        ).pack(anchor="w")
        tk.Label(
            form, text="Enter the pickup, destination, date, and time.",
            bg=ui.CARD, fg=ui.MUTED, font=("Arial", 9),
        ).pack(anchor="w", pady=(3, 12))
        fields = {}
        now = datetime.now()
        initial = {
            "Pickup location": existing["pickup"] if existing else "",
            "Drop-off location": existing["dropoff"] if existing else "",
            "Date (YYYY-MM-DD)": (
                existing["booking_date"] if existing else now.strftime("%Y-%m-%d")
            ),
            "Time (HH:MM)": (
                existing["booking_time"] if existing else now.strftime("%H:%M")
            ),
        }
        for label, value in initial.items():
            tk.Label(
                form, text=label, bg=ui.CARD, fg=ui.TEXT,
                font=("Arial", 9, "bold"), anchor="w",
            ).pack(
                fill="x", pady=(8, 3)
            )
            entry = tk.Entry(
                form, font=("Arial", 10), relief="flat", bd=0,
                bg="#f8fafd", fg=ui.TEXT,
                highlightthickness=1, highlightbackground=ui.BORDER,
                highlightcolor=ui.ACCENT,
            )
            entry.pack(fill="x", ipady=7)
            entry.insert(0, value)
            fields[label] = entry
        fields["Pickup location"].focus_set()

        def save():
            values = [fields[label].get() for label in initial]
            try:
                if existing:
                    saved = booking.update_booking(
                        existing["id"], user["id"], *values
                    )
                    if not saved:
                        raise ValueError("This trip can no longer be updated.")
                else:
                    booking.create_booking(user["id"], *values)
            except (ValueError, database.DatabaseError) as error:
                _show_error(error)
                return
            dialog.destroy()
            refresh()

        tk.Button(
            form, text="Save trip", command=save,
            bg=ui.ACCENT, fg="white", activebackground="#12558e",
            activeforeground="white", relief="flat", cursor="hand2",
            font=("Arial", 10, "bold"), padx=18, pady=8,
        ).pack(fill="x", pady=(18, 0))

    def selected_booking():
        selected = table.selection()
        if not selected:
            messagebox.showwarning("Select a trip", "Choose a trip from the list.")
            return None
        try:
            rows = booking.get_customer_bookings(user["id"])
        except database.DatabaseError as error:
            _show_error(error)
            return None
        return next((row for row in rows if str(row["id"]) == selected[0]), None)

    def edit_selected():
        row = selected_booking()
        if row and row["status"] == "booked":
            booking_dialog(row)
        elif row:
            messagebox.showwarning("Trip cancelled", "Cancelled trips cannot be edited.")

    def cancel_selected():
        row = selected_booking()
        if not row:
            return
        if row["status"] != "booked":
            messagebox.showwarning("Trip cancelled", "This trip is already cancelled.")
            return
        if messagebox.askyesno("Cancel trip", "Cancel the selected trip?"):
            try:
                if booking.cancel_booking(row["id"], user["id"]):
                    refresh()
                else:
                    messagebox.showerror("NepalRide", "The trip could not be cancelled.")
            except database.DatabaseError as error:
                _show_error(error)

    tk.Label(
        actions, text="Booking actions", bg=ui.BACKGROUND, fg=ui.MUTED,
        font=("Arial", 9, "bold"),
    ).pack(side="left", padx=(0, 12))
    tk.Button(
        actions, text="Edit selected", command=edit_selected,
        bg="#eaf0f7", fg=ui.NAVY, activebackground="#dce6f1",
        relief="flat", cursor="hand2", font=("Arial", 9, "bold"),
        padx=13, pady=8,
    ).pack(side="left", padx=8)
    tk.Button(
        actions, text="Cancel selected", command=cancel_selected,
        bg="#fff0f0", fg="#a63232", activebackground="#f9dddd",
        relief="flat", cursor="hand2", font=("Arial", 9, "bold"),
        padx=13, pady=8,
    ).pack(side="left")
    refresh()
