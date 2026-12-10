# Engineering & Agent Rules

## Tech Stack
- **Backend (`backend/`)**: Python, FastAPI, SQLAlchemy, MySQL (runtime), SQLite (per-test pytest DB), pytest.
- **Frontend (`frontend/`)**: React, Vite, Tailwind CSS, Vitest.

## Test-Driven Development (TDD) Workflow
For every new behaviour or change:
1. Write failing tests first.
2. Run the tests and show the failure output.
3. Commit the failing tests with a `"test: ..."` commit message and push.
4. **Stop and wait for user approval** before implementing the feature.
5. Once approved, write the minimum code required to make the tests pass.
6. Run all tests to verify everything passes.
7. Commit the implementation with a `"feat: ..."` commit message and push.

Additional TDD rules:
- Refactors must be done in separate `"refactor: ..."` commits with all tests green.
- **Never** change an existing test just to make it pass without asking the user first.

## Architecture & Design
- **Routers**: Handle HTTP requests, responses, status codes, and input/output schemas only.
- **Services**: Hold all business rules and domain logic.
- **Repositories**: Handle all database access and persistence queries.

## Data Conventions
- **Money**: Always use `Decimal` (never `float`).
- **Datetimes**: Always use timezone-aware UTC datetimes.

## Commit Message Format
Every commit message must follow this exact structure:
1. Subject line (e.g., `test: ...`, `feat: ...`, `refactor: ...`, `docs: ...`).
2. One blank line.
3. A short body explaining **why** the change was made.
4. Two empty lines.
5. Co-author trailers:

```text
Co-authored-by: Antigravity <AI@users.noreply.github.com>
Co-authored-by: Claude <AI@users.noreply.github.com>
```
