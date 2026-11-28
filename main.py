import os

from contextlib import asynccontextmanager
from dotenv import load_dotenv

from fastapi import (
    FastAPI,
    Request,
    Form,
    HTTPException
)

from pydantic import BaseModel

from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from starlette.middleware.sessions import SessionMiddleware

from db import (
    init_db,
    connect,
    verify_password,
    create_work_order,
    list_work_orders,
    update_work_order,
    get_by_token
)

load_dotenv()


# =====================================
# Application lifecycle
# =====================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="FixFlow",
    lifespan=lifespan
)


# =====================================
# Session configuration
# =====================================

session_secret = os.getenv("SESSION_SECRET")

if not session_secret:
    raise RuntimeError(
        "SESSION_SECRET environment variable is missing"
    )

app.add_middleware(
    SessionMiddleware,
    secret_key=session_secret,
    same_site="lax",
    https_only=True
)


# =====================================
# Static files and templates
# =====================================

app.mount(
    "/static",
    StaticFiles(directory="static"),
    name="static"
)

templates = Jinja2Templates(
    directory="templates"
)


# =====================================
# Health check
# =====================================

@app.get("/health")
def health():
    return {
        "status": "running",
        "application": "FixFlow"
    }


# =====================================
# Database diagnostic
# =====================================

@app.get("/api/debug/database")
def debug_database():

    with connect() as con:

        result = con.execute(
            """
            SELECT
                COUNT(*) AS total,
                MIN(id) AS first_id,
                MAX(id) AS last_id
            FROM work_orders
            """
        ).fetchone()

    return {
        "database": "PostgreSQL",
        "total_work_orders": result["total"],
        "first_work_order_id": result["first_id"],
        "last_work_order_id": result["last_id"]
    }


# =====================================
# Authentication
# =====================================

@app.get("/login")
def login_page(request: Request):

    return templates.TemplateResponse(
        "login.html",
        {
            "request": request,
            "error": None
        }
    )


@app.post("/login")
def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...)
):

    with connect() as con:

        user = con.execute(
            """
            SELECT *
            FROM admins
            WHERE username = %s
            """,
            (username,)
        ).fetchone()

    if not user or not verify_password(
        password,
        user["password_hash"]
    ):

        return templates.TemplateResponse(
            "login.html",
            {
                "request": request,
                "error": "Invalid credentials"
            },
            status_code=401
        )

    request.session["user"] = username

    return RedirectResponse(
        "/",
        status_code=303
    )


@app.post("/logout")
def logout(request: Request):

    request.session.clear()

    return RedirectResponse(
        "/login",
        status_code=303
    )


# =====================================
# Dashboard
# =====================================

@app.get("/")
def dashboard(
    request: Request,
    status: str = ""
):

    if not request.session.get("user"):

        return RedirectResponse(
            "/login",
            status_code=303
        )

    orders = list_work_orders(
        status or None,
        200
    )

    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "orders": orders,
            "user": request.session["user"],
            "status": status,
            "base_url": os.getenv("BASE_URL", "")
        }
    )


# =====================================
# Create work order through dashboard
# =====================================

@app.post("/orders")
def create_order_ui(
    request: Request,
    property_name: str = Form(...),
    unit: str = Form(""),
    title: str = Form(...),
    description: str = Form(...),
    requester: str = Form(""),
    priority: str = Form("Medium"),
    assignee: str = Form(""),
    due_date: str = Form("")
):

    if not request.session.get("user"):
        raise HTTPException(status_code=401)

    create_work_order({
        "property_name": property_name,
        "unit": unit,
        "title": title,
        "description": description,
        "requester": requester,
        "priority": priority,
        "assignee": assignee,
        "due_date": due_date
    })

    return RedirectResponse(
        "/",
        status_code=303
    )


# =====================================
# Update work order through dashboard
# =====================================

@app.post("/orders/{order_id}/update")
def update_order_ui(
    request: Request,
    order_id: int,
    status: str = Form(...),
    assignee: str = Form(""),
    priority: str = Form("Medium"),
    due_date: str = Form("")
):

    if not request.session.get("user"):
        raise HTTPException(status_code=401)

    update_work_order(
        order_id,
        status=status,
        assignee=assignee,
        priority=priority,
        due_date=due_date
    )

    return RedirectResponse(
        "/",
        status_code=303
    )


# =====================================
# Public work-order tracking
# =====================================

@app.get("/track/{token}")
def track(
    request: Request,
    token: str
):

    order = get_by_token(token)

    if not order:

        raise HTTPException(
            status_code=404,
            detail="Tracking link not found"
        )

    return templates.TemplateResponse(
        "track.html",
        {
            "request": request,
            "order": order
        }
    )


# =====================================
# MCP API request models
# =====================================

class WorkOrderCreate(BaseModel):

    property_name: str
    title: str
    description: str

    unit: str = ""
    requester: str = ""
    priority: str = "Medium"
    assignee: str = ""
    due_date: str = ""


class WorkOrderUpdate(BaseModel):

    status: str | None = None
    assignee: str | None = None
    priority: str | None = None
    due_date: str | None = None
    title: str | None = None
    description: str | None = None
    requester: str | None = None
    property_name: str | None = None
    unit: str | None = None


# =====================================
# MCP API: Create work order
# =====================================

@app.post("/api/work-orders")
def api_create_work_order(data: WorkOrderCreate):

    try:

        return create_work_order(
            data.model_dump()
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# =====================================
# MCP API: List work orders
# =====================================

@app.get("/api/work-orders")
def api_list_work_orders(
    status: str = "",
    limit: int = 50
):

    return list_work_orders(
        status or None,
        limit
    )


# =====================================
# MCP API: Update work order
# =====================================

@app.patch("/api/work-orders/{order_id}")
def api_update_work_order(
    order_id: int,
    data: WorkOrderUpdate
):

    try:

        fields = data.model_dump(
            exclude_unset=True
        )

        return update_work_order(
            order_id,
            **fields
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )