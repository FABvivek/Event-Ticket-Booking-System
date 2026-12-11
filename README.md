# Event Ticket Booking System

A full-stack event discovery and ticket booking application built with **FastAPI**, **SQLAlchemy**, and **SQLite** on the backend, and **React**, **Vite**, **Tailwind CSS**, and **React Router** on the frontend.

---

## Overview

- **Authentication & RBAC**: User registration and JWT login (`HS256`), password hashing via `scrypt`, and role-based access (`user` vs `admin`). Client-supplied `role` values on signup are ignored; admins are provisioned server-side.
- **Event Catalog & Search**:
  - Authenticated users can browse upcoming events (soonest first) and open the top **Search Events** toggle to choose filter criteria (`Name`, `Location`, `Event Type`, `Date Range`, `Price Range`) backed by SQL queries.
  - Admins can create and edit events, conditionally delete events (hard-deleting empty events, soft-deleting events with only cancelled bookings via `deleted_at`, and rejecting events with confirmed bookings), atomically add seats, and inspect per-event booking rosters.
- **Ticket Booking & Cancellation**:
  - Authenticated users can book whole-number ticket quantities with atomic seat decrement (preventing overselling), price locking at booking time, past-event rejection, and a **My Bookings** view (`/bookings`, loaded automatically even on browser refresh).
  - Booking owners can cancel all or a chosen number of tickets before an event starts, conditionally updating booking status (`confirmed` vs `cancelled`) and proportional `total_price` (`Decimal`) while returning seats atomically in one transaction.

---

## Architecture

### Backend (`backend/`)
Layered architecture following [AGENTS.md](AGENTS.md):
- **Startup & App Factory (`app/main.py`)**: FastAPI lifespan handler creates missing tables via `Base.metadata.create_all(...)` and ensures legacy databases receive `events.deleted_at` via `_ensure_event_deleted_at_column()`.
- **Routers (`app/routers/`)**: HTTP routing, request/response schemas, and HTTP status mapping (`auth.py`, `events.py`, `bookings.py`).
- **Services (`app/services/`)**: Domain rules and validation (`auth_service.py`, `event_service.py`, `booking_service.py`).
- **Repositories (`app/repositories/`)**: SQLAlchemy database queries and atomic single-transaction updates (`user_repository.py`, `event_repository.py`, `booking_repository.py`).
- **Models & Types (`app/models/`)**: `User`, `Event` (with nullable `deleted_at`), `Booking`, and `UTCDateTime` (`TypeDecorator` preserving UTC timezone awareness).
- **Schemas (`app/schemas/`)**: Pydantic v2 validation (`StrictInt`, `AwareDatetime`, `Decimal`, blank-text checks, range checks).
- **Security & Dependencies (`app/core/security.py`, `app/dependencies.py`)**: `scrypt` password hashing, `PyJWT` token creation/verification, `get_current_user`, and `require_admin`.

### Frontend (`frontend/`)
- **Routing & State (`src/App.jsx`)**: React Router (`BrowserRouter`) with dedicated `/login`, `/register`, protected `/` (upcoming events, top header search toggle, booking modal/forms, admin controls), and `/bookings` (**My Bookings**, automatically loaded on direct reload).
- **API Client (`src/lib/api.js`, `src/lib/auth.js`)**: Automatically attaches the stored JWT (`Authorization: Bearer ...`) and clears credentials + redirects on `401`.
- **UI Components (`src/components/`)**:
  - `AuthForm.jsx`: Login/registration forms with password visibility toggle (`Show secret` / `Hide secret`).
  - `EventSearchForm.jsx`: Collapsible top search panel with selectable basis chips (`Name`, `Location`, `Event Type`, `Date Range`, `Price Range`).
  - `EventForm.jsx`: Admin event creation and editing form.
  - `EventsList.jsx`: Event cards with availability badges (`Available` / `Limited` / `Sold out`), `Details` modal trigger, inline ticket booking with live estimated total, and admin actions (`Edit`, `Add Seats`, `View bookings`, `Delete`).
  - `EventDetailsModal.jsx`: Accessible event detail modal.
  - `EventBookingsModal.jsx`: Admin roster dialog showing `total_confirmed_tickets` and a table of `Email`, `Tickets`, `Total Price`, `Booked At`, and `Status` with loading, empty, and error states.
  - `MyBookingsList.jsx`: User booking cards with upcoming/past indicators, status badges, and inline **Cancel Booking** confirmation allowing the user to pick how many tickets (`1..booked`) to cancel.
  - `Toast.jsx`: Dismissible success/error feedback banner.

