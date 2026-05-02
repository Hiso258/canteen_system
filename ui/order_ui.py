"""
Order UI — Place orders, view vw_OrderSummary (SUM), manage status
"""
import tkinter as tk
from tkinter import ttk
from utils.ui_helpers import *
from utils import db


class OrderUI(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=WHITE)
        self._build()
        self.load()

    def _build(self):
        page_title(self, "Order Management")
        divider(self)

        fbar = tk.Frame(self, bg=WHITE)
        fbar.pack(fill="x", padx=16, pady=6)

        tk.Label(fbar, text="Employee:", bg=WHITE, font=FONT_BODY).pack(side="left")
        self.emp_var = tk.StringVar(value="All")
        self.emp_cb  = ttk.Combobox(fbar, textvariable=self.emp_var,
                                     state="readonly", width=22)
        self.emp_cb.pack(side="left", padx=4)
        self.emp_cb.bind("<<ComboboxSelected>>", lambda e: self.load())

        tk.Label(fbar, text="Status:", bg=WHITE, font=FONT_BODY).pack(side="left", padx=(10,0))
        self.status_var = tk.StringVar(value="All")
        ttk.Combobox(fbar, textvariable=self.status_var,
                     values=["All","pending","confirmed","completed","cancelled"],
                     state="readonly", width=12).pack(side="left", padx=4)

        tk.Label(fbar, text="Date (YYYY-MM-DD):", bg=WHITE, font=FONT_BODY).pack(side="left", padx=(10,0))
        self.date_var = tk.StringVar()
        ttk.Entry(fbar, textvariable=self.date_var, width=14).pack(side="left", padx=4)

        btn(fbar, "🔍 Search",   self.load,         color=ACCENT2).pack(side="left", padx=6)
        btn(fbar, "+ New Order", self._open_new_order, color=ACCENT).pack(side="right")

        cols = ["Order ID","Date","Status","Total (₫)","Employee","Department","Items"]
        tf, self.tree = make_tree(self, cols)
        tf.pack(fill="both", expand=True, padx=16, pady=6)

        ab = tk.Frame(self, bg=WHITE)
        ab.pack(fill="x", padx=16, pady=6)
        btn(ab, "📋 View Detail",  self._view_detail,   color=ACCENT2).pack(side="left", padx=4)
        btn(ab, "❌ Cancel Order", self._cancel_order,  color=DANGER).pack(side="left", padx=4)
        btn(ab, "🔄 Refresh",      self.load,            color=TEXT_GRAY).pack(side="right")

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
            SELECT order_id, CONVERT(VARCHAR,order_date,120) AS date,
                   status,
                   FORMAT(total_amount,'N0') + ' ₫' AS total,
                   full_name, department,
                   ISNULL(total_items,0)
            FROM vw_OrderSummary WHERE 1=1
        """
        params = []
        sel_emp = self.emp_var.get()
        eid = self._emp_map.get(sel_emp) if hasattr(self, "_emp_map") else None
        if eid:
            sql += " AND employee_id = ?"
            params.append(eid)
        s = self.status_var.get()
        if s != "All":
            sql += " AND status = ?"
            params.append(s)
        d = self.date_var.get().strip()
        if d:
            sql += " AND CAST(order_date AS DATE) = ?"
            params.append(d)
        sql += " ORDER BY order_id DESC"
        cols, rows = db.fetch_all(sql, tuple(params))
        fill_tree(self.tree, cols, rows)

    def _selected_oid(self):
        sel = self.tree.selection()
        if not sel:
            error("Select an order first.")
            return None
        return self.tree.item(sel[0])["values"][0]

    # ── New Order dialog ─────────────────────────────────────
    def _open_new_order(self):
        d = tk.Toplevel(self, bg=WHITE)
        d.title("Place New Order")
        screen_w = d.winfo_screenwidth()
        screen_h = d.winfo_screenheight()

        w = int(screen_w * 0.7)
        h = int(screen_h * 0.8)

        x = int((screen_w - w) / 2)
        y = int((screen_h - h) / 2)

        d.geometry(f"{w}x{h}+{x}+{y}")
        d.grab_set()

        top = tk.Frame(d, bg=WHITE)
        top.pack(fill="x", padx=12, pady=8)

        # Employee selector
        tk.Label(top, text="Employee:", bg=WHITE, font=FONT_BODY).grid(row=0, column=0, sticky="w")
        emp_var2 = tk.StringVar()
        emp_cb2  = ttk.Combobox(top, textvariable=emp_var2, state="readonly", width=28)
        _, emp_rows = db.fetch_all(
            "SELECT employee_id, full_name, balance FROM Employee WHERE is_active=1 ORDER BY full_name")
        emp_data = {f"{r[1]} (#{r[0]}) — ₫{r[2]:,.0f}": r[0] for r in emp_rows}
        emp_cb2["values"] = list(emp_data.keys())
        emp_cb2.grid(row=0, column=1, padx=6, pady=4, sticky="ew")

        notes_var = label_entry(top, "Notes:", 1, width=30)

        # Food list
        tk.Label(d, text="Available Food Items:", bg=WHITE,
                 font=FONT_HEAD, fg=TEXT_DARK).pack(anchor="w", padx=12)
        food_cols = ["ID","Food","Category","Price (₫)"]
        ff, food_tree = make_tree(d, food_cols)
        ff.pack(fill="x", padx=12, pady=4)
        food_tree.config(height=8)

        _, food_rows = db.fetch_all(
            "SELECT food_id, food_name, category_name, FORMAT(price,'N0') "
            "FROM vw_FoodWithCategory WHERE is_available=1 ORDER BY category_name, food_name")
        fill_tree(food_tree, food_cols, food_rows)
        food_prices = {r[0]: float(str(r[3]).replace(",","")) for r in food_rows}

        # Cart area
        tk.Label(d, text="Cart:", bg=WHITE, font=FONT_HEAD, fg=TEXT_DARK).pack(anchor="w", padx=12)
        cart_cols = ["Food ID","Food Name","Qty","Subtotal (₫)"]
        cf, cart_tree = make_tree(d, cart_cols)
        cf.pack(fill="x", padx=12)
        cart_tree.config(height=5)

        cart = {}   # food_id -> (name, qty, price)
        total_var = tk.StringVar(value="Total: ₫0")
        tk.Label(d, textvariable=total_var, bg=WHITE,
                 font=FONT_HEAD, fg=ACCENT2).pack(anchor="e", padx=12)

        def refresh_cart():
            cart_tree.delete(*cart_tree.get_children())
            total = 0
            for fid, (fname, qty, price) in cart.items():
                sub = qty * price
                total += sub
                cart_tree.insert("", "end",
                    values=[fid, fname, qty, f"{sub:,.0f}"])
            total_var.set(f"Total: ₫{total:,.0f}")

        def add_to_cart():
            sel = food_tree.selection()
            if not sel:
                error("Select a food item.")
                return
            fid, fname = (food_tree.item(sel[0])["values"][0],
                          food_tree.item(sel[0])["values"][1])
            qty_str = qty_var.get().strip()
            try:
                qty = int(qty_str)
                if qty <= 0: raise ValueError
            except ValueError:
                error("Enter a valid quantity.")
                return
            price = food_prices.get(fid, 0)
            if fid in cart:
                old = cart[fid]
                cart[fid] = (old[0], old[1]+qty, old[2])
            else:
                cart[fid] = (fname, qty, price)
            refresh_cart()

        def remove_from_cart():
            sel = cart_tree.selection()
            if not sel:
                return
            fid = cart_tree.item(sel[0])["values"][0]
            cart.pop(fid, None)
            refresh_cart()

        ctrl = tk.Frame(d, bg=WHITE)
        ctrl.pack(fill="x", padx=12, pady=4)
        qty_var = tk.StringVar(value="1")
        tk.Label(ctrl, text="Qty:", bg=WHITE, font=FONT_BODY).pack(side="left")
        ttk.Entry(ctrl, textvariable=qty_var, width=6).pack(side="left", padx=4)
        btn(ctrl, "➕ Add to Cart",    add_to_cart,    color=ACCENT).pack(side="left", padx=4)
        btn(ctrl, "➖ Remove",          remove_from_cart, color=WARNING).pack(side="left", padx=4)

        def place_order():
            if not emp_var2.get():
                error("Select an employee.")
                return
            if not cart:
                error("Cart is empty.")
                return
            eid = emp_data[emp_var2.get()]
            try:
                with db.get_connection() as conn:
                    cur = conn.cursor()
                    # Place order
                    cur.execute("EXEC sp_PlaceOrder ?,?,?", (eid, notes_var.get(), None))
                    cur.execute("SELECT MAX(order_id) FROM [Order] WHERE employee_id=?", (eid,))
                    row = cur.fetchone()
                    if not row or row[0] is None:
                        raise ValueError("Failed to retrieve new order ID.")
                    oid = row[0]
                    # Add details
                    for fid, (_, qty, _) in cart.items():
                        cur.execute("EXEC sp_AddOrderDetail ?,?,?", (oid, fid, qty))
                    conn.commit()
                info(f"Order #{oid} placed successfully!")
                d.destroy()
                self.load()
            except Exception as ex:
                error(str(ex))

        btn(d, "✅ Place Order", place_order, color=ACCENT, width=18).pack(pady=8)

    def _view_detail(self):
        oid = self._selected_oid()
        if not oid:
            return
        d = tk.Toplevel(self, bg=WHITE)
        d.title(f"Order #{oid} Detail")
        d.geometry("540x380")
        _, rows = db.fetch_all(
            "SELECT od.detail_id, f.name, od.quantity, "
            "FORMAT(od.unit_price,'N0') + ' ₫', FORMAT(od.subtotal,'N0') + ' ₫' "
            "FROM OrderDetail od JOIN Food f ON od.food_id=f.food_id "
            "WHERE od.order_id=?", (oid,))
        cols = ["Detail ID","Food","Qty","Unit Price","Subtotal"]
        tf, tree = make_tree(d, cols)
        tf.pack(fill="both", expand=True, padx=12, pady=12)
        fill_tree(tree, cols, rows)

    def _cancel_order(self):
        oid = self._selected_oid()
        if not oid:
            return
        if confirm(f"Cancel order #{oid}?"):
            try:
                db.execute(
                    "UPDATE [Order] SET status='cancelled' WHERE order_id=? AND status IN ('pending','confirmed')",
                    (oid,))
                info("Order cancelled.")
                self.load()
            except Exception as ex:
                error(str(ex))
