# Stage 5: the service live in the cloud

## What changed
| File | Job |
|---|---|
| `api/precompute.py` | Works out the forecast while the Docker image is built and saves it as `api/forecast_cache.json` |
| `api/main.py` | Loads the saved forecast at start up instead of computing it, so the service starts in seconds |
| `Dockerfile` | Runs the precompute step during the build |

Render builds the Dockerfile straight from GitHub and runs it on its free tier.

## My answers (write them in your own words)
1. Why move the forecast calculation from start up to build time, and what is the trade off?
2. Render's free service sleeps after 15 idle minutes. What does that mean for the first visitor, and why is it acceptable here?
3. Why could the same Dockerfile run on your laptop, Google Cloud Run, Hugging Face and Render without changes?
