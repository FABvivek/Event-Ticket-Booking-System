# Test Report

Generated from real test runs on the current repository state without modifying any counts or coverage numbers.

## Summary
- **Backend (`backend/`)**: `107 passed` (`692` statements, `9` missed, **`99%` coverage**)
- **Frontend (`frontend/`)**: `4` test files passed, `26` tests passed

---

## Backend (`pytest -v` with `pytest-cov`)

```text
============================= test session starts =============================
platform win32 -- Python 3.11.7, pytest-9.2.0, pluggy-1.7.0 -- C:\Users\vivek\OneDrive\Desktop\Assignment\Event-Ticket-Booking-System\backend\.venv\Scripts\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\vivek\OneDrive\Desktop\Assignment\Event-Ticket-Booking-System\backend
configfile: pyproject.toml
testpaths: tests
plugins: anyio-4.16.0, cov-7.1.0
collecting ... collected 107 items

tests/test_auth_login.py::test_login_success_returns_jwt PASSED          [  0%]
tests/test_auth_login.py::test_login_wrong_password_and_unknown_email_return_same_401 PASSED [  1%]
tests/test_auth_login.py::test_admin_route_returns_401_without_token PASSED [  2%]
tests/test_auth_login.py::test_admin_route_returns_403_for_normal_user PASSED [  3%]
tests/test_auth_login.py::test_admin_route_allows_admin_user PASSED      [  4%]
tests/test_auth_login.py::test_expired_token_is_rejected PASSED          [  5%]
tests/test_auth_login.py::test_tampered_and_malformed_tokens_are_rejected PASSED [  6%]
tests/test_auth_register.py::test_register_success_returns_201_without_password PASSED [  7%]
tests/test_auth_register.py::test_register_duplicate_email_returns_409 PASSED [  8%]
tests/test_auth_register.py::test_register_invalid_email_or_short_password_returns_422[payload0] PASSED [  9%]
tests/test_auth_register.py::test_register_invalid_email_or_short_password_returns_422[payload1] PASSED [ 10%]
tests/test_auth_register.py::test_register_invalid_email_or_short_password_returns_422[payload2] PASSED [ 11%]
tests/test_auth_register.py::test_register_invalid_email_or_short_password_returns_422[payload3] PASSED [ 12%]
tests/test_auth_register.py::test_register_stores_password_hashed PASSED [ 13%]
tests/test_auth_register.py::test_register_sending_role_admin_does_not_make_admin PASSED [ 14%]
tests/test_auth_register.py::test_register_creates_tables_on_app_startup PASSED [ 14%]
tests/test_bookings.py::test_book_event_requires_login PASSED            [ 15%]
tests/test_bookings.py::test_book_event_success_stores_booking_and_reduces_seats PASSED [ 16%]
tests/test_bookings.py::test_book_event_rejects_invalid_ticket_counts_and_keeps_seats[0] PASSED [ 17%]
tests/test_bookings.py::test_book_event_rejects_invalid_ticket_counts_and_keeps_seats[-1] PASSED [ 18%]
tests/test_bookings.py::test_book_event_rejects_invalid_ticket_counts_and_keeps_seats[-5] PASSED [ 19%]
tests/test_bookings.py::test_book_event_rejects_invalid_ticket_counts_and_keeps_seats[1.5] PASSED [ 20%]
tests/test_bookings.py::test_book_event_rejects_invalid_ticket_counts_and_keeps_seats[2] PASSED [ 21%]
tests/test_bookings.py::test_book_event_rejects_more_tickets_than_available PASSED [ 22%]
tests/test_bookings.py::test_book_event_rejects_past_event PASSED        [ 23%]
tests/test_bookings.py::test_book_missing_event_returns_404 PASSED       [ 24%]
tests/test_bookings.py::test_changing_event_price_later_does_not_change_booking_total_price PASSED [ 25%]
tests/test_bookings.py::test_concurrent_bookings_never_oversell_or_go_negative PASSED [ 26%]
tests/test_bookings.py::test_my_bookings_requires_login PASSED           [ 27%]
tests/test_bookings.py::test_my_bookings_returns_only_own_bookings_newest_first_with_event_details PASSED [ 28%]
tests/test_bookings.py::test_many_concurrent_multi_ticket_bookings_never_oversell PASSED [ 28%]
tests/test_bookings.py::test_cancel_booking_requires_login PASSED        [ 29%]
tests/test_bookings.py::test_cancel_booking_owner_succeeds_and_returns_seats PASSED [ 30%]
tests/test_bookings.py::test_cancel_booking_forbidden_for_other_user_and_admin PASSED [ 31%]
tests/test_bookings.py::test_cancel_missing_booking_returns_404 PASSED   [ 32%]
tests/test_bookings.py::test_cancel_booking_twice_returns_409_and_does_not_double_return_seats PASSED [ 33%]
tests/test_bookings.py::test_cancel_booking_after_event_start_returns_409 PASSED [ 34%]
tests/test_bookings.py::test_concurrent_cancels_return_seats_only_once PASSED [ 35%]
tests/test_bookings.py::test_partial_cancel_reduces_tickets_keeps_confirmed_and_returns_seats PASSED [ 36%]
tests/test_bookings.py::test_partial_cancel_rejects_invalid_ticket_counts_with_422[0] PASSED [ 37%]
tests/test_bookings.py::test_partial_cancel_rejects_invalid_ticket_counts_with_422[-1] PASSED [ 38%]
tests/test_bookings.py::test_partial_cancel_rejects_invalid_ticket_counts_with_422[1.5] PASSED [ 39%]
tests/test_bookings.py::test_partial_cancel_rejects_invalid_ticket_counts_with_422[2] PASSED [ 40%]
tests/test_bookings.py::test_partial_cancel_rejects_more_tickets_than_booked_with_409 PASSED [ 41%]
tests/test_bookings.py::test_concurrent_partial_cancels_conserve_seats_and_never_over_return PASSED [ 42%]
tests/test_create_admin_script.py::test_create_admin_creates_admin_user_from_env PASSED [ 42%]
tests/test_create_admin_script.py::test_create_admin_is_safe_to_run_twice PASSED [ 43%]
tests/test_create_admin_script.py::test_create_admin_promotes_existing_non_admin_user PASSED [ 44%]
tests/test_create_admin_script.py::test_create_admin_requires_env_vars[None-None] PASSED [ 45%]
tests/test_create_admin_script.py::test_create_admin_requires_env_vars[admin@example.com-None] PASSED [ 46%]
tests/test_create_admin_script.py::test_create_admin_requires_env_vars[None-AdminPassword123] PASSED [ 47%]
tests/test_create_admin_script.py::test_create_admin_requires_env_vars[-AdminPassword123] PASSED [ 48%]
tests/test_create_admin_script.py::test_create_admin_requires_env_vars[admin@example.com-] PASSED [ 49%]
tests/test_event_bookings.py::test_event_bookings_requires_admin PASSED  [ 50%]
tests/test_event_bookings.py::test_event_bookings_missing_event_returns_404 PASSED [ 51%]
tests/test_event_bookings.py::test_event_bookings_empty_event_returns_zero_total_and_empty_list PASSED [ 52%]
tests/test_event_bookings.py::test_event_bookings_lists_newest_first_excludes_cancelled_from_total_and_hides_hashes PASSED [ 53%]
tests/test_events.py::test_create_event_requires_admin PASSED            [ 54%]
tests/test_events.py::test_create_event_success_as_admin PASSED          [ 55%]
tests/test_events.py::test_create_event_converts_aware_datetime_to_utc PASSED [ 56%]
tests/test_events.py::test_create_event_duplicate_event_code_returns_409_with_clear_message PASSED [ 57%]
tests/test_events.py::test_create_event_invalid_values_return_422[overrides0] PASSED [ 57%]
tests/test_events.py::test_create_event_invalid_values_return_422[overrides1] PASSED [ 58%]
tests/test_events.py::test_create_event_invalid_values_return_422[overrides2] PASSED [ 59%]
tests/test_events.py::test_create_event_invalid_values_return_422[overrides3] PASSED [ 60%]
tests/test_events.py::test_create_event_invalid_values_return_422[overrides4] PASSED [ 61%]
tests/test_events.py::test_create_event_invalid_values_return_422[overrides5] PASSED [ 62%]
tests/test_events.py::test_create_event_invalid_values_return_422[overrides6] PASSED [ 63%]
tests/test_events.py::test_create_event_invalid_values_return_422[overrides7] PASSED [ 64%]
tests/test_events.py::test_create_event_invalid_values_return_422[overrides8] PASSED [ 65%]
tests/test_events.py::test_create_event_invalid_values_return_422[overrides9] PASSED [ 66%]
tests/test_events.py::test_create_event_invalid_values_return_422[overrides10] PASSED [ 67%]
tests/test_events.py::test_create_event_rejects_naive_datetime_without_timezone PASSED [ 68%]
tests/test_events.py::test_list_events_requires_login PASSED             [ 69%]
tests/test_events.py::test_list_events_returns_only_upcoming_soonest_first PASSED [ 70%]
tests/test_events.py::test_update_event_requires_admin PASSED            [ 71%]
tests/test_events.py::test_delete_event_requires_admin PASSED            [ 71%]
tests/test_events.py::test_update_and_delete_missing_event_return_404 PASSED [ 72%]
tests/test_events.py::test_update_event_keeping_own_code_succeeds PASSED [ 73%]
tests/test_events.py::test_update_event_changing_to_another_events_code_returns_409 PASSED [ 74%]
tests/test_events.py::test_delete_event_without_bookings_succeeds PASSED [ 75%]
tests/test_events.py::test_delete_event_with_confirmed_booking_returns_409_and_keeps_history PASSED [ 76%]
tests/test_events.py::test_delete_event_with_only_cancelled_bookings_soft_deletes_and_enforces_rules PASSED [ 77%]
tests/test_events.py::test_booking_cannot_be_created_while_event_is_being_deleted[False] PASSED [ 78%]
tests/test_events.py::test_booking_cannot_be_created_while_event_is_being_deleted[True] PASSED [ 79%]
tests/test_events.py::test_add_seats_requires_admin PASSED               [ 80%]
tests/test_events.py::test_add_seats_success_and_missing_event_404 PASSED [ 81%]
tests/test_events.py::test_add_seats_rejects_non_strict_positive_integer_with_422[0] PASSED [ 82%]
tests/test_events.py::test_add_seats_rejects_non_strict_positive_integer_with_422[-1] PASSED [ 83%]
tests/test_events.py::test_add_seats_rejects_non_strict_positive_integer_with_422[-10] PASSED [ 84%]
tests/test_events.py::test_add_seats_rejects_non_strict_positive_integer_with_422[1.5] PASSED [ 85%]
tests/test_events.py::test_add_seats_rejects_non_strict_positive_integer_with_422[5] PASSED [ 85%]
tests/test_events.py::test_add_seats_is_atomic_under_concurrent_requests PASSED [ 86%]
tests/test_events.py::test_startup_adds_deleted_at_column_to_legacy_events_table PASSED [ 87%]
tests/test_events_search.py::test_search_events_requires_login PASSED    [ 88%]
tests/test_events_search.py::test_search_events_partial_case_insensitive_name_and_venue PASSED [ 89%]
tests/test_events_search.py::test_search_events_by_category PASSED       [ 90%]
tests/test_events_search.py::test_search_events_date_from_and_date_to_inclusive PASSED [ 91%]
tests/test_events_search.py::test_search_events_min_price_and_max_price PASSED [ 92%]
tests/test_events_search.py::test_search_events_combined_filters PASSED  [ 93%]
tests/test_events_search.py::test_search_events_reversed_ranges_return_422 PASSED [ 94%]
tests/test_events_search.py::test_search_events_excludes_past_events_even_within_date_from PASSED [ 95%]
tests/test_setup.py::test_settings_load_from_environment PASSED          [ 96%]
tests/test_setup.py::test_db_session_uses_temporary_sqlite_file PASSED   [ 97%]
tests/test_setup.py::test_get_db_yields_session PASSED                   [ 98%]
tests/test_setup.py::test_create_app_returns_configured_fastapi PASSED   [ 99%]
tests/test_setup.py::test_cors_origins_loaded_from_environment PASSED    [100%]

============================== warnings summary ===============================
.venv\Lib\site-packages\fastapi\testclient.py:1
  C:\Users\vivek\OneDrive\Desktop\Assignment\Event-Ticket-Booking-System\backend\.venv\Lib\site-packages\fastapi\testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
    from starlette.testclient import TestClient as TestClient  # noqa

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=============================== tests coverage ================================
_______________ coverage: platform win32, python 3.11.7-final-0 _______________

Name                                     Stmts   Miss  Cover   Missing
----------------------------------------------------------------------
app\__init__.py                              0      0   100%
app\config.py                               17      0   100%
app\core\__init__.py                         0      0   100%
app\core\security.py                        31      3    90%   30-31, 34
app\database.py                             17      0   100%
app\dependencies.py                         30      2    93%   38, 42
app\main.py                                 35      1    97%   22
app\models\__init__.py                       4      0   100%
app\models\booking.py                       15      0   100%
app\models\event.py                         17      0   100%
app\models\types.py                         17      2    88%   18, 28
app\models\user.py                          11      0   100%
app\repositories\__init__.py                 0      0   100%
app\repositories\booking_repository.py      47      0   100%
app\repositories\event_repository.py        74      0   100%
app\repositories\user_repository.py         20      0   100%
app\routers\__init__.py                      0      0   100%
app\routers\auth.py                         23      0   100%
app\routers\bookings.py                     47      0   100%
app\routers\events.py                       53      0   100%
app\schemas\__init__.py                      0      0   100%
app\schemas\auth.py                         16      0   100%
app\schemas\booking.py                      35      0   100%
app\schemas\event.py                        49      0   100%
app\services\__init__.py                     0      0   100%
app\services\auth_service.py                30      1    97%   50
app\services\booking_service.py             65      0   100%
app\services\event_service.py               39      0   100%
----------------------------------------------------------------------
TOTAL                                      692      9    99%
======================= 107 passed, 1 warning in 22.48s =======================
```

