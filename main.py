import sqlite3
import time
from contextlib import asynccontextmanager, closing, contextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, field_validator

from auth import Credentials, SESSION_COOKIE, authenticate, register_user, set_session, token_hash

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
DB_PATH = BASE_DIR / "todos.db"


@contextmanager
def database():
    with closing(sqlite3.connect(DB_PATH)) as conn, conn:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        yield conn


@asynccontextmanager
async def lifespan(app: FastAPI):
    with database() as conn:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                username TEXT NOT NULL UNIQUE,
                salt BLOB NOT NULL,
                password_hash BLOB NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                token_hash BLOB PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id),
                expires_at INTEGER NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS todos (
                ID INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                completed INTEGER NOT NULL DEFAULT 0,
                user_id INTEGER REFERENCES users(id)
            )
        """)
        columns = conn.execute("PRAGMA table_info(todos)").fetchall()
        if all(column["name"] != "user_id" for column in columns):
            conn.execute("ALTER TABLE todos ADD COLUMN user_id INTEGER REFERENCES users(id)")
        conn.execute("CREATE INDEX IF NOT EXISTS todos_by_user ON todos(user_id, ID)")
    yield


app = FastAPI(
    title="Todo API",
    description="A simple, fast, and elegant Todo API built with FastAPI.",
    version="1.0.0",
    lifespan=lifespan,
)

def current_user(request: Request):
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        with database() as conn:
            user = conn.execute(
                "SELECT users.id, users.username FROM sessions "
                "JOIN users ON users.id = sessions.user_id "
                "WHERE sessions.token_hash = ? AND sessions.expires_at > ?",
                (token_hash(token), int(time.time())),
            ).fetchone()
        if user is not None:
            return user
    raise HTTPException(401, "Sign in to access your tasks")


@app.post("/auth/register", status_code=201)
def register(credentials: Credentials, request: Request, response: Response):
    with database() as conn:
        user_id = register_user(conn, credentials)
        set_session(conn, user_id, request, response)
    return {"username": credentials.username}


@app.post("/auth/login")
def login(credentials: Credentials, request: Request, response: Response):
    with database() as conn:
        user_id = authenticate(conn, credentials)
        set_session(conn, user_id, request, response)
    return {"username": credentials.username}


@app.get("/auth/me")
def get_account(user=Depends(current_user)):
    return {"username": user["username"]}


@app.post("/auth/logout", status_code=204)
def logout(request: Request):
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        with database() as conn:
            conn.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash(token),))
    response = Response(status_code=204)
    response.delete_cookie(SESSION_COOKIE, httponly=True, samesite="strict")
    return response


@app.exception_handler(RequestValidationError)
async def handle_validation_error(request: Request, exc: RequestValidationError):
    if request.url.path in {"/auth/register", "/auth/login"}:
        return JSONResponse(status_code=422, content={"detail": "Invalid username or password format"})
    return await request_validation_exception_handler(request, exc)


@app.middleware("http")
async def disable_private_response_caching(request: Request, call_next):
    response = await call_next(request)
    if request.url.path.startswith(("/auth/", "/todos")):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/", response_class=FileResponse)
def serve_frontend():
    return FileResponse(STATIC_DIR / "index.html")


class TodoInput(BaseModel):
    title: str
    completed: bool = False

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        cleaned_title = value.strip()

        if not cleaned_title:
            raise ValueError("Title cannot be blank")

        return cleaned_title

def serialize_todo(row):
    return {
        "ID": row["ID"],
        "title": row["title"],
        "completed": bool(row["completed"]),
    }

@app.post("/todos", status_code=status.HTTP_201_CREATED)
def create_todo(todo: TodoInput, user=Depends(current_user)):
    with database() as conn:
        result = conn.execute(
            "INSERT INTO todos (title, completed, user_id) VALUES (?, ?, ?)",
            (todo.title, todo.completed, user["id"]),
        )
        todo_id = result.lastrowid

    return {
        "message": "Todo added successfully",
        "data": {"ID": todo_id, **todo.model_dump()},
    }


@app.get("/todos")
def get_todos(user=Depends(current_user)):
    with database() as conn:
        rows = conn.execute(
            "SELECT * FROM todos WHERE user_id = ? ORDER BY ID", (user["id"],)
        ).fetchall()

    return [serialize_todo(row) for row in rows]


@app.get("/todos/{todo_id}")
def get_todo(todo_id: int, user=Depends(current_user)):
    with database() as conn:
        row = conn.execute(
            "SELECT * FROM todos WHERE ID = ? AND user_id = ?", (todo_id, user["id"])
        ).fetchone()

    if row is None:
        raise HTTPException(status_code=404, detail="Todo not found")
    return serialize_todo(row)


@app.put("/todos/{todo_id}")
def update_todo(todo_id: int, todo: TodoInput, user=Depends(current_user)):
    with database() as conn:
        result = conn.execute(
            "UPDATE todos SET title = ?, completed = ? WHERE ID = ? AND user_id = ?",
            (todo.title, todo.completed, todo_id, user["id"]),
        )
        if result.rowcount == 0:
            raise HTTPException(status_code=404, detail="Todo not found")

    return {
        "Message": "Todo updated successfully",
        "data": {"ID": todo_id, **todo.model_dump()},
    }


@app.delete("/todos/{todo_id}")
def delete_todo(todo_id: int, user=Depends(current_user)):
    with database() as conn:
        result = conn.execute(
            "DELETE FROM todos WHERE ID = ? AND user_id = ?", (todo_id, user["id"])
        )
        if result.rowcount == 0:
            raise HTTPException(status_code=404, detail="Todo not found")

    return {"Message": "Data Deleted"}


if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
