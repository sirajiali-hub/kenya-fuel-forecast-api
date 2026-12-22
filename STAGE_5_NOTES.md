# Stage 5: the service live in the cloud

## What changed
| File | Job |
|---|---|
| `api/precompute.py` | Works out the forecast while the Docker image is built and saves it as `api/forecast_cache.json` |
| `api/main.py` | Loads the saved forecast at start up instead of computing it, so the service starts in seconds |
| `Dockerfile` | Runs the precompute step during the build |

Render builds the Dockerfile straight from GitHub and runs it on its free tier.

1- Why build time, and what's the trade-off? Working out the forecast takes minutes on a tiny free server, and Render restarts the service every time it wakes from sleep. Doing it once during the build means every start up just loads a saved file in about a second. The trade-off: the forecast is frozen at build time. When new data arrives (for example after EPRA's 14 January announcement), the image must be rebuilt to update it. Stage 7 will do that automatically each month.
2- What does the 15-minute sleep mean? After 15 minutes with no visitors, Render switches the service off to save resources. The next visitor waits about 30 to 60 seconds while it wakes up, and after that it answers instantly. Why that's fine here: the forecast only changes once a month, and the users are people checking it now and then (recruiters, contacts, you), not a bank needing an answer in milliseconds. Paying to keep it always on would buy nothing useful.
3- Why does the same Dockerfile run everywhere? The container carries everything it needs: its own Linux, Python 3.13, the exact pinned package versions, your code and your data. Each platform just needs to run containers, and they all speak the same Docker standard. The one thing that differs between platforms, the port, is read from the PORT setting rather than fixed in the code. That's why it moved between your laptop and Render without a single code change.
