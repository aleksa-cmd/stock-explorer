import pandas as pd
import pytest
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app import compute_top_grower, compute_most_volatile, compute_investment


def make_df():
    return pd.DataFrame({
        "date": pd.date_range("2018-01-01", periods=5),
        "AAPL": [1.0, 1.10, 0.90, 1.20, 2.00],
        "MSFT": [1.0, 1.02, 1.04, 1.06, 3.00],
        "GOOG": [1.0, 1.01, 1.02, 1.03, 1.50],
    })


# compute_top_grower
def test_top_grower_picks_highest_final_value():
    df = make_df()
    ticker, pct = compute_top_grower(df, ["AAPL", "MSFT", "GOOG"])
    assert ticker == "MSFT"
    assert abs(pct - 200.0) < 0.01  # (3.0 - 1) * 100

def test_top_grower_single_stock():
    df = make_df()
    ticker, pct = compute_top_grower(df, ["AAPL"])
    assert ticker == "AAPL"
    assert abs(pct - 100.0) < 0.01  # (2.0 - 1) * 100


# compute_most_volatile
def test_most_volatile_picks_highest_std():
    df = make_df()
    ticker, std = compute_most_volatile(df, ["AAPL", "GOOG"])
    # AAPL swings more than GOOG
    assert ticker == "AAPL"
    assert std > 0

def test_most_volatile_returns_decimal_not_percent():
    df = make_df()
    _, std = compute_most_volatile(df, ["AAPL", "MSFT"])
    assert std < 1.0  # it's a proportion, not 184%


# compute_investment
def test_investment_multiplies_amount_by_final_value():
    df = make_df()
    result = compute_investment(df, "MSFT", 1000.0)
    assert abs(result - 3000.0) < 0.01

def test_investment_default_amount_is_1000():
    df = make_df()
    result = compute_investment(df, "MSFT")
    assert abs(result - 3000.0) < 0.01

def test_investment_custom_amount():
    df = make_df()
    result = compute_investment(df, "AAPL", 500.0)
    assert abs(result - 1000.0) < 0.01  # 500 * 2.0
