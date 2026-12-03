# HabitQuest

HabitQuest is a full-stack web application that turns daily habit tracking into a game.
Users create habits, check them off each day, earn XP, level up and keep a streak.

## Features
- Registration, login and logout (cookie sessions, passwords hashed with scrypt)
- Each user sees and changes only their own habits
- Create, read, update and delete habits (SQLite)
- Daily check-off that resets every new day
- XP, levels, current and best streak, profile page
- Validation (422), clear 401 / 404 / 409 errors
- Automatic API documentation at `/docs`
- Automated tests (pytest) with a separate test database
- Responsive interface

## Technology Stack
- Frontend: HTML, CSS, JavaScript (fetch API)
- Backend: Python, FastAPI, SQLModel
- Database: SQLite

## Project Structure
```
backend/    main.py (routes), models.py, auth.py, database.py, stats.py, test_habits.py
frontend/   HTML pages, css/, js/
docs/       wireframes, screenshots, weekly reports
```

## How to Run (macOS / Linux)
Requirements: Python 3.10+
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
fastapi dev main.py
```
Open **http://127.0.0.1:8000/dashboard.html**. API documentation: **http://127.0.0.1:8000/docs**

On Windows (PowerShell) use `.venv\Scripts\Activate.ps1`.

## Run the Tests
```bash
cd backend
pytest
```

## API Endpoints
| Method | URL | Login | Description | Success |
|--------|-----|-------|-------------|---------|
| POST | /api/auth/register | no | Create an account | 201 |
| POST | /api/auth/login | no | Log in | 200 |
| POST | /api/auth/logout | no | Log out | 204 |
| GET | /api/profile | yes | User and statistics | 200 |
| POST | /api/habits | yes | Create a habit | 201 |
| GET | /api/habits | yes | List habits | 200 |
| GET | /api/habits/{id} | yes | One habit | 200 |
| PATCH | /api/habits/{id} | yes | Update title, difficulty or done | 200 |
| DELETE | /api/habits/{id} | yes | Remove a habit | 204 |

## Known Limitations
- Days are based on the server's date.
- No password reset and no limit on login attempts.
- All habits are daily.
- Not deployed; runs locally.

## Author
- Duman Zhasbulat
