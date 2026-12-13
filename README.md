# Event Ticket Booking System

A full-stack event ticket booking application built as a TDD kata for Incubyte.

- **Backend:** Python, FastAPI, SQLAlchemy 2, PostgreSQL, JWT authentication
- **Frontend:** React (Vite), Tailwind CSS, React Router
- **Tests:** pytest, 90 backend tests, written test-first (see the red/green commit history)

Users can register and log in, search and filter upcoming events, book tickets, view and cancel their bookings. Admins can add, update and delete events and add seats.

## Screenshots

| Login | Events |
|---|---|
| ![Login](screenshots/01-login.png) | ![Events](screenshots/02-events.png) |

| Book dialog | My bookings |
|---|---|
| ![Book dialog](screenshots/03-book-dialog.png) | ![My bookings](screenshots/04-my-bookings.png) |

**Admin page**

![Admin](screenshots/05-admin.png)

## Project structure

```
backend/
  app/
    routers/        HTTP layer: request parsing, auth dependencies, responses
    services/       Business rules (validation, ownership, cancellation, pricing)
    repositories/   All database access (including atomic seat updates)
    models/         SQLAlchemy models: User, Event, Booking
    schemas/        Pydantic request/response models
    core/           JWT and password helpers, auth dependencies, error types
  scripts/seed_admin.py   Creates the first admin user
  tests/                  pytest suite
frontend/                 React + Tailwind single-page app
prompts/                  Raw AI chat history
```

## Setup

### Prerequisites

- Python 3.10+
- Node.js 20+ and npm
- PostgreSQL 14 or newer (developed on PostgreSQL 19)
- Git

### 1. Database

Create two databases (one for the app, one for tests), for example in `psql`:

```sql
CREATE DATABASE ticketing_dev;
CREATE DATABASE ticketing_test;
```

### 2. Backend

```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1      macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # Windows: copy .env.example .env
```

Edit `backend/.env` and put in your PostgreSQL password and a long random `JWT_SECRET`:

```
DATABASE_URL=postgresql+psycopg://postgres:YOURPASSWORD@localhost:5432/ticketing_dev
TEST_DATABASE_URL=postgresql+psycopg://postgres:YOURPASSWORD@localhost:5432/ticketing_test
JWT_SECRET=a-long-random-string
```

Create the first admin (registration only ever creates normal users):

```bash
python -m scripts.seed_admin --email admin@example.com --password AdminPass1 --name Admin
```

Start the API (tables are created automatically on startup):

```bash
uvicorn app.main:app --reload
```

The API runs at http://localhost:8000. Interactive docs are at http://localhost:8000/docs.

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. To point the app at a different API address, set `VITE_API_URL` (default `http://localhost:8000`).

### Demo accounts

| Role | Email | Password |
|---|---|---|
| Admin | admin@example.com | AdminPass1 |
| User | register one on the login page | |

## Running the tests

```bash
cd backend
pytest                                       # run everything
pytest --cov=app --cov-report=term-missing   # with coverage
```

Tests run against the `ticketing_test` database. Tables are dropped and recreated before every test, so your dev data is never touched.

## API overview

| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| POST | `/api/auth/register` | public | Register (always creates a normal user) |
| POST | `/api/auth/login` | public | Log in, returns a JWT |
| GET | `/api/auth/me` | logged in | Current user (used by the frontend) |
| POST | `/api/events` | admin | Add an event |
| GET | `/api/events` | logged in | Upcoming events, soonest first |
| GET | `/api/events/search` | logged in | Filter by `name`, `venue`, `category`, `date_from`, `date_to`, `min_price`, `max_price` |
| PUT | `/api/events/:id` | admin | Update an event (partial update) |
| DELETE | `/api/events/:id` | admin | Delete an event |
| POST | `/api/events/:id/book` | logged in | Book tickets, body `{ "tickets": 2 }` |
| POST | `/api/events/:id/add-seats` | admin | Add seats, body `{ "seats": 50 }` |
| GET | `/api/bookings/me` | logged in | My bookings, newest first |
| POST | `/api/bookings/:id/cancel` | owner | Cancel a booking |

