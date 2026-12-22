"""Work out the forecast once and save it, so the web service can start instantly.
The Dockerfile runs this while building the image: python -m api.precompute"""
from api.main import CACHE, STATE, compute

if __name__ == "__main__":
    compute()
    CACHE.write_text(STATE["response"].model_dump_json(indent=1))
    print(f"Saved {len(STATE['response'].forecasts)} forecasts to {CACHE}")
