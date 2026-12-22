"""Loading the data and turning it into model inputs."""
import hashlib

import pandas as pd

from .config import DATA_DIR, FEATURES, FRED_FILE, INPUT


def fred_monthly(name, data_dir=DATA_DIR):
    """Monthly average of a daily FRED price series."""
    d = pd.read_csv(data_dir / "fred" / f"{name}.csv", parse_dates=["date"])
    return d.set_index("date")["value"].resample("MS").mean()


def load_fuel_data(data_dir=DATA_DIR):
    """National pump prices plus world prices converted to KSh per litre."""
    fuel = pd.read_csv(data_dir / "fuel_data.csv", index_col=0, parse_dates=True)
    for f, name in FRED_FILE.items():
        if f == "diesel":
            continue  # diesel follows crude, not the refined diesel price
        fuel[f + "_ref_kes_litre"] = fred_monthly(name, data_dir).reindex(fuel.index) * fuel["kes_per_usd"] / 3.785
    fuel["crude_kes_litre"] = fuel["brent_usd"] * fuel["kes_per_usd"] / 159
    return fuel


def load_town_prices(data_dir=DATA_DIR):
    """EPRA prices for every town, keeping the latest revision of each cycle."""
    towns = pd.read_csv(data_dir / "epra_pump_prices_all_towns.csv", parse_dates=["from_date"])
    return towns.sort_values("from_date").drop_duplicates(["cycle_month", "town"], keep="last")


def nairobi_prices(towns):
    nbi = towns[towns["town"] == "Nairobi"].copy()
    nbi.index = pd.to_datetime(nbi["cycle_month"])
    return nbi


def build_features(fuel, f):
    """Monthly % change in the pump price (target) and in its world price one and two months earlier."""
    inp = fuel[INPUT[f]].pct_change(fill_method=None) * 100
    X = pd.DataFrame(index=fuel.index)
    X["chg"] = fuel[f].pct_change(fill_method=None) * 100
    X[FEATURES[0]] = inp.shift(1)
    X[FEATURES[1]] = inp.shift(2)
    return X, inp


def data_fingerprint(data_dir=DATA_DIR):
    """A short code that changes whenever any input file changes, so every run shows exactly which data it used."""
    files = [data_dir / "fuel_data.csv", data_dir / "epra_pump_prices_all_towns.csv"]
    files += [data_dir / "fred" / f"{n}.csv" for n in FRED_FILE.values()] + [data_dir / "fred" / "DCOILBRENTEU.csv"]
    h = hashlib.sha256()
    for p in files:
        if p.exists():
            h.update(p.read_bytes().replace(b"\r\n", b"\n"))  # same code on Windows and Linux
    return h.hexdigest()[:12]
