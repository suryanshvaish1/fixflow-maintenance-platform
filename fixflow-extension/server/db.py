import os
import sqlite3
import hashlib
import secrets

from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

DB_FILE = os.getenv(
    "DATABASE_FILE",
    "./data/fixflow.db"
)


def connect():

    Path(DB_FILE).parent.mkdir(
        parents=True,
        exist_ok=True
    )

    con = sqlite3.connect(DB_FILE)

    con.row_factory = sqlite3.Row

    con.execute("PRAGMA foreign_keys=ON")

    return con


def hash_password(password):

    salt = secrets.token_bytes(16)

    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt,
        310000
    )

    return salt.hex() + "$" + digest.hex()


def verify_password(password, stored):

    try:

        salt_hex, digest_hex = stored.split("$", 1)

        salt = bytes.fromhex(salt_hex)

        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode(),
            salt,
            310000
        )

        return secrets.compare_digest(
            digest.hex(),
            digest_hex
        )

    except Exception:

        return False


def init_db():

    with connect() as con:

        con.executescript("""

        CREATE TABLE IF NOT EXISTS admins (

            username TEXT PRIMARY KEY,

            password_hash TEXT NOT NULL

        );


        CREATE TABLE IF NOT EXISTS work_orders (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            property_name TEXT NOT NULL,

            unit TEXT,

            title TEXT NOT NULL,

            description TEXT NOT NULL,

            requester TEXT,

            priority TEXT DEFAULT 'Medium',

            status TEXT DEFAULT 'Open',

            assignee TEXT,

            due_date TEXT,

            public_token TEXT UNIQUE NOT NULL,

            created_at TEXT DEFAULT CURRENT_TIMESTAMP,

            updated_at TEXT DEFAULT CURRENT_TIMESTAMP

        );

        """)

        username = os.getenv("ADMIN_USERNAME", "admin")

        password = os.getenv(
            "ADMIN_PASSWORD",
            "ChangeThisImmediately"
        )

        existing = con.execute(
            "SELECT 1 FROM admins WHERE username=?",
            (username,)
        ).fetchone()

        if not existing:

            con.execute(
                """
                INSERT INTO admins
                (username, password_hash)
                VALUES (?, ?)
                """,
                (username, hash_password(password))
            )


def create_work_order(data):

    required = [
        "property_name",
        "title",
        "description"
    ]

    for field in required:

        if not str(data.get(field, "")).strip():

            raise ValueError(
                f"{field} is required"
            )

    priority = data.get("priority", "Medium")

    if priority not in [
        "Low",
        "Medium",
        "High",
        "Urgent"
    ]:

        raise ValueError("Invalid priority")

    token = secrets.token_urlsafe(18)

    with connect() as con:

        cursor = con.execute(
            """
            INSERT INTO work_orders
            (
                property_name,
                unit,
                title,
                description,
                requester,
                priority,
                status,
                assignee,
                due_date,
                public_token
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,

            (
                data["property_name"],
                data.get("unit", ""),
                data["title"],
                data["description"],
                data.get("requester", ""),
                priority,
                "Open",
                data.get("assignee", ""),
                data.get("due_date", ""),
                token
            )
        )

        order = con.execute(
            "SELECT * FROM work_orders WHERE id=?",
            (cursor.lastrowid,)
        ).fetchone()

        return dict(order)


def list_work_orders(status=None, limit=50):

    limit = max(1, min(int(limit), 200))

    with connect() as con:

        if status:

            rows = con.execute(
                """
                SELECT * FROM work_orders
                WHERE status=?
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (status, limit)
            ).fetchall()

        else:

            rows = con.execute(
                """
                SELECT * FROM work_orders
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (limit,)
            ).fetchall()

        return [dict(row) for row in rows]


def update_work_order(order_id, **fields):

    allowed = {
        "status",
        "assignee",
        "priority",
        "due_date",
        "title",
        "description",
        "requester",
        "property_name",
        "unit"
    }

    updates = {
        key: value
        for key, value in fields.items()
        if key in allowed and value is not None
    }

    if not updates:

        raise ValueError("No fields to update")

    if "status" in updates:

        if updates["status"] not in [
            "Open",
            "Scheduled",
            "In Progress",
            "Completed",
            "Cancelled"
        ]:

            raise ValueError("Invalid status")

    if "priority" in updates:

        if updates["priority"] not in [
            "Low",
            "Medium",
            "High",
            "Urgent"
        ]:

            raise ValueError("Invalid priority")

    columns = ", ".join(
        f"{key}=?" for key in updates
    )

    values = list(updates.values())

    with connect() as con:

        cursor = con.execute(
            f"""
            UPDATE work_orders
            SET {columns},
                updated_at=CURRENT_TIMESTAMP
            WHERE id=?
            """,
            (*values, order_id)
        )

        if cursor.rowcount == 0:

            raise ValueError("Work order not found")

        updated = con.execute(
            "SELECT * FROM work_orders WHERE id=?",
            (order_id,)
        ).fetchone()

        return dict(updated)


def get_by_token(token):

    with connect() as con:

        row = con.execute(
            """
            SELECT *
            FROM work_orders
            WHERE public_token=?
            """,
            (token,)
        ).fetchone()

        return dict(row) if row else None