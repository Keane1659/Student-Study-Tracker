import os
import sqlite3
from datetime import date, timedelta
from flask import Flask, render_template, request, redirect, url_for, abort

app = Flask(__name__)
DB_PATH = os.environ.get("DB_PATH", "assignments.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.execute(
        """CREATE TABLE IF NOT EXISTS assignments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            class_name TEXT NOT NULL,
            due_date TEXT NOT NULL,
            estimated_hours REAL DEFAULT 0,
            completed INTEGER DEFAULT 0
        )"""
    )
    conn.commit()
    conn.close()


init_db()


# AI-generated: dashboard stats drafted with Claude
def build_dashboard(rows):
    today = date.today()
    soon_cutoff = today + timedelta(days=2)
    assignments = []
    done = 0
    hours_left = 0.0
    for row in rows:
        item = dict(row)
        item["status"] = ""
        if item["completed"]:
            done += 1
        else:
            hours_left += item["estimated_hours"] or 0
            try:
                due = date.fromisoformat(item["due_date"])
            except ValueError:
                due = None
            if due is not None and due < today:
                item["status"] = "overdue"
            elif due is not None and due <= soon_cutoff:
                item["status"] = "soon"
        assignments.append(item)
    total = len(assignments)
    stats = {
        "total": total,
        "done": done,
        "percent": round(done / total * 100) if total else 0,
        "hours_left": hours_left,
    }
    return assignments, stats


@app.route("/")
def index():
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM assignments ORDER BY completed, due_date"
    ).fetchall()
    conn.close()
    assignments, stats = build_dashboard(rows)
    return render_template("index.html", assignments=assignments, stats=stats)

@app.route("/add", methods=["POST"])
def add():
    title = request.form.get("title", "").strip()
    class_name = request.form.get("class_name", "").strip()
    due_date = request.form.get("due_date", "").strip()
    try:
        hours = float(request.form.get("estimated_hours") or 0)
    except ValueError:
        hours = 0
    if title and class_name and due_date:
        conn = get_db()
        conn.execute(
            "INSERT INTO assignments (title, class_name, due_date, estimated_hours) VALUES (?, ?, ?, ?)",
            (title, class_name, due_date, hours),
        )
        conn.commit()
        conn.close()
    return redirect(url_for("index"))


@app.route("/toggle/<int:assignment_id>", methods=["POST"])
def toggle(assignment_id):
    conn = get_db()
    conn.execute(
        "UPDATE assignments SET completed = 1 - completed WHERE id = ?",
        (assignment_id,),
    )
    conn.commit()
    conn.close()
    return redirect(url_for("index"))


@app.route("/delete/<int:assignment_id>", methods=["POST"])
def delete(assignment_id):
    conn = get_db()
    conn.execute("DELETE FROM assignments WHERE id = ?", (assignment_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("index"))

# AI-generated: edit route drafted with Claude
@app.route("/edit/<int:assignment_id>", methods=["GET", "POST"])
def edit(assignment_id):
    conn = get_db()
    assignment = conn.execute(
        "SELECT * FROM assignments WHERE id = ?", (assignment_id,)
    ).fetchone()
    if assignment is None:
        conn.close()
        abort(404)

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        class_name = request.form.get("class_name", "").strip()
        due_date = request.form.get("due_date", "").strip()
        try:
            hours = float(request.form.get("estimated_hours") or 0)
        except ValueError:
            hours = 0
        if not (title and class_name and due_date):
            conn.close()
            return (
                render_template(
                    "edit.html",
                    assignment=assignment,
                    error="Title, class, and due date are required.",
                ),
                400,
            )
        conn.execute(
            "UPDATE assignments SET title = ?, class_name = ?, due_date = ?, estimated_hours = ? WHERE id = ?",
            (title, class_name, due_date, hours, assignment_id),
        )
        conn.commit()
        conn.close()
        return redirect(url_for("index"))

    conn.close()
    return render_template("edit.html", assignment=assignment, error=None)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8080)))