## Business rules and design decisions

- **Unique event code:** codes are trimmed and uppercased, so `evt-1` and `EVT-1` collide. Enforced in the service and by a database unique constraint, on both create and update (409).
- **Ticket count:** must be a whole number of at least 1 and no more than the seats available. Invalid requests are rejected and seats never change.
- **No overbooking, even under concurrency:** seats are reserved with a single atomic statement, `UPDATE events SET seats_available = seats_available - n WHERE id = ? AND seats_available >= n`. A database `CHECK (seats_available >= 0)` is a second safety net.
- **No past events:** an event that has started cannot be booked.
- **Booking record:** stores user, event, tickets, total price (price at booking time x tickets), booking time and status. Later price changes do not alter existing bookings.
- **Cancellation:** only the owner, only before the event starts, only once. Seats return to the event. Another user's booking returns 404 so its existence is not revealed.
- **Deleting events:** an event that has any bookings (even cancelled ones) cannot be deleted (409), so booking history is never lost.
- **Admins:** created only through the seed script. Role is read from the database on every request, so role changes apply immediately.
- **Layering:** routers handle HTTP, services hold business rules, repositories hold all SQL. Services never touch HTTP, and routers never contain rules.

## Known trade-offs

- Tables are created with `create_all` at startup instead of migrations (Alembic), to keep the project small.
- Frontend unit tests were not written because of the time limit; TDD was applied to the backend logic, which is where the business rules live.
- The JWT is kept in `localStorage`, which is simple but exposed to XSS. A production app would prefer an HttpOnly cookie.
- Not deployed.

## Test report

Result of `pytest` on the final code: **90 passed**. The full output with per-file coverage is in [`backend/test-report.txt`](backend/test-report.txt).

## My AI Usage

**Tools used:** Claude (Anthropic), through the claude.ai chat interface, for the whole project. No other AI tool was used. The complete, unedited conversation is in the `prompts/` folder.

**How I used it:**
- Breaking the assessment PDF down into requirements, business rules and a time-boxed phase plan.
- Choosing the stack and the database, and walking through installing PostgreSQL, Python and Node on Windows.
- Designing the layered structure (routers, services, repositories) and the database schema.
- Generating the tests first for each feature (registration, login and JWT, events, search, bookings, cancellation, CORS), which I ran to confirm they failed before generating the implementation that made them pass.
- Generating the React pages, API client and Tailwind styling.
- Debugging, for example the missing `.env` file error and Vite setup prompts.
- Drafting this README.

**Decisions I made myself:** **Decisions I made myself:** Claude proposed options and I chose between them. I picked Python and FastAPI as the stack, and PostgreSQL (the newest version) as the database. I chose to create admins with a seed script rather than a `role` field on registration, so nobody can make themselves an admin through the API. I chose to block deleting an event that has bookings (409) instead of cascading the delete or auto-cancelling, so booking history is never lost. I chose two separate dev servers (Vite and FastAPI) with CORS over serving the frontend from FastAPI, and I kept the UI plain because of the 4-hour limit. I also skipped Docker and installed PostgreSQL natively because I had never used Docker and time was short.

**Reflection:** **Reflection:** AI made this project possible in the time limit. It produced the layered structure, the tests and the React pages much faster than I could have written them, and it walked me through setup problems like the missing `.env` file. The workflow was to run each failing test first, confirm it failed, and only then add the implementation, which gave me a clear red/green history. AI is not always right, though. At one point it told me PostgreSQL 18 was the newest version, and I caught from the download page that 19 existed, so I checked the page myself. It also generated large blocks of code that I could only trust because the tests passed. The frontend has no automated tests, so that part rests on manual checking. The main things I learned are how to prevent overbooking with a single atomic SQL `UPDATE` instead of read-then-write, how JWT authentication and role checks fit together, and that TDD is most useful for business rules like cancellation and ticket counts.

Every commit where AI helped carries a `Co-authored-by: Claude <noreply@anthropic.com>` trailer.