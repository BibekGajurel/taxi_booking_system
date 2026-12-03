"""Profile viewing and editing shared by the role dashboards."""

import tkinter as tk
from tkinter import messagebox

from app.database import repository as database
from app.ui import components as ui


class ProfileDialog:
    def __init__(self, parent, user, username_label):
        self.parent = parent
        self.user = user
        self.username_label = username_label

    def open(self):
        return open_profile(self.parent, self.user, self.username_label)


def open_profile(parent, user, username_label):
    try:
        profile = database.get_profile(user["id"], user["role"])
    except database.DatabaseError as error:
        messagebox.showerror("Profile error", str(error), parent=parent)
        return
    if profile is None:
        messagebox.showerror(
            "Profile error", "The account profile could not be found.",
            parent=parent,
        )
        return

    dialog = tk.Toplevel(parent)
    dialog.title("My profile")
    dialog.transient(parent)
    dialog.grab_set()
    dialog.configure(bg=ui.BACKGROUND)
    dialog.resizable(False, False)

    card = tk.Frame(
        dialog, bg=ui.CARD, padx=24, pady=20,
        highlightthickness=1, highlightbackground=ui.BORDER,
    )
    card.pack(fill="both", expand=True, padx=18, pady=18)
    tk.Label(
        card, text="My profile", bg=ui.CARD, fg=ui.NAVY,
        font=("Arial", 18, "bold"),
    ).pack(anchor="w")
    tk.Label(
        card, text="Edit your username and available profile details.",
        bg=ui.CARD, fg=ui.MUTED, font=("Arial", 9),
    ).pack(anchor="w", pady=(3, 16))
    role_label = {
        "customer": "Passenger",
        "driver": "Driver",
        "administrator": "Administrator",
    }.get(user["role"], user["role"].title())
    tk.Label(
        card, text="Account type: {}".format(role_label),
        bg=ui.CARD, fg=ui.ACCENT, font=("Arial", 9, "bold"),
    ).pack(anchor="w", pady=(0, 4))

    fields = {}

    def add_field(label, key, value):
        tk.Label(
            card, text=label, bg=ui.CARD, fg=ui.TEXT,
            font=("Arial", 9, "bold"),
        ).pack(fill="x", anchor="w", pady=(8, 3))
        entry = tk.Entry(
            card, font=("Arial", 10), relief="flat", bd=0,
            bg="#f8fafd", fg=ui.TEXT,
            highlightthickness=1, highlightbackground=ui.BORDER,
            highlightcolor=ui.ACCENT,
        )
        entry.pack(fill="x", ipady=7)
        entry.insert(0, value or "")
        fields[key] = entry

    add_field("Username", "username", profile["username"])
    if user["role"] == "customer":
        add_field("Full name", "name", profile["name"])
        add_field("Email", "email", profile["email"])
    elif user["role"] == "driver":
        add_field("Full name", "name", profile["name"])
        add_field("Phone number", "phone", profile["phone"])
    else:
        tk.Label(
            card, text="Administrator profile",
            bg=ui.CARD, fg=ui.MUTED, font=("Arial", 9),
        ).pack(anchor="w", pady=(12, 0))

    def save():
        username = fields["username"].get().strip()
        if len(username) < 3:
            messagebox.showwarning(
                "Invalid username", "Username needs at least 3 characters.",
                parent=dialog,
            )
            return

        details = {}
        if user["role"] == "customer":
            details = {
                "name": fields["name"].get().strip(),
                "email": fields["email"].get().strip(),
            }
        elif user["role"] == "driver":
            details = {
                "name": fields["name"].get().strip(),
                "phone": fields["phone"].get().strip(),
            }
        if any(not value for value in details.values()):
            messagebox.showwarning(
                "Missing information", "Complete all profile fields.",
                parent=dialog,
            )
            return

        try:
            saved = database.update_profile(
                user["id"], user["role"], username, **details
            )
        except database.IntegrityError:
            messagebox.showerror(
                "Username unavailable",
                "That username is already in use.",
                parent=dialog,
            )
            return
        except ValueError as error:
            messagebox.showwarning(
                "Invalid profile", str(error), parent=dialog
            )
            return
        except database.DatabaseError as error:
            messagebox.showerror("Profile error", str(error), parent=dialog)
            return
        if not saved:
            messagebox.showerror(
                "Profile error", "The account profile could not be updated.",
                parent=dialog,
            )
            return

        user["username"] = username
        username_label.configure(text="Signed in as {}".format(username))
        dialog.destroy()
        messagebox.showinfo(
            "Profile saved", "Your profile was updated.",
            parent=parent,
        )

    actions = tk.Frame(card, bg=ui.CARD)
    actions.pack(fill="x", pady=(18, 0))
    tk.Button(
        actions, text="Save changes", command=save,
        bg=ui.ACCENT, fg="white", activebackground="#12558e",
        activeforeground="white", relief="flat", cursor="hand2",
        font=("Arial", 9, "bold"), padx=14, pady=7,
    ).pack(side="right")
    tk.Button(
        actions, text="Cancel", command=dialog.destroy,
        bg="#eaf0f7", fg=ui.NAVY, activebackground="#dce6f1",
        relief="flat", cursor="hand2", font=("Arial", 9, "bold"),
        padx=14, pady=7,
    ).pack(side="right", padx=(0, 8))
