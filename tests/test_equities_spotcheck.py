"""Tests for scripts/equities_spotcheck.py — Gate-1 H2 retail delisting spot-check.

Verdict-logic tests only (no network). Fixture payloads use the real
Nasdaq Data Link datatables JSON shape (``datatable.columns`` +
``datatable.data`` row-arrays) so the parser is exercised against the
actual API response format per the project's testing rules.

Protocol under test: docs/equities_pivot/GATE1_RETAIL_DELISTING_SPOTCHECK_PROTOCOL.md
- bankruptcies (LEH, WAMUQ, optional ENE): series must extend THROUGH the
  delisting and terminal value must be ≈ $0 (not a silent stop at a
  non-zero distressed price)
- cash mergers (TWTR $54.20, ATVI $95.00): final close must sit at/near
  the cash takeout price
- overall H2 PASS requires >=1 bankruptcy PASS AND >=1 cash-merger PASS
"""

from __future__ import annotations

from datetime import date

import pytest

from scripts.equities_spotcheck import (
    EXPECTATIONS,
    PriceRow,
    TickerExpectation,
    evaluate_ticker,
    overall_verdict,
    parse_datatable_response,
)

# ---------------------------------------------------------------------------
# Fixtures — real Sharadar SEP datatables response shape
# ---------------------------------------------------------------------------


def _sep_payload(rows: list[list]) -> dict:
    """Wrap row-arrays in the Nasdaq Data Link datatables envelope."""
    return {
        "datatable": {
            "data": rows,
            "columns": [
                {"name": "ticker", "type": "String"},
                {"name": "date", "type": "Date"},
                {"name": "close", "type": "BigDecimal(34,12)"},
                {"name": "closeadj", "type": "BigDecimal(34,12)"},
            ],
        },
        "meta": {"next_cursor_id": None},
    }


def _bankruptcy_exp(**overrides) -> TickerExpectation:
    defaults = dict(
        ticker="LEH",
        kind="bankruptcy",
        min_last_date=date(2008, 9, 15),
        terminal_max=1.00,
        cash_price=None,
    )
    defaults.update(overrides)
    return TickerExpectation(**defaults)


def _merger_exp(**overrides) -> TickerExpectation:
    defaults = dict(
        ticker="TWTR",
        kind="cash_merger",
        min_last_date=date(2022, 10, 25),
        terminal_max=None,
        cash_price=54.20,
    )
    defaults.update(overrides)
    return TickerExpectation(**defaults)


# ---------------------------------------------------------------------------
# Parser
# ---------------------------------------------------------------------------


class TestParseDatatableResponse:
    def test_maps_columns_by_name(self):
        payload = _sep_payload(
            [
                ["LEH", "2008-09-12", 3.65, 3.65],
                ["LEH", "2008-09-17", 0.13, 0.13],
            ]
        )
        rows = parse_datatable_response(payload)
        assert rows == [
            PriceRow(date(2008, 9, 12), 3.65, 3.65),
            PriceRow(date(2008, 9, 17), 0.13, 0.13),
        ]

    def test_sorts_ascending_by_date(self):
        payload = _sep_payload(
            [
                ["LEH", "2008-09-17", 0.13, 0.13],
                ["LEH", "2008-09-12", 3.65, 3.65],
            ]
        )
        rows = parse_datatable_response(payload)
        assert rows[0].date < rows[1].date

    def test_column_order_independent(self):
        payload = {
            "datatable": {
                "data": [[3.65, "2008-09-12", "LEH", 3.60]],
                "columns": [
                    {"name": "close", "type": "BigDecimal(34,12)"},
                    {"name": "date", "type": "Date"},
                    {"name": "ticker", "type": "String"},
                    {"name": "closeadj", "type": "BigDecimal(34,12)"},
                ],
            },
            "meta": {"next_cursor_id": None},
        }
        rows = parse_datatable_response(payload)
        assert rows == [PriceRow(date(2008, 9, 12), 3.65, 3.60)]

    def test_empty_data_returns_empty_list(self):
        assert parse_datatable_response(_sep_payload([])) == []


# ---------------------------------------------------------------------------
# Bankruptcy evaluation
# ---------------------------------------------------------------------------


