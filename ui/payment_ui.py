"""
Payment UI — Process payments (triggers balance deduction), view history
"""
import tkinter as tk
from tkinter import ttk
from utils.ui_helpers import *
from utils import db


class PaymentUI(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=WHITE)
        self._build()
        self.load()

    def _build(self):
        page_title(self, "Payment Management")
        divider(self)

        fbar = tk.Frame(self, bg=WHITE)
        fbar.pack(fill="x", padx=16, pady=6)

        tk.Label(fbar, text="Employee:", bg=WHITE, font=FONT_BODY).pack(side="left")
        self.emp_var = tk.StringVar(value="All")
        self.emp_cb  = ttk.Combobox(fbar, textvariable=self.emp_var,
                                     state="readonly", width=24)
        self.emp_cb.pack(side="left", padx=4)
        self.emp_cb.bind("<<ComboboxSelected>>", lambda e: self.load())

        tk.Label(fbar, text="Status:", bg=WHITE, font=FONT_BODY).pack(side="left", padx=(10,0))
        self.status_var = tk.StringVar(value="All")
        ttk.Combobox(fbar, textvariable=self.status_var,
                     values=["All","pending","success","failed"],
                     state="readonly", width=10).pack(side="left", padx=4)

        tk.Label(fbar, text="Method:", bg=WHITE, font=FONT_BODY).pack(side="left", padx=(10,0))
        self.method_var = tk.StringVar(value="All")
        ttk.Combobox(fbar, textvariable=self.method_var,
                     values=["All","balance","cash","transfer"],
                     state="readonly", width=10).pack(side="left", padx=4)

        btn(fbar, "🔍 Filter", self.load, color=ACCENT2).pack(side="left", padx=6)

        cols = ["Pay ID","Order ID","Employee","Dept","Amount (₫)",
                "Method","Status","Paid At"]
        tf, self.tree = make_tree(self, cols)
        tf.pack(fill="both", expand=True, padx=16, pady=6)

        # Summary row
        self.summary_var = tk.StringVar(value="")
        tk.Label(self, textvariable=self.summary_var, bg=WHITE,
                 font=FONT_HEAD, fg=ACCENT2).pack(anchor="e", padx=20, pady=2)

        ab = tk.Frame(self, bg=WHITE)
        ab.pack(fill="x", padx=16, pady=6)
        btn(ab, "💳 Process Payment", self._process_payment, color=ACCENT).pack(side="left", padx=4)
        btn(ab, "🔄 Refresh",          self.load,              color=TEXT_GRAY).pack(side="right")

        self._load_employees()

    def _load_employees(self):
        _, rows = db.fetch_all(
            "SELECT employee_id, full_name FROM Employee WHERE is_active=1 ORDER BY full_name")
        self._emp_map = {"All": None}
        names = ["All"]
        for eid, name in rows:
            key = f"{name} (#{eid})"
            self._emp_map[key] = eid
            names.append(key)
        self.emp_cb["values"] = names

    def load(self, *_):
        sql = """
            SELECT payment_id, order_id, full_name, department,
                   FORMAT(amount,'N0') + ' ₫', method, payment_status,
                   ISNULL(CONVERT(VARCHAR,paid_at,120),'—')
            FROM vw_PaymentDetail WHERE 1=1
        """
        params = []
        sel = self.emp_var.get()
        eid = self._emp_map.get(sel) if hasattr(self, "_emp_map") else None
        if eid:
            sql += " AND employee_id = ?"
            params.append(eid)
        s = self.status_var.get()
        if s != "All":
            sql += " AND payment_status = ?"
            params.append(s)
        m = self.method_var.get()
        if m != "All":
            sql += " AND method = ?"
            params.append(m)
        sql += " ORDER BY payment_id DESC"
        cols, rows = db.fetch_all(sql, tuple(params))
        fill_tree(self.tree, cols, rows)

        # Summary
        _, srow = db.fetch_one(
            "SELECT COUNT(*), ISNULL(SUM(amount),0) FROM Payment WHERE status='success'")
        if srow:
            self.summary_var.set(f"Total successful: {srow[0]} payments | ₫{srow[1]:,.0f}")

    def _selected_pay(self):
        sel = self.tree.selection()
        if not sel:
            error("Select a payment row.")
            return None, None
        vals = self.tree.item(sel[0])["values"]
        return vals[0], vals[1]   # payment_id, order_id

    def _process_payment(self):
        """Find pending orders and allow payment processing."""
        d = tk.Toplevel(self, bg=WHITE)
        d.title("Process Payment")
        d.geometry("500x380")
        d.grab_set()

        tk.Label(d, text="Pending Orders:", bg=WHITE,
                 font=FONT_HEAD, fg=TEXT_DARK).pack(anchor="w", padx=12, pady=(10,4))

        _, rows = db.fetch_all("""
            SELECT o.order_id, e.full_name,
                   FORMAT(o.total_amount,'N0') + ' ₫',
                   FORMAT(e.balance,'N0') + ' ₫',
                   o.status
            FROM [Order] o
            JOIN Employee e ON o.employee_id = e.employee_id
            WHERE o.status IN ('confirmed','completed')
              AND NOT EXISTS (SELECT 1 FROM Payment p WHERE p.order_id=o.order_id AND p.status='success')
            ORDER BY o.order_id DESC
        """)
        cols = ["Order ID","Employee","Amount","Balance","Status"]
        tf, tree = make_tree(d, cols)
        tf.pack(fill="both", expand=True, padx=12, pady=4)
        fill_tree(tree, cols, rows)

        ctrl = tk.Frame(d, bg=WHITE)
        ctrl.pack(fill="x", padx=12, pady=6)
        tk.Label(ctrl, text="Method:", bg=WHITE, font=FONT_BODY).pack(side="left")
        method_var = tk.StringVar(value="balance")
        ttk.Combobox(ctrl, textvariable=method_var,
                     values=["balance","cash","transfer"],
                     state="readonly", width=12).pack(side="left", padx=6)

        def do_pay():
            sel2 = tree.selection()
            if not sel2:
                error("Select an order.")
                return
            oid = tree.item(sel2[0])["values"][0]
            meth = method_var.get()
            try:
                with db.get_connection() as conn:
                    cur = conn.cursor()
                    cur.execute("EXEC sp_ProcessPayment ?,?", (oid, meth))
                    conn.commit()
                info(f"Payment for Order #{oid} successful via {meth}.")
                d.destroy()
                self.load()
            except Exception as ex:
                error(str(ex))

        btn(d, "✅ Pay Now", do_pay, color=ACCENT, width=16).pack(pady=8)
