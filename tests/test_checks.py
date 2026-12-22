"""The data checks that guard monthly retraining."""
import pandas as pd
import pytest

from fuel_model.checks import check_fuel_table
from fuel_model.config import DATA_DIR


@pytest.fixture(scope="module")
def table():
    return pd.read_csv(DATA_DIR / "fuel_data.csv", index_col=0, parse_dates=True)


def test_unchanged_data_passes(table):
    assert check_fuel_table(table, table.copy()) == []


def test_a_new_month_passes(table):
    new = table.copy()
    m = new.index.max() + pd.DateOffset(months=1)
    new.loc[m] = new.iloc[-1] * 1.02
    assert check_fuel_table(table, new) == []


def test_changed_history_is_caught(table):
    new = table.copy()
    new.loc[new.index[50:60], "diesel"] += 5
    assert any("past values changed" in p for p in check_fuel_table(table, new))


def test_impossible_jump_is_caught(table):
    new = table.copy()
    m = new.index.max() + pd.DateOffset(months=1)
    new.loc[m] = new.iloc[-1]
    new.loc[m, "petrol"] *= 1.6
    assert any("petrol" in p and "move" in p for p in check_fuel_table(table, new))


def test_empty_latest_month_is_caught(table):
    new = table.copy()
    m = new.index.max() + pd.DateOffset(months=1)
    new.loc[m] = new.iloc[-1]
    new.loc[m, "kerosene"] = None
    assert any("kerosene: latest month is empty" in p for p in check_fuel_table(table, new))
