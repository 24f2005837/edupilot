# EduPilot – Academic & Career Mentor

A Flask + SQLite implementation of the EduPilot concept described in the supplied internship report.

## Included modules
1. **AI Dashboard** – classes, pending tasks, attendance, free-time windows and daily mentor briefing.
2. **Career Roadmap** – milestones, tags, estimated hours and adjustable mastery.
3. **Analytics** – weekly study hours, task completion, consistency and skill progress.
4. **AI Chat Mentor** – built-in academic/career guidance with optional server-side Gemini responses.
5. **Student Setup** – profile, timetable, attendance and academic task entry.
6. **Settings** – reminder preferences, theme and optional AI configuration.

## Technology stack
- Python 3 and Flask (backend)
- SQLite (persistent database, created automatically)
- HTML5, CSS3 and Bootstrap 5 (frontend layout)
- Vanilla JavaScript and Chart.js (interactions and charts)
- Google Gemini API (optional; server-side only)

The source report describes the technology layers conceptually and does not identify the original frameworks. This is a new implementation of the documented requirements, not a claim to reproduce an unavailable original source repository.

## Run locally (macOS / Windows / Linux)

```bash
# 1. Open the project folder
cd EduPilot

# 2. Create a virtual environment
python3 -m venv .venv

# 3. Activate it (macOS/Linux)
source .venv/bin/activate

# Windows PowerShell:
# .venv\Scripts\Activate.ps1

# 4. Install dependencies
pip install -r requirements.txt

# 5. Optional environment configuration
cp .env.example .env
# Add GEMINI_API_KEY to .env only if you want generative mentor responses.

# 6. Start the app
python app.py
```

Open **http://127.0.0.1:5000** in your browser. The SQLite database and sample records are created automatically on first run.

## Demo data
The initial database is seeded with a sample student profile, timetable, attendance, tasks, six Web Developer milestones and seven days of study logs. Values are illustrative and can be edited in Student Setup and Career Roadmap.

## Notes and limitations
- Attendance values are manually entered planning estimates, not official university records.
- AI readiness is an illustrative indicator calculated from roadmap progress and study consistency; it is not a validated assessment.
- The built-in mentor works without an API key. If `GEMINI_API_KEY` is configured, mentor requests attempt to use Gemini and fall back to built-in responses if the external service is unavailable.
- Timetable OCR is described as a possible optional capability in the report, but is not implemented in this version.
- This starter implementation is intended for local demonstration. Before public deployment, add authentication, per-user authorization, CSRF protection, production configuration, database backups and security review.

## Main API routes
- `GET /api/dashboard`
- `GET /api/setup`
- `POST /api/profile`
- `POST /api/timetable`
- `POST /api/attendance`
- `POST /api/tasks`
- `PATCH /api/tasks/<id>`
- `PATCH /api/milestones/<id>`
- `POST /api/study`
- `POST /api/chat`
- `GET /api/chat/history`
- `POST /api/reset-demo`
