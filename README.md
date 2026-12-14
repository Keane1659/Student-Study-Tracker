# Student Study Tracker

Student Study Tracker is a web application that helps college students organize their assignments, manage their time, and keep track of their academic progress. It gives students one central place to see upcoming deadlines, estimate how long work will take, and see how much they have finished.

**Live app:** https://student-study-tracker-753670552196.us-central1.run.app

## Features
- Add assignments with a class, due date, and estimated hours
- Mark assignments complete or undo, and delete them
- Edit assignments, with validation and a 404 for missing records
- Dashboard with a progress bar, percent complete, and total hours of work remaining
- "Due soon" (within 2 days) and "Overdue" flags on incomplete assignments

## Technology Stack
- **Frontend**: Flask templates (HTML/CSS)
- **Backend**: Python, Flask, Gunicorn
- **Database**: SQLite
- **Testing**: pytest
- **Containerization**: Docker
- **CI/CD**: GitHub Actions
- **Hosting**: Google Cloud Run
- **Project Management**: Jira, Confluence

## Architecture and Decisions
- `app.py`: Flask routes, SQLite setup, and dashboard logic (`build_dashboard`)
- `templates/`: `index.html` (dashboard and list) and `edit.html`
- `static/style.css`: styling
- `tests/test_app.py`: pytest unit tests (12 tests)
- `Dockerfile`, `.dockerignore`: container setup
- `.github/workflows/test.yml`: runs tests on every push and pull request
- `.github/workflows/deploy.yml`: tests, then deploys to Cloud Run on merge to `main`

Decisions:
- **Plain Flask templates instead of React.** The original plan used React. I chose server-rendered pages to get a working end-to-end app with CI/CD in the time available.
- **SQLite.** It needs no extra setup. Known limitation: the database lives inside the container, so data resets when Cloud Run restarts or redeploys. Cloud SQL is the planned upgrade.
- **Database path via environment variable** (`DB_PATH`) so tests use a throwaway database. No credentials are stored in the repository.

## Getting Started

### Run with Docker
```bash
docker build -t student-study-tracker .
docker run -p 8080:8080 student-study-tracker
```
Then open http://localhost:8080. The container reads the `PORT` environment variable (default 8080).

### Run the tests
```bash
pip install -r requirements-dev.txt
pytest -v
```
Or without installing Python (Git Bash on Windows):
```bash
MSYS_NO_PATHCONV=1 docker run --rm -v "$(pwd -W):/app" -w /app python:3.12-slim sh -c "pip install -q -r requirements-dev.txt && pytest -v"
```

## CI/CD Pipeline
1. **Tests workflow** (`test.yml`) runs pytest on every push and on pull requests to `main`.
2. **Deploy workflow** (`deploy.yml`) runs on every merge to `main`:
   - The `test` job runs pytest. The `deploy` job only runs if it passes (`needs: test`).
   - The `deploy` job authenticates to Google Cloud and deploys to Cloud Run from source.
   - A health check requests the live URL. If any step fails, a rollback step sends traffic back to the previous revision.

Required GitHub secret: `GCP_SA_KEY` (JSON key for a service account with Cloud Run, Cloud Build, and Artifact Registry permissions). It is stored in GitHub Secrets and never committed.

Manual deploy (from Google Cloud Shell):
```bash
gcloud run deploy student-study-tracker --source . --region us-central1 --allow-unauthenticated
```

## Development Workflow
- Every change was built on a feature branch (`feature/assignment-tracker`, `feature/css-styling`, `feature/automated-tests`, `feature/auto-deploy`, `feature/edit-assignment`, `feature/dashboard`, and docs branches) and merged to `main` through a pull request.
- Commits are small and descriptive. The history also shows mistakes I caught and fixed: an empty `app.py` commit and a misnamed `.dockerignore`.
- Sprint 1: MVP and Docker. Sprint 2: tests and CI/CD. Sprint 3: edit feature and dashboard. Planned work, tracked in Jira, includes login, class notes, and assignment comments.

## AI Usage
AI-generated code is marked with `# AI-generated` comments in the source.

### Claude
Generated the first versions of `app.py`, `templates/index.html`, the `Dockerfile`, the pytest tests, both GitHub Actions workflows, the edit route, and the dashboard logic. It also guided me through git, Docker, Cloud Run, and debugging.

Example (dashboard logic in `app.py`):
```python
# AI-generated: dashboard stats drafted with Claude
def build_dashboard(rows):
    today = date.today()
    soon_cutoff = today + timedelta(days=2)
    ...
```

Example (test in `tests/test_app.py`):
```python
def test_overdue_assignment_is_flagged(client):
    add_sample(client, due="2000-01-01")
    response = client.get("/")
    assert b'class="badge overdue"' in response.data
```

### GitHub Copilot
Generated the stylesheet (`static/style.css`) from a Copilot Chat prompt. I reviewed it, tested it in Docker, and kept the layout.

Prompt I used:

> Write a clean, modern stylesheet for my Flask assignment tracker page. It has a heading, an add-assignment form, and a table with Complete and Delete buttons. Completed rows have a "done" class. Use a card-style layout, readable fonts, a blue accent color, and make it look good on mobile.

```css
form.add button[type="submit"] {
  background: var(--blue);
  color: #fff;
  white-space: nowrap;
}
```

### What I did myself
Reviewed and ran all generated code, fixed an empty-file commit and a misnamed `.dockerignore`, fixed a pasted GCP key that was not valid JSON, rotated the key after authentication failed, and debugged a missing template variable caused by an unsaved file.

### Lessons
AI-generated code still needs verification. Saving files, reading test output, and checking commit summaries caught most of my mistakes.