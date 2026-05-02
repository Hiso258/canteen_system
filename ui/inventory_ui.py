"""
Inventory UI — ingredient stock management with low-stock alerts
"""
import tkinter as tk
from tkinter import ttk
from utils.ui_helpers import *
from utils import db


class InventoryUI(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=WHITE)
        self._build()
        self.load()

    def _build(self):
        page_title(self, "Inventory Management")
        divider(self)

        fbar = tk.Frame(self, bg=WHITE)
        fbar.pack(fill="x", padx=16, pady=6)
        self.search_var = tk.StringVar()
        tk.Label(fbar, text="Search:", bg=WHITE, font=FONT_BODY).pack(side="left")
        ttk.Entry(fbar, textvariable=self.search_var, width=22).pack(side="left", padx=4)

        self.low_var = tk.BooleanVar()
        ttk.Checkbutton(fbar, text="Show low stock only",
                         variable=self.low_var,
                         command=self.load).pack(side="left", padx=10)

        btn(fbar, "🔍 Search", self.load,      color=ACCENT2).pack(side="left", padx=4)
        btn(fbar, "+ Add",     self._open_add, color=ACCENT).pack(side="right")

        cols = ["ID","Ingredient","Quantity","Unit","Min Stock","Status","Updated"]
        tf, self.tree = make_tree(self, cols)
        tf.pack(fill="both", expand=True, padx=16, pady=6)
        self.tree.tag_configure("low", background="#FDEDEC", foreground="#E74C3C")

        ab = tk.Frame(self, bg=WHITE)
        ab.pack(fill="x", padx=16, pady=6)
        btn(ab, "✏ Edit",       self._open_edit,  color=WARNING).pack(side="left", padx=4)
        btn(ab, "📦 Restock",   self._restock,    color=ACCENT).pack(side="left", padx=4)
        btn(ab, "🗑 Delete",    self._delete,     color=DANGER).pack(side="left", padx=4)
        btn(ab, "🔄 Refresh",   self.load,        color=TEXT_GRAY).pack(side="right")

    def load(self, *_):
        sql = """
            SELECT inventory_id, ingredient, quantity, unit, min_stock,
                   CASE WHEN quantity < min_stock THEN 'LOW STOCK' ELSE 'OK' END AS status,
                   CONVERT(VARCHAR, updated_at, 103) AS updated
            FROM Inventory WHERE 1=1
        """
        params = []
        kw = self.search_var.get().strip()
        if kw:
            sql += " AND ingredient LIKE ?"
            params.append(f"%{kw}%")
        if self.low_var.get():
            sql += " AND quantity < min_stock"
        sql += " ORDER BY ingredient"
        cols, rows = db.fetch_all(sql, tuple(params))
        self.tree.delete(*self.tree.get_children())
        for i, row in enumerate(rows):
            tag = "low" if row[5] == "LOW STOCK" else ("alt" if i%2 else "")
            self.tree.insert("", "end", values=list(row), tags=(tag,))

    def _selected_id(self):
        sel = self.tree.selection()
        if not sel:
            error("Select a row first.")
            return None
        return self.tree.item(sel[0])["values"][0]

    def _open_add(self):
        self._dialog("Add Ingredient")

    def _open_edit(self):
        iid = self._selected_id()
        if not iid:
            return
        _, row = db.fetch_one(
            "SELECT ingredient, quantity, unit, min_stock FROM Inventory WHERE inventory_id=?", (iid,))
        self._dialog("Edit Ingredient", iid, row)

    def _dialog(self, title, iid=None, row=None):
        d = tk.Toplevel(self, bg=WHITE)
        d.title(title)
        d.resizable(False, False)
        d.grab_set()
        defaults = list(row) if row else ["", "0", "kg", "1"]
        name_var = label_entry(d, "Ingredient:", 0, default=str(defaults[0]))
        qty_var  = label_entry(d, "Quantity:",   1, default=str(defaults[1]))
        unit_var = label_entry(d, "Unit:",        2, default=str(defaults[2]))
        min_var  = label_entry(d, "Min Stock:",   3, default=str(defaults[3]))

        def save():
            if not name_var.get().strip():
                error("Name required.")
                return
            try:
                if iid:
                    db.execute(
                        "UPDATE Inventory SET ingredient=?,quantity=?,unit=?,min_stock=?,updated_at=GETDATE() "
                        "WHERE inventory_id=?",
                        (name_var.get(), float(qty_var.get()),
                         unit_var.get(), float(min_var.get()), iid))
                else:
                    db.execute(
                        "INSERT INTO Inventory (ingredient,quantity,unit,min_stock) VALUES (?,?,?,?)",
                        (name_var.get(), float(qty_var.get()),
                         unit_var.get(), float(min_var.get())))
                info("Saved!")
                d.destroy()
                self.load()
            except Exception as ex:
                error(str(ex))

        btn(d, "💾 Save", save, color=ACCENT).grid(row=4, column=0, columnspan=2, pady=10)

    def _restock(self):
        iid = self._selected_id()
        if not iid:
            return
        d = tk.Toplevel(self, bg=WHITE)
        d.title("Restock")
        d.resizable(False, False)
        d.grab_set()
        amt_var = label_entry(d, "Add Amount:", 0, default="0")

        def do_restock():
            try:
                amt = float(amt_var.get())
                if amt <= 0: raise ValueError
            except ValueError:
                error("Enter a valid positive number.")
                return
            try:
                db.execute(
                    "UPDATE Inventory SET quantity=quantity+?,updated_at=GETDATE() "
                    "WHERE inventory_id=?", (amt, iid))
                info("Restocked!")
                d.destroy()
                self.load()
            except Exception as ex:
                error(str(ex))

        btn(d, "📦 Restock", do_restock, color=ACCENT).grid(row=1, column=0, columnspan=2, pady=10)

    def _delete(self):
        iid = self._selected_id()
        if not iid:
            return
        if confirm("Delete this ingredient?"):
            try:
                db.execute("DELETE FROM Inventory WHERE inventory_id=?", (iid,))
                info("Deleted.")
                self.load()
            except Exception as ex:
                error(str(ex))
