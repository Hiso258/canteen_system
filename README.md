# 🍴 Canteen Management System
**Python + SQL Server | Company / Office Canteen**

---

## Project Structure
```
canteen_system/
├── main.py                  # Entry point — run this
├── requirements.txt
├── db/
│   └── schema.sql           # Full SQL Server schema
├── utils/
│   ├── db.py                # Connection & query helpers
│   └── ui_helpers.py        # Shared widgets & theme
└── ui/
    ├── employee_ui.py        # Employee CRUD + Filter
    ├── category_ui.py        # Category CRUD + JOIN count
    ├── food_ui.py            # Food CRUD + vw_FoodWithCategory view
    ├── order_ui.py           # Order management + SUM totals
    ├── payment_ui.py         # Payment + Trigger-based balance deduction
    ├── inventory_ui.py       # Inventory + low-stock alerts
    └── admin_ui.py           # Admin dashboard + vw_AdminDashboard
```

---

## Setup Instructions

### 1. Install SQL Server
- SQL Server 2019+ or SQL Server Express (free)
- Install **ODBC Driver 17 for SQL Server**

### 2. Create the database
Open SQL Server Management Studio (SSMS) and run:
```
db/schema.sql
```
This creates:
- All tables (Employee, Category, Food, Inventory, Order, OrderDetail, Payment)
- 3 Triggers (auto-payment, balance deduction, total recalculation)
- 4 Views (food+category JOIN, order summary SUM, payment detail, admin dashboard)
- 4 Stored Procedures (PlaceOrder, AddOrderDetail, ProcessPayment, TopUpBalance)
- Sample data (4 categories, 5 employees, 10 food items, 7 inventory items)

### 3. Configure connection
Edit `utils/db.py`:
```python
SERVER   = "localhost"          # or "DESKTOP-XYZ\\SQLEXPRESS"
DATABASE = "CanteenDB"
```
Using SQL authentication? Uncomment and fill the UID/PWD section.

### 4. Install Python dependencies
```bash
pip install pyodbc
```
Python 3.8+ required. Tkinter is included with standard Python.

### 5. Run the app
```bash
python main.py
```

---

## SQL Concepts Used (per module)

| Module       | SQL Feature             |
|--------------|-------------------------|
| Employee     | CRUD + filter (WHERE)   |
| Category     | CRUD + JOIN (food count)|
| Food         | vw_FoodWithCategory VIEW|
| Order        | vw_OrderSummary (SUM)   |
| Payment      | TRIGGER (balance deduct)|
| Inventory    | CRUD + CASE expression  |
| Admin        | vw_AdminDashboard (tổng)|

---

## Features

- **Dashboard** — live KPIs: employees, food count, today's orders & revenue, low stock alert
- **Employee** — full CRUD, department filter, balance top-up
- **Category** — CRUD with food count per category (LEFT JOIN)
- **Food/Menu** — CRUD using `vw_FoodWithCategory` view, filter by category/availability
- **Orders** — place new orders with cart, view detail, cancel
- **Payments** — process payment via balance/cash/transfer, trigger auto-deducts balance
- **Inventory** — ingredient tracking, restock, low-stock highlighting
- **Reports** — daily report, monthly report, top-selling food ranking
