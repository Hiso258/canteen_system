"""
Database connection helper — SQL Server via pyodbc.

Supports Windows Auth (default) and SQL Auth (after login).
"""

import pyodbc

SERVER = "localhost\\SQLEXPRESS"  # e.g. "DESKTOP-XYZ\\SQLEXPRESS"
DATABASE = "CANTEEN"
DRIVER = "{ODBC Driver 17 for SQL Server}"

_conn_str: str | None = None
_auth_mode: str = "windows"  # "windows" | "sql"
_login_user: str | None = None
_login_role: str | None = None  # "admin" | "cashier" | "staff"


def _windows_conn_str() -> str:
    return (
        f"DRIVER={DRIVER};"
        f"SERVER={SERVER};"
        f"DATABASE={DATABASE};"
        "Trusted_Connection=yes;"
    )


def _sql_conn_str(uid: str, pwd: str) -> str:
    return (
        f"DRIVER={DRIVER};"
        f"SERVER={SERVER};"
        f"DATABASE={DATABASE};"
        f"UID={uid};"
        f"PWD={pwd};"
    )


def _ensure_conn_str() -> str:
    global _conn_str
    if _conn_str is None:
        _conn_str = _windows_conn_str()
    return _conn_str


def get_auth_context() -> dict:
    return {"mode": _auth_mode, "user": _login_user, "role": _login_role}


def logout():
    """Reset connection back to default Windows Auth."""
    global _conn_str, _auth_mode, _login_user, _login_role
    _conn_str = None
    _auth_mode = "windows"
    _login_user = None
    _login_role = None


def login_as(username: str, password: str) -> str:
    """
    Switch connection mode to SQL Auth.

    Returns normalized role: "admin" | "cashier" | "staff". Raises on failure.
    """
    global _conn_str, _auth_mode, _login_user, _login_role

    test_conn_str = _sql_conn_str(username, password)
    with pyodbc.connect(test_conn_str) as conn:
        cur = conn.cursor()

        def is_member(role_name: str) -> bool:
            cur.execute("SELECT IS_ROLEMEMBER(?)", (role_name,))
            row = cur.fetchone()
            if row is not None:
                return bool(row[0])
            else:
                return False

        if is_member("db_owner"):
            role = "admin"
        elif is_member("CashierRole"):
            role = "cashier"
        elif is_member("StaffRole"):
            role = "staff"
        else:
            u = username.lower()
            if "admin" in u:
                role = "admin"
            elif "cashier" in u:
                role = "cashier"
            else:
                role = "staff"

    _conn_str = test_conn_str
    _auth_mode = "sql"
    _login_user = username
    _login_role = role
    return role


def get_connection():
    return pyodbc.connect(_ensure_conn_str())


def fetch_all(sql: str, params: tuple = ()):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        cols = [c[0] for c in cur.description]
        rows = cur.fetchall()
    return cols, rows


def fetch_one(sql: str, params: tuple = ()):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        cols = [c[0] for c in cur.description]
        row = cur.fetchone()
    return cols, row


def execute(sql: str, params: tuple = ()):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        conn.commit()


def execute_proc(proc: str, params: tuple = ()):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(f"EXEC {proc} " + ",".join(["?" for _ in params]), params)
        conn.commit()
