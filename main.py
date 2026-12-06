import sqlite3
from contextlib import asynccontextmanager, closing, contextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, field_validator

from fastapi import FastAPI, HTTPException, status



BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
DB_PATH = BASE_DIR / "todos.db"


@contextmanager
def database():
    with closing(sqlite3.connect(DB_PATH)) as conn, conn:
        conn.row_factory = sqlite3.Row
        yield conn


@asynccontextmanager
async def lifespan(app: FastAPI):
    with database() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS todos (
                ID INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                completed INTEGER NOT NULL DEFAULT 0
            )
        """)
    yield


app = FastAPI(
    title="Todo API",
    description="A simple, fast, and elegant Todo API built with FastAPI.",
    version="1.0.0",
    lifespan=lifespan,
)

# Enable CORS for cross-origin requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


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
def create_todo(todo: TodoInput):
    with database() as conn:
        result = conn.execute(
            "INSERT INTO todos (title, completed) VALUES (?, ?)",
            (todo.title, todo.completed),
        )
        todo_id = result.lastrowid

    return {
        "message": "Todo added successfully",
        "data": {"ID": todo_id, **todo.model_dump()},
    }


@app.get("/todos")
def get_todos():
    with database() as conn:
        rows = conn.execute("SELECT * FROM todos ORDER BY ID").fetchall()

    return [serialize_todo(row) for row in rows]


@app.get("/todos/{todo_id}")
def get_todo(todo_id: int):
    with database() as conn:
        row = conn.execute(
            "SELECT * FROM todos WHERE ID = ?", (todo_id,)
        ).fetchone()

    if row is None:
        raise HTTPException(status_code=404, detail="Todo not found")
    return serialize_todo(row)


@app.put("/todos/{todo_id}")
def update_todo(todo_id: int, todo: TodoInput):
    with database() as conn:
        result = conn.execute(
            "UPDATE todos SET title = ?, completed = ? WHERE ID = ?",
            (todo.title, todo.completed, todo_id),
        )
        if result.rowcount == 0:
            raise HTTPException(status_code=404, detail="Todo not found")

    return {
        "Message": "Todo updated successfully",
        "data": {"ID": todo_id, **todo.model_dump()},
    }


@app.delete("/todos/{todo_id}")
def delete_todo(todo_id: int):
    with database() as conn:
        result = conn.execute("DELETE FROM todos WHERE ID = ?", (todo_id,))
        if result.rowcount == 0:
            raise HTTPException(status_code=404, detail="Todo not found")

    return {"Message": "Data Deleted"}


if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
