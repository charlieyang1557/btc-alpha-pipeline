"""Adapt synthetic trade fixtures to the engine's per-window position contract.

Only these test fixtures derive positions from their specified trade intervals.
Production floor consumers require directly observed per-bar broker positions.
"""
import pandas as pd


def with_window_positions(result, kwargs):
    index = result.equity_curve.index
    positions = pd.Series(0., index=index)
    for trade in result.trades:
        entered = pd.to_datetime(trade["entry_time_utc"], utc=True)
        exited = pd.to_datetime(trade["exit_time_utc"], utc=True)
        positions.loc[(index >= entered) & (index < exited)] = 1.
    # Clip a fixture's synthetic history to the requested fresh engine window.
    # Open terminal exposure survives in positions; incomplete trades do not
    # appear among the engine's completed round trips.
    if kwargs.get("start_date") is not None and kwargs.get("end_date") is not None:
        lo = pd.to_datetime(kwargs["start_date"], utc=True)
        hi = pd.to_datetime(kwargs["end_date"], utc=True)
        mask = (index >= lo) & (index <= hi)
        positions = positions[mask]
        result.equity_curve = result.equity_curve[mask]
        result.trades = [t for t in result.trades
                         if lo <= pd.to_datetime(t["entry_time_utc"], utc=True)
                         and pd.to_datetime(t["exit_time_utc"], utc=True) <= hi]
    result.positions = positions
    return result
