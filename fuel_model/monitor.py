"""Monitoring: score every published forecast against EPRA's real Nairobi price, and watch for decay.

Grades (KSh per litre, set before the January 2027 announcement):
  excellent  within the tight band
  good       within the wider band
  acceptable inside the forecast's own likely range
  miss       outside the range
"""
import pandas as pd

from .config import DATA_DIR, FUELS

BANDS = {"diesel": (2.0, 4.0), "petrol": (1.0, 2.5), "kerosene": (1.5, 4.0)}
LEDGER = DATA_DIR / "published_forecasts.csv"
WINDOW = 6        # health looks at the last six scored cycles
MIN_SCORED = 3    # and says nothing until at least three are scored


def actual_nairobi(towns):
    """EPRA's final Nairobi price for each cycle (the last revision if EPRA changed it mid cycle)."""
    nbi = towns[towns["town"] == "Nairobi"].sort_values("from_date").drop_duplicates("cycle_month", keep="last")
    return {(r.cycle_month, f): getattr(r, f) for r in nbi.itertuples() for f in FUELS}


def grade(fuel, miss, inside_range):
    tight, wide = BANDS[fuel]
    if abs(miss) <= tight:
        return "excellent"
    if abs(miss) <= wide:
        return "good"
    return "acceptable" if inside_range else "miss"


def scorecard(ledger, actual):
    """One row per published forecast whose cycle EPRA has announced."""
    rows = []
    for r in ledger.to_dict("records"):
        act = actual.get((r["cycle"], r["fuel"]))
        if act is None or pd.isna(act):
            continue
        miss = round(r["forecast"] - act, 2)
        inside = r["low"] <= act <= r["high"]
        real_move, said_move = act - r["last_price"], r["forecast"] - r["last_price"]
        direction = (abs(real_move) < 0.5 and abs(said_move) < 0.5) or (real_move * said_move > 0)
        rows.append({**r, "epra_actual": act, "miss": miss, "abs_miss": abs(miss),
                     "no_change_miss": round(abs(r["last_price"] - act), 2), "inside_range": inside,
                     "direction_right": direction, "grade": grade(r["fuel"], miss, inside)})
    return pd.DataFrame(rows)


def health(card):
    """Per fuel: ok, watch or alert. Each cycle counts once: the first forecast published for it,
    so a later update can never improve the record after the fact."""
    out = {}
    if len(card):
        card = card.sort_values("made_on").drop_duplicates(["cycle", "fuel"], keep="first")
    for f in FUELS:
        c = card[card["fuel"] == f].sort_values("cycle").tail(WINDOW) if len(card) else card
        if len(c) < MIN_SCORED:
            out[f] = {"status": "waiting", "scored": int(len(c)), "reason": f"needs {MIN_SCORED} scored cycles"}
            continue
        model, naive = c["abs_miss"].mean(), c["no_change_miss"].mean()
        last_two_out = len(c) >= 2 and not c["inside_range"].tail(2).any()
        if model > naive or last_two_out:
            status = "alert"
            reason = ("model misses more than no change" if model > naive else "") + \
                     (" and " if model > naive and last_two_out else "") + \
                     ("last two outside the range" if last_two_out else "")
        elif model > 0.9 * naive:
            status, reason = "watch", "model only just beats no change"
        else:
            status, reason = "ok", "beats no change"
        out[f] = {"status": status, "scored": int(len(c)), "reason": reason,
                  "avg_miss_ksh": round(model, 2), "no_change_avg_miss_ksh": round(naive, 2),
                  "inside_range_share": round(c["inside_range"].mean(), 2),
                  "direction_right_share": round(c["direction_right"].mean(), 2)}
    return out


def load_ledger():
    return pd.read_csv(LEDGER, dtype={"cycle": str})


def load_towns():
    return pd.read_csv(DATA_DIR / "epra_pump_prices_all_towns.csv", parse_dates=["from_date", "to_date"])
