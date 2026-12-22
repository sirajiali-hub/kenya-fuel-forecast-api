"""Data checks run before any retraining. If a check fails, the new data is not used."""
import pandas as pd

from .config import FUELS

MAX_PUMP_MOVE = 25   # % in one month; EPRA has never moved prices this much
MAX_WORLD_MOVE = 50  # % in one month for monthly average world prices


def check_fuel_table(old, new):
    """Compare the fuel table before and after the update. Returns a list of problems (empty means OK)."""
    problems = []
    if new.index.max() < old.index.max():
        problems.append(f"latest month went backwards: {old.index.max():%Y-%m} to {new.index.max():%Y-%m}")
    shared = old.index.intersection(new.index)
    for col in FUELS + ["brent_usd", "kes_per_usd"]:
        before, after = old.loc[shared, col], new.loc[shared, col]
        changed = (before.notna() & after.notna() & ((before - after).abs() > 0.01)).sum()
        lost = (before.notna() & after.isna()).sum()
        if lost:
            problems.append(f"{col}: {lost} past values disappeared")
        if changed > 2:  # the last month or two can be revised; older history should not change
            problems.append(f"{col}: {changed} past values changed")
    recent = new.loc[new.index >= new.index.max() - pd.DateOffset(months=3)]
    for col in FUELS:
        move = recent[col].pct_change(fill_method=None).abs().max() * 100
        if move > MAX_PUMP_MOVE:
            problems.append(f"{col}: a {move:.0f}% move in one month, check the data")
    move = recent["brent_usd"].pct_change(fill_method=None).abs().max() * 100
    if move > MAX_WORLD_MOVE:
        problems.append(f"brent_usd: a {move:.0f}% move in one month, check the data")
    for col in FUELS + ["kes_per_usd"]:
        if pd.isna(new[col].iloc[-1]):
            problems.append(f"{col}: latest month is empty")
    return problems
