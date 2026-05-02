"""
Category UI — CRUD, shown with food count (JOIN)
"""

import tkinter as tk
import tkinter.ttk as ttk

from utils.ui_helpers import *
from utils import db


class CategoryUI(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=WHITE)
        self._role = (db.get_auth_context().get("role") or "staff").lower()
        self._build()
        self.load()

    def _build(self):
        page_title(self, "Category Management")
        divider(self)

        tb = tk.Frame(self, bg=WHITE)
        tb.pack(fill="x", padx=16, pady=6)

        self.search_var = tk.StringVar()
        tk.Label(tb, text="Search:", bg=WHITE, font=FONT_BODY).pack(side="left")
        ttk.Entry(tb, textvariable=self.search_var, width=22).pack(side="left", padx=4)
        btn(tb, "Search", self.load, color=ACCENT2).pack(side="left", padx=4)
        btn(tb, "+ Add", self._open_add, color=ACCENT).pack(side="right")

        cols = ["ID", "Category Name", "Description", "Food Count", "Active"]
        tf, self.tree = make_tree(self, cols)
        tf.pack(fill="both", expand=True, padx=16, pady=6)

        ab = tk.Frame(self, bg=WHITE)
        ab.pack(fill="x", padx=16, pady=6)
        btn(ab, "Edit", self._open_edit, color=WARNING).pack(side="left", padx=4)
        if self._role == "admin":
            btn(ab, "Deactivate", self._delete, color=DANGER).pack(side="left", padx=4)
        btn(ab, "Refresh", self.load, color=TEXT_GRAY).pack(side="right")

    def load(self, *_):
        kw = self.search_var.get().strip()
        sql = """
            SELECT c.category_id, c.name,
                   ISNULL(c.description,''),
                   COUNT(f.food_id) AS food_count,
                   c.is_active
            FROM Category c
            LEFT JOIN Food f ON c.category_id = f.category_id
        """
        params = []
        if kw:
            sql += " WHERE c.name LIKE ?"
            params.append(f"%{kw}%")
        sql += " GROUP BY c.category_id, c.name, c.description, c.is_active ORDER BY c.category_id"
        cols, rows = db.fetch_all(sql, tuple(params))
        fill_tree(self.tree, cols, rows)

    def _selected_id(self):
        sel = self.tree.selection()
        if not sel:
            error("Select a row first.")
            return None
        return self.tree.item(sel[0])["values"][0]

    def _open_add(self):
        self._dialog("Add Category")

    def _open_edit(self):
        cid = self._selected_id()
        if not cid:
            return
        _, row = db.fetch_one(
            "SELECT name, description, is_active FROM Category WHERE category_id=?", (cid,)
        )
        self._dialog("Edit Category", cid, row)

    def _dialog(self, title, cid=None, row=None):
        d = tk.Toplevel(self, bg=WHITE)
        d.title(title)
        d.resizable(False, False)
        d.grab_set()

        defaults = list(row) if row else ["", "", 1]
        name_var = label_entry(d, "Name:", 0, default=str(defaults[0]))
        desc_var = label_entry(d, "Description:", 1, default=str(defaults[1]))

        act_var = None
        if self._role == "admin":
            act_var = label_entry(d, "Active (1/0):", 2, default=str(defaults[2]))

        def save():
            if not name_var.get().strip():
                error("Name required.")
                return
            try:
                if cid:
                    if self._role == "admin":
                        db.execute(
                            "UPDATE Category SET name=?,description=?,is_active=? WHERE category_id=?",
                            (name_var.get(), desc_var.get(), int(act_var.get()), cid),
                        )
                    else:
                        db.execute(
                            "UPDATE Category SET name=?,description=? WHERE category_id=?",
                            (name_var.get(), desc_var.get(), cid),
                        )
                else:
                    db.execute(
                        "INSERT INTO Category (name,description) VALUES (?,?)",
                        (name_var.get(), desc_var.get()),
                    )
                info("Saved!")
                d.destroy()
                self.load()
            except Exception as ex:
                error(str(ex))

        save_row = 3 if self._role == "admin" else 2
        btn(d, "Save", save, color=ACCENT).grid(row=save_row, column=0, columnspan=2, pady=10)

    def _delete(self):
        cid = self._selected_id()
        if not cid:
            return
        if confirm("Deactivate this category? (Foods linked will remain.)"):
            try:
                db.execute("UPDATE Category SET is_active=0 WHERE category_id=?", (cid,))
                info("Deactivated.")
                self.load()
            except Exception as ex:
                error(str(ex))