class TestBankruptcyEvaluation:
    def test_low_price_is_only_a_proxy(self):
        rows = [
            PriceRow(date(2008, 9, 8), 14.15, 14.15),
            PriceRow(date(2008, 9, 12), 3.65, 3.65),
            PriceRow(date(2008, 9, 17), 0.13, 0.13),
        ]
        result = evaluate_ticker(_bankruptcy_exp(), rows)
        assert result["verdict"] == "INCOMPLETE"
        assert result["price_series_reaches_proxy_date"] is True
        assert result["price_proxy_matches"] is True

    def test_silent_stop_before_delisting_fails(self):
        # Series truncated at the last pre-bankruptcy NYSE close — the
        # exact FAIL signature the protocol targets.
        rows = [
            PriceRow(date(2008, 9, 8), 14.15, 14.15),
            PriceRow(date(2008, 9, 12), 3.65, 3.65),
        ]
        result = evaluate_ticker(_bankruptcy_exp(), rows)
        assert result["verdict"] == "INCOMPLETE"
        assert result["price_series_reaches_proxy_date"] is False

    def test_nonzero_terminal_price_fails(self):
        # Extends past the filing date but never registers the collapse.
        rows = [
            PriceRow(date(2008, 9, 12), 3.65, 3.65),
            PriceRow(date(2008, 9, 30), 2.50, 2.50),
        ]
        result = evaluate_ticker(_bankruptcy_exp(), rows)
        assert result["verdict"] == "INCOMPLETE"
        assert result["price_series_reaches_proxy_date"] is True
        assert result["price_proxy_matches"] is False

    def test_no_data_is_fail_with_status(self):
        result = evaluate_ticker(_bankruptcy_exp(), [])
        assert result["verdict"] == "INCOMPLETE"
        assert result["status"] == "no_data"


# ---------------------------------------------------------------------------
# Cash-merger evaluation
# ---------------------------------------------------------------------------


class TestCashMergerEvaluation:
    def test_near_cash_price_is_only_a_proxy(self):
        rows = [
            PriceRow(date(2022, 10, 26), 53.35, 53.35),
            PriceRow(date(2022, 10, 27), 53.86, 53.86),
        ]
        result = evaluate_ticker(_merger_exp(), rows)
        assert result["verdict"] == "INCOMPLETE"
        assert result["price_proxy_matches"] is True

    def test_far_from_cash_price_fails(self):
        rows = [
            PriceRow(date(2022, 10, 26), 44.10, 44.10),
            PriceRow(date(2022, 10, 27), 44.00, 44.00),
        ]
        result = evaluate_ticker(_merger_exp(), rows)
        assert result["verdict"] == "INCOMPLETE"
        assert result["price_proxy_matches"] is False

    def test_truncated_before_close_date_fails(self):
        rows = [PriceRow(date(2022, 9, 30), 43.90, 43.90)]
        result = evaluate_ticker(_merger_exp(), rows)
        assert result["verdict"] == "INCOMPLETE"
        assert result["price_series_reaches_proxy_date"] is False

    def test_uses_unadjusted_close_for_price_match(self):
        # closeadj may drift from close via retroactive adjustments; the
        # cash-price comparison must use the raw close field.
        rows = [PriceRow(date(2022, 10, 27), 53.86, 48.20)]
        result = evaluate_ticker(_merger_exp(), rows)
        assert result["verdict"] == "INCOMPLETE"


# ---------------------------------------------------------------------------
# Overall protocol verdict
# ---------------------------------------------------------------------------


def _res(ticker: str, kind: str, verdict: str, optional: bool = False) -> dict:
    return {
        "ticker": ticker,
        "kind": kind,
        "verdict": verdict,
        "optional": optional,
        "status": "evaluated" if verdict in ("PASS", "FAIL") else verdict,
    }


