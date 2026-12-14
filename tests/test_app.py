# AI-generated: unit tests written with Claude for the assignment tracker routes
import os
import tempfile

import pytest

# Point the app at a throwaway database BEFORE importing it,
# because app.py creates its tables when it is imported.
_fd, _db_path = tempfile.mkstemp(suffix=".db")
os.close(_fd)
os.environ["DB_PATH"] = _db_path

import app as app_module  # noqa: E402


@pytest.fixture
def client():
    app_module.app.config["TESTING"] = True
    with app_module.app.test_client() as test_client:
        yield test_client
    conn = app_module.get_db()
    conn.execute("DELETE FROM assignments")
    conn.commit()
    conn.close()


def add_sample(client, title="Essay", class_name="English", due="2026-12-20", hours="3"):
    return client.post(
        "/add",
        data={
            "title": title,
            "class_name": class_name,
            "due_date": due,
            "estimated_hours": hours,
        },
    )


def get_rows():
    conn = app_module.get_db()
    rows = conn.execute("SELECT * FROM assignments").fetchall()
    conn.close()
    return rows


def test_home_page_loads(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Student Study Tracker" in response.data


def test_add_assignment(client):
    add_sample(client)
    rows = get_rows()
    assert len(rows) == 1
    assert rows[0]["title"] == "Essay"
    assert rows[0]["estimated_hours"] == 3


def test_add_requires_title_class_and_date(client):
    add_sample(client, title="")
    assert len(get_rows()) == 0


def test_toggle_completion(client):
    add_sample(client)
    assignment_id = get_rows()[0]["id"]
    client.post(f"/toggle/{assignment_id}")
    assert get_rows()[0]["completed"] == 1
    client.post(f"/toggle/{assignment_id}")
    assert get_rows()[0]["completed"] == 0


def test_delete_assignment(client):
    add_sample(client)
    assignment_id = get_rows()[0]["id"]
    client.post(f"/delete/{assignment_id}")
    assert len(get_rows()) == 0

def test_edit_assignment(client):
    add_sample(client)
    assignment_id = get_rows()[0]["id"]
    client.post(
        f"/edit/{assignment_id}",
        data={
            "title": "Final Essay",
            "class_name": "History",
            "due_date": "2026-12-22",
            "estimated_hours": "5",
        },
    )
    row = get_rows()[0]
    assert row["title"] == "Final Essay"
    assert row["class_name"] == "History"
    assert row["estimated_hours"] == 5


def test_edit_rejects_empty_title(client):
    add_sample(client)
    assignment_id = get_rows()[0]["id"]
    response = client.post(
        f"/edit/{assignment_id}",
        data={"title": "", "class_name": "English", "due_date": "2026-12-20"},
    )
    assert response.status_code == 400
    assert get_rows()[0]["title"] == "Essay"


def test_edit_missing_assignment_returns_404(client):
    response = client.get("/edit/9999")
    assert response.status_code == 404

def test_dashboard_progress_percent(client):
    add_sample(client, title="One")
    add_sample(client, title="Two")
    first_id = get_rows()[0]["id"]
    client.post(f"/toggle/{first_id}")
    response = client.get("/")
    assert b"(50%)" in response.data


def test_dashboard_hours_remaining(client):
    add_sample(client, title="One", hours="3")
    add_sample(client, title="Two", hours="2")
    response = client.get("/")
    assert b"5.0 hours of work remaining" in response.data


def test_overdue_assignment_is_flagged(client):
    add_sample(client, due="2000-01-01")
    response = client.get("/")
    assert b'class="badge overdue"' in response.data


def test_due_soon_assignment_is_flagged(client):
    from datetime import date, timedelta

    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    add_sample(client, due=tomorrow)
    response = client.get("/")
    assert b'class="badge soon"' in response.data