### CI (`.github/workflows/ci.yml`)
- Runs on every `push`:
  - **Backend job**: Installs `backend/requirements.txt` and runs `pytest -v` (with `pytest-cov`) plus `python -m scripts.create_admin` against SQLite (`sqlite:///./ci_app.db`).
  - **Frontend job**: Runs `npm ci`, `npm test` (Vitest + React Testing Library), and `npm run build` (Vite).

---

## Setup

### Backend (`backend/`)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```
- API base URL: `http://127.0.0.1:8000`
- Interactive Swagger docs: `http://127.0.0.1:8000/docs`
- Run backend tests with coverage:
  ```powershell
  .\.venv\Scripts\python.exe -m pytest -v
  ```

### Frontend (`frontend/`)
```powershell
cd frontend
npm install
npm run dev
```
- Dev server runs at `http://localhost:5173` and proxies `/api/*` requests to `http://127.0.0.1:8000` via [frontend/vite.config.js](frontend/vite.config.js).
- Run frontend tests and production build:
  ```powershell
  npm test
  npm run build
  ```

---

## Admin Seeding

Admins cannot self-register via `/api/auth/register`. Provision or promote an admin account safely (idempotent — safe to run more than once) from `backend/`:

```powershell
cd backend
$env:ADMIN_EMAIL="admin@example.com"
$env:ADMIN_PASSWORD="AdminPassword123"
.\.venv\Scripts\python.exe -m scripts.create_admin
```

---

## API Endpoints

| Method | Path | Access | Description |
| --- | --- | --- | --- |
| `POST` | `/api/auth/register` | Public | Register a new `user` account (`201`, `409` duplicate email, `422` validation) |
| `POST` | `/api/auth/login` | Public | Authenticate and return a Bearer JWT (`200`, `401` invalid credentials) |
| `GET` | `/api/events` | Logged in | List active upcoming events ordered soonest first (`200`, `401`) |
| `GET` | `/api/events/search` | Logged in | Search active upcoming events by `name`, `venue`, `category`, `date_from`, `date_to`, `min_price`, `max_price` (`200`, `422` reversed ranges) |
| `POST` | `/api/events` | Admin | Create an event (`201`, `409` duplicate `event_code`, `422` validation) |
| `PUT` | `/api/events/{event_id}` | Admin | Update an active event (`200`, `404` missing/deleted, `409` code conflict, `422` validation) |
| `DELETE` | `/api/events/{event_id}` | Admin | Hard-delete if no bookings; soft-delete (`deleted_at`) if only cancelled bookings (`204`); `409` if any confirmed booking exists; `404` if missing/already deleted |
| `POST` | `/api/events/{event_id}/add-seats` | Admin | Atomically add seats (`StrictInt > 0`) to an active event (`200`, `404`, `422`) |
| `GET` | `/api/events/{event_id}/bookings` | Admin | Return `total_confirmed_tickets` and newest-first booking list with `user_email`, `tickets`, `total_price`, `booked_at`, `status` (cancelled bookings listed but not totalled; `404` missing) |
| `POST` | `/api/events/{event_id}/book` | Logged in | Atomically book tickets (`StrictInt > 0`), lock `total_price`, and decrement seats (`201`, `400` past event, `404` missing/deleted, `409` insufficient seats, `422`) |
| `GET` | `/api/bookings/me` | Logged in | List the authenticated user's bookings, newest first, including history on soft-deleted events (`200`, `401`) |
| `POST` | `/api/bookings/{booking_id}/cancel` | Owner only | Atomically cancel all or `{"tickets": n}` tickets (`StrictInt > 0`) before event start and return seats (`200`, `403` for non-owners including admins, `404`, `409` already cancelled / event started / exceeds booked, `422`) |

---

## Design Decisions & Limitations

