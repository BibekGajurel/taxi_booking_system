"""Driver dashboard for assigned and upcoming trips."""

import tkinter as tk
from tkinter import messagebox, ttk

from app.database import repository as database
from app.services import booking
from app.ui import components as ui
from app.ui import profile_dialog


class DriverDashboard:
    def __init__(self, window, user, on_logout):
        self.window = window
        self.user = user
        self.on_logout = on_logout

    def open(self):
        return open_dashboard(self.window, self.user, self.on_logout)


def open_dashboard(window, user, on_logout):
    window.title("NepalRide | Driver")
    window.geometry("1080x650")
    window.minsize(900, 560)
    window.configure(bg=ui.BACKGROUND)
    ui.configure_styles(window)

    header_actions, username_label = ui.create_header(
        window, "Driver dashboard", "View trips assigned by the administrator",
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
        [("assigned", "Assigned trips", 0), ("upcoming", "Upcoming trips", 0)],
    )
    tabs = ttk.Notebook(content, style="Dashboard.TNotebook")
    tabs.pack(fill="both", expand=True)
    columns = ("date", "time", "pickup", "dropoff", "customer", "phone")
    headings = {
        "date": "Date", "time": "Time", "pickup": "Pickup",
        "dropoff": "Drop-off", "customer": "Passenger", "phone": "Phone",
    }

    def make_trip_table(title, upcoming_only, stat_key):
        frame = ttk.Frame(tabs)
        tabs.add(frame, text=title)
        card = tk.Frame(
            frame, bg=ui.CARD, padx=12, pady=12,
            highlightthickness=1, highlightbackground=ui.BORDER,
        )
        card.pack(fill="both", expand=True, padx=8, pady=8)
        toolbar = tk.Frame(card, bg=ui.CARD)
        toolbar.pack(fill="x", pady=(0, 10))
        tk.Label(
            toolbar, text=title, bg=ui.CARD, fg=ui.NAVY,
            font=("Arial", 12, "bold"),
        ).pack(side="left")
        table_area = tk.Frame(card, bg=ui.CARD)
        table_area.pack(fill="both", expand=True)
        table = ttk.Treeview(
            table_area, columns=columns, show="headings", height=14,
            style="Dashboard.Treeview",
        )
        for column in columns:
            table.heading(column, text=headings[column])
            table.column(
                column, width=145 if column in ("pickup", "dropoff") else 105
            )
        table.tag_configure("alternate", background="#f6f9fc")
        table.pack(side="left", fill="both", expand=True)
        scrollbar = ttk.Scrollbar(
            table_area, orient="vertical", command=table.yview
        )
        scrollbar.pack(side="right", fill="y")
        table.configure(yscrollcommand=scrollbar.set)

        def refresh():
            table.delete(*table.get_children())
            try:
                trips = booking.get_driver_bookings(user["id"], upcoming_only)
            except database.DatabaseError as error:
                messagebox.showerror("Trip refresh failed", str(error))
                return
            stats[stat_key].configure(text=len(trips))
            for index, trip in enumerate(trips):
                table.insert(
                    "", "end",
                    values=(trip["booking_date"], trip["booking_time"],
                            trip["pickup"], trip["dropoff"],
                            trip["customer_name"], trip["customer_phone"]),
                    tags=("alternate",) if index % 2 else (),
                )

        tk.Button(
            toolbar, text="Refresh", command=refresh,
            bg="#eaf0f7", fg=ui.NAVY, activebackground="#dce6f1",
            relief="flat", cursor="hand2", font=("Arial", 9, "bold"),
            padx=12, pady=6,
        ).pack(side="right")
        refresh()

    make_trip_table("All assigned trips", False, "assigned")
    make_trip_table("Upcoming trips", True, "upcoming")
