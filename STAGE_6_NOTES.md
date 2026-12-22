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

1- Why only one row per fingerprint, fuel, cycle and months ahead? On the free tier, Render restarts your service every time it wakes from sleep, which could be many times a day. Each start up tries to save the forecast. Without the rule, the table would fill with the same forecast repeated hundreds of times, and counting or scoring would be wrong. The rule means a forecast is saved once per data version. A new row only appears when the data really changes, and that's exactly when there's a genuinely new forecast to record.
2- Why keep the address in DATABASE_URL? The address contains the database password. Your code is public on GitHub, so anything in the code can be read by anyone, and bots scan GitHub for leaked passwords all the time. Keeping it in a Render setting means only Render and you can see it. As a bonus, you can switch to another database just by changing the setting, without touching the code.
3- What happens if Neon is down? /forecast still works normally. The forecast is held in memory from the saved file, and the database is only used for logging. Every database call is wrapped so that a failure only writes a warning in the logs and never breaks the answer. The main job of the service is giving the forecast; logging is useful but secondary, so it should never be able to take the main job down with it.
