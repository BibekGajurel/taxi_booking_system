"""Application entry point and role-based dashboard navigation."""

import tkinter as tk
from tkinter import messagebox

from app.authentication import login
from app.database import repository as database
from app.database.connection import DatabaseConfigurationError, DatabaseError
from app.dashboards import admin, customer, driver
 

class NepalRideApplication:
    def __init__(self):
        self.root = tk.Tk()

    def show_dashboard(self, account):
        if account["role"] == "customer":
            dashboard = customer.CustomerDashboard(self.root, account, self.return_to_login)
        elif account["role"] == "driver":
            dashboard = driver.DriverDashboard(self.root, account, self.return_to_login)
        else:
            dashboard = admin.AdministratorDashboard(
                self.root, account, self.return_to_login
            )

        for widget in self.root.winfo_children():
            widget.destroy()
        dashboard.open()

    def return_to_login(self):
        login.LoginScreen(self.root, self.show_dashboard).show()

    def run(self):
        try:
            database.initialize_database()
        except (DatabaseError, DatabaseConfigurationError) as error:
            messagebox.showerror("Database Error", str(error))
            return
        login.LoginScreen(self.root, self.show_dashboard).show()
        self.root.mainloop()


def main():
    NepalRideApplication().run()


if __name__ == "__main__":
    main()