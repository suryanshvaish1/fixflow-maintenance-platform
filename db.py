import os
import hashlib
import secrets

import psycopg

from psycopg.rows import dict_row
from dotenv import load_dotenv

load_dotenv()


# =====================================
# Database connection
# =====================================

DATABASE_URL = os.getenv("DATABASE_URL")


def connect():

    if not DATABASE_URL:
        raise RuntimeError(
            "DATABASE_URL is not configured."
        )

    return psycopg.connect(
        DATABASE_URL,
        row_factory=dict_row
    )


# =====================================
# Password security
# =====================================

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


# =====================================
# Initialize database
# =====================================

def init_db():

    with connect() as con:

        con.execute("""
            CREATE TABLE IF NOT EXISTS admins (
                username TEXT PRIMARY KEY,
                password_hash TEXT NOT NULL
            )
        """)

        con.execute("""
            CREATE TABLE IF NOT EXISTS work_orders (
                id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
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
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        username = os.getenv(
            "ADMIN_USERNAME",
            "admin"
        )

        password = os.getenv(
            "ADMIN_PASSWORD",
            "ChangeThisImmediately"
        )

        existing = con.execute(
            """
            SELECT 1 FROM admins
            WHERE username = %s
            """,
            (username,)
        ).fetchone()

        if not existing:

            con.execute(
                """
                INSERT INTO admins
                (username, password_hash)
                VALUES (%s, %s)
                """,
                (
                    username,
                    hash_password(password)
                )
            )


# =====================================
# Create work order
# =====================================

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

        order = con.execute(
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
            VALUES (
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s
            )
            RETURNING *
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
        ).fetchone()

        return order


# =====================================
# List work orders
# =====================================

def list_work_orders(status=None, limit=50):

    limit = max(1, min(int(limit), 200))

    with connect() as con:

        if status:

            rows = con.execute(
                """
                SELECT * FROM work_orders
                WHERE status = %s
                ORDER BY created_at DESC
                LIMIT %s
                """,
                (status, limit)
            ).fetchall()

        else:

            rows = con.execute(
                """
                SELECT * FROM work_orders
                ORDER BY created_at DESC
                LIMIT %s
                """,
                (limit,)
            ).fetchall()

        return rows


# =====================================
# Update work order
# =====================================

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

        raise ValueError(
            "No fields to update"
        )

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
        f"{key} = %s" for key in updates
    )

    values = list(updates.values())

    with connect() as con:

        updated = con.execute(
            f"""
            UPDATE work_orders
            SET {columns},
                updated_at = CURRENT_TIMESTAMP
            WHERE id = %s
            RETURNING *
            """,
            (*values, order_id)
        ).fetchone()

        if not updated:

            raise ValueError(
                "Work order not found"
            )

        return updated


# =====================================
# Get work order by tracking token
# =====================================

def get_by_token(token):

    with connect() as con:

        row = con.execute(
            """
            SELECT *
            FROM work_orders
            WHERE public_token = %s
            """,
            (token,)
        ).fetchone()

        return row