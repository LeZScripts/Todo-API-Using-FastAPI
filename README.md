# 📝 Todo API & Dashboard Using FastAPI

A fast, lightweight, and modern Todo application built with **FastAPI** on the backend and a clean, responsive single-page web dashboard on the frontend.

---

## ✨ Features

- **⚡ High-Performance REST API**: Built using [FastAPI](https://fastapi.tiangolo.com/) with asynchronous endpoint support and data validation via Pydantic.
- **🎨 Interactive Web Dashboard**:
  - **Live Task Management**: Add, update, toggle completion, and delete tasks.
  - **Live Progress & Stats**: Instant counters for Total, Pending, and Completed tasks with a visual progress bar.
  - **Search & Filters**: Search by title or displayed task number, or filter by All, Pending, or Completed. Task numbers follow their position in the full list.
  - **Inline Editing**: Quickly rename tasks or edit completion status via a clean modal interface.
  - **Toast Notifications**: Smooth visual feedback for all user actions.
  - **Responsive Design**: Beautiful typography, fluid transitions, and mobile-friendly layout.
- **📖 Auto-Generated Documentation**: Instant Swagger UI (`/docs`) and ReDoc (`/redoc`) API explorers.
- **Private task lists**: Create an account and sign in. FastAPI uses a session cookie and checks the signed-in account on every task request.

---

## 📁 Project Structure

```text
Todo API Using FastAPI/
├── main.py              # FastAPI application, data models, and REST endpoints
├── static/
│   ├── index.html       # Web dashboard markup
│   ├── style.css        # Responsive CSS styling and design system
│   └── app.js           # Frontend state management & fetch API calls
├── requirements.txt     # Python dependencies
├── .gitignore           # Git ignore configurations
└── README.md            # Project documentation
```

---

## 🚀 Getting Started

### 1. Prerequisites

Ensure you have **Python 3.8+** installed on your system.

### 2. Clone and Setup Environment

```bash
# Clone the repository (if applicable) or navigate to project directory
cd "Todo API Using FastAPI"

# Create a virtual environment
python3 -m venv venv

# Activate the virtual environment
# On Linux/macOS:
source venv/bin/activate
# On Windows:
# venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the Server

Start the development server with auto-reload:

```bash
uvicorn main:app --reload
```

The application will be running at:
- **Web Dashboard**: [http://127.0.0.1:8000](http://127.0.0.1:8000)
- **Interactive Swagger Docs**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **Alternative ReDoc**: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

---

## 📡 API Reference

| Method | Endpoint | Description | Request Body Example |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | Serves the web frontend dashboard | _None_ |
| `GET` | `/todos` | Retrieve all todo items | _None_ |
| `GET` | `/todos/{todo_id}` | Retrieve a specific todo item by ID | _None_ |
| `POST` | `/todos` | Create a new todo item | `{"title": "Buy groceries", "completed": false}` |
| `PUT` | `/todos/{todo_id}` | Update an existing todo item | `{"title": "Buy groceries and cook", "completed": true}` |
| `DELETE` | `/todos/{todo_id}` | Delete a todo item by ID | _None_ |

Task IDs are assigned by SQLite. The dashboard displays the task’s position in your list.

Existing tasks created before accounts were introduced remain in SQLite without an owner and are hidden from every account. New tasks are visible only to their creator.

---

## Try the API with an account

Register once and save the session cookie. On later visits, use `/auth/login` with the same credentials.

```bash
curl -c todo-cookies.txt -X POST http://127.0.0.1:8000/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"username":"demo_user","password":"a-local-demo-password"}'

curl -b todo-cookies.txt -X POST http://127.0.0.1:8000/todos \
  -H 'Content-Type: application/json' \
  -d '{"title":"Complete FastAPI project"}'

curl -b todo-cookies.txt http://127.0.0.1:8000/todos
```

The session cookie grants access to your account. Keep the cookie file local. On a hosted service, the SQLite database must be on persistent storage if accounts and tasks need to survive redeployment.

---

## 🛠️ Tech Stack

- **Backend**: [FastAPI](https://fastapi.tiangolo.com/), [Pydantic](https://docs.pydantic.dev/), [Starlette](https://www.starlette.io/), [Uvicorn](https://www.uvicorn.org/)
- **Frontend**: HTML5, Modern CSS3 (CSS Variables, Flexbox/Grid), Vanilla JavaScript (ES6+ Fetch API)
- **Docs**: Swagger UI / OpenAPI 3.0
# Todo-API-Using-FastAPI
