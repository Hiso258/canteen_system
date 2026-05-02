"""
Admin Dashboard UI — vw_AdminDashboard (tổng hợp), daily / monthly reports
"""
import tkinter as tk
from tkinter import ttk
from utils.ui_helpers import *
from utils import db
from datetime import date


class AdminUI(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=WHITE)
        self._build()
        self.refresh()

    def _build(self):
        page_title(self, "Admin Dashboard")
        divider(self)

        # ── KPI cards row ────────────────────────────────────
        card_frame = tk.Frame(self, bg=BG)
        card_frame.pack(fill="x", padx=16, pady=10)

        self._kpis = {}
        specs = [
            ("👥 Employees",     "total_employees", ACCENT2),
            ("🍽 Food Items",    "total_foods",     ACCENT),
            ("📋 Orders Today",  "orders_today",    WARNING),
            ("💰 Revenue Today", "revenue_today",   "#8E44AD"),
            ("📅 This Month",    "revenue_this_month","#16A085"),
            ("⚠ Low Stock",     "low_stock_items", DANGER),
        ]
        for i, (label, key, color) in enumerate(specs):
            c = tk.Frame(card_frame, bg=WHITE, padx=14, pady=10,
                         relief="flat", bd=1,
                         highlightbackground="#DDE1E7", highlightthickness=1)
            c.grid(row=0, column=i, padx=6, pady=4, sticky="nsew")
            card_frame.columnconfigure(i, weight=1)
            tk.Label(c, text=label, bg=WHITE, font=FONT_SMALL, fg=TEXT_GRAY).pack(anchor="w")
            val_lbl = tk.Label(c, text="—", bg=WHITE, font=("Segoe UI",15,"bold"), fg=color)
            val_lbl.pack(anchor="w", pady=(4,0))
            self._kpis[key] = val_lbl

        btn(card_frame, "🔄 Refresh", self.refresh, color=ACCENT2)\
            .grid(row=1, column=5, padx=6, pady=4, sticky="e")

        divider(self)

        # ── Report tabs ──────────────────────────────────────
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=16, pady=8)

        self._tab_daily(nb)
        self._tab_monthly(nb)
        self._tab_top_food(nb)

    def refresh(self):
        try:
            _, row = db.fetch_one("SELECT * FROM vw_AdminDashboard")
            if row:
                keys = ["total_employees","total_foods","orders_today",
                        "revenue_today","revenue_this_month","low_stock_items"]
                for k, v in zip(keys, row):
                    lbl = self._kpis.get(k)
                    if lbl:
                        if "revenue" in k:
                            lbl.config(text=f"₫{float(v):,.0f}")
                        else:
                            lbl.config(text=str(v))
        except Exception as ex:
            error(f"Dashboard load error: {ex}")

    # ── Daily report tab ─────────────────────────────────────
    def _tab_daily(self, nb):
        frame = tk.Frame(nb, bg=WHITE)
        nb.add(frame, text="📅 Daily Report")

        ctrl = tk.Frame(frame, bg=WHITE)
        ctrl.pack(fill="x", padx=12, pady=8)
        tk.Label(ctrl, text="Date:", bg=WHITE, font=FONT_BODY).pack(side="left")
        self.daily_date = tk.StringVar(value=str(date.today()))
        ttk.Entry(ctrl, textvariable=self.daily_date, width=14).pack(side="left", padx=4)
        btn(ctrl, "📊 Generate", self._load_daily, color=ACCENT2).pack(side="left", padx=6)

        cols = ["Employee","Dept","Orders","Items","Total Spent (₫)"]
        tf, self.daily_tree = make_tree(frame, cols)
        tf.pack(fill="both", expand=True, padx=12, pady=4)

        self.daily_total_var = tk.StringVar()
        tk.Label(frame, textvariable=self.daily_total_var, bg=WHITE,
                 font=FONT_HEAD, fg=ACCENT2).pack(anchor="e", padx=16, pady=4)

    def _load_daily(self):
        d = self.daily_date.get().strip()
        sql = """
            SELECT e.full_name, e.department,
                   COUNT(DISTINCT o.order_id) AS orders,
                   SUM(od.quantity)            AS items,
                   FORMAT(SUM(od.subtotal),'N0') + ' ₫'
            FROM [Order] o
            JOIN Employee    e  ON o.employee_id = e.employee_id
            LEFT JOIN OrderDetail od ON o.order_id = od.order_id
            WHERE CAST(o.order_date AS DATE) = ?
              AND o.status IN ('completed','confirmed')
            GROUP BY e.employee_id, e.full_name, e.department
            ORDER BY SUM(od.subtotal) DESC
        """
        try:
            cols, rows = db.fetch_all(sql, (d,))
            fill_tree(self.daily_tree, cols, rows)
            _, trow = db.fetch_one(
                "SELECT ISNULL(SUM(total_amount),0) FROM [Order] "
                "WHERE CAST(order_date AS DATE)=? AND status IN ('completed','confirmed')", (d,))
            self.daily_total_var.set(f"Day total: ₫{float(trow[0]):,.0f}")
        except Exception as ex:
            error(str(ex))

    # ── Monthly report tab ───────────────────────────────────
    def _tab_monthly(self, nb):
        frame = tk.Frame(nb, bg=WHITE)
        nb.add(frame, text="📆 Monthly Report")

        ctrl = tk.Frame(frame, bg=WHITE)
        ctrl.pack(fill="x", padx=12, pady=8)
        tk.Label(ctrl, text="Year:", bg=WHITE, font=FONT_BODY).pack(side="left")
        self.yr_var = tk.StringVar(value=str(date.today().year))
        ttk.Entry(ctrl, textvariable=self.yr_var, width=8).pack(side="left", padx=4)
        tk.Label(ctrl, text="Month:", bg=WHITE, font=FONT_BODY).pack(side="left", padx=(10,0))
        self.mo_var = tk.StringVar(value=str(date.today().month))
        ttk.Entry(ctrl, textvariable=self.mo_var, width=6).pack(side="left", padx=4)
        btn(ctrl, "📊 Generate", self._load_monthly, color=ACCENT2).pack(side="left", padx=6)

        cols = ["Date","Orders","Revenue (₫)","Payments Success"]
        tf, self.monthly_tree = make_tree(frame, cols)
        tf.pack(fill="both", expand=True, padx=12, pady=4)

        self.monthly_total_var = tk.StringVar()
        tk.Label(frame, textvariable=self.monthly_total_var, bg=WHITE,
                 font=FONT_HEAD, fg=ACCENT2).pack(anchor="e", padx=16, pady=4)

    def _load_monthly(self):
        try:
            yr, mo = int(self.yr_var.get()), int(self.mo_var.get())
        except ValueError:
            error("Enter valid year and month.")
            return
        sql = """
            SELECT CAST(o.order_date AS DATE) AS day,
                   COUNT(DISTINCT o.order_id),
                   FORMAT(ISNULL(SUM(o.total_amount),0),'N0') + ' ₫',
                   COUNT(DISTINCT p.payment_id)
            FROM [Order] o
            LEFT JOIN Payment p ON p.order_id = o.order_id AND p.status='success'
            WHERE YEAR(o.order_date)=? AND MONTH(o.order_date)=?
              AND o.status IN ('completed','confirmed')
            GROUP BY CAST(o.order_date AS DATE)
            ORDER BY CAST(o.order_date AS DATE)
        """
        try:
            cols, rows = db.fetch_all(sql, (yr, mo))
            fill_tree(self.monthly_tree, cols, rows)
            _, trow = db.fetch_one(
                "SELECT ISNULL(SUM(amount),0) FROM Payment "
                "WHERE status='success' AND YEAR(paid_at)=? AND MONTH(paid_at)=?", (yr, mo))
            self.monthly_total_var.set(f"Month revenue: ₫{float(trow[0]):,.0f}")
        except Exception as ex:
            error(str(ex))

    # ── Top food tab ─────────────────────────────────────────
    def _tab_top_food(self, nb):
        frame = tk.Frame(nb, bg=WHITE)
        nb.add(frame, text="🏆 Top Foods")

        ctrl = tk.Frame(frame, bg=WHITE)
        ctrl.pack(fill="x", padx=12, pady=8)
        tk.Label(ctrl, text="Top N:", bg=WHITE, font=FONT_BODY).pack(side="left")
        self.top_n_var = tk.StringVar(value="10")
        ttk.Entry(ctrl, textvariable=self.top_n_var, width=6).pack(side="left", padx=4)
        btn(ctrl, "📊 Show", self._load_top, color=ACCENT2).pack(side="left", padx=6)

        cols = ["Rank","Food Name","Category","Total Qty","Total Revenue (₫)"]
        tf, self.top_tree = make_tree(frame, cols)
        tf.pack(fill="both", expand=True, padx=12, pady=4)

    def _load_top(self):
        try:
            n = int(self.top_n_var.get())
        except ValueError:
            n = 10
        sql = f"""
            SELECT TOP {n}
                ROW_NUMBER() OVER (ORDER BY SUM(od.quantity) DESC) AS rank,
                f.name, c.name AS category,
                SUM(od.quantity) AS total_qty,
                FORMAT(SUM(od.subtotal),'N0') + ' ₫'
            FROM OrderDetail od
            JOIN Food f     ON od.food_id     = f.food_id
            JOIN Category c ON f.category_id  = c.category_id
            GROUP BY f.food_id, f.name, c.name
            ORDER BY total_qty DESC
        """
        try:
            cols, rows = db.fetch_all(sql)
            fill_tree(self.top_tree, cols, rows)
        except Exception as ex:
            error(str(ex))
