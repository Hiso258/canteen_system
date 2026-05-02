"""
Employee UI — CRUD operations + department filter
"""
import tkinter as tk
from tkinter import ttk
from utils.ui_helpers import *
from utils import db


class EmployeeUI(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=WHITE)
        self._build()
        self.load()

    # ── layout ──────────────────────────────────────────────
    def _build(self):
        page_title(self, "Employee Management")
        divider(self)

        # Filter bar
        fbar = tk.Frame(self, bg=WHITE)
        fbar.pack(fill="x", padx=16, pady=6)

        tk.Label(fbar, text="Search:", bg=WHITE, font=FONT_BODY).pack(side="left")
        self.search_var = tk.StringVar()
        ttk.Entry(fbar, textvariable=self.search_var, width=22).pack(side="left", padx=4)

        tk.Label(fbar, text="Department:", bg=WHITE, font=FONT_BODY).pack(side="left", padx=(10,0))
        self.dept_var = tk.StringVar(value="All")
        self.dept_cb  = ttk.Combobox(fbar, textvariable=self.dept_var,
                                      state="readonly", width=16)
        self.dept_cb.pack(side="left", padx=4)
        self.dept_cb.bind("<<ComboboxSelected>>", lambda e: self.load())

        tk.Label(fbar, text="Role:", bg=WHITE, font=FONT_BODY).pack(side="left", padx=(10,0))
        self.role_var = tk.StringVar(value="All")
        ttk.Combobox(fbar, textvariable=self.role_var,
                     values=["All","admin","staff"],
                     state="readonly", width=10).pack(side="left", padx=4)

        btn(fbar, "🔍 Search", self.load, color=ACCENT2).pack(side="left", padx=6)
        btn(fbar, "+ Add",     self._open_add, color=ACCENT).pack(side="right")

        # Table
        cols = ["ID","Full Name","Email","Phone","Department","Role","Balance","Active"]
        tf, self.tree = make_tree(self, cols)
        tf.pack(fill="both", expand=True, padx=16, pady=6)

        # Action buttons
        ab = tk.Frame(self, bg=WHITE)
        ab.pack(fill="x", padx=16, pady=6)
        btn(ab, "✏ Edit",     self._open_edit,   color=WARNING).pack(side="left", padx=4)
        btn(ab, "💳 Top-up",  self._topup,        color=ACCENT).pack(side="left", padx=4)
        btn(ab, "🗑 Delete",  self._delete,       color=DANGER).pack(side="left", padx=4)
        btn(ab, "🔄 Refresh", self.load,           color=TEXT_GRAY).pack(side="right")

        self._load_departments()

    # ── data ────────────────────────────────────────────────
    def _load_departments(self):
        _, rows = db.fetch_all(
            "SELECT DISTINCT department FROM Employee WHERE department IS NOT NULL ORDER BY department")
        depts = ["All"] + [r[0] for r in rows]
        self.dept_cb["values"] = depts

    def load(self, *_):
        sql = """
            SELECT employee_id, full_name, email, phone,
                   department, role, balance, is_active
            FROM Employee WHERE 1=1
        """
        params = []
        kw   = self.search_var.get().strip()
        dept = self.dept_var.get()
        role = self.role_var.get()

        if kw:
            sql += " AND (full_name LIKE ? OR email LIKE ? OR phone LIKE ?)"
            params += [f"%{kw}%", f"%{kw}%", f"%{kw}%"]
        if dept != "All":
            sql += " AND department = ?"
            params.append(dept)
        if role != "All":
            sql += " AND role = ?"
            params.append(role)

        sql += " ORDER BY employee_id"
        cols, rows = db.fetch_all(sql, tuple(params))
        fill_tree(self.tree, cols, rows)

    def _selected_id(self):
        sel = self.tree.selection()
        if not sel:
            error("Please select a row first.")
            return None
        return self.tree.item(sel[0])["values"][0]

    # ── CRUD dialogs ─────────────────────────────────────────
    def _open_add(self):
        self._emp_dialog("Add Employee")

    def _open_edit(self):
        eid = self._selected_id()
        if not eid:
            return
        _, row = db.fetch_one(
            "SELECT full_name,email,phone,department,role,is_active "
            "FROM Employee WHERE employee_id=?", (eid,))
        self._emp_dialog("Edit Employee", eid, row)

    def _emp_dialog(self, title, eid=None, row=None):
        d = tk.Toplevel(self, bg=WHITE)
        d.title(title)
        d.resizable(False, False)
        d.grab_set()

        defaults = list(row) if row else ["","","","","staff",1]
        fields   = ["Full Name","Email","Phone","Department","Role","Active (1/0)"]
        vars_    = []
        for i, (f, v) in enumerate(zip(fields, defaults)):
            vars_.append(label_entry(d, f, i, default=str(v)))

        def save():
            vals = [v.get().strip() for v in vars_]
            if not vals[0] or not vals[1]:
                error("Name and Email are required.")
                return
            try:
                if eid:
                    db.execute(
                        "UPDATE Employee SET full_name=?,email=?,phone=?,department=?,role=?,is_active=? "
                        "WHERE employee_id=?",
                        (*vals[:5], int(vals[5]), eid))
                else:
                    db.execute(
                        "INSERT INTO Employee (full_name,email,phone,department,role,is_active) "
                        "VALUES (?,?,?,?,?,?)",
                        (*vals[:5], int(vals[5])))
                info("Saved!")
                d.destroy()
                self.load()
                self._load_departments()
            except Exception as ex:
                error(str(ex))

        btn(d, "💾 Save", save, color=ACCENT).grid(
            row=len(fields), column=0, columnspan=2, pady=10)

    def _delete(self):
        eid = self._selected_id()
        if not eid:
            return
        if confirm("Delete this employee?"):
            try:
                db.execute("UPDATE Employee SET is_active=0 WHERE employee_id=?", (eid,))
                info("Employee deactivated.")
                self.load()
            except Exception as ex:
                error(str(ex))

    def _topup(self):
        eid = self._selected_id()
        if not eid:
            return
        d = tk.Toplevel(self, bg=WHITE)
        d.title("Top-up Balance")
        d.resizable(False, False)
        d.grab_set()
        amount_var = label_entry(d, "Amount (VND):", 0)

        def do_topup():
            try:
                amt = float(amount_var.get().replace(",",""))
                if amt <= 0:
                    raise ValueError
            except ValueError:
                error("Enter a valid positive amount.")
                return
            try:
                db.execute_proc("sp_TopUpBalance", (eid, amt))
                info(f"Balance updated by +{amt:,.0f} VND")
                d.destroy()
                self.load()
            except Exception as ex:
                error(str(ex))

        btn(d, "💰 Top-up", do_topup, color=ACCENT).grid(
            row=1, column=0, columnspan=2, pady=10)
