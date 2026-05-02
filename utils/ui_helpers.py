"""
ui_helpers.py — Shared widgets and theme for Canteen Management System
"""
import tkinter as tk
from tkinter import ttk, messagebox

# ── Colour palette ──────────────────────────────────────────
BG        = "#F5F6FA"
SIDEBAR   = "#1E2A3A"
ACCENT    = "#2ECC71"
ACCENT2   = "#3498DB"
WHITE     = "#FFFFFF"
TEXT_DARK = "#2C3E50"
TEXT_GRAY = "#7F8C8D"
DANGER    = "#E74C3C"
WARNING   = "#F39C12"
ROW_ALT   = "#EAF4FB"

FONT_TITLE  = ("Segoe UI", 16, "bold")
FONT_HEAD   = ("Segoe UI", 11, "bold")
FONT_BODY   = ("Segoe UI", 10)
FONT_SMALL  = ("Segoe UI", 9)


def apply_theme(root: tk.Tk):
    style = ttk.Style(root)
    style.theme_use("clam")

    style.configure("Treeview",
        background=WHITE, foreground=TEXT_DARK,
        fieldbackground=WHITE, rowheight=28,
        font=FONT_BODY)
    style.configure("Treeview.Heading",
        background=ACCENT2, foreground=WHITE,
        font=FONT_HEAD, relief="flat")
    style.map("Treeview",
        background=[("selected", ACCENT2)],
        foreground=[("selected", WHITE)])

    style.configure("TButton",
        font=FONT_BODY, padding=6)
    style.configure("TEntry",
        font=FONT_BODY, padding=4)
    style.configure("TCombobox",
        font=FONT_BODY)
    style.configure("TLabel",
        background=WHITE, font=FONT_BODY)
    style.configure("TFrame",
        background=WHITE)

    root.configure(bg=BG)


def btn(parent, text, cmd, color=ACCENT2, fg=WHITE, width=14):
    b = tk.Button(parent, text=text, command=cmd,
                  bg=color, fg=fg, activebackground=color,
                  font=FONT_BODY, relief="flat", bd=0,
                  padx=10, pady=5, width=width, cursor="hand2")
    return b


def label_entry(parent, label_text, row, col=0, width=24, default=""):
    tk.Label(parent, text=label_text, bg=WHITE,
             font=FONT_BODY, fg=TEXT_DARK).grid(
        row=row, column=col, sticky="w", padx=6, pady=4)
    var = tk.StringVar(value=default)
    e   = ttk.Entry(parent, textvariable=var, width=width)
    e.grid(row=row, column=col+1, padx=6, pady=4, sticky="ew")
    return var


def label_combo(parent, label_text, values, row, col=0, width=22):
    tk.Label(parent, text=label_text, bg=WHITE,
             font=FONT_BODY, fg=TEXT_DARK).grid(
        row=row, column=col, sticky="w", padx=6, pady=4)
    var = tk.StringVar()
    c   = ttk.Combobox(parent, textvariable=var,
                        values=values, state="readonly", width=width)
    c.grid(row=row, column=col+1, padx=6, pady=4, sticky="ew")
    return var, c


def make_tree(parent, cols: list, show_idx=False):
    """Return (frame, tree) with scrollbar."""
    frame = tk.Frame(parent, bg=WHITE)
    cols_all = (["#"] + cols) if show_idx else cols
    tree = ttk.Treeview(frame, columns=cols_all,
                         show="headings", selectmode="browse")
    for c in cols_all:
        w = 50 if c == "#" else 120
        tree.heading(c, text=c)
        tree.column(c, width=w, anchor="center")
    sb_y = ttk.Scrollbar(frame, orient="vertical",   command=tree.yview)
    sb_x = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
    tree.configure(yscrollcommand=sb_y.set, xscrollcommand=sb_x.set)
    sb_y.pack(side="right", fill="y")
    sb_x.pack(side="bottom", fill="x")
    tree.pack(fill="both", expand=True)
    tree.tag_configure("alt", background=ROW_ALT)
    return frame, tree


def fill_tree(tree, cols, rows):
    tree.delete(*tree.get_children())
    for i, row in enumerate(rows):
        tag  = "alt" if i % 2 else ""
        vals = list(row)
        tree.insert("", "end", values=vals, tags=(tag,))


def page_title(parent, text):
    tk.Label(parent, text=text, bg=WHITE,
             font=FONT_TITLE, fg=TEXT_DARK).pack(
        anchor="w", padx=16, pady=(14, 6))


def divider(parent):
    tk.Frame(parent, bg="#DDE1E7", height=1).pack(fill="x", padx=16, pady=2)


def confirm(msg):
    return messagebox.askyesno("Confirm", msg)


def info(msg):
    messagebox.showinfo("Info", msg)


def error(msg):
    messagebox.showerror("Error", msg)
