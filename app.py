import os
import sqlite3
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory, session
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "todo.db"

app = Flask(__name__, static_folder=".")
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "change-this-dev-key")


def get_db():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    with get_db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS todos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                text TEXT NOT NULL,
                deadline TEXT,
                completed INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
            """
        )


def current_user_id():
    return session.get("user_id")


def require_auth():
    user_id = current_user_id()
    if not user_id:
        return None, (jsonify({"error": "Нужна авторизация"}), 401)
    return user_id, None


@app.route("/")
def index():
    return send_from_directory(BASE_DIR, "index.html")


@app.route("/<path:filename>")
def static_files(filename):
    return send_from_directory(BASE_DIR, filename)


@app.post("/api/register")
def register():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    if len(username) < 3 or len(password) < 4:
        return jsonify({"error": "Логин от 3 символов, пароль от 4"}), 400

    password_hash = generate_password_hash(password)
    try:
        with get_db() as conn:
            cursor = conn.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                (username, password_hash),
            )
            user_id = cursor.lastrowid
    except sqlite3.IntegrityError:
        return jsonify({"error": "Пользователь уже существует"}), 409

    session["user_id"] = user_id
    session["username"] = username
    return jsonify({"ok": True, "username": username}), 201


@app.post("/api/login")
def login():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    with get_db() as conn:
        user = conn.execute(
            "SELECT id, username, password_hash FROM users WHERE username = ?",
            (username,),
        ).fetchone()

    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "Неверный логин или пароль"}), 401

    session["user_id"] = user["id"]
    session["username"] = user["username"]
    return jsonify({"ok": True, "username": user["username"]})


@app.post("/api/logout")
def logout():
    session.clear()
    return jsonify({"ok": True})


@app.get("/api/me")
def me():
    user_id = current_user_id()
    if not user_id:
        return jsonify({"authenticated": False})
    return jsonify(
        {
            "authenticated": True,
            "user": {"id": user_id, "username": session.get("username", "")},
        }
    )


@app.get("/api/todos")
def get_todos():
    user_id, error = require_auth()
    if error:
        return error

    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT id, text, deadline, completed
            FROM todos
            WHERE user_id = ?
            ORDER BY completed ASC, deadline IS NULL ASC, deadline ASC, id DESC
            """,
            (user_id,),
        ).fetchall()

    todos = [
        {
            "id": row["id"],
            "text": row["text"],
            "deadline": row["deadline"],
            "completed": bool(row["completed"]),
        }
        for row in rows
    ]
    return jsonify({"todos": todos})


@app.post("/api/todos")
def create_todo():
    user_id, error = require_auth()
    if error:
        return error

    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()
    deadline = (data.get("deadline") or "").strip() or None

    if not text:
        return jsonify({"error": "Текст задачи обязателен"}), 400

    with get_db() as conn:
        cursor = conn.execute(
            "INSERT INTO todos (user_id, text, deadline, completed) VALUES (?, ?, ?, 0)",
            (user_id, text, deadline),
        )
        todo_id = cursor.lastrowid

    return jsonify({"ok": True, "todo": {"id": todo_id, "text": text, "deadline": deadline, "completed": False}}), 201


@app.patch("/api/todos/<int:todo_id>")
def update_todo(todo_id):
    user_id, error = require_auth()
    if error:
        return error

    data = request.get_json(silent=True) or {}
    completed = data.get("completed")

    if not isinstance(completed, bool):
        return jsonify({"error": "Неверный статус completed"}), 400

    with get_db() as conn:
        cursor = conn.execute(
            "UPDATE todos SET completed = ? WHERE id = ? AND user_id = ?",
            (1 if completed else 0, todo_id, user_id),
        )
        if cursor.rowcount == 0:
            return jsonify({"error": "Задача не найдена"}), 404

    return jsonify({"ok": True})


@app.delete("/api/todos/<int:todo_id>")
def delete_todo(todo_id):
    user_id, error = require_auth()
    if error:
        return error

    with get_db() as conn:
        cursor = conn.execute(
            "DELETE FROM todos WHERE id = ? AND user_id = ?",
            (todo_id, user_id),
        )
        if cursor.rowcount == 0:
            return jsonify({"error": "Задача не найдена"}), 404

    return jsonify({"ok": True})


init_db()

if __name__ == "__main__":
    app.run(debug=True)
