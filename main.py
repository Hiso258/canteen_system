"""
Canteen Management System — Main Application
Run: python main.py
"""

import tkinter as tk

from utils.ui_helpers import (
    apply_theme,
    SIDEBAR,
    ACCENT,
    ACCENT2,
    WHITE,
    BG,
    TEXT_GRAY,
    FONT_BODY,
    FONT_SMALL,
)

from ui.login_ui import LoginDialog

# Page imports
from ui.employee_ui import EmployeeUI
from ui.category_ui import CategoryUI
from ui.food_ui import FoodUI
from ui.order_ui import OrderUI
from ui.payment_ui import PaymentUI
from ui.inventory_ui import InventoryUI
from ui.admin_ui import AdminUI


ALL_NAV_ITEMS: list[tuple[str, type[tk.Frame]]] = [
    ("🏠 Dashboard", AdminUI),
    ("👥 Employees", EmployeeUI),
    ("📁 Categories", CategoryUI),
    ("🍽 Foods / Menu", FoodUI),
    ("📋 Orders", OrderUI),
    ("💳 Payments", PaymentUI),
    ("📦 Inventory", InventoryUI),
]

ROLE_ALLOWED = {
    "admin": {"🏠 Dashboard", "👥 Employees", "📁 Categories", "🍽 Foods / Menu", "📋 Orders", "💳 Payments", "📦 Inventory"},
    "cashier": {"📋 Orders", "💳 Payments"},
    "staff": {"📁 Categories", "🍽 Foods / Menu"},
}

ROLE_DEFAULT_PAGE = {
    "admin": "🏠 Dashboard",
    "cashier": "📋 Orders",
    "staff": "🍽 Foods / Menu",
}


class CanteenApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Canteen Management System")
        self.geometry("1200x720")
        self.minsize(900, 600)
        apply_theme(self)

        self._pages: dict[str, tk.Frame] = {}
        self._nav_btns: dict[str, tk.Button] = {}
        self._content: tk.Frame | None = None

        self._auth_user: str | None = None
        self._auth_role: str | None = None

        self._login()
        if not self._auth_role:
            return

        self._build()
        self._show(ROLE_DEFAULT_PAGE.get(self._auth_role, "🍽 Foods / Menu"))

    def _login(self):
        def on_success(*, username: str, role: str):
            self._auth_user = username
            self._auth_role = role
            self.title(f"Canteen Management System — {username} ({role})")

        def on_cancel():
            self.destroy()

        dlg = LoginDialog(self, on_success=on_success, on_cancel=on_cancel)
        self.wait_window(dlg)

    def _nav_items_for_role(self) -> list[tuple[str, type[tk.Frame]]]:
        allowed = ROLE_ALLOWED.get(self._auth_role or "staff", ROLE_ALLOWED["staff"])
        return [(label, cls) for (label, cls) in ALL_NAV_ITEMS if label in allowed]

    # —— Layout ————————————————————————————————————————————————
    def _build(self):
        sidebar = tk.Frame(self, bg=SIDEBAR, width=210)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        logo_frame = tk.Frame(sidebar, bg=SIDEBAR, pady=20)
        logo_frame.pack(fill="x")
        tk.Label(logo_frame, text="🍴", bg=SIDEBAR, font=("Segoe UI", 26)).pack()
        tk.Label(
            logo_frame,
            text="Canteen System",
            bg=SIDEBAR,
            fg=WHITE,
            font=("Segoe UI", 12, "bold"),
        ).pack()
        tk.Label(
            logo_frame,
            text="Company / Office",
            bg=SIDEBAR,
            fg=TEXT_GRAY,
            font=FONT_SMALL,
        ).pack()

        tk.Frame(sidebar, bg="#2C3E50", height=1).pack(fill="x", pady=8)

        for label, _ in self._nav_items_for_role():
            b = tk.Button(
                sidebar,
                text=label,
                bg=SIDEBAR,
                fg="#BDC3C7",
                font=FONT_BODY,
                relief="flat",
                anchor="w",
                padx=20,
                pady=10,
                activebackground="#2C3E50",
                activeforeground=WHITE,
                cursor="hand2",
                command=lambda l=label: self._show(l),
            )
            b.pack(fill="x")
            self._nav_btns[label] = b

        bottom = tk.Frame(sidebar, bg=SIDEBAR)
        bottom.pack(side="bottom", fill="x", pady=10)
        tk.Label(
            bottom,
            text=f"{self._auth_user} ({self._auth_role})" if self._auth_user and self._auth_role else "",
            bg=SIDEBAR,
            fg="#AAB7B8",
            font=FONT_SMALL,
        ).pack(side="top", pady=(0, 6))
        tk.Button(
            bottom,
            text="Logout",
            bg=SIDEBAR,
            fg="#D5D8DC",
            activebackground="#2C3E50",
            activeforeground=WHITE,
            font=FONT_BODY,
            relief="flat",
            bd=0,
            cursor="hand2",
            command=self._logout,
        ).pack(side="top", pady=(0, 10), fill="x", padx=16)
        tk.Label(bottom, text="v1.0.0", bg=SIDEBAR, fg="#566573", font=FONT_SMALL).pack(side="top")

        self._content = tk.Frame(self, bg=WHITE)
        self._content.pack(side="left", fill="both", expand=True)

    def _logout(self):
        from utils.ui_helpers import confirm
        from utils import db

        if not confirm("Logout and return to login screen?"):
            return

        db.logout()

        self._auth_user = None
        self._auth_role = None

        for page in self._pages.values():
            try:
                page.destroy()
            except Exception:
                pass
        self._pages.clear()
        self._nav_btns.clear()

        for child in self.winfo_children():
            try:
                child.destroy()
            except Exception:
                pass

        self.title("Canteen Management System")
        self._content = None

        self._login()
        if not self._auth_role:
            return

        self._build()
        self._show(ROLE_DEFAULT_PAGE.get(self._auth_role, "🍽 Foods / Menu"))

    # —— Navigation ——————————————————————————————————————————————
    def _show(self, label: str):
        if not self._content:
            return

        for lbl, btn in self._nav_btns.items():
            if lbl == label:
                btn.config(bg=ACCENT2, fg=WHITE)
            else:
                btn.config(bg=SIDEBAR, fg="#BDC3C7")

        if label not in self._pages:
            page_class = next(cls for l, cls in ALL_NAV_ITEMS if l == label)
            page = page_class(self._content)
            page.place(relx=0, rely=0, relwidth=1, relheight=1)
            self._pages[label] = page

        self._pages[label].lift()


if __name__ == "__main__":
    app = CanteenApp()
    if app.winfo_exists():
        app.mainloop()
