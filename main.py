import os

from contextlib import asynccontextmanager
from dotenv import load_dotenv

from fastapi import (
    FastAPI,
    Request,
    Form,
    HTTPException
)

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


@asynccontextmanager
async def lifespan(app: FastAPI):

    init_db()

    yield


app = FastAPI(
    title="FixFlow",
    lifespan=lifespan
)


app.add_middleware(
    SessionMiddleware,
    secret_key=os.getenv("SESSION_SECRET"),
    same_site="lax"
)


app.mount(
    "/static",
    StaticFiles(directory="static"),
    name="static"
)


templates = Jinja2Templates(
    directory="templates"
)


@app.get("/health")
def health():

    return {
        "status": "running",
        "application": "FixFlow"
    }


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
            "SELECT * FROM admins WHERE username=?",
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


@app.get("/")
def dashboard(request: Request, status: str = ""):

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
            "base_url": os.getenv("BASE_URL")
        }
    )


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