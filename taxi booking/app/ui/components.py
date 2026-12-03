"""Shared dashboard colors, styles, headers, and summary cards."""

import tkinter as tk
from tkinter import ttk


BACKGROUND = "#f3f6fb"
NAVY = "#123d70"
ACCENT = "#1768ac"
TEXT = "#24364b"
MUTED = "#63748a"
CARD = "#ffffff"
BORDER = "#dce4ef"


class DashboardUI:
    @staticmethod
    def configure_styles(window):
        return configure_styles(window)

    @staticmethod
    def create_header(parent, title, subtitle, username):
        return create_header(parent, title, subtitle, username)

    @staticmethod
    def add_header_button(parent, text, command, primary=False):
        return add_header_button(parent, text, command, primary)

    @staticmethod
    def create_stat_cards(parent, items):
        return create_stat_cards(parent, items)


def configure_styles(window):
    style = ttk.Style(window)
    style.configure(
        "Dashboard.Treeview",
        background=CARD,
        fieldbackground=CARD,
        foreground=TEXT,
        rowheight=32,
        borderwidth=0,
        font=("Arial", 10),
    )
    style.configure(
        "Dashboard.Treeview.Heading",
        background="#eaf0f7",
        foreground=NAVY,
        font=("Arial", 9, "bold"),
        relief="flat",
    )
    style.map(
        "Dashboard.Treeview",
        background=[("selected", ACCENT)],
        foreground=[("selected", "white")],
    )
    style.configure(
        "Dashboard.TNotebook", background=BACKGROUND, borderwidth=0
    )
    style.configure(
        "Dashboard.TNotebook.Tab",
        padding=(18, 9),
        background="#eaf0f7",
        foreground=NAVY,
        font=("Arial", 9, "bold"),
    )
    style.map(
        "Dashboard.TNotebook.Tab",
        background=[("selected", CARD)],
        foreground=[("selected", ACCENT)],
    )
    style.configure("Dashboard.TCombobox", padding=5)


def create_header(parent, title, subtitle, username):
    header = tk.Frame(parent, bg=NAVY, padx=24, pady=14)
    header.pack(fill="x")

    text = tk.Frame(header, bg=NAVY)
    text.pack(side="left", fill="x", expand=True)
    tk.Label(
        text, text=title, bg=NAVY, fg="white",
        font=("Arial", 18, "bold"),
    ).pack(anchor="w")
    tk.Label(
        text, text=subtitle, bg=NAVY, fg="#d4e2f1",
        font=("Arial", 9),
    ).pack(anchor="w", pady=(3, 0))

    actions = tk.Frame(header, bg=NAVY)
    actions.pack(side="right")
    username_label = tk.Label(
        actions, text="Signed in as {}".format(username),
        bg=NAVY, fg="#d4e2f1", font=("Arial", 9),
    )
    username_label.pack(side="left", padx=(0, 14))
    return actions, username_label


def add_header_button(parent, text, command, primary=False):
    tk.Button(
        parent,
        text=text,
        command=command,
        bg=ACCENT if primary else "#244f7b",
        fg="white",
        activebackground="#2a639c",
        activeforeground="white",
        relief="flat",
        cursor="hand2",
        font=("Arial", 9, "bold"),
        padx=12,
        pady=6,
    ).pack(side="left", padx=(0, 7))


def create_stat_cards(parent, items):
    row = tk.Frame(parent, bg=BACKGROUND)
    row.pack(fill="x", pady=(0, 14))
    values = {}
    for index, (key, title, value) in enumerate(items):
        card = tk.Frame(
            row, bg=CARD, highlightthickness=1,
            highlightbackground=BORDER, padx=16, pady=10,
        )
        card.pack(side="left", fill="x", expand=True,
                  padx=(0 if index == 0 else 8, 0))
        tk.Label(
            card, text=title, bg=CARD, fg=MUTED,
            font=("Arial", 9, "bold"),
        ).pack(anchor="w")
        value_label = tk.Label(
            card, text=str(value), bg=CARD, fg=NAVY,
            font=("Arial", 18, "bold"),
        )
        value_label.pack(anchor="w", pady=(2, 0))
        values[key] = value_label
    return values
