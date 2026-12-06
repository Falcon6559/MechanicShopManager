"""
Mechanic Shop Manager
---------------------
Customers, vehicles (VIN etc.), parts & labor catalog, parts stores, and invoices.
Runs on Windows with Python 3.8+ (no extra packages needed).
Data is saved in:  C:\\Users\\<you>\\MechanicShopManager\\shop.db
"""
import os
import sqlite3
import html
import tempfile
import webbrowser
import datetime
import threading
import queue
import json
import re
import time
import shutil
import math
import asyncio
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

APP_VERSION = "1.0.0"
GITHUB_REPO = "YOUR-USERNAME/MechanicShopManager"   # set automatically when built by GitHub Actions
APP_DIR = os.path.join(os.path.expanduser("~"), "MechanicShopManager")
os.makedirs(APP_DIR, exist_ok=True)
REPORT_DIR = os.path.join(APP_DIR, "scan_reports")
os.makedirs(REPORT_DIR, exist_ok=True)
DB_PATH = os.path.join(APP_DIR, "shop.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS customers(
    id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, phone TEXT,
    email TEXT, address TEXT, notes TEXT);
CREATE TABLE IF NOT EXISTS vehicles(
    id INTEGER PRIMARY KEY AUTOINCREMENT, customer_id INTEGER NOT NULL,
    year TEXT, make TEXT, model TEXT, vin TEXT, plate TEXT, mileage TEXT,
    engine TEXT, color TEXT, notes TEXT);
CREATE TABLE IF NOT EXISTS stores(
    id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, phone TEXT,
    contact TEXT, account TEXT, address TEXT, website TEXT, notes TEXT);
CREATE TABLE IF NOT EXISTS catalog(
    id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL, description TEXT NOT NULL,
    part_number TEXT, store_id INTEGER, cost REAL DEFAULT 0, price REAL DEFAULT 0);
CREATE TABLE IF NOT EXISTS invoices(
    id INTEGER PRIMARY KEY AUTOINCREMENT, number TEXT, customer_id INTEGER,
    vehicle_id INTEGER, date TEXT, mileage TEXT, status TEXT, tax_rate REAL,
    tax_labor INTEGER, notes TEXT);
CREATE TABLE IF NOT EXISTS invoice_items(
    id INTEGER PRIMARY KEY AUTOINCREMENT, invoice_id INTEGER NOT NULL,
    kind TEXT, description TEXT, qty REAL, price REAL);
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS scans(
    id INTEGER PRIMARY KEY AUTOINCREMENT, vehicle_id INTEGER NOT NULL, date TEXT,
    mileage TEXT, source TEXT, vin TEXT, codes TEXT, live TEXT, notes TEXT);
CREATE TABLE IF NOT EXISTS scan_files(
    id INTEGER PRIMARY KEY AUTOINCREMENT, scan_id INTEGER NOT NULL, name TEXT, path TEXT);
"""

DEFAULT_SETTINGS = {
    "shop_name": "My Auto Repair",
    "shop_address": "",
    "shop_phone": "",
    "shop_email": "",
    "tax_rate": "8.25",
    "tax_labor": "No",
    "labor_rate": "100.00",
    "footer": "Thank you for your business!",
}

db = sqlite3.connect(DB_PATH)
db.row_factory = sqlite3.Row
db.executescript(SCHEMA)
if "diagnostics" not in [r[1] for r in db.execute("PRAGMA table_info(invoices)")]:
    db.execute("ALTER TABLE invoices ADD COLUMN diagnostics TEXT")
for _k, _v in DEFAULT_SETTINGS.items():
    db.execute("INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)", (_k, _v))
db.commit()


# ---------------------------------------------------------------- theme
BG, PANEL, CARD, CARD2, HOVER = "#0f1219", "#151923", "#1c2130", "#262c3f", "#323a52"
INPUT, BORDER, TEXT, MUTED = "#12161f", "#2a3147", "#e6e9f2", "#8a93ab"
ACCENT, ACCENT_H = "#ff6a2b", "#ff8250"
GREEN, YELLOW, BLUE = "#4ade80", "#fbbf24", "#60a5fa"
FONT, FONT_B = ("Segoe UI", 10), ("Segoe UI", 10, "bold")


def apply_theme(root):
    root.configure(bg=BG)
    root.option_add("*Font", FONT)
    root.option_add("*TCombobox*Listbox.background", INPUT)
    root.option_add("*TCombobox*Listbox.foreground", TEXT)
    root.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
    root.option_add("*TCombobox*Listbox.selectForeground", "#ffffff")
    s = ttk.Style()
    s.theme_use("clam")
    s.configure(".", background=BG, foreground=TEXT, font=FONT, bordercolor=BORDER,
                lightcolor=BG, darkcolor=BG, troughcolor=BG, focuscolor=BG)
    s.configure("TFrame", background=BG)
    s.configure("TLabel", background=BG, foreground=TEXT)
    s.configure("TEntry", fieldbackground=INPUT, foreground=TEXT, insertcolor=TEXT,
                bordercolor=BORDER, lightcolor=INPUT, darkcolor=INPUT, padding=6)
    s.map("TEntry", bordercolor=[("focus", ACCENT)], lightcolor=[("focus", ACCENT)],
          darkcolor=[("focus", ACCENT)])
    s.configure("TCombobox", fieldbackground=INPUT, background=CARD2, foreground=TEXT,
                arrowcolor=TEXT, bordercolor=BORDER, lightcolor=INPUT, darkcolor=INPUT, padding=5)
    s.map("TCombobox", fieldbackground=[("readonly", INPUT)], foreground=[("readonly", TEXT)],
          selectbackground=[("readonly", INPUT)], selectforeground=[("readonly", TEXT)],
          bordercolor=[("focus", ACCENT)], background=[("active", HOVER)])
    s.configure("TCheckbutton", background=BG, foreground=TEXT)
    s.map("TCheckbutton", background=[("active", BG)])
    s.configure("TButton", background=CARD2, foreground=TEXT, borderwidth=0, padding=(14, 7),
                font=FONT_B, focusthickness=0)
    s.map("TButton", background=[("active", HOVER), ("pressed", HOVER)])
    for name, bg, fg, hov in [("Accent", ACCENT, "#ffffff", ACCENT_H),
                              ("Danger", "#3a1f26", "#ff7b8a", "#5a2630"),
                              ("Success", "#1d3b2c", "#5fe3a1", "#285240")]:
        s.configure(f"{name}.TButton", background=bg, foreground=fg)
        s.map(f"{name}.TButton", background=[("active", hov), ("pressed", hov)])
    s.configure("Card.TFrame", background=CARD)
    s.configure("Card.TLabel", background=CARD, foreground=TEXT)
    s.configure("CardMuted.TLabel", background=CARD, foreground=MUTED)
    s.configure("TNotebook", background=BG, borderwidth=0, tabmargins=(0, 0, 0, 0))
    s.configure("TNotebook.Tab", background=PANEL, foreground=MUTED, padding=(18, 9),
                borderwidth=0, font=FONT_B)
    s.map("TNotebook.Tab", background=[("selected", CARD)], foreground=[("selected", ACCENT)])
    s.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
    s.configure("Treeview", background=CARD, fieldbackground=CARD, foreground=TEXT,
                rowheight=32, borderwidth=0)
    s.map("Treeview", background=[("selected", ACCENT)], foreground=[("selected", "#ffffff")])
    s.configure("Treeview.Heading", background=PANEL, foreground=MUTED, font=FONT_B,
                relief="flat", padding=8, borderwidth=0)
    s.map("Treeview.Heading", background=[("active", PANEL)])
    s.configure("Vertical.TScrollbar", background=CARD2, troughcolor=BG, arrowcolor=MUTED,
                bordercolor=BG, lightcolor=CARD2, darkcolor=CARD2)
    s.map("Vertical.TScrollbar", background=[("active", HOVER)])


def dark_titlebar(win):
    """Dark title bar on Windows 10/11 (silently ignored elsewhere)."""
    try:
        import ctypes
        win.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(win.winfo_id())
        val = ctypes.c_int(1)
        for attr in (20, 19):
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(val), ctypes.sizeof(val))
    except Exception:
        pass


def style_text(w):
    w.configure(bg=INPUT, fg=TEXT, insertbackground=TEXT, relief="flat", font=FONT,
                highlightthickness=1, highlightbackground=BORDER, highlightcolor=ACCENT,
                padx=6, pady=4)


def Btn(parent, text="", command=None, **kw):
    t = text.lower().lstrip("+ ")
    if t.startswith(("add", "new", "save")):
        style = "Accent.TButton"
    elif t.startswith(("delete", "remove")):
        style = "Danger.TButton"
    elif t.startswith(("mark paid", "preview", "open")):
        style = "Success.TButton"
    else:
        style = "TButton"
    return ttk.Button(parent, text=text, command=command, style=style, cursor="hand2", **kw)


class Tree(ttk.Treeview):
    """Treeview with zebra striping."""

    def insert(self, parent, index, iid=None, **kw):
        stripe = "odd" if len(self.get_children(parent)) % 2 else "even"
        kw["tags"] = tuple(kw.get("tags", ())) + (stripe,)
        return super().insert(parent, index, iid=iid, **kw)


# ---------------------------------------------------------------- helpers
def get_setting(key):
    r = db.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    return r["value"] if r else DEFAULT_SETTINGS.get(key, "")


def set_setting(key, value):
    db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (key, value))


def num(s, default=0.0):
    try:
        return float(str(s).replace("$", "").replace(",", "").strip())
    except ValueError:
        return default


def money(x):
    return f"${x:,.2f}"


def calc_totals(items, tax_rate, tax_labor):
    parts = sum(i["qty"] * i["price"] for i in items if i["kind"] == "Part")
    labor = sum(i["qty"] * i["price"] for i in items if i["kind"] == "Labor")
    taxable = parts + (labor if tax_labor else 0)
    tax = round(taxable * tax_rate / 100.0, 2)
    return parts, labor, tax, parts + labor + tax


def invoice_total(inv_id):
    inv = db.execute("SELECT * FROM invoices WHERE id=?", (inv_id,)).fetchone()
    items = db.execute("SELECT * FROM invoice_items WHERE invoice_id=?", (inv_id,)).fetchall()
    return calc_totals(items, inv["tax_rate"] or 0, inv["tax_labor"])[3]


def vehicle_label(v):
    return " ".join(x for x in [v["year"], v["make"], v["model"]] if x) or "Vehicle"


def new_invoice_number():
    r = db.execute("SELECT MAX(id) AS m FROM invoices").fetchone()
    return f"INV-{(r['m'] or 0) + 1:04d}"


def make_tree(parent, columns, height=8):
    """columns = [(id, heading, width)]"""
    frame = ttk.Frame(parent)
    tree = Tree(frame, columns=[c[0] for c in columns], show="headings",
                height=height, selectmode="browse")
    tree.tag_configure("even", background=CARD)
    tree.tag_configure("odd", background="#212739")
    tree.tag_configure("paid", foreground=GREEN)
    tree.tag_configure("unpaid", foreground=YELLOW)
    tree.tag_configure("estimate", foreground=BLUE)
    for cid, head, width in columns:
        tree.heading(cid, text=head)
        tree.column(cid, width=width, anchor="w")
    sb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=sb.set)
    tree.pack(side="left", fill="both", expand=True)
    sb.pack(side="right", fill="y")
    return frame, tree


def selected_id(tree):
    sel = tree.selection()
    return int(sel[0]) if sel else None


# ---------------------------------------------------------------- generic form dialog
class FormDialog(tk.Toplevel):
    """fields: (key, label, kind['entry'|'text'|'combo'], options)"""

    def __init__(self, parent, title, fields, values=None, required=()):
        super().__init__(parent)
        self.configure(bg=BG)
        self.title(title)
        self.transient(parent)
        self.resizable(False, False)
        self.result = None
        self.required = required
        self.fields = fields
        self.widgets = {}
        values = values or {}
        body = ttk.Frame(self, padding=12)
        body.pack(fill="both", expand=True)
        first = None
        for r, f in enumerate(fields):
            key, label = f[0], f[1]
            kind = f[2] if len(f) > 2 else "entry"
            opts = f[3] if len(f) > 3 else None
            ttk.Label(body, text=label).grid(row=r, column=0, sticky="ne", padx=(0, 8), pady=3)
            v = values.get(key, "")
            v = "" if v is None else str(v)
            if kind == "text":
                w = tk.Text(body, width=40, height=4, wrap="word")
                style_text(w)
                w.insert("1.0", v)
            elif kind == "combo":
                w = ttk.Combobox(body, values=opts, width=38, state="readonly")
                w.set(v if v else (opts[0] if opts else ""))
            else:
                w = ttk.Entry(body, width=42)
                w.insert(0, v)
            w.grid(row=r, column=1, pady=3, sticky="w")
            self.widgets[key] = (kind, w)
            first = first or w
        bf = ttk.Frame(body)
        bf.grid(row=len(fields), column=0, columnspan=2, pady=(10, 0), sticky="e")
        Btn(bf, text="Save", command=self.ok).pack(side="right", padx=4)
        Btn(bf, text="Cancel", command=self.destroy).pack(side="right")
        self.bind("<Escape>", lambda e: self.destroy())
        dark_titlebar(self)
        self.grab_set()
        if first:
            first.focus_set()
        self.wait_window()

    def ok(self):
        out = {}
        for key, (kind, w) in self.widgets.items():
            out[key] = w.get("1.0", "end").strip() if kind == "text" else w.get().strip()
        for key in self.required:
            if not out.get(key):
                messagebox.showwarning("Missing info", "Please fill in the required field.", parent=self)
                return
        self.result = out
        self.destroy()


def ask_form(parent, title, fields, values=None, required=()):
    return FormDialog(parent, title, fields, values, required).result


# ---------------------------------------------------------------- invoice HTML
def build_invoice_html(inv_id):
    inv = db.execute("SELECT * FROM invoices WHERE id=?", (inv_id,)).fetchone()
    cust = db.execute("SELECT * FROM customers WHERE id=?", (inv["customer_id"],)).fetchone()
    veh = db.execute("SELECT * FROM vehicles WHERE id=?", (inv["vehicle_id"],)).fetchone()
    items = db.execute("SELECT * FROM invoice_items WHERE invoice_id=? ORDER BY id", (inv_id,)).fetchall()
    parts, labor, tax, total = calc_totals(items, inv["tax_rate"] or 0, inv["tax_labor"])
    e = lambda s: html.escape(str(s or ""))

    rows = ""
    for i in items:
        rows += (f"<tr><td>{e(i['kind'])}</td><td>{e(i['description'])}</td>"
                 f"<td class='r'>{i['qty']:g}</td><td class='r'>{money(i['price'])}</td>"
                 f"<td class='r'>{money(i['qty'] * i['price'])}</td></tr>")

    veh_html = ""
    if veh:
        veh_html = (f"<b>{e(vehicle_label(veh))}</b><br>VIN: {e(veh['vin'])}<br>"
                    f"Plate: {e(veh['plate'])}<br>Mileage: {e(inv['mileage'] or veh['mileage'])}")

    diag_html = ""
    if inv["diagnostics"]:
        diag_html = ('<div class="notes"><b>Diagnostic Findings</b><div style="white-space:pre-wrap;'
                     'background:#f6f7fb;border-radius:10px;padding:12px 14px;margin-top:6px">'
                     + e(inv["diagnostics"]) + "</div></div>")
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>{e(inv['number'])}</title>
<style>
 *{{-webkit-print-color-adjust:exact;print-color-adjust:exact}}
 body{{font-family:'Segoe UI',Arial,sans-serif;color:#1b1f2a;margin:0 auto;max-width:820px;padding:30px}}
 .band{{height:10px;background:linear-gradient(90deg,#ff6a2b,#ff9a5c);border-radius:6px;margin-bottom:22px}}
 h1{{margin:0;font-size:26px}} .top{{display:flex;justify-content:space-between;padding-bottom:16px;border-bottom:1px solid #e3e6ee;line-height:1.5}}
 .meta{{text-align:right}} .meta h1{{color:#ff6a2b;letter-spacing:3px}}
 .cols{{display:flex;gap:20px;margin:22px 0}} .cols div{{flex:1;background:#f6f7fb;border-radius:10px;padding:14px 16px;line-height:1.5}}
 table{{width:100%;border-collapse:collapse;margin-top:10px}}
 th{{background:#1b1f2a;color:#fff;text-align:left;padding:10px 8px;font-size:13px}}
 td{{padding:9px 8px;border-bottom:1px solid #e9ecf3}} .r{{text-align:right}}
 .tot{{width:290px;margin-left:auto;margin-top:15px}} .tot td{{border:none;padding:5px 8px}}
 .grand td{{font-weight:bold;font-size:18px;color:#ff6a2b;border-top:2px solid #1b1f2a}}
 .notes{{margin-top:25px}} .foot{{margin-top:30px;text-align:center;color:#777}}
 .btn{{padding:10px 18px;margin-bottom:15px;background:#ff6a2b;color:#fff;border:0;border-radius:8px;font-size:14px;cursor:pointer}}
 @media print{{.btn{{display:none}} body{{padding:0}}}}
</style></head><body>
<button class="btn" onclick="window.print()">Print / Save as PDF</button>
<div class="band"></div>
<div class="top"><div><h1>{e(get_setting('shop_name'))}</h1>
 {e(get_setting('shop_address')).replace(chr(10), '<br>')}<br>{e(get_setting('shop_phone'))}<br>{e(get_setting('shop_email'))}</div>
 <div class="meta"><h1>INVOICE</h1>{e(inv['number'])}<br>Date: {e(inv['date'])}<br>Status: {e(inv['status'])}</div></div>
<div class="cols"><div><b>Bill To</b><br>{e(cust['name']) if cust else ''}<br>{e(cust['address']).replace(chr(10), '<br>') if cust else ''}<br>
 {e(cust['phone']) if cust else ''}<br>{e(cust['email']) if cust else ''}</div><div><b>Vehicle</b><br>{veh_html}</div></div>
<table><tr><th>Type</th><th>Description</th><th class="r">Qty/Hrs</th><th class="r">Price</th><th class="r">Amount</th></tr>{rows}</table>
<table class="tot"><tr><td>Parts</td><td class="r">{money(parts)}</td></tr>
 <tr><td>Labor</td><td class="r">{money(labor)}</td></tr>
 <tr><td>Tax ({inv['tax_rate'] or 0:g}%)</td><td class="r">{money(tax)}</td></tr>
 <tr class="grand"><td>TOTAL</td><td class="r">{money(total)}</td></tr></table>
{diag_html}<div class="notes"><b>Notes</b><br>{e(inv['notes']).replace(chr(10), '<br>')}</div>
<div class="foot">{e(get_setting('footer'))}</div></body></html>"""


