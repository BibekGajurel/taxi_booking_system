"""NepalRide login and registration UI, retaining the original visual style."""

import hashlib
import hmac
import secrets
import tkinter as tk
from tkinter import messagebox, ttk

from PIL import Image, ImageOps, ImageTk

from app.core.config import LOGIN_BACKGROUND
from app.database import repository as database


WINDOW_W = 1366
WINDOW_H = 768
PANEL_W = 460
PANEL_H = 620
PANEL_X = 850
PANEL_Y = 70
BACKGROUND_PATH = LOGIN_BACKGROUND


class PasswordManager:
    @staticmethod
    def hash(password, salt=None):
        return hash_password(password, salt)

    @staticmethod
    def verify(password, stored_hash, stored_salt):
        return verify_password(password, stored_hash, stored_salt)


class LoginScreen:
    def __init__(self, root, on_authenticated):
        self.root = root
        self.on_authenticated = on_authenticated

    def show(self):
        show_login(self.root, self.on_authenticated)

    def run(self):
        self.show()
        self.root.mainloop()


def hash_password(password, salt=None):
    if salt is None:
        salt = secrets.token_bytes(16)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, 200_000
    )
    return password_hash.hex(), salt.hex()


def verify_password(password, stored_hash, stored_salt):
    salt = bytes.fromhex(stored_salt)
    new_hash, _ = hash_password(password, salt)
    return hmac.compare_digest(new_hash, stored_hash)