class TestOverallVerdict:
    def test_pass_needs_one_bankruptcy_and_one_merger(self):
        results = [
            _res("LEH", "bankruptcy", "PASS"),
            _res("WAMUQ", "bankruptcy", "FAIL"),
            _res("TWTR", "cash_merger", "PASS"),
            _res("ATVI", "cash_merger", "FAIL"),
        ]
        assert overall_verdict(results)["h2_verdict"] == "PASS"

    def test_no_bankruptcy_pass_fails(self):
        results = [
            _res("LEH", "bankruptcy", "FAIL"),
            _res("TWTR", "cash_merger", "PASS"),
        ]
        assert overall_verdict(results)["h2_verdict"] == "FAIL"

    def test_no_merger_pass_fails(self):
        results = [
            _res("LEH", "bankruptcy", "PASS"),
            _res("TWTR", "cash_merger", "FAIL"),
        ]
        assert overall_verdict(results)["h2_verdict"] == "FAIL"

    def test_fetch_error_yields_incomplete(self):
        results = [
            _res("LEH", "bankruptcy", "PASS"),
            {
                "ticker": "TWTR",
                "kind": "cash_merger",
                "verdict": "ERROR",
                "optional": False,
                "status": "fetch_error",
            },
        ]
        assert overall_verdict(results)["h2_verdict"] == "INCOMPLETE"

    def test_optional_ticker_error_does_not_block(self):
        results = [
            _res("LEH", "bankruptcy", "PASS"),
            _res("TWTR", "cash_merger", "PASS"),
            {
                "ticker": "ENE",
                "kind": "bankruptcy",
                "verdict": "ERROR",
                "optional": True,
                "status": "fetch_error",
            },
        ]
        assert overall_verdict(results)["h2_verdict"] == "PASS"


# ---------------------------------------------------------------------------
# Pre-committed expectations (anti-cherry-pick: fixed by the protocol)
# ---------------------------------------------------------------------------


class TestExpectationsPrecommitted:
    def test_protocol_tickers_present(self):
        tickers = {e.ticker for e in EXPECTATIONS}
        assert {"LEH", "WAMUQ", "TWTR", "ATVI"} <= tickers

    def test_ene_is_optional(self):
        ene = [e for e in EXPECTATIONS if e.ticker == "ENE"]
        assert len(ene) == 1 and ene[0].optional is True

    def test_merger_cash_prices_match_protocol(self):
        by_ticker = {e.ticker: e for e in EXPECTATIONS}
        assert by_ticker["TWTR"].cash_price == pytest.approx(54.20)
        assert by_ticker["ATVI"].cash_price == pytest.approx(95.00)

    def test_kinds_are_valid(self):
        assert all(e.kind in ("bankruptcy", "cash_merger") for e in EXPECTATIONS)


def test_price_proxies_cannot_establish_terminal_total_return():
    # Both passed previously although neither row establishes cancellation or
    # the shareholder's merger distribution and total return.
    bankruptcy = evaluate_ticker(_bankruptcy_exp(), [PriceRow(date(2008, 9, 17), .13, .13)])
    merger = evaluate_ticker(_merger_exp(), [PriceRow(date(2022, 10, 27), 53.86, 53.86)])
    assert bankruptcy["verdict"] == "INCOMPLETE"
    assert merger["verdict"] == "INCOMPLETE"
    assert bankruptcy["terminal_captured"] is None
    assert merger["terminal_captured"] is None
    assert overall_verdict([bankruptcy, merger])["h2_verdict"] == "INCOMPLETE"
    assert "total_return" in bankruptcy["required_terminal_evidence"]


def test_http_error_does_not_publish_vendor_secret(tmp_path, monkeypatch, caplog):
    import json
    import requests
    from scripts import equities_spotcheck as spotcheck
    sentinel = "OFFLINE_VENDOR_SECRET_7F8F"
    monkeypatch.setattr("sys.argv", ["equities_spotcheck", "--api-key", sentinel,
                                   "--out-dir", str(tmp_path)])
    def fail(*args, **kwargs):
        raise requests.HTTPError(f"403 for url: https://data.nasdaq.com/v3/SEP?api_key={sentinel}")
    monkeypatch.setattr(spotcheck, "fetch_sharadar_sep", fail)
    assert spotcheck.main() == 0
    assert sentinel not in caplog.text
    for path in tmp_path.iterdir():
        assert sentinel not in path.read_text()
    report = json.loads(next(tmp_path.glob("*.json")).read_text())
    assert report["overall"]["h2_verdict"] == "INCOMPLETE"
