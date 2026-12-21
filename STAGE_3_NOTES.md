# Stage 3: the forecast as a web API (FastAPI)

## What changed
| File | Job |
|---|---|
| `api/main.py` | The web service. Runs the model once at start up, keeps the answer in memory, and serves it at five addresses |
| `tests/test_api.py` | Seven checks that call the API in memory (15 tests in total) |

## The endpoints
| Address | What it returns |
|---|---|
| `/` | Short description and the list of endpoints |
| `/health` | `ok` if the service is alive. Docker and the cloud use this in Stages 4 and 5 |
| `/forecast` | All three fuels, next three cycles. Add `?months_ahead=1` for the next cycle only |
| `/forecast/diesel` | One fuel (diesel, petrol or kerosene) |
| `/model-info` | Data fingerprint, last data month, inputs and hold lines |
| `/docs` | A page FastAPI builds by itself where anyone can try every endpoint |

## Why it matters
Until now only you could run the forecast, inside Python. Now any program can ask for it over the web and get JSON back: a website, an Excel sheet, a phone app, another analyst's code. That is the step that turns a model into a service.

1- Why compute once at start up? Working out the forecast and its error ranges takes about 10 to 30 seconds, because the model retrains for every past month since 2015. Doing that on every call would make each user wait and overload the server if many people called at once. The answer only changes when the data changes (once a month), so the service works it out once, keeps it in memory, and answers every call instantly.
2- What happens with /forecast/jetfuel or months_ahead=5? FastAPI rejects them straight away with error 422 and a clear message saying what's allowed (diesel, petrol or kerosene; months_ahead 1 to 3). That's better than letting the code run, which might crash with a confusing error or, worse, return a wrong number that looks real. Checking inputs at the door protects both the service and the person using it.
3- What is /health for? It's a quick "are you alive?" check. Docker and the cloud call it every few seconds. If it stops answering ok, they know the service has crashed and restart it automatically, with nobody watching. It's kept separate from /forecast so the check is fast and doesn't depend on the forecast data.
