
from flask import (
    Flask, render_template, request,
    redirect, url_for, flash, session
)
import sqlite3
from pathlib import Path
from datetime import datetime
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

app = Flask(__name__)
app.secret_key = "fundora_college_demo_key"

BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "fundora.db"


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS fundora_projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            name TEXT NOT NULL,
            description TEXT NOT NULL,
            goal REAL NOT NULL,
            category TEXT NOT NULL,
            raised REAL DEFAULT 0,
            created_at TEXT
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS fundora_users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


@app.route("/")
def home():
    search = request.args.get("search", "").strip()
    category = request.args.get("category", "").strip()

    conn = get_db()

    sql = "SELECT * FROM fundora_projects WHERE 1=1"
    values = []

    if search:
        sql += " AND (title LIKE ? OR description LIKE ?)"
        values.extend([f"%{search}%", f"%{search}%"])

    if category and category != "All Categories":
        sql += " AND category = ?"
        values.append(category)

    sql += " ORDER BY id DESC"

    projects = conn.execute(sql, values).fetchall()
    conn.close()

    categories = [
        "Technology", "Education", "Environment",
        "Health", "Art", "Other"
    ]

    return render_template(
        "index.html",
        projects=projects,
        categories=categories,
        search_query=search,
        selected_category=category
    )


@app.route("/create", methods=["GET", "POST"])
@app.route("/create-project", methods=["GET", "POST"])
def create_project():

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        goal_text = request.form.get("goal", "").strip()
        category = request.form.get("category", "Other").strip()

        try:
            goal = float(goal_text)
        except ValueError:
            goal = 0

        if not title or not description or goal <= 0:
            flash("Please enter valid project details.")
            return render_template("create_project.html")

        conn = get_db()

        conn.execute("""
            INSERT INTO fundora_projects
            (title, name, description, goal, category, raised, created_at)
            VALUES (?, ?, ?, ?, ?, 0, ?)
        """, (
            title,
            title,
            description,
            goal,
            category,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ))

        conn.commit()
        conn.close()

        flash("Project created successfully!")
        return redirect(url_for("home"))

    return render_template("create_project.html")


@app.route("/project/<int:project_id>")
def project_detail(project_id):
    conn = get_db()

    project = conn.execute(
        "SELECT * FROM fundora_projects WHERE id = ?",
        (project_id,)
    ).fetchone()

    conn.close()

    if project is None:
        return "Project not found", 404

    percentage = min(
        (project["raised"] / project["goal"]) * 100,
        100
    )

    return render_template(
        "project_detail.html",
        project=project,
        percentage=round(percentage, 1)
    )


@app.route("/support/<int:project_id>", methods=["POST"])
def support_project(project_id):
    amount_text = request.form.get("amount", "0")

    try:
        amount = float(amount_text)
    except ValueError:
        amount = 0

    if amount <= 0:
        flash("Please enter a valid amount.")
        return redirect(url_for(
            "project_detail",
            project_id=project_id
        ))

    conn = get_db()

    project = conn.execute(
        "SELECT * FROM fundora_projects WHERE id = ?",
        (project_id,)
    ).fetchone()

    if project is None:
        conn.close()
        return "Project not found", 404

    conn.execute(
        "UPDATE fundora_projects SET raised = raised + ? WHERE id = ?",
        (amount, project_id)
    )

    conn.commit()
    conn.close()

    flash("Demo contribution recorded successfully!")
    return redirect(url_for(
        "project_detail",
        project_id=project_id
    ))


@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not username or not email or not password:
            flash("Please fill in all fields.")
            return render_template("register.html")

        if len(password) < 6:
            flash("Password must contain at least 6 characters.")
            return render_template("register.html")

        hashed_password = generate_password_hash(password)

        conn = get_db()

        try:
            conn.execute("""
                INSERT INTO fundora_users
                (username, email, password)
                VALUES (?, ?, ?)
            """, (username, email, hashed_password))

            conn.commit()
            flash("Registration successful! Please log in.")
            return redirect(url_for("login"))

        except sqlite3.IntegrityError:
            flash("This email is already registered.")

        finally:
            conn.close()

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        conn = get_db()

        user = conn.execute(
            "SELECT * FROM fundora_users WHERE email = ?",
            (email,)
        ).fetchone()

        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]

            flash("Login successful!")
            return redirect(url_for("home"))

        flash("Invalid email or password.")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have logged out.")
    return redirect(url_for("home"))


if __name__ == "__main__":
    init_db()
    app.run(debug=True, host="0.0.0.0", port=5000)