def preview_invoice(inv_id):
    path = os.path.join(tempfile.gettempdir(), f"invoice_{inv_id}.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(build_invoice_html(inv_id))
    webbrowser.open("file://" + path)


# ---------------------------------------------------------------- catalog picker
class CatalogPicker(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.configure(bg=BG)
        self.title("Pick from Parts & Labor Catalog")
        self.transient(parent)
        self.result = None
        frame, self.tree = make_tree(self, [("kind", "Type", 60), ("desc", "Description", 260),
                                            ("pn", "Part #", 110), ("store", "Store", 120),
                                            ("price", "Price", 80)], height=12)
        frame.pack(fill="both", expand=True, padx=10, pady=10)
        for r in db.execute("""SELECT c.*, s.name AS store FROM catalog c
                               LEFT JOIN stores s ON s.id=c.store_id ORDER BY c.kind, c.description"""):
            self.tree.insert("", "end", iid=str(r["id"]),
                             values=(r["kind"], r["description"], r["part_number"] or "",
                                     r["store"] or "", money(r["price"] or 0)))
        bf = ttk.Frame(self)
        bf.pack(pady=(0, 10))
        ttk.Label(bf, text="Qty / Hours:").pack(side="left")
        self.qty = ttk.Entry(bf, width=6)
        self.qty.insert(0, "1")
        self.qty.pack(side="left", padx=6)
        Btn(bf, text="Add to Invoice", command=self.ok).pack(side="left", padx=4)
        Btn(bf, text="Cancel", command=self.destroy).pack(side="left")
        self.tree.bind("<Double-1>", lambda e: self.ok())
        dark_titlebar(self)
        self.grab_set()
        self.wait_window()

    def ok(self):
        cid = selected_id(self.tree)
        if not cid:
            return
        c = db.execute("SELECT * FROM catalog WHERE id=?", (cid,)).fetchone()
        desc = c["description"] + (f" (#{c['part_number']})" if c["part_number"] else "")
        self.result = {"kind": c["kind"], "description": desc,
                       "qty": num(self.qty.get(), 1), "price": c["price"] or 0}
        self.destroy()


# ---------------------------------------------------------------- invoice editor
ITEM_FIELDS = [("kind", "Type", "combo", ["Part", "Labor"]),
               ("description", "Description"),
               ("qty", "Qty / Hours"),
               ("price", "Unit Price / Rate")]


class InvoiceEditor(tk.Toplevel):
    def __init__(self, app, invoice_id=None, customer_id=None):
        super().__init__(app.root)
        self.configure(bg=BG)
        self.app = app
        self.invoice_id = invoice_id
        self.title("Invoice")
        self.geometry("820x760")
        self.transient(app.root)
        self.items = []
        self.vehicle_ids = []
        self.customers = db.execute("SELECT id, name FROM customers ORDER BY name").fetchall()

        top = ttk.Frame(self, padding=10)
        top.pack(fill="x")
        ttk.Label(top, text="Customer:").grid(row=0, column=0, sticky="e")
        self.cust_cb = ttk.Combobox(top, state="readonly", width=32,
                                    values=[c["name"] for c in self.customers])
        self.cust_cb.grid(row=0, column=1, padx=6, pady=3, sticky="w")
        self.cust_cb.bind("<<ComboboxSelected>>", lambda e: self.load_vehicles())
        ttk.Label(top, text="Vehicle:").grid(row=0, column=2, sticky="e")
        self.veh_cb = ttk.Combobox(top, state="readonly", width=38)
        self.veh_cb.grid(row=0, column=3, padx=6, sticky="w")
        ttk.Label(top, text="Date:").grid(row=1, column=0, sticky="e")
        self.date_e = ttk.Entry(top, width=14)
        self.date_e.grid(row=1, column=1, padx=6, sticky="w")
        ttk.Label(top, text="Mileage:").grid(row=1, column=2, sticky="e")
        self.mile_e = ttk.Entry(top, width=14)
        self.mile_e.grid(row=1, column=3, padx=6, sticky="w")
        ttk.Label(top, text="Status:").grid(row=2, column=0, sticky="e")
        self.status_cb = ttk.Combobox(top, state="readonly", width=12, values=["Unpaid", "Paid", "Estimate"])
        self.status_cb.grid(row=2, column=1, padx=6, pady=3, sticky="w")
        ttk.Label(top, text="Tax rate %:").grid(row=2, column=2, sticky="e")
        self.tax_e = ttk.Entry(top, width=8)
        self.tax_e.grid(row=2, column=3, padx=6, sticky="w")
        self.tax_e.bind("<KeyRelease>", lambda e: self.refresh_items())
        self.taxlabor_var = tk.BooleanVar()
        ttk.Checkbutton(top, text="Tax labor too", variable=self.taxlabor_var,
                        command=self.refresh_items).grid(row=3, column=1, sticky="w", padx=6)

        bar = ttk.Frame(self, padding=(10, 0))
        bar.pack(fill="x")
        for text, cmd in [("Add Part", lambda: self.add_item("Part")),
                          ("Add Labor", lambda: self.add_item("Labor")),
                          ("Add from Catalog", self.add_catalog),
                          ("Edit Line", self.edit_item), ("Remove Line", self.remove_item)]:
            Btn(bar, text=text, command=cmd).pack(side="left", padx=2, pady=4)

        frame, self.tree = make_tree(self, [("kind", "Type", 60), ("desc", "Description", 380),
                                            ("qty", "Qty/Hrs", 70), ("price", "Price", 90),
                                            ("amt", "Amount", 100)], height=10)
        frame.pack(fill="both", expand=True, padx=10)
        self.tree.bind("<Double-1>", lambda e: self.edit_item())

        self.totals_lbl = ttk.Label(self, font=("Segoe UI", 12, "bold"), foreground=ACCENT, anchor="e")
        self.totals_lbl.pack(fill="x", padx=10, pady=4)
        ttk.Label(self, text="Notes:").pack(anchor="w", padx=10)
        self.notes_t = tk.Text(self, height=3, wrap="word")
        style_text(self.notes_t)
        self.notes_t.pack(fill="x", padx=10)
        dh = ttk.Frame(self)
        dh.pack(fill="x", padx=10, pady=(8, 2))
        ttk.Label(dh, text="Diagnostic findings (prints on the invoice):").pack(side="left")
        Btn(dh, text="Insert from saved scan", command=self.insert_scan).pack(side="right")
        self.diag_t = tk.Text(self, height=4, wrap="word")
        style_text(self.diag_t)
        self.diag_t.pack(fill="x", padx=10)
        bf = ttk.Frame(self, padding=10)
        bf.pack(fill="x")
        Btn(bf, text="Save", command=lambda: self.save(False)).pack(side="right", padx=4)
        Btn(bf, text="Save & Preview / Print", command=lambda: self.save(True)).pack(side="right", padx=4)
        Btn(bf, text="Cancel", command=self.destroy).pack(side="right")

        self.load(customer_id)
        dark_titlebar(self)
        self.grab_set()

    # -- loading
    def load(self, customer_id):
        if self.invoice_id:
            inv = db.execute("SELECT * FROM invoices WHERE id=?", (self.invoice_id,)).fetchone()
            customer_id = inv["customer_id"]
            self.date_e.insert(0, inv["date"] or "")
            self.mile_e.insert(0, inv["mileage"] or "")
            self.status_cb.set(inv["status"] or "Unpaid")
            self.tax_e.insert(0, f"{inv['tax_rate'] or 0:g}")
            self.taxlabor_var.set(bool(inv["tax_labor"]))
            self.notes_t.insert("1.0", inv["notes"] or "")
            self.diag_t.insert("1.0", inv["diagnostics"] or "")
            self.items = [dict(r) for r in db.execute(
                "SELECT kind, description, qty, price FROM invoice_items WHERE invoice_id=? ORDER BY id",
                (self.invoice_id,))]
            self.title(f"Invoice {inv['number']}")
        else:
            self.date_e.insert(0, datetime.date.today().isoformat())
            self.status_cb.set("Unpaid")
            self.tax_e.insert(0, get_setting("tax_rate"))
            self.taxlabor_var.set(get_setting("tax_labor") == "Yes")
            self.title("New Invoice")
        for i, c in enumerate(self.customers):
            if c["id"] == customer_id:
                self.cust_cb.current(i)
        self.load_vehicles(select_id=inv["vehicle_id"] if self.invoice_id else None)
        self.refresh_items()

    def load_vehicles(self, select_id=None):
        idx = self.cust_cb.current()
        self.vehicle_ids = []
        labels = []
        if idx >= 0:
            for v in db.execute("SELECT * FROM vehicles WHERE customer_id=?", (self.customers[idx]["id"],)):
                self.vehicle_ids.append(v["id"])
                labels.append(f"{vehicle_label(v)}  ({v['vin'] or 'no VIN'})")
        self.veh_cb["values"] = labels
        self.veh_cb.set("")
        if select_id in self.vehicle_ids:
            self.veh_cb.current(self.vehicle_ids.index(select_id))
        elif len(labels) == 1:
            self.veh_cb.current(0)

    # -- items
    def refresh_items(self):
        self.tree.delete(*self.tree.get_children())
        for n, i in enumerate(self.items):
            self.tree.insert("", "end", iid=str(n),
                             values=(i["kind"], i["description"], f"{i['qty']:g}",
                                     money(i["price"]), money(i["qty"] * i["price"])))
        p, l, t, tot = calc_totals(self.items, num(self.tax_e.get()), self.taxlabor_var.get())
        self.totals_lbl.config(text=f"Parts {money(p)}   Labor {money(l)}   Tax {money(t)}   TOTAL {money(tot)}")

    def add_item(self, kind):
        vals = {"kind": kind, "qty": "1", "price": get_setting("labor_rate") if kind == "Labor" else ""}
        r = ask_form(self, f"Add {kind}", ITEM_FIELDS, vals, required=["description"])
        if r:
            self.items.append({"kind": r["kind"], "description": r["description"],
                               "qty": num(r["qty"], 1), "price": num(r["price"])})
            self.refresh_items()

    def add_catalog(self):
        r = CatalogPicker(self).result
        if r:
            self.items.append(r)
            self.refresh_items()

    def edit_item(self):
        sel = self.tree.selection()
        if not sel:
            return
        n = int(sel[0])
        r = ask_form(self, "Edit Line", ITEM_FIELDS, self.items[n], required=["description"])
        if r:
            self.items[n] = {"kind": r["kind"], "description": r["description"],
                             "qty": num(r["qty"], 1), "price": num(r["price"])}
            self.refresh_items()

    def remove_item(self):
        sel = self.tree.selection()
        if sel:
            del self.items[int(sel[0])]
            self.refresh_items()

    def insert_scan(self):
        vi = self.veh_cb.current()
        if vi < 0:
            messagebox.showinfo("Scan", "Choose the vehicle first.", parent=self)
            return
        text = ScanPicker(self, self.vehicle_ids[vi]).result
        if text:
            cur = self.diag_t.get("1.0", "end").strip()
            self.diag_t.insert("end", ("\n\n" if cur else "") + text)

    # -- save
    def save(self, preview):
        ci = self.cust_cb.current()
        if ci < 0:
            messagebox.showwarning("Customer", "Please choose a customer.", parent=self)
            return
        vi = self.veh_cb.current()
        vehicle_id = self.vehicle_ids[vi] if vi >= 0 else None
        data = (self.customers[ci]["id"], vehicle_id, self.date_e.get().strip(), self.mile_e.get().strip(),
                self.status_cb.get(), num(self.tax_e.get()), int(self.taxlabor_var.get()),
                self.notes_t.get("1.0", "end").strip(), self.diag_t.get("1.0", "end").strip())
        if self.invoice_id:
            db.execute("""UPDATE invoices SET customer_id=?, vehicle_id=?, date=?, mileage=?, status=?,
                          tax_rate=?, tax_labor=?, notes=?, diagnostics=? WHERE id=?""", data + (self.invoice_id,))
            db.execute("DELETE FROM invoice_items WHERE invoice_id=?", (self.invoice_id,))
        else:
            cur = db.execute("""INSERT INTO invoices(customer_id, vehicle_id, date, mileage, status,
                                tax_rate, tax_labor, notes, diagnostics, number) VALUES(?,?,?,?,?,?,?,?,?,?)""",
                             data + (new_invoice_number(),))
            self.invoice_id = cur.lastrowid
        for i in self.items:
            db.execute("INSERT INTO invoice_items(invoice_id, kind, description, qty, price) VALUES(?,?,?,?,?)",
                       (self.invoice_id, i["kind"], i["description"], i["qty"], i["price"]))
        db.commit()
        self.app.refresh_all()
        inv_id = self.invoice_id
        self.destroy()
        if preview:
            preview_invoice(inv_id)


# ---------------------------------------------------------------- OBD2 / scanner support
class ObdError(Exception):
    pass


class NoData(Exception):
    pass


DTC = {
    "P0016": "Crankshaft/Camshaft Position Correlation - Bank 1 Sensor A",
    "P0030": "HO2S Heater Control Circuit - Bank 1 Sensor 1",
    "P0036": "HO2S Heater Control Circuit - Bank 1 Sensor 2",
    "P0087": "Fuel Rail/System Pressure Too Low",
    "P0100": "Mass Air Flow (MAF) Circuit Malfunction",
    "P0101": "MAF Circuit Range/Performance",
    "P0102": "MAF Circuit Low Input",
    "P0103": "MAF Circuit High Input",
    "P0106": "MAP/Barometric Pressure Circuit Range/Performance",
    "P0107": "MAP Circuit Low Input",
    "P0108": "MAP Circuit High Input",
    "P0112": "Intake Air Temp Sensor 1 Circuit Low",
    "P0113": "Intake Air Temp Sensor 1 Circuit High",
    "P0116": "Engine Coolant Temp Circuit Range/Performance",
    "P0117": "Engine Coolant Temp Sensor 1 Circuit Low",
    "P0118": "Engine Coolant Temp Sensor 1 Circuit High",
    "P0121": "Throttle/Pedal Position Sensor A Range/Performance",
    "P0122": "Throttle/Pedal Position Sensor A Circuit Low",
    "P0123": "Throttle/Pedal Position Sensor A Circuit High",
    "P0125": "Insufficient Coolant Temp for Closed Loop Fuel Control",
    "P0128": "Coolant Thermostat (Coolant Temp Below Thermostat Regulating Temp)",
    "P0171": "System Too Lean - Bank 1",
    "P0172": "System Too Rich - Bank 1",
    "P0174": "System Too Lean - Bank 2",
    "P0175": "System Too Rich - Bank 2",
    "P0191": "Fuel Rail Pressure Sensor Circuit Range/Performance",
    "P0217": "Engine Overtemperature Condition",
    "P0220": "Throttle/Pedal Position Sensor B Circuit",
    "P0230": "Fuel Pump Primary Circuit",
    "P0234": "Engine Overboost Condition",
    "P0299": "Turbo/Supercharger Underboost",
    "P0300": "Random/Multiple Cylinder Misfire Detected",
    "P0315": "Crankshaft Position System Variation Not Learned",
    "P0325": "Knock Sensor 1 Circuit - Bank 1",
    "P0327": "Knock Sensor 1 Circuit Low - Bank 1",
    "P0328": "Knock Sensor 1 Circuit High - Bank 1",
    "P0335": "Crankshaft Position Sensor A Circuit",
    "P0336": "Crankshaft Position Sensor A Range/Performance",
    "P0340": "Camshaft Position Sensor A Circuit - Bank 1",
    "P0341": "Camshaft Position Sensor A Range/Performance - Bank 1",
    "P0345": "Camshaft Position Sensor A Circuit - Bank 2",
    "P0365": "Camshaft Position Sensor B Circuit - Bank 1",
    "P0401": "EGR Flow Insufficient",
    "P0402": "EGR Flow Excessive",
    "P0403": "EGR Circuit Malfunction",
    "P0404": "EGR Circuit Range/Performance",
    "P0405": "EGR Sensor A Circuit Low",
    "P0420": "Catalyst System Efficiency Below Threshold - Bank 1",
    "P0430": "Catalyst System Efficiency Below Threshold - Bank 2",
    "P0440": "EVAP System Malfunction",
    "P0441": "EVAP Incorrect Purge Flow",
    "P0442": "EVAP System Small Leak Detected",
    "P0443": "EVAP Purge Control Valve Circuit",
    "P0446": "EVAP Vent Control Circuit",
    "P0449": "EVAP Vent Valve/Solenoid Circuit",
    "P0450": "EVAP Pressure Sensor Malfunction",
    "P0455": "EVAP System Large Leak Detected",
    "P0456": "EVAP System Very Small Leak Detected",
    "P0457": "EVAP Leak Detected (Fuel Cap Loose/Off)",
    "P0461": "Fuel Level Sensor Range/Performance",
    "P0462": "Fuel Level Sensor Circuit Low",
    "P0463": "Fuel Level Sensor Circuit High",
    "P0480": "Cooling Fan 1 Control Circuit",
    "P0481": "Cooling Fan 2 Control Circuit",
    "P0500": "Vehicle Speed Sensor A Malfunction",
    "P0501": "Vehicle Speed Sensor Range/Performance",
    "P0505": "Idle Control System Malfunction",
    "P0506": "Idle Control System RPM Lower Than Expected",
    "P0507": "Idle Control System RPM Higher Than Expected",
    "P0520": "Engine Oil Pressure Sensor/Switch Circuit",
    "P0521": "Engine Oil Pressure Sensor Range/Performance",
    "P0562": "System Voltage Low",
    "P0563": "System Voltage High",
    "P0571": "Brake Switch A Circuit",
    "P0600": "Serial Communication Link Malfunction",
    "P0601": "Internal Control Module Memory Check Sum Error",
    "P0606": "Control Module Processor Fault",
    "P0620": "Generator Control Circuit",
    "P0627": "Fuel Pump Control Circuit/Open",
    "P0641": "Sensor Reference Voltage A Circuit/Open",
    "P0700": "Transmission Control System Malfunction",
    "P0705": "Transmission Range Sensor Circuit Malfunction",
    "P0715": "Input/Turbine Speed Sensor A Circuit",
    "P0720": "Output Speed Sensor Circuit",
    "P0730": "Incorrect Gear Ratio",
    "P0740": "Torque Converter Clutch Circuit",
    "P0741": "Torque Converter Clutch Circuit Performance or Stuck Off",
    "P0750": "Shift Solenoid A Malfunction",
    "P0755": "Shift Solenoid B Malfunction",
    "P2096": "Post Catalyst Fuel Trim System Too Lean - Bank 1",
    "P2097": "Post Catalyst Fuel Trim System Too Rich - Bank 1",
    "P2106": "Throttle Actuator Control System - Forced Limited Power",
    "P2111": "Throttle Actuator Control System - Stuck Open",
    "P2112": "Throttle Actuator Control System - Stuck Closed",
    "P2135": "Throttle/Pedal Position Sensor A/B Voltage Correlation",
    "P2187": "System Too Lean at Idle - Bank 1",
    "P2188": "System Too Rich at Idle - Bank 1",
    "P2610": "ECM/PCM Internal Engine Off Timer Performance",
    "P2A00": "O2 Sensor Circuit Range/Performance - Bank 1 Sensor 1",
    "U0100": "Lost Communication With ECM/PCM A",
    "U0101": "Lost Communication With TCM",
    "U0121": "Lost Communication With ABS Control Module",
    "U0140": "Lost Communication With Body Control Module",
    "U0155": "Lost Communication With Instrument Panel Cluster",
    "C0035": "Left Front Wheel Speed Sensor Circuit",
    "C0040": "Right Front Wheel Speed Sensor Circuit",
    "C0045": "Left Rear Wheel Speed Sensor Circuit",
    "C0050": "Right Rear Wheel Speed Sensor Circuit",
}
_o2 = ["Circuit Malfunction", "Circuit Low Voltage", "Circuit High Voltage",
       "Circuit Slow Response", "Circuit No Activity Detected", "Heater Circuit Malfunction"]
for _codes, _label in [(["P0130", "P0131", "P0132", "P0133", "P0134", "P0135"], "Bank 1 Sensor 1"),
                       (["P0136", "P0137", "P0138", "P0139", "P0140", "P0141"], "Bank 1 Sensor 2"),
                       (["P0150", "P0151", "P0152", "P0153", "P0154", "P0155"], "Bank 2 Sensor 1"),
                       (["P0156", "P0157", "P0158", "P0159", "P0160", "P0161"], "Bank 2 Sensor 2")]:
    for _c, _d in zip(_codes, _o2):
        DTC[_c] = f"O2 Sensor {_d} - {_label}"
for _n in range(1, 9):
    DTC[f"P020{_n}"] = f"Injector Circuit/Open - Cylinder {_n}"
    DTC[f"P030{_n}"] = f"Cylinder {_n} Misfire Detected"
    DTC[f"P035{_n}"] = f"Ignition Coil {'ABCDEFGH'[_n - 1]} Primary/Secondary Circuit"


def describe_dtc(code):
    if code in DTC:
        return DTC[code]
    area = {"P": "Powertrain", "C": "Chassis", "B": "Body", "U": "Network/communication"}.get(code[:1], "")
    kind = "generic (SAE)" if code[1:2] in "02" else "manufacturer-specific"
    return f"{area} code, {kind}. Not in the built-in list - look it up for this make/model."


def dtc_from_hex(h4):
    v = int(h4, 16)
    return f"{'PCBU'[(v >> 14) & 3]}{(v >> 12) & 3}{v & 0xFFF:03X}"


# (name, decoder(bytes) -> number, unit, decimals) - US units
LIVE_PIDS = {
    "0C": ("Engine RPM", lambda d: (d[0] * 256 + d[1]) / 4, "rpm", 0),
    "0D": ("Vehicle Speed", lambda d: d[0] * 0.621371, "mph", 0),
    "05": ("Coolant Temp", lambda d: (d[0] - 40) * 9 / 5 + 32, "\u00b0F", 0),
    "0F": ("Intake Air Temp", lambda d: (d[0] - 40) * 9 / 5 + 32, "\u00b0F", 0),
    "04": ("Engine Load", lambda d: d[0] * 100 / 255, "%", 1),
    "11": ("Throttle Position", lambda d: d[0] * 100 / 255, "%", 1),
    "06": ("Short Term Fuel Trim B1", lambda d: (d[0] - 128) * 100 / 128, "%", 1),
    "07": ("Long Term Fuel Trim B1", lambda d: (d[0] - 128) * 100 / 128, "%", 1),
    "0B": ("Intake Manifold Pressure", lambda d: d[0], "kPa", 0),
    "10": ("MAF Air Flow", lambda d: (d[0] * 256 + d[1]) / 100, "g/s", 2),
    "0E": ("Timing Advance", lambda d: d[0] / 2 - 64, "\u00b0", 1),
    "42": ("Control Module Voltage", lambda d: (d[0] * 256 + d[1]) / 1000, "V", 2),
    "2F": ("Fuel Level", lambda d: d[0] * 100 / 255, "%", 0),
    "5C": ("Engine Oil Temp", lambda d: (d[0] - 40) * 9 / 5 + 32, "\u00b0F", 0),
    "46": ("Ambient Air Temp", lambda d: (d[0] - 40) * 9 / 5 + 32, "\u00b0F", 0),
}

HEX_LINE = re.compile(r"^(?:[0-9A-F]:)?[0-9A-F]+$")


def assemble(raw, cmd=""):
    """Turn raw adapter text into a list of hex payload strings (one per ECU message)."""
    echo = cmd.upper().replace(" ", "")
    lines = []
    for ln in raw.replace("\r", "\n").split("\n"):
        ln = ln.strip().upper().replace(" ", "")
        if ln and ln != echo:
            lines.append(ln)
    msgs, i = [], 0
    while i < len(lines):
        ln = lines[i]
        if not HEX_LINE.match(ln):          # SEARCHING..., BUSINIT:OK, etc.
            i += 1
            continue
        if re.fullmatch(r"[0-9A-F]{3}", ln) and i + 1 < len(lines) and lines[i + 1][:2] == "0:":
            data, i = "", i + 1             # multi-frame CAN message
            while i < len(lines) and re.match(r"^[0-9A-F]:", lines[i]):
                data += lines[i][2:]
                i += 1
            msgs.append(data)
            continue
        msgs.append(ln)
        i += 1
    return msgs


def check_errors(raw):
    up = raw.upper()
    if "NO DATA" in up:
        raise NoData()
    if "UNABLE TO CONNECT" in up:
        raise ObdError("The adapter is connected, but the vehicle did not answer.\n"
                       "Turn the ignition ON (engine off or running) and try again.")
    for line in up.replace("\r", "\n").split("\n"):
        if line.strip() == "?":
            raise ObdError("The adapter did not understand a command.")
    for bad in ("CAN ERROR", "BUS BUSY", "BUFFER FULL", "DATA ERROR", "FB ERROR", "LV RESET", "STOPPED"):
        if bad in up:
            raise ObdError(f"The adapter reported: {bad.title()}")


class ELM:
    """Minimal ELM327 OBD2 client working over any transport."""

    def __init__(self, transport):
        self.t = transport
        self.lock = threading.Lock()
        self.info = "OBD2 adapter"
        self.protocol = ""

    def send(self, cmd, timeout=3.0):
        with self.lock:
            self.t.write(cmd + "\r")
            return self.t.read_until_prompt(timeout)

    def command(self, cmd, timeout=3.0):
        raw = self.send(cmd, timeout)
        check_errors(raw)
        return assemble(raw, cmd)

    def init(self):
        raw = self.send("ATZ", timeout=6)
        names = [x.strip() for x in raw.replace("\r", "\n").split("\n") if x.strip()]
        self.info = names[-1] if names else "OBD2 adapter"
        for c in ("ATE0", "ATL0", "ATS0", "ATH0", "ATSP0"):
            self.send(c)
        try:
            self.command("0100", timeout=25)
        except NoData:
            raise ObdError("The adapter is connected, but the vehicle did not answer.\n"
                           "Turn the ignition ON and try again.")
        prot = self.send("ATDP").replace("\r", " ").replace("\n", " ").strip()
        self.protocol = prot.replace("AUTO, ", "")

    def read_vin(self):
        try:
            msgs = self.command("0902", timeout=10)
        except NoData:
            msgs = []
        data = b""
        for m in msgs:
            if m.startswith("4902"):
                m = m[6:]
            if len(m) % 2:
                m = m[:-1]
            try:
                data += bytes.fromhex(m)
            except ValueError:
                pass
        text = "".join(chr(b) for b in data if 48 <= b <= 90 or 97 <= b <= 122).upper()
        found = re.search(r"[A-HJ-NPR-Z0-9]{17}", text)
        if not found:
            raise ObdError("This vehicle did not report a VIN over OBD2 (common on pre-2005 vehicles).")
        return found.group(0)

    def read_mil(self):
        try:
            for m in self.command("0101"):
                if m.startswith("4101") and len(m) >= 6:
                    a = int(m[4:6], 16)
                    return bool(a & 0x80), a & 0x7F
        except NoData:
            pass
        return None

    def read_dtcs(self):
        out, seen = [], set()
        for mode, resp, label in (("03", "43", "Stored"), ("07", "47", "Pending"), ("0A", "4A", "Permanent")):
            try:
                msgs = self.command(mode, timeout=6)
            except NoData:
                continue
            except ObdError:
                if mode == "03":
                    raise
                continue
            for m in msgs:
                if not m.startswith(resp):
                    continue
                body = m[2:]
                if (len(body) // 2) % 2 == 1:      # CAN adds a count byte
                    body = body[2:]
                for i in range(0, len(body) - 3, 4):
                    chunk = body[i:i + 4]
                    if chunk == "0000":
                        continue
                    code = dtc_from_hex(chunk)
                    if (code, label) not in seen:
                        seen.add((code, label))
                        out.append({"code": code, "type": label, "desc": describe_dtc(code)})
        return out

    def clear_dtcs(self):
        self.command("04", timeout=6)

    def read_pid(self, pid, freeze=False):
        cmd = ("02" + pid + "00") if freeze else ("01" + pid)
        pre = ("42" + pid + "00") if freeze else ("41" + pid)
        for m in self.command(cmd, timeout=3):
            if m.startswith(pre):
                h = m[len(pre):]
                if len(h) % 2:
                    h = h[:-1]
                name, func, unit, dec = LIVE_PIDS[pid]
                try:
                    return f"{func(bytes.fromhex(h)):.{dec}f}", unit
                except (IndexError, ValueError):
                    return None
        return None

    def read_freeze(self):
        trigger, rows = None, []
        try:
            for m in self.command("020200", timeout=5):
                if m.startswith("420200") and len(m) >= 10 and m[6:10] != "0000":
                    trigger = dtc_from_hex(m[6:10])
        except (NoData, ObdError):
            pass
        for pid, (name, _f, _u, _d) in LIVE_PIDS.items():
            try:
                v = self.read_pid(pid, freeze=True)
            except (NoData, ObdError):
                continue
            if v:
                rows.append((pid, name, v[0], v[1]))
        return trigger, rows


# ---- transports -----------------------------------------------------------
class SerialTransport:
    """Bluetooth Classic (paired in Windows -> COM port) or USB adapters."""

    def __init__(self, port, baud):
        self.port, self.baud, self.ser = port, baud, None

    def open(self):
        try:
            import serial
        except ImportError:
            raise ObdError("The 'pyserial' package is not installed.\n"
                           "Open Command Prompt and run:   pip install pyserial")
        try:
            self.ser = serial.Serial(self.port, self.baud, timeout=0.2, write_timeout=3)
        except Exception as e:
            raise ObdError(f"Could not open {self.port}: {e}\n\nIf this is a paired Bluetooth adapter, "
                           "Windows creates two COM ports for it - try the other one.")

    def write(self, text):
        self.ser.reset_input_buffer()
        self.ser.write(text.encode("ascii"))

    def read_until_prompt(self, timeout):
        end, buf = time.time() + timeout, b""
        while time.time() < end:
            chunk = self.ser.read(self.ser.in_waiting or 1)
            if chunk:
                buf += chunk
                if b">" in buf:
                    return buf.decode("ascii", "ignore").split(">")[0]
        raise ObdError("Timed out waiting for the adapter. Check that it is powered (plugged into the car) "
                       "and the right COM port/baud rate is selected.")

    def close(self):
        try:
            if self.ser:
                self.ser.close()
        except Exception:
            pass


class BleTransport:
    """Bluetooth Low Energy adapters (uses the 'bleak' package)."""
    PREFERRED = ("fff0", "ffe0", "18f0", "6e400001", "e7810a71")

    def __init__(self, address):
        self.address, self.q = address, queue.Queue()
        self.loop = self.client = self.wchar = None
        self.wresp = False

    def _run(self, coro, timeout=30):
        return asyncio.run_coroutine_threadsafe(coro, self.loop).result(timeout)

    def open(self):
        try:
            import bleak  # noqa: F401
        except ImportError:
            raise ObdError("The 'bleak' package is not installed.\n"
                           "Open Command Prompt and run:   pip install bleak")
        self.loop = asyncio.new_event_loop()
        threading.Thread(target=self.loop.run_forever, daemon=True).start()
        try:
            self._run(self._connect(), 45)
        except ObdError:
            self.close()
            raise
        except Exception as e:
            self.close()
            raise ObdError(f"Bluetooth LE connection failed: {e}")

    async def _connect(self):
        from bleak import BleakClient
        self.client = BleakClient(self.address)
        await self.client.connect()
        best = None
        for svc in self.client.services:
            n = w = None
            for ch in svc.characteristics:
                p = ch.properties
                if n is None and ("notify" in p or "indicate" in p):
                    n = ch
                if w is None and ("write" in p or "write-without-response" in p):
                    w = ch
            if n and w:
                rank = 0 if any(k in svc.uuid.lower() for k in self.PREFERRED) else 1
                if best is None or rank < best[0]:
                    best = (rank, n, w)
        if not best:
            raise ObdError("No serial-style (UART) service found on this Bluetooth LE device.\n"
                           "It may not be an OBD2 adapter.")
        _, n, w = best
        self.wchar = w
        self.wresp = "write" in w.properties and "write-without-response" not in w.properties
        await self.client.start_notify(n, lambda s, d: self.q.put(bytes(d)))

    async def _write(self, data):
        for i in range(0, len(data), 20):
            await self.client.write_gatt_char(self.wchar, data[i:i + 20], response=self.wresp)

    def write(self, text):
        while not self.q.empty():
            self.q.get_nowait()
        self._run(self._write(text.encode("ascii")), 10)

    def read_until_prompt(self, timeout):
        end, buf = time.time() + timeout, b""
        while time.time() < end:
            try:
                buf += self.q.get(timeout=0.2)
            except queue.Empty:
                continue
            if b">" in buf:
                return buf.decode("ascii", "ignore").split(">")[0]
        raise ObdError("Timed out waiting for the adapter.")

    def close(self):
        try:
            if self.client and self.loop:
                self._run(self.client.disconnect(), 5)
        except Exception:
            pass
        try:
            if self.loop:
                self.loop.call_soon_threadsafe(self.loop.stop)
        except Exception:
            pass


def ble_scan(seconds=6):
    try:
        from bleak import BleakScanner
    except ImportError:
        raise ObdError("The 'bleak' package is not installed.\n"
                       "Open Command Prompt and run:   pip install bleak")

    async def go():
        return await BleakScanner.discover(timeout=seconds)
    devs = asyncio.run(go())
    out = [(d.name or "Unknown", d.address) for d in devs]
    out.sort(key=lambda x: (x[0] == "Unknown", x[0].lower()))
    return out


class DemoTransport:
    """Fake adapter so you can try the screens without a car."""
    VIN = "1FTFW1ET5DFC10312"

    def __init__(self):
        self.resp, self.t0 = "", time.time()

    def open(self):
        pass

    def close(self):
        pass

    def write(self, text):
        self.resp = self._answer(text.strip().upper().replace(" ", ""))
        time.sleep(0.06)

    def read_until_prompt(self, timeout):
        return self.resp

    def _pid(self, pid):
        t = time.time() - self.t0
        s = (math.sin(t) + 1) / 2
        two = lambda v: f"{int(v) >> 8 & 255:02X}{int(v) & 255:02X}"
        one = lambda v: f"{int(v) & 255:02X}"
        table = {"0C": two((800 + 500 * s) * 4), "0D": one(25 + 20 * s), "05": one(130),
                 "0F": one(68), "04": one(25 * 2.55 + 20 * s), "11": one(15 * 2.55 + 10 * s),
                 "06": one(128 + 2), "07": one(128 - 4), "0B": one(35), "10": two(1250 + 200 * s),
                 "0E": one(152), "42": two(14100), "2F": one(62 * 2.55), "5C": one(135), "46": one(61)}
        return table.get(pid)

    def _answer(self, cmd):
        if cmd.startswith("AT"):
            if cmd == "ATZ":
                return "ELM327 v1.5 (DEMO)"
            if cmd.startswith("ATDP"):
                return "AUTO, ISO 15765-4 (CAN 11/500) [demo]"
            return "OK"
        if cmd == "0100":
            return "SEARCHING...\r4100BE3FA813"
        if cmd == "0101":
            return "41018207E100"
        if cmd == "0902":
            payload = bytes([0x49, 0x02, 0x01]) + self.VIN.encode()
            lines = ["014", "0:" + payload[:6].hex().upper()]
            rest, n = payload[6:], 1
            while rest:
                lines.append(f"{n}:" + rest[:7].hex().upper())
                rest, n = rest[7:], n + 1
            return "\r".join(lines)
        if cmd == "03":
            return "430201330420"
        if cmd == "07":
            return "47010171"
        if cmd == "0A":
            return "4A00"
        if cmd == "04":
            return "44"
        if cmd == "020200":
            return "4202000133"
        if len(cmd) == 4 and cmd[:2] == "01":
            v = self._pid(cmd[2:])
            return f"41{cmd[2:]}{v}" if v else "NO DATA"
        if len(cmd) == 6 and cmd[:2] == "02":
            v = self._pid(cmd[2:4])
            return f"42{cmd[2:4]}00{v}" if v else "NO DATA"
        return "NO DATA"


# ---------------------------------------------------------------- scans: storage helpers
def open_file(path):
    try:
        os.startfile(path)
    except AttributeError:
        webbrowser.open("file://" + path)
    except OSError as e:
        messagebox.showerror("Open file", str(e))


def attach_file(scan_id, src):
    base = os.path.basename(src)
    dest = os.path.join(REPORT_DIR, f"{scan_id}_{int(time.time())}_{base}")
    shutil.copy2(src, dest)
    db.execute("INSERT INTO scan_files(scan_id, name, path) VALUES(?,?,?)", (scan_id, base, dest))


def format_scan(scan, brief=False):
    codes = json.loads(scan["codes"] or "[]")
    live = json.loads(scan["live"] or "{}")
    lines = [f"Scan date: {scan['date']}    Tool: {scan['source'] or 'n/a'}"]
    if scan["mileage"]:
        lines.append(f"Mileage: {scan['mileage']}")
    if scan["vin"]:
        lines.append(f"VIN: {scan['vin']}")
    if codes:
        lines.append("Trouble codes:")
        for c in codes:
            lines.append(f"  {c['code']} ({c['type']}) - {c['desc']}")
    else:
        lines.append("Trouble codes: none recorded")
    if live and not brief:
        lines.append("Data snapshot: " + "; ".join(f"{k} {v}" for k, v in live.items()))
    if scan["notes"]:
        lines.append("Notes: " + scan["notes"])
    return "\n".join(lines)


class ScanViewer(tk.Toplevel):
    """All saved scans for one vehicle."""

    def __init__(self, app, vehicle_id):
        super().__init__(app.root)
        self.configure(bg=BG)
        self.vid = vehicle_id
        veh = db.execute("SELECT * FROM vehicles WHERE id=?", (vehicle_id,)).fetchone()
        self.title("Scans & Diagnostics")
        self.geometry("960x600")
        self.transient(app.root)
        ttk.Label(self, text=f"{vehicle_label(veh)}   VIN: {veh['vin'] or '-'}",
                  font=("Segoe UI", 13, "bold"), foreground=ACCENT).pack(anchor="w", padx=16, pady=(14, 8))
        body = ttk.Frame(self, padding=(16, 0, 16, 8))
        body.pack(fill="both", expand=True)
        left = ttk.Frame(body)
        left.pack(side="left", fill="y")
        frame, self.tree = make_tree(left, [("date", "Date", 90), ("src", "Tool", 150), ("n", "Codes", 50)], height=18)
        frame.pack(fill="y", expand=True)
        self.tree.bind("<<TreeviewSelect>>", lambda e: self.on_select())
        right = ttk.Frame(body, padding=(14, 0, 0, 0))
        right.pack(side="left", fill="both", expand=True)
        self.txt = tk.Text(right, wrap="word", height=14, state="disabled")
        style_text(self.txt)
        self.txt.pack(fill="both", expand=True)
        ttk.Label(right, text="Attached reports (double-click to open)").pack(anchor="w", pady=(10, 4))
        frame, self.files = make_tree(right, [("name", "File", 420)], height=4)
        frame.pack(fill="x")
        self.files.bind("<Double-1>", lambda e: self.open_attachment())
        bf = ttk.Frame(self, padding=(16, 4, 16, 14))
        bf.pack(fill="x")
        Btn(bf, text="Attach Report File", command=self.attach).pack(side="left", padx=2)
        Btn(bf, text="Open Attachment", command=self.open_attachment).pack(side="left", padx=2)
        Btn(bf, text="Delete Scan", command=self.delete_scan).pack(side="left", padx=2)
        Btn(bf, text="Close", command=self.destroy).pack(side="right")
        self.load()
        dark_titlebar(self)

    def load(self):
        keep = selected_id(self.tree)
        self.tree.delete(*self.tree.get_children())
        for s in db.execute("SELECT * FROM scans WHERE vehicle_id=? ORDER BY date DESC, id DESC", (self.vid,)):
            self.tree.insert("", "end", iid=str(s["id"]),
                             values=(s["date"], s["source"] or "", len(json.loads(s["codes"] or "[]"))))
        kids = self.tree.get_children()
        if keep and self.tree.exists(str(keep)):
            self.tree.selection_set(str(keep))
        elif kids:
            self.tree.selection_set(kids[0])
        else:
            self.on_select()

    def show(self, text):
        self.txt.config(state="normal")
        self.txt.delete("1.0", "end")
        self.txt.insert("1.0", text)
        self.txt.config(state="disabled")

    def on_select(self):
        sid = selected_id(self.tree)
        self.files.delete(*self.files.get_children())
        if not sid:
            self.show("No scans saved for this vehicle yet.\n\nUse the Scanner page to read codes, or attach a "
                      "report from your scan tool, then click 'Save Scan to Vehicle'.")
            return
        s = db.execute("SELECT * FROM scans WHERE id=?", (sid,)).fetchone()
        self.show(format_scan(s))
        for f in db.execute("SELECT * FROM scan_files WHERE scan_id=?", (sid,)):
            self.files.insert("", "end", iid=str(f["id"]), values=(f["name"],))

    def attach(self):
        sid = selected_id(self.tree)
        if not sid:
            return
        paths = filedialog.askopenfilenames(parent=self, title="Choose scan report file(s)")
        for p in paths:
            attach_file(sid, p)
        db.commit()
        self.on_select()

    def open_attachment(self):
        fid = selected_id(self.files)
        if fid:
            f = db.execute("SELECT * FROM scan_files WHERE id=?", (fid,)).fetchone()
            if os.path.exists(f["path"]):
                open_file(f["path"])
            else:
                messagebox.showwarning("Missing file", "That file is no longer on disk.", parent=self)

    def delete_scan(self):
        sid = selected_id(self.tree)
        if sid and messagebox.askyesno("Delete", "Delete this scan and its attachments?", parent=self):
            db.execute("DELETE FROM scan_files WHERE scan_id=?", (sid,))
            db.execute("DELETE FROM scans WHERE id=?", (sid,))
            db.commit()
            self.load()


class ScanPicker(tk.Toplevel):
    """Pick a saved scan to paste into an invoice."""

    def __init__(self, parent, vehicle_id):
        super().__init__(parent)
        self.configure(bg=BG)
        self.title("Insert saved scan")
        self.transient(parent)
        self.result = None
        rows = db.execute("SELECT * FROM scans WHERE vehicle_id=? ORDER BY date DESC, id DESC", (vehicle_id,)).fetchall()
        if not rows:
            messagebox.showinfo("Scans", "No saved scans for this vehicle yet.", parent=parent)
            self.destroy()
            return
        frame, self.tree = make_tree(self, [("date", "Date", 90), ("src", "Tool", 170), ("codes", "Codes", 330)], height=10)
        frame.pack(fill="both", expand=True, padx=12, pady=12)
        for s in rows:
            codes = ", ".join(c["code"] for c in json.loads(s["codes"] or "[]")) or "none"
            self.tree.insert("", "end", iid=str(s["id"]), values=(s["date"], s["source"] or "", codes))
        bf = ttk.Frame(self)
        bf.pack(pady=(0, 12))
        Btn(bf, text="Insert Into Invoice", command=self.ok).pack(side="left", padx=4)
        Btn(bf, text="Cancel", command=self.destroy).pack(side="left")
        self.tree.bind("<Double-1>", lambda e: self.ok())
        dark_titlebar(self)
        self.grab_set()
        self.wait_window()

    def ok(self):
        sid = selected_id(self.tree)
        if sid:
            self.result = format_scan(db.execute("SELECT * FROM scans WHERE id=?", (sid,)).fetchone(), brief=True)
            self.destroy()


# ---------------------------------------------------------------- Scanner page
def B(parent, text, cmd, style="TButton"):
    return ttk.Button(parent, text=text, command=cmd, style=style, cursor="hand2")


class ScannerPanel:
    MODES = ["Bluetooth / USB  (COM port)", "Bluetooth LE  (scan)", "Demo mode  (no car needed)"]

    def __init__(self, app, parent):
        self.app, self.root = app, app.root
        self.elm = self.transport = None
        self.live_running = False
        self.vin = ""
        self.codes, self.pending, self.devices = [], [], []
        self.cust_ids, self.veh_ids = [], []
        self.live_vals, self.unsupported = {}, set()
        self.uiq = queue.Queue()
        self.build(parent)
        self.root.after(100, self.poll)

    # ---- threading helpers
    def poll(self):
        try:
            while True:
                fn, args = self.uiq.get_nowait()
                try:
                    fn(*args)
                except Exception as e:
                    print("UI error:", e)
        except queue.Empty:
            pass
        self.root.after(100, self.poll)

    def ui(self, fn, *args):
        self.uiq.put((fn, args))

    def bg(self, task, done=None, fail=None):
        def run():
            try:
                res, err = task(), None
            except Exception as e:
                res, err = None, e
            self.ui(self._finish, done, fail, res, err)
        threading.Thread(target=run, daemon=True).start()

    def _finish(self, done, fail, res, err):
        if err is not None:
            if fail:
                fail(err)
            messagebox.showerror("Scanner", str(err) or err.__class__.__name__)
        elif done:
            done(res)

    def set_status(self, text, color=MUTED):
        self.status.config(text=text, fg=color)

    # ---- layout
    def build(self, parent):
        card = ttk.Frame(parent, style="Card.TFrame", padding=14)
        card.pack(fill="x")
        ttk.Label(card, text="ADAPTER CONNECTION", style="CardMuted.TLabel",
                  font=("Segoe UI", 8, "bold")).grid(row=0, column=0, columnspan=6, sticky="w", pady=(0, 8))
        ttk.Label(card, text="Type", style="Card.TLabel").grid(row=1, column=0, sticky="e", padx=(0, 8))
        self.mode_cb = ttk.Combobox(card, values=self.MODES, state="readonly", width=28)
        self.mode_cb.current(0)
        self.mode_cb.grid(row=1, column=1, sticky="w", pady=3)
        self.mode_cb.bind("<<ComboboxSelected>>", lambda e: self.on_mode())
        ttk.Label(card, text="Device", style="Card.TLabel").grid(row=1, column=2, sticky="e", padx=(16, 8))
        self.dev_cb = ttk.Combobox(card, state="readonly", width=44)
        self.dev_cb.grid(row=1, column=3, sticky="w")
        B(card, "Refresh / Scan", self.refresh_devices).grid(row=1, column=4, padx=(8, 0))
        ttk.Label(card, text="Baud", style="Card.TLabel").grid(row=2, column=0, sticky="e", padx=(0, 8))
        self.baud_cb = ttk.Combobox(card, values=["38400", "115200", "9600", "500000"], state="readonly", width=10)
        self.baud_cb.current(0)
        self.baud_cb.grid(row=2, column=1, sticky="w", pady=3)
        self.conn_btn = B(card, "Connect", self.toggle_connect, "Accent.TButton")
        self.conn_btn.grid(row=2, column=4, padx=(8, 0))
        self.status = tk.Label(card, text="Not connected", bg=CARD, fg=MUTED, anchor="w", font=FONT_B)
        self.status.grid(row=2, column=3, sticky="w")
        ttk.Label(card, style="CardMuted.TLabel", wraplength=900, justify="left",
                  text="Classic Bluetooth adapters: pair them first in Windows Settings > Bluetooth & devices, then pick "
                       "their COM port here. BLE adapters: choose 'Bluetooth LE' and click Scan. Plug the adapter into "
                       "the car and turn the ignition on.").grid(row=3, column=0, columnspan=6, sticky="w", pady=(8, 0))

        vc = ttk.Frame(parent, style="Card.TFrame", padding=14)
        vc.pack(fill="x", pady=(10, 0))
        ttk.Label(vc, text="Customer", style="Card.TLabel").grid(row=0, column=0, sticky="e", padx=(0, 8))
        self.cust_cb = ttk.Combobox(vc, state="readonly", width=28)
        self.cust_cb.grid(row=0, column=1, sticky="w", pady=3)
        self.cust_cb.bind("<<ComboboxSelected>>", lambda e: self.on_customer())
        ttk.Label(vc, text="Vehicle", style="Card.TLabel").grid(row=0, column=2, sticky="e", padx=(16, 8))
        self.veh_cb = ttk.Combobox(vc, state="readonly", width=40)
        self.veh_cb.grid(row=0, column=3, sticky="w")
        ttk.Label(vc, text="Mileage", style="Card.TLabel").grid(row=1, column=0, sticky="e", padx=(0, 8))
        self.mile_e = ttk.Entry(vc, width=14)
        self.mile_e.grid(row=1, column=1, sticky="w", pady=3)
        ttk.Label(vc, text="Scan tool used", style="Card.TLabel").grid(row=1, column=2, sticky="e", padx=(16, 8))
        self.tool_e = ttk.Entry(vc, width=30)
        self.tool_e.grid(row=1, column=3, sticky="w")
        self.vin_var = tk.StringVar()
        ttk.Label(vc, text="VIN read:", style="CardMuted.TLabel").grid(row=2, column=0, sticky="e", padx=(0, 8))
        ttk.Label(vc, textvariable=self.vin_var, style="Card.TLabel", font=FONT_B).grid(row=2, column=1, sticky="w")
        B(vc, "Save VIN to Vehicle", self.save_vin).grid(row=2, column=3, sticky="w", pady=(4, 0))

        bottom = ttk.Frame(parent)
        bottom.pack(side="bottom", fill="x", pady=(10, 0))
        B(bottom, "Save Scan to Vehicle", self.save_scan, "Accent.TButton").pack(side="left", padx=(0, 6))
        B(bottom, "View Saved Scans", self.view_scans).pack(side="left", padx=2)
        B(bottom, "New Scan / Clear", self.new_scan).pack(side="left", padx=2)

        nb = ttk.Notebook(parent)
        nb.pack(fill="both", expand=True, pady=(10, 0))
        # --- trouble codes tab
        t1 = ttk.Frame(nb, padding=10)
        nb.add(t1, text="  Trouble Codes  ")
        bar = ttk.Frame(t1)
        bar.pack(fill="x")
        B(bar, "Read Trouble Codes", self.read_codes, "Accent.TButton").pack(side="left", padx=(0, 6))
        B(bar, "Read VIN", self.read_vin).pack(side="left", padx=2)
        B(bar, "Clear Codes", self.clear_codes, "Danger.TButton").pack(side="left", padx=2)
        self.mil_var = tk.StringVar()
        ttk.Label(bar, textvariable=self.mil_var, foreground=YELLOW).pack(side="left", padx=14)
        frame, self.code_tree = make_tree(t1, [("code", "Code", 90), ("type", "Type", 90), ("desc", "Description", 640)], height=8)
        frame.pack(fill="both", expand=True, pady=8)
        man = ttk.Frame(t1)
        man.pack(fill="x")
        ttk.Label(man, text="Add a code manually (from any scan tool):").pack(side="left")
        self.manual_e = ttk.Entry(man, width=10)
        self.manual_e.pack(side="left", padx=6)
        self.manual_e.bind("<Return>", lambda e: self.add_manual())
        B(man, "Add Code", self.add_manual).pack(side="left", padx=2)
        B(man, "Remove Selected", self.remove_code, "Danger.TButton").pack(side="left", padx=2)
        # --- live data tab
        t2 = ttk.Frame(nb, padding=10)
        nb.add(t2, text="  Live Data  ")
        bar = ttk.Frame(t2)
        bar.pack(fill="x")
        B(bar, "Start Live Data", self.start_live, "Accent.TButton").pack(side="left", padx=(0, 6))
        B(bar, "Stop", self.stop_live).pack(side="left", padx=2)
        B(bar, "Read Freeze Frame", self.freeze).pack(side="left", padx=2)
        self.live_title = tk.StringVar(value="Live sensor data")
        ttk.Label(bar, textvariable=self.live_title, foreground=MUTED).pack(side="left", padx=14)
        frame, self.live_tree = make_tree(t2, [("name", "Parameter", 280), ("value", "Value", 140), ("unit", "Unit", 80)], height=12)
        frame.pack(fill="both", expand=True, pady=8)
        self.reset_live_rows()
        # --- notes & reports tab
        t3 = ttk.Frame(nb, padding=10)
        nb.add(t3, text="  Notes & Reports  ")
        ttk.Label(t3, text="Notes about this scan:").pack(anchor="w")
        self.notes_t = tk.Text(t3, height=5, wrap="word")
        style_text(self.notes_t)
        self.notes_t.pack(fill="x", pady=(2, 10))
        ttk.Label(t3, text="Attached reports from Snap-on, Matco, Autel, Launch, Maddox, etc. "
                           "(PDF, CSV, photos, text)").pack(anchor="w")
        frame, self.file_tree = make_tree(t3, [("name", "File", 220), ("path", "Location", 500)], height=5)
        frame.pack(fill="both", expand=True, pady=6)
        bf = ttk.Frame(t3)
        bf.pack(anchor="w")
        B(bf, "Attach Report File...", self.attach_files, "Accent.TButton").pack(side="left", padx=(0, 6))
        B(bf, "Remove Selected", self.remove_attachment, "Danger.TButton").pack(side="left")
        self.refresh_devices()

    # ---- customers / vehicles
    def refresh_customers(self):
        keep = self.cust_ids[self.cust_cb.current()] if self.cust_cb.current() >= 0 else None
        rows = db.execute("SELECT id, name FROM customers ORDER BY name").fetchall()
        self.cust_ids = [r["id"] for r in rows]
        self.cust_cb["values"] = [r["name"] for r in rows]
        self.cust_cb.set("")
        if keep in self.cust_ids:
            self.cust_cb.current(self.cust_ids.index(keep))
        self.on_customer()

    def on_customer(self):
        keep = self.veh_ids[self.veh_cb.current()] if self.veh_cb.current() >= 0 else None
        ci = self.cust_cb.current()
        self.veh_ids, labels = [], []
        if ci >= 0:
            for v in db.execute("SELECT * FROM vehicles WHERE customer_id=?", (self.cust_ids[ci],)):
                self.veh_ids.append(v["id"])
                labels.append(f"{vehicle_label(v)}  ({v['vin'] or 'no VIN'})")
        self.veh_cb["values"] = labels
        self.veh_cb.set("")
        if keep in self.veh_ids:
            self.veh_cb.current(self.veh_ids.index(keep))
        elif len(labels) == 1:
            self.veh_cb.current(0)

    def select_vehicle(self, customer_id, vehicle_id):
        if customer_id in self.cust_ids:
            self.cust_cb.current(self.cust_ids.index(customer_id))
            self.on_customer()
            if vehicle_id in self.veh_ids:
                self.veh_cb.current(self.veh_ids.index(vehicle_id))

    # ---- connection
    def on_mode(self):
        self.devices = []
        self.dev_cb["values"] = []
        self.dev_cb.set("")
        self.refresh_devices()

    def refresh_devices(self):
        mode = self.mode_cb.current()
        if mode == 0:
            try:
                from serial.tools import list_ports
                ports = list_ports.comports()
            except ImportError:
                self.set_status("pyserial is not installed (pip install pyserial)", "#ff7b8a")
                return
            self.devices = [(f"{p.device}  -  {p.description}", p.device) for p in sorted(ports, key=lambda p: p.device)]
            self.dev_cb["values"] = [d[0] for d in self.devices]
            if self.devices:
                self.dev_cb.current(0)
            if not self.elm:
                self.set_status(f"{len(self.devices)} COM port(s) found" if self.devices
                                else "No COM ports found - pair the adapter in Windows first", MUTED)
        elif mode == 1:
            self.set_status("Scanning for Bluetooth LE devices (6 s)...", YELLOW)
            self.bg(ble_scan, self.on_ble_found, lambda e: self.set_status("Scan failed", MUTED))
        else:
            self.devices = [("Demo adapter (simulated car)", "demo")]
            self.dev_cb["values"] = [self.devices[0][0]]
            self.dev_cb.current(0)
            if not self.elm:
                self.set_status("Demo mode - no car needed", MUTED)

    def on_ble_found(self, devs):
        self.devices = [(f"{n}  ({a})", a) for n, a in devs]
        self.dev_cb["values"] = [d[0] for d in self.devices]
        if self.devices:
            self.dev_cb.current(0)
        self.set_status(f"{len(devs)} Bluetooth LE device(s) found - pick your adapter" if devs
                        else "No Bluetooth LE devices found", MUTED)

    def toggle_connect(self):
        if self.elm:
            self.disconnect()
        else:
            self.connect()

    def connect(self):
        mode, idx = self.mode_cb.current(), self.dev_cb.current()
        if idx < 0:
            messagebox.showinfo("Scanner", "Choose a device first (click Refresh / Scan).")
            return
        ident = self.devices[idx][1]
        baud = int(self.baud_cb.get() or 38400)
        self.set_status("Connecting...", YELLOW)

        def task():
            t = DemoTransport() if mode == 2 else (SerialTransport(ident, baud) if mode == 0 else BleTransport(ident))
            try:
                t.open()
                e = ELM(t)
                e.init()
            except Exception:
                t.close()
                raise
            return t, e
        self.bg(task, self.on_connected, lambda e: self.set_status("Not connected", MUTED))

    def on_connected(self, res):
        self.transport, self.elm = res
        self.set_status(f"Connected  -  {self.elm.info}  -  {self.elm.protocol}", GREEN)
        self.conn_btn.config(text="Disconnect")

    def disconnect(self):
        self.live_running = False
        if self.transport:
            self.transport.close()
        self.elm = self.transport = None
        self.conn_btn.config(text="Connect")
        self.set_status("Not connected", MUTED)

    def need_elm(self):
        if not self.elm:
            messagebox.showinfo("Scanner", "Connect to an adapter first (or choose Demo mode to try it out).")
            return False
        self.live_running = False
        return True

    # ---- VIN
    def read_vin(self):
        if self.need_elm():
            self.set_status("Reading VIN...", YELLOW)
            self.bg(self.elm.read_vin, self.on_vin, lambda e: self.set_status("VIN read failed", MUTED))

    def on_vin(self, vin):
        self.vin = vin
        self.vin_var.set(vin)
        row = db.execute("SELECT * FROM vehicles WHERE UPPER(vin)=?", (vin.upper(),)).fetchone()
        if row:
            self.select_vehicle(row["customer_id"], row["id"])
            self.set_status(f"VIN {vin} matched a vehicle on file - selected it for you", GREEN)
        else:
            self.set_status(f"VIN {vin} is not on file. Choose the customer/vehicle, then 'Save VIN to Vehicle'.", YELLOW)

    def save_vin(self):
        vi = self.veh_cb.current()
        if not self.vin or vi < 0:
            messagebox.showinfo("VIN", "Read a VIN and choose a vehicle first.")
            return
        db.execute("UPDATE vehicles SET vin=? WHERE id=?", (self.vin, self.veh_ids[vi]))
        db.commit()
        self.app.refresh_all()
        messagebox.showinfo("VIN", "VIN saved to the vehicle.")

    # ---- codes
    def read_codes(self):
        if not self.need_elm():
            return
        self.set_status("Reading trouble codes...", YELLOW)
        self.bg(lambda: (self.elm.read_mil(), self.elm.read_dtcs()), self.on_codes,
                lambda e: self.set_status("Read failed", MUTED))

    def on_codes(self, res):
        mil, codes = res
        self.codes = [c for c in self.codes if c["type"] == "Manual"] + codes
        self.refresh_code_tree()
        self.mil_var.set("" if not mil else
                         f"Check engine light: {'ON' if mil[0] else 'OFF'}   |   ECU reports {mil[1]} code(s)")
        self.set_status(f"Read complete - {len(codes)} code(s) found", GREEN)
        if not codes:
            messagebox.showinfo("Trouble codes", "No trouble codes were reported.")

    def clear_codes(self):
        if not self.elm:
            self.need_elm()
            return
        if not messagebox.askyesno("Clear codes",
                                   "This erases the stored codes, freeze-frame data and readiness monitors from the "
                                   "vehicle.\n\nMake sure you've saved the scan first. Clear codes now?"):
            return
        self.live_running = False
        self.bg(self.elm.clear_dtcs, lambda r: (
            setattr(self, "codes", [c for c in self.codes if c["type"] == "Manual"]),
            self.refresh_code_tree(), self.set_status("Codes cleared - re-read to verify", GREEN)))

    def refresh_code_tree(self):
        self.code_tree.delete(*self.code_tree.get_children())
        for i, c in enumerate(self.codes):
            self.code_tree.insert("", "end", iid=str(i), values=(c["code"], c["type"], c["desc"]))

    def add_manual(self):
        code = self.manual_e.get().strip().upper()
        if not re.fullmatch(r"[PCBU][0-9A-F]{4}", code):
            messagebox.showwarning("Code", "Enter a code like P0301, C0035, B1000 or U0100.")
            return
        self.codes.append({"code": code, "type": "Manual", "desc": describe_dtc(code)})
        self.manual_e.delete(0, "end")
        self.refresh_code_tree()

    def remove_code(self):
        i = selected_id(self.code_tree)
        if i is not None:
            del self.codes[i]
            self.refresh_code_tree()

    # ---- live data / freeze frame
    def reset_live_rows(self):
        self.live_tree.delete(*self.live_tree.get_children())
        for pid, (name, _f, unit, _d) in LIVE_PIDS.items():
            self.live_tree.insert("", "end", iid=pid, values=(name, "-", unit))

    def start_live(self):
        if not self.elm:
            self.need_elm()
            return
        if self.live_running:
            return
        self.reset_live_rows()
        self.live_title.set("Live sensor data")
        self.live_running = True
        elm = self.elm
        threading.Thread(target=self._live_loop, args=(elm,), daemon=True).start()

    def _live_loop(self, elm):
        while self.live_running and self.elm is elm:
            for pid in LIVE_PIDS:
                if not (self.live_running and self.elm is elm):
                    return
                if pid in self.unsupported:
                    continue
                try:
                    v = elm.read_pid(pid)
                except NoData:
                    self.unsupported.add(pid)
                    self.ui(self.update_live, pid, None)
                    continue
                except Exception as e:
                    self.live_running = False
                    self.ui(self.live_error, e)
                    return
                self.ui(self.update_live, pid, v)
            time.sleep(0.05)

    def update_live(self, pid, v):
        name, _f, unit, _d = LIVE_PIDS[pid]
        if v:
            self.live_vals[name] = f"{v[0]} {v[1]}"
        if self.live_tree.exists(pid):
            self.live_tree.item(pid, values=(name, v[0] if v else "n/a", unit))

    def live_error(self, e):
        messagebox.showerror("Live data stopped", str(e))

    def stop_live(self):
        self.live_running = False

    def freeze(self):
        if not self.need_elm():
            return
        self.set_status("Reading freeze frame...", YELLOW)
        self.bg(self.elm.read_freeze, self.on_freeze, lambda e: self.set_status("Read failed", MUTED))

    def on_freeze(self, res):
        trigger, rows = res
        self.live_tree.delete(*self.live_tree.get_children())
        for pid, name, val, unit in rows:
            self.live_tree.insert("", "end", iid=pid, values=(name, val, unit))
        self.live_title.set("Freeze frame (when the fault was stored)" +
                            (f" - triggered by {trigger}" if trigger else ""))
        self.set_status("Freeze frame read" if rows else "No freeze frame data available", GREEN if rows else MUTED)

    # ---- attachments
    def attach_files(self):
        paths = filedialog.askopenfilenames(title="Choose scan report file(s)")
        for p in paths:
            if p not in self.pending:
                self.pending.append(p)
        self.refresh_files()

    def remove_attachment(self):
        i = selected_id(self.file_tree)
        if i is not None:
            del self.pending[i]
            self.refresh_files()

    def refresh_files(self):
        self.file_tree.delete(*self.file_tree.get_children())
        for i, p in enumerate(self.pending):
            self.file_tree.insert("", "end", iid=str(i), values=(os.path.basename(p), p))

    # ---- saving
    def save_scan(self):
        vi = self.veh_cb.current()
        if vi < 0:
            messagebox.showinfo("Save scan", "Choose the customer and vehicle this scan belongs to.")
            return
        notes = self.notes_t.get("1.0", "end").strip()
        if not (self.codes or self.live_vals or self.pending or notes):
            messagebox.showinfo("Save scan", "Nothing to save yet - read codes, add a code, attach a report "
                                             "or write a note.")
            return
        vid = self.veh_ids[vi]
        veh = db.execute("SELECT * FROM vehicles WHERE id=?", (vid,)).fetchone()
        source = self.tool_e.get().strip() or (f"OBD2 adapter ({self.elm.info})" if self.elm else "Manual / imported report")
        cur = db.execute("""INSERT INTO scans(vehicle_id, date, mileage, source, vin, codes, live, notes)
                            VALUES(?,?,?,?,?,?,?,?)""",
                         (vid, datetime.date.today().isoformat(), self.mile_e.get().strip(), source,
                          self.vin or veh["vin"] or "", json.dumps(self.codes), json.dumps(self.live_vals), notes))
        for p in self.pending:
            try:
                attach_file(cur.lastrowid, p)
            except OSError as e:
                messagebox.showwarning("Attachment", f"Could not copy {os.path.basename(p)}: {e}")
        db.commit()
        messagebox.showinfo("Saved", f"Scan saved to {vehicle_label(veh)}.")
        self.new_scan()

    def new_scan(self):
        self.live_running = False
        self.codes, self.pending, self.live_vals = [], [], {}
        self.unsupported = set()
        self.vin = ""
        self.vin_var.set("")
        self.mil_var.set("")
        self.refresh_code_tree()
        self.refresh_files()
        self.reset_live_rows()
        self.notes_t.delete("1.0", "end")

    def view_scans(self):
        vi = self.veh_cb.current()
        if vi < 0:
            messagebox.showinfo("Scans", "Choose a customer and vehicle first.")
            return
        ScanViewer(self.app, self.veh_ids[vi])

    def close(self):
        self.live_running = False
        if self.transport:
            self.transport.close()



# ---------------------------------------------------------------- main application
CUSTOMER_FIELDS = [("name", "Name *"), ("phone", "Phone"), ("email", "Email"),
                   ("address", "Address", "text"), ("notes", "Notes", "text")]
VEHICLE_FIELDS = [("year", "Year"), ("make", "Make"), ("model", "Model"), ("vin", "VIN"),
                  ("plate", "License Plate"), ("mileage", "Mileage"), ("engine", "Engine"),
                  ("color", "Color"), ("notes", "Notes", "text")]
STORE_FIELDS = [("name", "Store Name *"), ("phone", "Phone"), ("contact", "Contact Person"),
                ("account", "Account #"), ("address", "Address", "text"),
                ("website", "Website"), ("notes", "Notes", "text")]


class App:
    def __init__(self, root):
        self.root = root
        root.title("Mechanic Shop Manager")
        root.geometry("1180x740")
        root.minsize(1000, 640)
        apply_theme(root)
        dark_titlebar(root)

        # sidebar
        self.sidebar = tk.Frame(root, bg=PANEL, width=220)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        tk.Label(self.sidebar, text="\U0001F527", bg=PANEL, fg=ACCENT, font=("Segoe UI Emoji", 26)).pack(pady=(24, 0))
        self.brand = tk.Label(self.sidebar, text="", bg=PANEL, fg=TEXT, font=("Segoe UI", 13, "bold"),
                              wraplength=190)
        self.brand.pack(pady=(2, 0))
        tk.Label(self.sidebar, text=f"SHOP MANAGER  v{APP_VERSION}", bg=PANEL, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(pady=(0, 24))
        self.nav = {}
        for key, label in [("dashboard", "\U0001F4CA   Dashboard"), ("customers", "\U0001F465   Customers"),
                           ("scanner", "\U0001F4E1   Scanner"), ("invoices", "\U0001F9FE   Invoices"), ("catalog", "\U0001F529   Parts & Labor"),
                           ("stores", "\U0001F3EA   Parts Stores"), ("settings", "\u2699\uFE0F   Settings")]:
            b = tk.Label(self.sidebar, text=label, bg=PANEL, fg=MUTED, anchor="w", padx=24, pady=12,
                         font=("Segoe UI", 11), cursor="hand2")
            b.pack(fill="x")
            b.bind("<Button-1>", lambda e, k=key: self.show_page(k))
            b.bind("<Enter>", lambda e, k=key: self.nav_hover(k, True))
            b.bind("<Leave>", lambda e, k=key: self.nav_hover(k, False))
            self.nav[key] = b

        self.content = tk.Frame(root, bg=BG)
        self.content.pack(side="left", fill="both", expand=True)
        self.pages = {}
        self.current = None
        self.build_dashboard()
        self.build_customers()
        self.build_scanner()
        self.build_invoices()
        self.build_catalog()
        self.build_stores()
        self.build_settings()
        self.refresh_all()
        self.show_page("dashboard")
        root.protocol("WM_DELETE_WINDOW", self.on_close)

    # ======================= navigation / layout
    def add_page(self, key, title, subtitle=""):
        page = tk.Frame(self.content, bg=BG)
        head = tk.Frame(page, bg=BG)
        head.pack(fill="x", padx=28, pady=(22, 14))
        tk.Label(head, text=title, bg=BG, fg=TEXT, font=("Segoe UI", 22, "bold")).pack(anchor="w")
        if subtitle:
            tk.Label(head, text=subtitle, bg=BG, fg=MUTED, font=("Segoe UI", 10)).pack(anchor="w")
        body = ttk.Frame(page, padding=(28, 0, 28, 18))
        body.pack(fill="both", expand=True)
        self.pages[key] = page
        return body

    def show_page(self, key):
        for k, p in self.pages.items():
            p.pack_forget()
        self.pages[key].pack(fill="both", expand=True)
        self.current = key
        for k, b in self.nav.items():
            b.config(bg=CARD if k == key else PANEL, fg=ACCENT if k == key else MUTED)
        if key == "dashboard":
            self.load_dashboard()

    def nav_hover(self, key, inside):
        if key != self.current:
            self.nav[key].config(bg=CARD2 if inside else PANEL, fg=TEXT if inside else MUTED)

    # ======================= Dashboard
    def build_dashboard(self):
        tab = self.add_page("dashboard", "Dashboard", "Your shop at a glance")
        cards = ttk.Frame(tab)
        cards.pack(fill="x")
        self.stat_vars = {}
        for i, (key, label, color) in enumerate([("customers", "Customers", ACCENT), ("vehicles", "Vehicles", BLUE),
                                                 ("unpaid", "Unpaid Balance", YELLOW), ("month", "Paid This Month", GREEN)]):
            c = tk.Frame(cards, bg=CARD, padx=18, pady=14)
            c.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 14, 0))
            cards.columnconfigure(i, weight=1, uniform="stat")
            tk.Frame(c, bg=color, height=3).pack(fill="x", pady=(0, 12))
            v = tk.StringVar()
            self.stat_vars[key] = v
            tk.Label(c, textvariable=v, bg=CARD, fg=TEXT, font=("Segoe UI", 24, "bold"), anchor="w").pack(fill="x")
            tk.Label(c, text=label, bg=CARD, fg=MUTED, font=("Segoe UI", 10), anchor="w").pack(fill="x")
        qa = ttk.Frame(tab)
        qa.pack(fill="x", pady=16)
        Btn(qa, text="+  New Invoice", command=self.new_invoice).pack(side="left", padx=(0, 8))
        Btn(qa, text="+  Add Customer", command=lambda: (self.show_page("customers"), self.add_customer())).pack(side="left", padx=(0, 8))
        Btn(qa, text="Parts Stores", command=lambda: self.show_page("stores")).pack(side="left")
        ttk.Label(tab, text="Recent Invoices", font=("Segoe UI", 12, "bold"), foreground=ACCENT).pack(anchor="w", pady=(4, 6))
        frame, self.dash_tree = make_tree(tab, [("number", "Invoice", 90), ("date", "Date", 100),
                                                ("cust", "Customer", 240), ("veh", "Vehicle", 240),
                                                ("total", "Total", 100), ("status", "Status", 90)], height=10)
        frame.pack(fill="both", expand=True)
        self.dash_tree.bind("<Double-1>", lambda e: (lambda i: i and InvoiceEditor(self, invoice_id=i))(selected_id(self.dash_tree)))

    def load_dashboard(self):
        self.stat_vars["customers"].set(str(db.execute("SELECT COUNT(*) FROM customers").fetchone()[0]))
        self.stat_vars["vehicles"].set(str(db.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0]))
        unpaid = sum(invoice_total(r["id"]) for r in db.execute("SELECT id FROM invoices WHERE status='Unpaid'"))
        month = datetime.date.today().strftime("%Y-%m")
        paid = sum(invoice_total(r["id"]) for r in
                   db.execute("SELECT id FROM invoices WHERE status='Paid' AND date LIKE ?", (month + "%",)))
        self.stat_vars["unpaid"].set(money(unpaid))
        self.stat_vars["month"].set(money(paid))
        self.brand.config(text=get_setting("shop_name"))
        self.dash_tree.delete(*self.dash_tree.get_children())
        for i in db.execute("""SELECT i.*, c.name AS cname, v.year, v.make, v.model FROM invoices i
                               LEFT JOIN customers c ON c.id=i.customer_id
                               LEFT JOIN vehicles v ON v.id=i.vehicle_id ORDER BY i.id DESC LIMIT 10"""):
            self.dash_tree.insert("", "end", iid=str(i["id"]), tags=((i["status"] or "").lower(),),
                                  values=(i["number"], i["date"], i["cname"] or "",
                                          vehicle_label(i) if i["make"] or i["model"] else "",
                                          money(invoice_total(i["id"])), i["status"]))

    def build_scanner(self):
        body = self.add_page("scanner", "Scanner", "Connect an OBD2 adapter, read codes, and save results to a vehicle")
        self.scanner = ScannerPanel(self, body)

    def on_close(self):
        try:
            self.scanner.close()
        except Exception:
            pass
        self.root.destroy()

    def open_scans(self):
        vid = selected_id(self.veh_tree)
        if not vid:
            messagebox.showinfo("Scans", "Select a vehicle first.")
            return
        ScanViewer(self, vid)

    def refresh_all(self):
        self.load_dashboard()
        if hasattr(self, "scanner"):
            self.scanner.refresh_customers()
        self.load_customers()
        self.load_invoices()
        self.load_catalog()
        self.load_stores()

    # ======================= Customers tab
    def build_customers(self):
        tab = self.add_page("customers", "Customers", "Accounts, vehicles & work history")
        left = ttk.Frame(tab)
        left.pack(side="left", fill="y")
        ttk.Label(left, text="Search:").pack(anchor="w")
        self.cust_search = tk.StringVar()
        self.cust_search.trace_add("write", lambda *a: self.load_customers())
        ttk.Entry(left, textvariable=self.cust_search, width=34).pack(fill="x", pady=(0, 4))
        frame, self.cust_tree = make_tree(left, [("name", "Customer", 170), ("phone", "Phone", 110)], height=20)
        frame.pack(fill="y", expand=True)
        self.cust_tree.bind("<<TreeviewSelect>>", lambda e: self.show_customer())
        bf = ttk.Frame(left)
        bf.pack(pady=6)
        Btn(bf, text="Add", command=self.add_customer).pack(side="left", padx=2)
        Btn(bf, text="Edit", command=self.edit_customer).pack(side="left", padx=2)
        Btn(bf, text="Delete", command=self.delete_customer).pack(side="left", padx=2)

        right = ttk.Frame(tab, padding=(12, 0, 0, 0))
        right.pack(side="left", fill="both", expand=True)
        self.cust_info = tk.Label(right, justify="left", anchor="w", font=("Segoe UI", 10),
                                  bg=CARD, fg=TEXT, relief="flat", padx=14, pady=10)
        self.cust_info.pack(fill="x")

        ttk.Label(right, text="Vehicles", font=("Segoe UI", 11, "bold"), foreground=ACCENT).pack(anchor="w", pady=(10, 0))
        frame, self.veh_tree = make_tree(right, [("ymm", "Vehicle", 190), ("vin", "VIN", 180),
                                                 ("plate", "Plate", 80), ("mileage", "Mileage", 80),
                                                 ("engine", "Engine", 110), ("color", "Color", 70)], height=6)
        frame.pack(fill="x")
        self.veh_tree.bind("<Double-1>", lambda e: self.edit_vehicle())
        bf = ttk.Frame(right)
        bf.pack(anchor="w", pady=4)
        Btn(bf, text="Add Vehicle", command=self.add_vehicle).pack(side="left", padx=2)
        Btn(bf, text="Edit Vehicle", command=self.edit_vehicle).pack(side="left", padx=2)
        Btn(bf, text="Delete Vehicle", command=self.delete_vehicle).pack(side="left", padx=2)
        Btn(bf, text="Scans / Diagnostics", command=self.open_scans).pack(side="left", padx=(14, 2))

        ttk.Label(right, text="Work History / Invoices", font=("Segoe UI", 11, "bold"), foreground=ACCENT).pack(anchor="w", pady=(8, 0))
        frame, self.hist_tree = make_tree(right, [("number", "Invoice", 80), ("date", "Date", 90),
                                                  ("veh", "Vehicle", 200), ("total", "Total", 90),
                                                  ("status", "Status", 80)], height=6)
        frame.pack(fill="both", expand=True)
        self.hist_tree.bind("<Double-1>", lambda e: self.open_hist_invoice())
        bf = ttk.Frame(right)
        bf.pack(anchor="w", pady=4)
        Btn(bf, text="New Invoice for Customer", command=self.invoice_for_customer).pack(side="left", padx=2)
        Btn(bf, text="Open Invoice", command=self.open_hist_invoice).pack(side="left", padx=2)

    def load_customers(self):
        keep = selected_id(self.cust_tree)
        q = f"%{self.cust_search.get().strip()}%"
        self.cust_tree.delete(*self.cust_tree.get_children())
        # also match by VIN or plate
        rows = db.execute("""SELECT DISTINCT c.* FROM customers c LEFT JOIN vehicles v ON v.customer_id=c.id
                             WHERE c.name LIKE ? OR c.phone LIKE ? OR v.vin LIKE ? OR v.plate LIKE ?
                             ORDER BY c.name""", (q, q, q, q))
        for r in rows:
            self.cust_tree.insert("", "end", iid=str(r["id"]), values=(r["name"], r["phone"] or ""))
        if keep and self.cust_tree.exists(str(keep)):
            self.cust_tree.selection_set(str(keep))
        else:
            self.show_customer()

    def show_customer(self):
        cid = selected_id(self.cust_tree)
        self.veh_tree.delete(*self.veh_tree.get_children())
        self.hist_tree.delete(*self.hist_tree.get_children())
        if not cid:
            self.cust_info.config(text="Select or add a customer.")
            return
        c = db.execute("SELECT * FROM customers WHERE id=?", (cid,)).fetchone()
        self.cust_info.config(text=(f"{c['name']}\nPhone: {c['phone'] or ''}    Email: {c['email'] or ''}\n"
                                    f"Address: {(c['address'] or '').replace(chr(10), ', ')}\n"
                                    f"Notes: {c['notes'] or ''}"))
        for v in db.execute("SELECT * FROM vehicles WHERE customer_id=?", (cid,)):
            self.veh_tree.insert("", "end", iid=str(v["id"]),
                                 values=(vehicle_label(v), v["vin"] or "", v["plate"] or "",
                                         v["mileage"] or "", v["engine"] or "", v["color"] or ""))
        for i in db.execute("""SELECT i.*, v.year, v.make, v.model FROM invoices i
                               LEFT JOIN vehicles v ON v.id=i.vehicle_id
                               WHERE i.customer_id=? ORDER BY i.date DESC, i.id DESC""", (cid,)):
            self.hist_tree.insert("", "end", iid=str(i["id"]), tags=((i["status"] or "").lower(),),
                                  values=(i["number"], i["date"], vehicle_label(i) if i["make"] or i["model"] else "",
                                          money(invoice_total(i["id"])), i["status"]))

    def add_customer(self):
        r = ask_form(self.root, "Add Customer", CUSTOMER_FIELDS, required=["name"])
        if r:
            cur = db.execute("INSERT INTO customers(name, phone, email, address, notes) VALUES(?,?,?,?,?)",
                             (r["name"], r["phone"], r["email"], r["address"], r["notes"]))
            db.commit()
            self.cust_search.set("")
            self.load_customers()
            self.cust_tree.selection_set(str(cur.lastrowid))
            self.cust_tree.see(str(cur.lastrowid))

    def edit_customer(self):
        cid = selected_id(self.cust_tree)
        if not cid:
            return
        c = dict(db.execute("SELECT * FROM customers WHERE id=?", (cid,)).fetchone())
        r = ask_form(self.root, "Edit Customer", CUSTOMER_FIELDS, c, required=["name"])
        if r:
            db.execute("UPDATE customers SET name=?, phone=?, email=?, address=?, notes=? WHERE id=?",
                       (r["name"], r["phone"], r["email"], r["address"], r["notes"], cid))
            db.commit()
            self.refresh_all()

    def delete_customer(self):
        cid = selected_id(self.cust_tree)
        if cid and messagebox.askyesno("Delete", "Delete this customer, their vehicles, and all their invoices?"):
            for (iid,) in db.execute("SELECT id FROM invoices WHERE customer_id=?", (cid,)).fetchall():
                db.execute("DELETE FROM invoice_items WHERE invoice_id=?", (iid,))
            db.execute("DELETE FROM invoices WHERE customer_id=?", (cid,))
            db.execute("DELETE FROM scan_files WHERE scan_id IN (SELECT id FROM scans WHERE vehicle_id IN "
                       "(SELECT id FROM vehicles WHERE customer_id=?))", (cid,))
            db.execute("DELETE FROM scans WHERE vehicle_id IN (SELECT id FROM vehicles WHERE customer_id=?)", (cid,))
            db.execute("DELETE FROM vehicles WHERE customer_id=?", (cid,))
            db.execute("DELETE FROM customers WHERE id=?", (cid,))
            db.commit()
            self.refresh_all()

    def add_vehicle(self):
        cid = selected_id(self.cust_tree)
        if not cid:
            messagebox.showinfo("Vehicle", "Select a customer first.")
            return
        r = ask_form(self.root, "Add Vehicle", VEHICLE_FIELDS)
        if r:
            db.execute("""INSERT INTO vehicles(customer_id, year, make, model, vin, plate, mileage, engine, color, notes)
                          VALUES(?,?,?,?,?,?,?,?,?,?)""",
                       (cid, r["year"], r["make"], r["model"], r["vin"].upper(), r["plate"], r["mileage"],
                        r["engine"], r["color"], r["notes"]))
            db.commit()
            self.show_customer()

    def edit_vehicle(self):
        vid = selected_id(self.veh_tree)
        if not vid:
            return
        v = dict(db.execute("SELECT * FROM vehicles WHERE id=?", (vid,)).fetchone())
        r = ask_form(self.root, "Edit Vehicle", VEHICLE_FIELDS, v)
        if r:
            db.execute("""UPDATE vehicles SET year=?, make=?, model=?, vin=?, plate=?, mileage=?, engine=?,
                          color=?, notes=? WHERE id=?""",
                       (r["year"], r["make"], r["model"], r["vin"].upper(), r["plate"], r["mileage"],
                        r["engine"], r["color"], r["notes"], vid))
            db.commit()
            self.show_customer()

    def delete_vehicle(self):
        vid = selected_id(self.veh_tree)
        if vid and messagebox.askyesno("Delete", "Delete this vehicle? (Past invoices are kept.)"):
            db.execute("DELETE FROM scan_files WHERE scan_id IN (SELECT id FROM scans WHERE vehicle_id=?)", (vid,))
            db.execute("DELETE FROM scans WHERE vehicle_id=?", (vid,))
            db.execute("DELETE FROM vehicles WHERE id=?", (vid,))
            db.commit()
            self.show_customer()

    def invoice_for_customer(self):
        cid = selected_id(self.cust_tree)
        if not cid:
            messagebox.showinfo("Invoice", "Select a customer first.")
            return
        InvoiceEditor(self, customer_id=cid)

    def open_hist_invoice(self):
        iid = selected_id(self.hist_tree)
        if iid:
            InvoiceEditor(self, invoice_id=iid)

    # ======================= Invoices tab
    def build_invoices(self):
        tab = self.add_page("invoices", "Invoices", "Create, print and track payments")
        frame, self.inv_tree = make_tree(tab, [("number", "Invoice #", 90), ("date", "Date", 90),
                                               ("cust", "Customer", 200), ("veh", "Vehicle", 220),
                                               ("total", "Total", 90), ("status", "Status", 80)], height=20)
        frame.pack(fill="both", expand=True)
        self.inv_tree.bind("<Double-1>", lambda e: self.edit_invoice())
        bf = ttk.Frame(tab)
        bf.pack(anchor="w", pady=6)
        for text, cmd in [("New Invoice", self.new_invoice), ("Edit", self.edit_invoice),
                          ("Preview / Print", self.print_invoice), ("Mark Paid", self.mark_paid),
                          ("Delete", self.delete_invoice)]:
            Btn(bf, text=text, command=cmd).pack(side="left", padx=2)

    def load_invoices(self):
        self.inv_tree.delete(*self.inv_tree.get_children())
        for i in db.execute("""SELECT i.*, c.name AS cname, v.year, v.make, v.model FROM invoices i
                               LEFT JOIN customers c ON c.id=i.customer_id
                               LEFT JOIN vehicles v ON v.id=i.vehicle_id ORDER BY i.id DESC"""):
            self.inv_tree.insert("", "end", iid=str(i["id"]), tags=((i["status"] or "").lower(),),
                                 values=(i["number"], i["date"], i["cname"] or "",
                                         vehicle_label(i) if i["make"] or i["model"] else "",
                                         money(invoice_total(i["id"])), i["status"]))

    def new_invoice(self):
        if not db.execute("SELECT 1 FROM customers").fetchone():
            messagebox.showinfo("Invoice", "Add a customer first.")
            return
        InvoiceEditor(self, customer_id=selected_id(self.cust_tree))

    def edit_invoice(self):
        iid = selected_id(self.inv_tree)
        if iid:
            InvoiceEditor(self, invoice_id=iid)

    def print_invoice(self):
        iid = selected_id(self.inv_tree)
        if iid:
            preview_invoice(iid)

    def mark_paid(self):
        iid = selected_id(self.inv_tree)
        if iid:
            db.execute("UPDATE invoices SET status='Paid' WHERE id=?", (iid,))
            db.commit()
            self.refresh_all()

    def delete_invoice(self):
        iid = selected_id(self.inv_tree)
        if iid and messagebox.askyesno("Delete", "Delete this invoice?"):
            db.execute("DELETE FROM invoice_items WHERE invoice_id=?", (iid,))
            db.execute("DELETE FROM invoices WHERE id=?", (iid,))
            db.commit()
            self.refresh_all()

    # ======================= Parts & Labor catalog tab
    def build_catalog(self):
        tab = self.add_page("catalog", "Parts & Labor", "Your saved parts and labor jobs")
        ttk.Label(tab, text="Save commonly used parts and labor jobs here, then add them to invoices with one click.", foreground=MUTED).pack(anchor="w")
        frame, self.cat_tree = make_tree(tab, [("kind", "Type", 60), ("desc", "Description", 300),
                                               ("pn", "Part #", 120), ("store", "Store", 140),
                                               ("cost", "My Cost", 80), ("price", "Price / Rate", 90)], height=20)
        frame.pack(fill="both", expand=True, pady=6)
        self.cat_tree.bind("<Double-1>", lambda e: self.edit_catalog())
        bf = ttk.Frame(tab)
        bf.pack(anchor="w")
        Btn(bf, text="Add Item", command=self.add_catalog).pack(side="left", padx=2)
        Btn(bf, text="Edit", command=self.edit_catalog).pack(side="left", padx=2)
        Btn(bf, text="Delete", command=self.delete_catalog).pack(side="left", padx=2)

    def catalog_fields(self):
        names = [""] + [r["name"] for r in db.execute("SELECT name FROM stores ORDER BY name")]
        return [("kind", "Type", "combo", ["Part", "Labor"]), ("description", "Description *"),
                ("part_number", "Part Number"), ("store", "Part Store", "combo", names),
                ("cost", "My Cost"), ("price", "Price / Rate")]

    def load_catalog(self):
        self.cat_tree.delete(*self.cat_tree.get_children())
        for r in db.execute("""SELECT c.*, s.name AS store FROM catalog c LEFT JOIN stores s ON s.id=c.store_id
                               ORDER BY c.kind, c.description"""):
            self.cat_tree.insert("", "end", iid=str(r["id"]),
                                 values=(r["kind"], r["description"], r["part_number"] or "", r["store"] or "",
                                         money(r["cost"] or 0), money(r["price"] or 0)))

    def store_id_by_name(self, name):
        r = db.execute("SELECT id FROM stores WHERE name=?", (name,)).fetchone()
        return r["id"] if r else None

    def add_catalog(self):
        r = ask_form(self.root, "Add Catalog Item", self.catalog_fields(), required=["description"])
        if r:
            db.execute("""INSERT INTO catalog(kind, description, part_number, store_id, cost, price)
                          VALUES(?,?,?,?,?,?)""",
                       (r["kind"], r["description"], r["part_number"], self.store_id_by_name(r["store"]),
                        num(r["cost"]), num(r["price"])))
            db.commit()
            self.load_catalog()

    def edit_catalog(self):
        cid = selected_id(self.cat_tree)
        if not cid:
            return
        c = dict(db.execute("""SELECT c.*, s.name AS store FROM catalog c LEFT JOIN stores s ON s.id=c.store_id
                               WHERE c.id=?""", (cid,)).fetchone())
        c["store"] = c["store"] or ""
        r = ask_form(self.root, "Edit Catalog Item", self.catalog_fields(), c, required=["description"])
        if r:
            db.execute("""UPDATE catalog SET kind=?, description=?, part_number=?, store_id=?, cost=?, price=?
                          WHERE id=?""",
                       (r["kind"], r["description"], r["part_number"], self.store_id_by_name(r["store"]),
                        num(r["cost"]), num(r["price"]), cid))
            db.commit()
            self.load_catalog()

    def delete_catalog(self):
        cid = selected_id(self.cat_tree)
        if cid and messagebox.askyesno("Delete", "Delete this catalog item?"):
            db.execute("DELETE FROM catalog WHERE id=?", (cid,))
            db.commit()
            self.load_catalog()

    # ======================= Parts stores tab
    def build_stores(self):
        tab = self.add_page("stores", "Parts Stores", "Suppliers, phone numbers and account info")
        frame, self.store_tree = make_tree(tab, [("name", "Store", 180), ("phone", "Phone", 120),
                                                 ("contact", "Contact", 130), ("account", "Account #", 100),
                                                 ("address", "Address", 260), ("website", "Website", 160)], height=12)
        frame.pack(fill="both", expand=True)
        self.store_tree.bind("<Double-1>", lambda e: self.edit_store())
        self.store_tree.bind("<<TreeviewSelect>>", lambda e: self.show_store_notes())
        self.store_notes = tk.Label(tab, anchor="w", justify="left", bg=CARD, fg=TEXT, relief="flat", padx=14, pady=10)
        self.store_notes.pack(fill="x", pady=6)
        bf = ttk.Frame(tab)
        bf.pack(anchor="w")
        Btn(bf, text="Add Store", command=self.add_store).pack(side="left", padx=2)
        Btn(bf, text="Edit", command=self.edit_store).pack(side="left", padx=2)
        Btn(bf, text="Delete", command=self.delete_store).pack(side="left", padx=2)

    def load_stores(self):
        self.store_tree.delete(*self.store_tree.get_children())
        for s in db.execute("SELECT * FROM stores ORDER BY name"):
            self.store_tree.insert("", "end", iid=str(s["id"]),
                                   values=(s["name"], s["phone"] or "", s["contact"] or "", s["account"] or "",
                                           (s["address"] or "").replace("\n", ", "), s["website"] or ""))
        self.show_store_notes()

    def show_store_notes(self):
        sid = selected_id(self.store_tree)
        if sid:
            s = db.execute("SELECT notes FROM stores WHERE id=?", (sid,)).fetchone()
            self.store_notes.config(text="Notes: " + (s["notes"] or ""))
        else:
            self.store_notes.config(text="Select a store to see its notes.")

    def add_store(self):
        r = ask_form(self.root, "Add Parts Store", STORE_FIELDS, required=["name"])
        if r:
            db.execute("""INSERT INTO stores(name, phone, contact, account, address, website, notes)
                          VALUES(?,?,?,?,?,?,?)""",
                       (r["name"], r["phone"], r["contact"], r["account"], r["address"], r["website"], r["notes"]))
            db.commit()
            self.load_stores()

    def edit_store(self):
        sid = selected_id(self.store_tree)
        if not sid:
            return
        s = dict(db.execute("SELECT * FROM stores WHERE id=?", (sid,)).fetchone())
        r = ask_form(self.root, "Edit Parts Store", STORE_FIELDS, s, required=["name"])
        if r:
            db.execute("""UPDATE stores SET name=?, phone=?, contact=?, account=?, address=?, website=?, notes=?
                          WHERE id=?""",
                       (r["name"], r["phone"], r["contact"], r["account"], r["address"], r["website"],
                        r["notes"], sid))
            db.commit()
            self.refresh_all()

    def delete_store(self):
        sid = selected_id(self.store_tree)
        if sid and messagebox.askyesno("Delete", "Delete this store?"):
            db.execute("UPDATE catalog SET store_id=NULL WHERE store_id=?", (sid,))
            db.execute("DELETE FROM stores WHERE id=?", (sid,))
            db.commit()
            self.refresh_all()

    # ======================= Settings tab
    def build_settings(self):
        tab = self.add_page("settings", "Shop Settings", "Your business info and defaults")
        ttk.Label(tab, text="These appear on your invoices.", foreground=MUTED).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))
        self.set_widgets = {}
        fields = [("shop_name", "Shop Name"), ("shop_address", "Address"), ("shop_phone", "Phone"),
                  ("shop_email", "Email"), ("tax_rate", "Default Tax Rate (%)"),
                  ("tax_labor", "Charge Tax on Labor?"), ("labor_rate", "Default Labor Rate ($/hr)"),
                  ("footer", "Invoice Footer Message")]
        for r, (key, label) in enumerate(fields, start=1):
            ttk.Label(tab, text=label).grid(row=r, column=0, sticky="e", padx=(0, 8), pady=4)
            if key == "tax_labor":
                w = ttk.Combobox(tab, values=["Yes", "No"], state="readonly", width=10)
                w.set(get_setting(key))
            else:
                w = ttk.Entry(tab, width=50)
                w.insert(0, get_setting(key))
            w.grid(row=r, column=1, sticky="w")
            self.set_widgets[key] = w
        Btn(tab, text="Save Settings", command=self.save_settings).grid(
            row=len(fields) + 1, column=1, sticky="w", pady=12)
        ttk.Label(tab, text=f"Data file: {DB_PATH}\n(Back it up by copying this file.)").grid(
            row=len(fields) + 2, column=0, columnspan=2, sticky="w")
        ttk.Label(tab, text=f"Version {APP_VERSION}", foreground=MUTED).grid(
            row=len(fields) + 3, column=0, columnspan=2, sticky="w", pady=(14, 4))
        Btn(tab, text="Check for Updates", command=self.check_updates).grid(
            row=len(fields) + 4, column=0, columnspan=2, sticky="w")

    def check_updates(self):
        import urllib.request
        if "YOUR-USERNAME" in GITHUB_REPO:
            messagebox.showinfo("Updates", "Update checking isn't set up in this copy of the program.")
            return
        try:
            req = urllib.request.Request(f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest",
                                         headers={"User-Agent": "MechanicShopManager"})
            with urllib.request.urlopen(req, timeout=8) as r:
                data = json.loads(r.read().decode("utf-8"))
        except Exception as e:
            messagebox.showwarning("Updates", f"Couldn't check for updates.\nCheck your internet connection.\n\n{e}")
            return
        parse = lambda v: tuple((list(map(int, re.findall(r"\d+", v))) + [0, 0, 0, 0])[:4])
        latest = (data.get("tag_name") or "").lstrip("vV")
        if latest and parse(latest) > parse(APP_VERSION):
            if messagebox.askyesno("Update available",
                                   f"Version {latest} is available (you have {APP_VERSION}).\n\n"
                                   "Open the download page?"):
                webbrowser.open(data.get("html_url") or f"https://github.com/{GITHUB_REPO}/releases/latest")
        else:
            messagebox.showinfo("Updates", f"You're up to date (version {APP_VERSION}).")

    def save_settings(self):
        for key, w in self.set_widgets.items():
            set_setting(key, w.get().strip())
        db.commit()
        self.brand.config(text=get_setting("shop_name"))
        messagebox.showinfo("Saved", "Settings saved.")


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
