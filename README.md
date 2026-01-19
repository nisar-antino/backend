# Task Management API

A robust, asynchronous Task Management API built with **FastAPI**, **PostgreSQL**, and **SQLAlchemy**. This system features JWT-based authentication, Role-Based Access Control (Admins vs Users), rate limiting, and comprehensive task management features.

---

## 🚀 Quick Start Guide

### 1. Prerequisites
*   **Python 3.10+**: Verify found with `python --version`.
*   **PostgreSQL**: Ensure your Postgres server is running and you have a user credentials ready (default: `postgres`/`password`).

### 2. Installation
1.  **Clone/Open Project**: Open your terminal in the project directory.
2.  **Create Environment**:
    ```powershell
    python -m venv venv
    .\venv\Scripts\activate
    ```
3.  **Install Dependencies**:
    ```powershell
    pip install -r requirements.txt
    ```

### 3. Database Setup
1.  Open your SQL Shell (psql) or pgAdmin.
2.  Create the database: `CREATE DATABASE taskdb;`
3.  Update the **`.env`** file in the project root with your credentials:
    ```env
    DATABASE_URL=postgresql+asyncpg://YOUR_USER:YOUR_PASSWORD@localhost/taskdb
    SECRET_KEY=your_super_secret_key
    ```

### 4. Run the Server
Start the application with live reload enabled:
```powershell
uvicorn app.main:app --reload
```
The API will be available at **http://localhost:8000**.

---

## 🧪 Testing the API

### Option A: Automated Test Suite
We have included a comprehensive test script that verifies all functionality (Auth, Tasks, Admin).
1.  Ensure the server is running.
2.  Run the test suite:
    ```powershell
    python test_api_suite.py
    ```
3.  Check the terminal output for ✅ SUCCESS messages.

### Option B: Manual Testing (Swagger UI)
FastAPI provides an interactive documentation interface.

1.  **Open Docs**: Go to [http://localhost:8000/docs](http://localhost:8000/docs).
2.  **Authentication (Crucial Step)**:
    *   Use the `POST /auth/login` endpoint to get an `access_token` (register a user first if needed).
    *   Copy the token.
    *   Click the **Authorize** button (top right).
    *   Type `Bearer YOUR_TOKEN_HERE` and click Authorize.
3.  **Create & Manage Tasks**:
    *   Use `POST /tasks/` to create a task. Note the `id` returned in the response.
    *   Use `GET /tasks/` to see your tasks.
    *   Use `GET /tasks/{task_id}` to see a specific task (replace `{task_id}` with the actual number, e.g., `2`).

---

## 🏗️ Project Architecture

### 📁 Key Directories
*   **`app/main.py`**: Application entry point and configuration.
*   **`app/routers/`**: API endpoints (Auth, Tasks, Admin).
*   **`app/models/`**: Database tables (User, Task).
*   **`app/schemas/`**: Pydantic models for data validation.
*   **`app/core/`**: Security (JWT), Config, and Rate Limiter.
*   **`app/db/`**: Database connection logic.

### 🔑 Key Features
*   **Security**: Argon2 password hashing and JWT access tokens.
*   **RBAC**: 
    *   **Users** can only manage their own tasks.
    *   **Admins** can view/manage all users and tasks.
*   **Rate Limiting**: Protects against abuse (100 requests / 15 mins).
*   **Async/Await**: High-performance non-blocking database operations.

---

### ❓ Troubleshooting
*   **"Internal Server Error" on Task Create**: Ensure you are not sending `assignee_id: 0`. The API handles this now, but valid IDs or `null` are preferred.
*   **"Unauthorized"**: Make sure you clicked the **Authorize** button in Swagger and entered your token with the `Bearer ` prefix.
*   **Database Connection Failed**: Double-check your username/password in the `.env` file and ensure the `taskdb` database exists.
