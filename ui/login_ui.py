import tkinter as tk
from tkinter import ttk

from utils.ui_helpers import WHITE, FONT_HEAD, FONT_BODY, ACCENT, ACCENT2, btn, error
from utils import db


class LoginDialog(tk.Toplevel):
    def __init__(self, parent, *, on_success, on_cancel):
        super().__init__(parent, bg=WHITE)
        self._on_success = on_success
        self._on_cancel = on_cancel

        self.title("Đăng nhập")
        self.geometry("420x240")
        self.resizable(False, False)

        self.protocol("WM_DELETE_WINDOW", self._handle_cancel)

        self._build()
        self.grab_set()
        self.transient(parent)
        self._username_cb.focus_set()

    def _build(self):
        tk.Label(
            self,
            text="Canteen System - Login",
            bg=WHITE,
            font=FONT_HEAD,
        ).pack(pady=(16, 10))

        form = tk.Frame(self, bg=WHITE)
        form.pack(fill="x", padx=20)

        tk.Label(form, text="Tài khoản:", bg=WHITE, font=FONT_BODY).grid(
            row=0, column=0, sticky="w", pady=8
        )
        self._username_var = tk.StringVar(value="admin_user")
        self._username_cb = ttk.Combobox(
            form,
            textvariable=self._username_var,
            values=["admin_user", "cashier_user", "staff_user"],
            state="readonly",
            width=28,
        )
        self._username_cb.grid(row=0, column=1, sticky="ew", padx=(8, 0))

        tk.Label(form, text="Mật khẩu:", bg=WHITE, font=FONT_BODY).grid(
            row=1, column=0, sticky="w", pady=8
        )
        self._password_var = tk.StringVar()
        self._password_entry = ttk.Entry(form, textvariable=self._password_var, show="*", width=30)
        self._password_entry.grid(row=1, column=1, sticky="ew", padx=(8, 0))

        form.columnconfigure(1, weight=1)

        actions = tk.Frame(self, bg=WHITE)
        actions.pack(fill="x", padx=20, pady=14)

        btn(actions, "Hủy", self._handle_cancel, color=ACCENT2, width=12).pack(side="right")
        btn(actions, "Đăng nhập", self._handle_login, color=ACCENT, width=12).pack(
            side="right", padx=8
        )

        self.bind("<Return>", lambda e: self._handle_login())

    def _handle_login(self):
        username = self._username_var.get().strip()
        password = self._password_var.get().strip()
        if not username or not password:
            error("Vui lòng nhập tài khoản và mật khẩu.")
            return

        try:
            role = db.login_as(username, password)
        except Exception as ex:
            error(str(ex))
            return

        if not role:
            error("Đăng nhập thất bại.")
            return

        try:
            self._on_success(username=username, role=role)
        finally:
            self.destroy()

    def _handle_cancel(self):
        try:
            self._on_cancel()
        finally:
            self.destroy()

