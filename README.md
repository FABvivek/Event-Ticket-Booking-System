# Event Ticket Booking System

A full-stack event discovery and ticket booking application built with **FastAPI**, **SQLAlchemy**, and **SQLite** on the backend, and **React**, **Vite**, **Tailwind CSS**, and **React Router** on the frontend.

---

## Overview

- **Authentication & RBAC**: User registration and JWT login (`HS256`), password hashing via `scrypt`, and role-based access (`user` vs `admin`). Client-supplied `role` values on signup are ignored; admins are provisioned server-side.
- **Event Catalog & Search**: Admins can create, edit, delete (when no bookings exist), and atomically add seats to events. Authenticated users can browse upcoming events (soonest first) and filter by name, venue, category, date range, and price range via SQL queries.
- **Ticket Booking**: Authenticated users can book whole-number ticket quantities with atomic seat decrement (preventing overselling), price locking at booking time, past-event rejection, and a **My Bookings** view.

---

## Architecture

### Backend (`backend/`)
Layered architecture following [AGENTS.md](AGENTS.md):
- **Routers (`app/routers/`)**: HTTP routing, request/response schemas, and HTTP status mapping (`auth.py`, `events.py`, `bookings.py`).
- **Services (`app/services/`)**: Domain rules and validation (`auth_service.py`, `event_service.py`, `booking_service.py`).
- **Repositories (`app/repositories/`)**: SQLAlchemy database queries and atomic updates (`user_repository.py`, `event_repository.py`, `booking_repository.py`).
- **Models & Types (`app/models/`)**: `User`, `Event`, `Booking`, and `UTCDateTime` (`TypeDecorator` preserving UTC timezone awareness).
- **Schemas (`app/schemas/`)**: Pydantic v2 validation (`StrictInt`, `AwareDatetime`, `Decimal`, blank-text checks, range checks).
- **Security & Dependencies (`app/core/security.py`, `app/dependencies.py`)**: `scrypt` password hashing, `PyJWT` token creation/verification, `get_current_user`, and `require_admin`.

### Frontend (`frontend/`)
- **Routing & State (`src/App.jsx`)**: React Router (`BrowserRouter`) with dedicated `/login`, `/register`, protected `/` (upcoming events, search, booking, admin controls), and `/bookings` (**My Bookings**).
- **API Client (`src/lib/api.js`, `src/lib/auth.js`)**: Automatically attaches the stored JWT (`Authorization: Bearer ...`) and clears credentials + redirects on `401`.
- **UI Components (`src/components/`)**: `AuthForm.jsx` (with password visibility toggle), `EventSearchForm.jsx`, `EventForm.jsx`, `EventsList.jsx` (click-to-book + admin Edit/Add Seats/Delete), and `MyBookingsList.jsx`.

### CI (`.github/workflows/ci.yml`)
- Runs on every `push`:
  - **Backend job**: Runs `pytest -v` (with `pytest-cov`) and `python -m scripts.create_admin` with a `mysql:8.0` service container.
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
| `GET` | `/api/events` | Logged in | List upcoming events ordered soonest first (`200`, `401`) |
| `GET` | `/api/events/search` | Logged in | Search upcoming events by `name`, `venue`, `category`, `date_from`, `date_to`, `min_price`, `max_price` (`200`, `422` reversed ranges) |
| `POST` | `/api/events` | Admin | Create an event (`201`, `409` duplicate `event_code`, `422` validation) |
| `PUT` | `/api/events/{event_id}` | Admin | Update an event (`200`, `404` missing, `409` code conflict, `422` validation) |
| `DELETE` | `/api/events/{event_id}` | Admin | Delete an event with no bookings (`204`, `404` missing, `409` has bookings) |
| `POST` | `/api/events/{event_id}/add-seats` | Admin | Atomically add seats (`StrictInt > 0`) to an event (`200`, `404`, `422`) |
| `POST` | `/api/events/{event_id}/book` | Logged in | Atomically book tickets (`StrictInt > 0`), lock `total_price`, and decrement seats (`201`, `400` past event, `404`, `409` insufficient seats, `422`) |
| `GET` | `/api/bookings/me` | Logged in | List the authenticated user's bookings, newest first, with `event_name` and `event_starts_at` (`200`, `401`) |

---

## Design Decisions & Limitations

### Design Decisions
- **Money & Precision**: All prices (`Event.ticket_price`, `Booking.total_price`) use `Decimal` (`Numeric(10, 2)`) rather than floating-point numbers, and `total_price` is captured at booking time so later price edits do not alter past bookings.
- **Timezone-Aware UTC**: Input datetimes require explicit timezone offsets (`AwareDatetime`), are normalized to UTC in schemas/services, and `UTCDateTime` restores UTC `tzinfo` when reading from SQLite.
- **Atomic Seat Updates**: Both ticket booking (`seats_available >= tickets` + decrement) and admin seat additions use single-statement conditional SQL `UPDATE`s to prevent overselling and lost updates under concurrent requests.
- **SQL-Level Search**: `/api/events/search` filters directly in SQLAlchemy (`lower(...).contains(...)`, UTC date bounds, `Decimal` price bounds) and is registered before `/{event_id}` routes.
- **Booking History Preservation**: Events with existing bookings return `409 Conflict` on `DELETE /api/events/{id}` so historical records are never orphaned.

### Limitations
- **Schema Migrations**: Tables are created at startup via `Base.metadata.create_all(...)` without a migration tool (e.g., Alembic); schema changes to existing local SQLite databases require recreating the database file.
- **Booking Cancellation**: Cancelling an existing booking is not yet implemented.
- **Frontend Admin Route**: Admin event management currently renders conditionally on `/` for admin tokens rather than on a separate `/admin` route.

---

## Screenshots

Screenshots are stored in [docs/screenshots/](docs/screenshots/). *(Add captured UI screenshots here.)*

---

## Test Report

Full unedited backend (`pytest` + `pytest-cov`) and frontend (`vitest`) test results are available in [docs/test-report.md](docs/test-report.md).

---

## My AI Usage

- **Antigravity**
- **Claude**

### Reflection
<!-- Add your personal reflection here -->