def show_login(root, on_authenticated):
    """Draw the login UI into the application root; reusable after logout."""
    for widget in root.winfo_children():
        widget.destroy()

    state = {"role": "customer", "page": "login", "entries": {}}
    root.title("NepalRide | Taxi Booking")
    root.geometry("{}x{}".format(WINDOW_W, WINDOW_H))
    root.minsize(1100, 650)
    root.configure(bg="#102b50")

    if BACKGROUND_PATH.exists():
        image = Image.open(BACKGROUND_PATH).convert("RGB")
        image = ImageOps.fit(
            image, (WINDOW_W, WINDOW_H), method=Image.Resampling.LANCZOS
        )
        root.background_photo = ImageTk.PhotoImage(image)
        tk.Label(root, image=root.background_photo, bd=0).place(
            x=0, y=0, relwidth=1, relheight=1
        )

    panel = tk.Frame(
        root, bg="#f5f8fc", width=PANEL_W, height=PANEL_H,
        highlightthickness=1, highlightbackground="#d8e3ef",
    )
    panel.place(x=PANEL_X, y=PANEL_Y)
    content = tk.Frame(panel, bg="#f5f8fc")
    content.place(x=30, y=22, width=PANEL_W - 60, height=PANEL_H - 44)
    tk.Label(
        content, text="NepalRide", font=("Arial", 27, "bold"),
        fg="#123d70", bg="#f5f8fc",
    ).pack(pady=(5, 2))
    tk.Label(
        content, text="Book • Ride • Explore Nepal", font=("Arial", 11),
        fg="#4b6078", bg="#f5f8fc",
    ).pack(pady=(0, 12))

    page_frame = tk.Frame(content, bg="#f5f8fc")
    page_frame.pack(fill="x", pady=(0, 12))
    form_frame = tk.Frame(content, bg="#f5f8fc")
    form_frame.pack(fill="both", expand=True)
    role_frame = tk.Frame(content, bg="#f5f8fc")
    role_frame.pack(side="bottom", anchor="center", pady=(4, 2))

    def clear(frame):
        for widget in frame.winfo_children():
            widget.destroy()

    def make_label(parent, text):
        return tk.Label(
            parent, text=text, font=("Arial", 9, "bold"), fg="#183b5c",
            bg="#f5f8fc", anchor="w",
        )

    def make_entry(parent, show=None):
        return tk.Entry(
            parent, font=("Arial", 11), show=show, relief="flat", bd=0,
            bg="white", fg="#1b2d42", insertbackground="#1b2d42",
            highlightthickness=1, highlightbackground="#cbd8e6",
            highlightcolor="#2878c7",
        )

    def draw_roles():
        clear(role_frame)
        role_labels = {
            "Passenger": "customer",
            "Driver": "driver",
            "Administrator": "administrator",
        }
        tk.Label(
            role_frame, text="Account type:", font=("Arial", 9, "bold"),
            fg="#183b5c", bg="#f5f8fc",
        ).pack(side="left", padx=(0, 8))
        role_choice = ttk.Combobox(
            role_frame, state="readonly", width=20,
            values=tuple(role_labels),
        )
        role_choice.set(next(
            label for label, role in role_labels.items() if role == state["role"]
        ))
        role_choice.pack(side="left")
        role_choice.bind(
            "<<ComboboxSelected>>",
            lambda event: select_role(role_labels[event.widget.get()]),
        )

    def draw_pages():
        clear(page_frame)
        for page, label in (("login", "LOG IN"), ("signup", "SIGN UP")):
            active = state["page"] == page
            action = draw_login if page == "login" else draw_signup
            tk.Button(
                page_frame, text=label, command=action,
                font=("Arial", 10, "bold"),
                bg="#1768ac" if active else "#e3edf7",
                fg="white" if active else "#17436b",
                activebackground="#12558e", activeforeground="white",
                relief="flat", cursor="hand2",
            ).pack(side="left", expand=True, fill="x",
                   padx=(0, 5) if page == "login" else (5, 0), ipady=7)

    def select_role(role):
        state["role"] = role
        (draw_login if state["page"] == "login" else draw_signup)()

    def field(parent, label, key, show=None, value=""):
        make_label(parent, label).pack(fill="x", pady=(0, 2))
        entry = make_entry(parent, show=show)
        entry.pack(fill="x", ipady=5, pady=(0, 6))
        if value:
            entry.insert(0, value)
        state["entries"][key] = entry

    def draw_login():
        state["page"] = "login"
        state["entries"] = {}
        draw_roles()
        draw_pages()
        clear(form_frame)
        title = {"customer": "Passenger Login", "driver": "Driver Login",
                 "administrator": "Administrator Login"}[state["role"]]
        tk.Label(
            form_frame, text=title, font=("Arial", 19, "bold"),
            fg="#123d70", bg="#f5f8fc",
        ).pack(pady=(0, 12))
        field(form_frame, "Username", "username")
        field(form_frame, "Password", "password", "*")

        def authenticate():
            username = state["entries"]["username"].get().strip()
            password = state["entries"]["password"].get()
            if not username or not password:
                messagebox.showwarning(
                    "Missing Information", "Enter your username and password."
                )
                return
            try:
                account = database.authenticate(username, state["role"])
            except database.DatabaseError as error:
                messagebox.showerror("Database Error", str(error))
                return
            if account is None or not verify_password(
                password, account["password_hash"], account["salt"]
            ):
                messagebox.showerror(
                    "Login Failed", "Username or password is incorrect."
                )
                return
            on_authenticated(account)

        tk.Button(
            form_frame,
            text="LOG IN AS {}".format(
                "PASSENGER" if state["role"] == "customer"
                else state["role"].upper()
            ),
            command=authenticate, font=("Arial", 11, "bold"),
            bg="#f5b51b", fg="#102b50", activebackground="#e4a40f",
            relief="flat", cursor="hand2",
        ).pack(fill="x", ipady=9, pady=(5, 10))
        tk.Label(
            form_frame, text="Forgot password? Contact the administrator.",
            font=("Arial", 9), fg="#285e91", bg="#f5f8fc",
        ).pack(pady=(0, 8))
        tk.Label(
            form_frame, text="Your trusted taxi service in Nepal",
            font=("Arial", 9), fg="#536b82", bg="#f5f8fc",
        ).pack(side="bottom", pady=(5, 0))

    def draw_signup():
        state["page"] = "signup"
        state["entries"] = {}
        draw_roles()
        draw_pages()
        clear(form_frame)
        if state["role"] == "administrator":
            try:
                exists = database.administrator_exists()
            except database.DatabaseError as error:
                messagebox.showerror("Database Error", str(error))
                return
            if exists:
                tk.Label(
                    form_frame, text="An administrator account already exists.",
                    font=("Arial", 12), fg="#123d70", bg="#f5f8fc",
                ).pack(pady=25)
                return

        is_customer = state["role"] == "customer"
        is_driver = state["role"] == "driver"
        if is_customer:
            heading = "Passenger Sign Up"
        elif is_driver:
            heading = "Driver Sign Up"
        else:
            heading = "Create Initial Administrator"
        tk.Label(
            form_frame, text=heading, font=("Arial", 18, "bold"),
            fg="#123d70", bg="#f5f8fc",
        ).pack(pady=(0, 8))
        if is_customer:
            field(form_frame, "Full name", "name")
            field(form_frame, "Email", "email")
        elif is_driver:
            field(form_frame, "Full name", "name")
            field(form_frame, "Phone number", "phone")
        field(form_frame, "Choose a username", "username")
        field(form_frame, "Create password (at least 8 characters)", "password", "*")
        field(form_frame, "Confirm password", "confirm", "*")

        def register():
            entries = state["entries"]
            username = entries["username"].get().strip()
            password = entries["password"].get()
            confirm = entries["confirm"].get()
            required = [username, password, confirm]
            if is_customer:
                details = [
                    entries["name"].get().strip(),
                    entries["email"].get().strip(),
                ]
                required.extend(details)
            elif is_driver:
                details = [
                    entries["name"].get().strip(),
                    entries["phone"].get().strip(),
                ]
                required.extend(details)
            else:
                details = []
            if not all(required):
                messagebox.showwarning(
                    "Missing Information", "Please complete all fields."
                )
                return
            if len(username) < 3 or len(password) < 8:
                messagebox.showwarning(
                    "Invalid Account",
                    "Username needs 3 characters and password needs 8.",
                )
                return
            if password != confirm:
                messagebox.showwarning(
                    "Password Mismatch", "The passwords do not match."
                )
                return
            password_hash, salt = hash_password(password)
            try:
                if is_customer:
                    database.create_customer(
                        username, password_hash, salt, *details
                    )
                elif is_driver:
                    database.create_driver(
                        username, password_hash, salt, *details
                    )
                elif not database.create_initial_administrator(
                    username, password_hash, salt
                ):
                    messagebox.showerror(
                        "Administrator Exists",
                        "An administrator account has already been created.",
                    )
                    return
            except database.IntegrityError:
                messagebox.showerror(
                    "Sign Up Failed", "That username is already registered."
                )
                return
            except database.DatabaseError as error:
                messagebox.showerror("Database Error", str(error))
                return
            messagebox.showinfo(
                "Account Created", "You can now log in with your new account."
            )
            draw_login()

        tk.Button(
            form_frame,
            text="CREATE {} ACCOUNT".format(
                "PASSENGER" if is_customer else state["role"].upper()
            ),
            command=register, font=("Arial", 10, "bold"),
            bg="#f5b51b", fg="#102b50", activebackground="#e4a40f",
            relief="flat", cursor="hand2",
        ).pack(fill="x", ipady=7, pady=(3, 5))

    tk.Button(
        panel, text="×", command=root.destroy, font=("Arial", 20, "bold"),
        bg="#f5f8fc", fg="#102b50", activebackground="#e3edf7",
        activeforeground="#102b50", relief="flat", cursor="hand2",
    ).place(x=PANEL_W - 42, y=5, width=36, height=36)
    draw_login()


def start(on_authenticated):
    root = tk.Tk()
    LoginScreen(root, on_authenticated).run()