### Design Decisions
- **Money & Precision**: All prices (`Event.ticket_price`, `Booking.total_price`) use `Decimal` (`Numeric(10, 2)`) rather than floating-point numbers; `total_price` is locked at booking time and recalculated proportionally (`quantize(Decimal("0.01"))`) on partial cancellation.
- **Timezone-Aware UTC**: Input datetimes require explicit timezone offsets (`AwareDatetime`), are normalized to UTC in schemas/services, and `UTCDateTime` restores UTC `tzinfo` when reading from SQLite.
- **Atomic Concurrency Control**: Seat booking, admin seat addition, full/partial cancellation, and event deletion all use single-transaction conditional SQL `UPDATE`s. `delete_event_atomic` locks the event row first (`deleted_at` tentative update) before checking bookings so concurrent booking and delete requests cannot both succeed.
- **Conditional Soft Delete & History**: Events with no bookings are removed cleanly; events with only cancelled bookings are soft-deleted (`deleted_at` set), hiding them from lists, searches, bookings, updates, seat additions, and repeat deletes (`404`) while preserving `GET /api/bookings/me` history and keeping `event_code` reserved (`409`). Events with confirmed bookings cannot be deleted (`409`).
- **Single-Query Event Roster**: `GET /api/events/{event_id}/bookings` joins `Booking` with `User.email` in one SQL query to avoid N+1 lookups and omits `hashed_password`.

### Limitations
- **Schema Migrations**: Tables are created at startup via `Base.metadata.create_all(...)` with an explicit startup check for `events.deleted_at` rather than a full Alembic migration history.
- **Frontend Admin Route**: Admin event management renders conditionally on `/` for admin tokens rather than on a separate `/admin` route.

### Future Improvements
- **Event Cancellation**: Allow admins to cancel an event that already has confirmed bookings—blocking new bookings, automatically marking existing bookings as `cancelled`, and notifying users that the event was called off while preserving their booking history.

---

## Screenshots

### Authentication & User Event Discovery
- **Sign In**:
  ![Sign In](docs/screenshots/01-login.png)
- **User Upcoming Events Dashboard**:
  ![User Upcoming Events Dashboard](docs/screenshots/11-user-events-dashboard.jpg)
- **Top Header Search — Select Filter Criteria**:
  ![Top Search Criteria Selector](docs/screenshots/09-search-basis-selector.jpg)
- **Top Header Search — Active Filter Inputs**:
  ![Top Search Active Filters](docs/screenshots/10-search-active-filters.jpg)

### User Bookings & Cancellation
- **My Bookings**:
  ![My Bookings](docs/screenshots/07-my-bookings.jpg)
- **Partial & Full Ticket Cancellation Confirmation**:
  ![Partial Ticket Cancellation](docs/screenshots/08-partial-cancel-tickets.jpg)

### Admin Controls
- **Create Event**:
  ![Admin Create Event](docs/screenshots/02-admin-create-event.jpg)
- **Admin Events List**:
  ![Admin Events List](docs/screenshots/03-admin-events-list.jpg)
- **Edit Event**:
  ![Admin Edit Event](docs/screenshots/04-admin-edit-event.jpg)
- **Event Bookings Roster Modal (`View bookings`)**:
  ![Admin View Bookings Table](docs/screenshots/05-admin-view-bookings.png)
- **Delete Guard Error (`409 Conflict` with Confirmed Bookings)**:
  ![Admin Delete Conflict](docs/screenshots/06-admin-delete-conflict.png)

---

## Test Report

Full unedited backend (`pytest -v` with `pytest-cov`) and frontend (`vitest`) test results are available in [docs/test-report.md](docs/test-report.md).

---

## My AI Usage

- **Antigravity**
- **Claude**

### Reflection
I used Antigravity to write tests and code and to make commits, and Claude to understand the brief, plan the TDD steps, write prompts and debug problems.

AI made me much faster at project setup, test cases and repetitive code. Working test-first helped me check what it produced, because each behaviour was defined before it was built.

It also showed me that passing tests don't prove the app works. Registration tests passed, but the real app returned a 500 error because the database tables weren't created at startup. We added a test for this and fixed it. Later, CI was still set up for MySQL after the project had moved to SQLite, so I had to correct that.

The decisions I made myself included what tech stack to use, changing the delete rule after trying it, and showing admins who booked and cancelled.

What I would do differently: reviewing each change more carefully before moving on, Document every thing on each step as i go.

The part I understand best is booking and cancellation: how seats go down when a ticket is booked, why the total price is saved at that moment, and how cancelling returns the seats. The part I'm still learning is handling concurrency, where several users try to book the last seats at the same time.
