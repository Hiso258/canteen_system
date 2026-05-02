"""
Food UI — uses vw_FoodWithCategory (JOIN view), full CRUD
"""
import tkinter as tk
from tkinter import ttk
from utils.ui_helpers import *
from utils import db


class FoodUI(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=WHITE)
        self._categories = {}    # name -> id
        self._build()
        self.load()

    def _build(self):
        page_title(self, "Food / Menu Management")
        divider(self)

        fbar = tk.Frame(self, bg=WHITE)
        fbar.pack(fill="x", padx=16, pady=6)
        tk.Label(fbar, text="Search:", bg=WHITE, font=FONT_BODY).pack(side="left")
        self.search_var = tk.StringVar()
        ttk.Entry(fbar, textvariable=self.search_var, width=20).pack(side="left", padx=4)

        tk.Label(fbar, text="Category:", bg=WHITE, font=FONT_BODY).pack(side="left", padx=(10,0))
        self.cat_var = tk.StringVar(value="All")
        self.cat_cb  = ttk.Combobox(fbar, textvariable=self.cat_var,
                                     state="readonly", width=18)
        self.cat_cb.pack(side="left", padx=4)
        self.cat_cb.bind("<<ComboboxSelected>>", lambda e: self.load())

        tk.Label(fbar, text="Available:", bg=WHITE, font=FONT_BODY).pack(side="left", padx=(10,0))
        self.avail_var = tk.StringVar(value="All")
        ttk.Combobox(fbar, textvariable=self.avail_var,
                     values=["All","Yes","No"],
                     state="readonly", width=8).pack(side="left", padx=4)

        btn(fbar, "🔍 Search", self.load,      color=ACCENT2).pack(side="left", padx=6)
        btn(fbar, "+ Add",     self._open_add, color=ACCENT).pack(side="right")

        cols = ["ID","Food Name","Category","Price (VND)","Available","Created"]
        tf, self.tree = make_tree(self, cols)
        tf.pack(fill="both", expand=True, padx=16, pady=6)

        ab = tk.Frame(self, bg=WHITE)
        ab.pack(fill="x", padx=16, pady=6)
        btn(ab, "✏ Edit",    self._open_edit,  color=WARNING).pack(side="left", padx=4)
        btn(ab, "🗑 Remove",  self._delete,     color=DANGER).pack(side="left", padx=4)
        btn(ab, "🔄 Refresh", self.load,        color=TEXT_GRAY).pack(side="right")

        self._load_categories()

    def _load_categories(self):
        _, rows = db.fetch_all(
            "SELECT category_id, name FROM Category WHERE is_active=1 ORDER BY name")
        self._categories = {r[1]: r[0] for r in rows}
        self.cat_cb["values"] = ["All"] + list(self._categories.keys())

    def load(self, *_):
        sql = """
            SELECT food_id, food_name, category_name,
                   FORMAT(price,'N0') + ' ₫' AS price,
                   CASE is_available WHEN 1 THEN 'Yes' ELSE 'No' END,
                   CONVERT(VARCHAR,created_at,103) AS created
            FROM vw_FoodWithCategory WHERE 1=1
        """
        params = []
        kw    = self.search_var.get().strip()
        cat   = self.cat_var.get()
        avail = self.avail_var.get()

        if kw:
            sql += " AND (food_name LIKE ? OR category_name LIKE ?)"
            params += [f"%{kw}%", f"%{kw}%"]
        if cat != "All":
            sql += " AND category_name = ?"
            params.append(cat)
        if avail == "Yes":
            sql += " AND is_available = 1"
        elif avail == "No":
            sql += " AND is_available = 0"

        sql += " ORDER BY food_id"
        cols, rows = db.fetch_all(sql, tuple(params))
        fill_tree(self.tree, cols, rows)

    def _selected_id(self):
        sel = self.tree.selection()
        if not sel:
            error("Select a row first.")
            return None
        return self.tree.item(sel[0])["values"][0]

    def _open_add(self):
        self._dialog("Add Food")

    def _open_edit(self):
        fid = self._selected_id()
        if not fid:
            return
        _, row = db.fetch_one(
            "SELECT f.name, c.name, f.price, f.description, f.is_available "
            "FROM Food f JOIN Category c ON f.category_id=c.category_id WHERE f.food_id=?", (fid,))
        self._dialog("Edit Food", fid, row)

    def _dialog(self, title, fid=None, row=None):
        d = tk.Toplevel(self, bg=WHITE)
        d.title(title)
        d.resizable(False, False)
        d.grab_set()

        defaults = list(row) if row else ["", list(self._categories.keys())[0] if self._categories else "", "0", "", 1]
        name_var = label_entry(d, "Name:",         0, default=str(defaults[0]))
        price_var= label_entry(d, "Price (VND):",  2, default=str(defaults[2]))
        desc_var = label_entry(d, "Description:",  3, default=str(defaults[3]))
        act_var  = label_entry(d, "Available(1/0)",4, default=str(defaults[4]))

        tk.Label(d, text="Category:", bg=WHITE, font=FONT_BODY).grid(
            row=1, column=0, sticky="w", padx=6, pady=4)
        cat_var2 = tk.StringVar(value=str(defaults[1]))
        ttk.Combobox(d, textvariable=cat_var2,
                     values=list(self._categories.keys()),
                     state="readonly", width=22).grid(
            row=1, column=1, padx=6, pady=4, sticky="ew")

        def save():
            if not name_var.get().strip():
                error("Name required.")
                return
            cat_name = cat_var2.get()
            if cat_name not in self._categories:
                error("Select a category.")
                return
            try:
                cid = self._categories[cat_name]
                if fid:
                    db.execute(
                        "UPDATE Food SET name=?,category_id=?,price=?,description=?,is_available=? "
                        "WHERE food_id=?",
                        (name_var.get(), cid, float(price_var.get()),
                         desc_var.get(), int(act_var.get()), fid))
                else:
                    db.execute(
                        "INSERT INTO Food (name,category_id,price,description) VALUES (?,?,?,?)",
                        (name_var.get(), cid, float(price_var.get()), desc_var.get()))
                info("Saved!")
                d.destroy()
                self.load()
            except Exception as ex:
                error(str(ex))

        btn(d, "💾 Save", save, color=ACCENT).grid(row=5, column=0, columnspan=2, pady=10)

    def _delete(self):
        fid = self._selected_id()
        if not fid:
            return
        if confirm("Remove this food item?"):
            try:
                db.execute("UPDATE Food SET is_available=0 WHERE food_id=?", (fid,))
                info("Food marked unavailable.")
                self.load()
            except Exception as ex:
                error(str(ex))
