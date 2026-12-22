# Stage 6: a logging database (Neon Postgres)

## What changed
| File | Job |
|---|---|
| `api/db.py` | Two tables. `forecasts`: every forecast the service publishes, with its data fingerprint. `requests`: every call (time, address, status, how long it took; no IP addresses) |
| `api/main.py` | Saves the forecast at start up (once per data version), logs each request, and adds `/history` and `/usage` |
| `fuel_model/data.py` | The data fingerprint now ignores Windows line endings, so it is the same on your laptop, GitHub and Render |
| `tests/test_db.py` | Five checks on a temporary database (20 tests in total) |

## Why it matters
Until now a forecast disappeared when the next one replaced it. Now there is a permanent record of what the model said, when, and from which data. That record is what Stage 8 scores against EPRA's real prices, and it is proof that nobody changed a forecast after the fact.

## My answers (write them in your own words)
1. Why does the `forecasts` table have a rule that allows only one row per data fingerprint, fuel, cycle and months ahead?
2. Why is the database address kept in a Render setting called DATABASE_URL instead of in the code?
3. If Neon is down, what happens to someone calling `/forecast`, and why was it built that way?