---

## Frontend (`npm test` / Vitest)

```text
> event-ticket-booking-frontend@0.0.0 test
> vitest run


 RUN  v2.1.9 C:/Users/vivek/OneDrive/Desktop/Assignment/Event-Ticket-Booking-System/frontend

 ✓ src/lib/api.test.js (2 tests) 20ms
 ✓ src/App.test.jsx (1 test) 84ms
 ✓ src/App.auth.routes.test.jsx (4 tests) 1087ms
   ✓ Auth pages and protected routes > shows server validation errors on /register and redirects to /login on logout 777ms
 ✓ src/App.features.test.jsx (19 tests) 23532ms
   ✓ Auth and Events frontend flows > allows a user to register and shows duplicate-email errors 1645ms
   ✓ Auth and Events frontend flows > shows 401 error when login credentials are invalid 683ms
   ✓ Auth and Events frontend flows > logs in a normal user, lists upcoming events, hides admin form, and logs out 716ms
   ✓ Auth and Events frontend flows > shows empty state when no upcoming events exist 687ms
   ✓ Auth and Events frontend flows > allows an admin to create an event and shows duplicate event_code errors 3358ms
   ✓ Auth and Events frontend flows > toggles password visibility with the eye button while typing 358ms
   ✓ Auth and Events frontend flows > shows event ID and hides edit and delete buttons for normal users 674ms
   ✓ Auth and Events frontend flows > allows an admin to edit an event via PUT /api/events/{id} 1211ms
   ✓ Auth and Events frontend flows > allows an admin to delete an event and displays 409 booking conflict errors 731ms
   ✓ Auth and Events frontend flows > allows logged-in users to open top search, choose search basis filters, search, and reset 2468ms
   ✓ Auth and Events frontend flows > displays validation errors when search returns 422 1251ms
   ✓ Auth and Events frontend flows > opens ticket input on Book click, validates float/negative/zero, and confirms booking 1755ms
   ✓ Auth and Events frontend flows > displays booking error when booking fails and disables sold out events 885ms
   ✓ Auth and Events frontend flows > allows a logged-in user to view their bookings on the My Bookings tab 839ms
   ✓ Auth and Events frontend flows > allows an admin to add seats with strict positive integer validation 1513ms
   ✓ Auth and Events frontend flows > shows Cancel Booking only for confirmed upcoming bookings, asks confirmation, cancels, and handles errors 1088ms
   ✓ Auth and Events frontend flows > allows user to choose number of tickets to cancel with validation and partial update 2007ms
   ✓ Auth and Events frontend flows > hides View bookings button for normal users 661ms
   ✓ Auth and Events frontend flows > allows an admin to view event bookings table with loading, empty, and error states 1001ms

 Test Files  4 passed (4)
      Tests  26 passed (26)
   Start at  14:11:00
   Duration  26.49s (transform 278ms, setup 954ms, collect 1.45s, tests 24.72s, environment 5.20s, prepare 460ms)
```
