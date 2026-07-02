"""
Gate-1 H2 retail delisting-return spot-check harness (Sharadar SEP).

Executes docs/equities_pivot/GATE1_RETAIL_DELISTING_SPOTCHECK_PROTOCOL.md:
fetch the protocol's pre-committed tickers from the Sharadar SEP table via
the Nasdaq Data Link datatables API and check, per ticker, that

  1. the price series extends THROUGH the delisting (no silent stop at the
     last exchange-traded price), and
  2. the terminal value is correctly signed — bankruptcy ~ $0 (approx
     -100% total return); cash merger ~ the cash takeout price.

Overall H2 verdict per the protocol: PASS requires >=1 bankruptcy PASS
AND >=1 cash-merger PASS. FAIL means the vendor's delisting handling is
biased (drop it for go/no-go data).

Operational thresholds (min_last_date / terminal_max / tolerance) are
pre-committed in EXPECTATIONS below, recorded in the emitted report, and
were fixed before any vendor data was viewed (anti-hindsight).

Read-only with respect to the repo's research data: writes only a JSON +
markdown report under data/equities_spotcheck/.

Usage:
    python -m scripts.equities_spotcheck --dry-run
    python -m scripts.equities_spotcheck                    # key from env/.env
    python -m scripts.equities_spotcheck --api-key KEY --include-optional

The API key comes from --api-key, else the NASDAQ_DATA_LINK_API_KEY
environment variable (loaded from the project .env via python-dotenv).
A free Nasdaq Data Link account key suffices for the SHARADAR sample
tier; without any Sharadar entitlement the API returns HTTP 403, which
the report records as fetch_error (verdict INCOMPLETE).
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, NamedTuple

from dotenv import load_dotenv

# load_dotenv() must run before any env reads (project security rule).
PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

import requests  # noqa: E402  (import after load_dotenv per project convention)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%SZ",
)
logging.Formatter.converter = __import__("time").gmtime
logger = logging.getLogger(__name__)

API_BASE = "https://data.nasdaq.com/api/v3/datatables/SHARADAR/SEP.json"
DEFAULT_OUT_DIR = PROJECT_ROOT / "data" / "equities_spotcheck"


class PriceRow(NamedTuple):
    """One SEP row: trading date, raw close, split+dividend-adjusted close."""

    date: date
    close: float
    closeadj: float


@dataclass(frozen=True)
class TickerExpectation:
    """Pre-committed pass criteria for one protocol ticker.

    Attributes:
        ticker: Vendor ticker symbol as named in the protocol.
        kind: "bankruptcy" or "cash_merger".
        min_last_date: series must extend at least to this date for the
            terminal event to count as captured (extends-through check).
        terminal_max: bankruptcies only — final closeadj must be <= this
            (a series stopping at a higher distressed price is the FAIL
            signature the protocol targets).
        cash_price: cash mergers only — final raw close must sit within
            tolerance_pct of this takeout price.
        tolerance_pct: merger price tolerance, percent.
        optional: optional tickers do not block the overall verdict.
        note: provenance note recorded in the report.
    """

    ticker: str
    kind: str
    min_last_date: date
    terminal_max: float | None
    cash_price: float | None
    tolerance_pct: float = 3.0
    optional: bool = False
    note: str = ""


# Protocol tickers are pre-committed in the protocol doc; the operational
# thresholds below were fixed 2026-07-02 BEFORE any vendor data was viewed.
EXPECTATIONS: tuple[TickerExpectation, ...] = (
    TickerExpectation(
        ticker="LEH",
        kind="bankruptcy",
        min_last_date=date(2008, 9, 15),
        terminal_max=1.00,
        cash_price=None,
        note="Lehman Brothers; Ch.11 filing 2008-09-15; traded ~$0.05-0.30 after",
    ),
    TickerExpectation(
        ticker="WAMUQ",
        kind="bankruptcy",
        min_last_date=date(2008, 9, 26),
        terminal_max=0.50,
        cash_price=None,
        note="Washington Mutual post-petition OTC ticker; holding co. filed 2008-09-26",
    ),
    TickerExpectation(
        ticker="ENE",
        kind="bankruptcy",
        min_last_date=date(2001, 12, 2),
        terminal_max=1.00,
        cash_price=None,
        optional=True,
        note="Enron; Ch.11 filing 2001-12-02; optional (pre-dates Sharadar 1998+ core coverage margin)",
    ),
    TickerExpectation(
        ticker="TWTR",
        kind="cash_merger",
        min_last_date=date(2022, 10, 25),
        terminal_max=None,
        cash_price=54.20,
        note="Twitter cash merger $54.20; last NYSE session 2022-10-27",
    ),
    TickerExpectation(
        ticker="ATVI",
        kind="cash_merger",
        min_last_date=date(2023, 10, 10),
        terminal_max=None,
        cash_price=95.00,
        note="Activision Blizzard cash merger $95.00; last session 2023-10-12",
    ),
)


def parse_datatable_response(payload: dict[str, Any]) -> list[PriceRow]:
    """Map a Nasdaq Data Link datatables JSON payload to sorted PriceRows.

    Columns are located by name (order-independent). Rows are sorted
    ascending by date.
    """
    table = payload["datatable"]
    names = [c["name"] for c in table["columns"]]
    idx = {name: names.index(name) for name in ("date", "close", "closeadj")}
    rows = [
        PriceRow(
            date.fromisoformat(r[idx["date"]]),
            float(r[idx["close"]]),
            float(r[idx["closeadj"]]),
        )
        for r in table["data"]
    ]
    return sorted(rows, key=lambda r: r.date)


def evaluate_ticker(exp: TickerExpectation, rows: list[PriceRow]) -> dict[str, Any]:
    """Apply the protocol's two per-ticker checks to a price series.

    Returns a result dict with `verdict` PASS/FAIL, the two check booleans,
    and the terminal observations used, so the report is auditable.
    """
    base: dict[str, Any] = {
        "ticker": exp.ticker,
        "kind": exp.kind,
        "optional": exp.optional,
        "expectation": {
            "min_last_date": exp.min_last_date.isoformat(),
            "terminal_max": exp.terminal_max,
            "cash_price": exp.cash_price,
            "tolerance_pct": exp.tolerance_pct,
        },
    }
    if not rows:
        return {
            **base,
            "status": "no_data",
            "verdict": "FAIL",
            "extends_through_delisting": False,
            "terminal_captured": False,
            "detail": "vendor returned no rows for this ticker (delisted name absent)",
        }

    last = rows[-1]
    peak_closeadj = max(r.closeadj for r in rows)
    extends_through = last.date >= exp.min_last_date

    if exp.kind == "bankruptcy":
        assert exp.terminal_max is not None
        terminal_captured = last.closeadj <= exp.terminal_max
        detail = (
            f"last bar {last.date} closeadj {last.closeadj:.4f} "
            f"(peak {peak_closeadj:.2f}, terminal return "
            f"{(last.closeadj / peak_closeadj - 1) * 100:.1f}% from peak)"
        )
    else:  # cash_merger — compare on the RAW close (closeadj can drift)
        assert exp.cash_price is not None
        terminal_captured = (
            abs(last.close - exp.cash_price) / exp.cash_price * 100 <= exp.tolerance_pct
        )
        detail = f"last bar {last.date} close {last.close:.2f} vs cash {exp.cash_price:.2f}"

    verdict = "PASS" if (extends_through and terminal_captured) else "FAIL"
    return {
        **base,
        "status": "evaluated",
        "verdict": verdict,
        "extends_through_delisting": extends_through,
        "terminal_captured": terminal_captured,
        "last_date": last.date.isoformat(),
        "last_close": last.close,
        "last_closeadj": last.closeadj,
        "peak_closeadj": peak_closeadj,
        "n_rows": len(rows),
        "detail": detail,
    }


def overall_verdict(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Protocol rule: H2 PASS iff >=1 bankruptcy PASS AND >=1 merger PASS.

    A fetch error on a non-optional ticker makes the run INCOMPLETE
    (cannot conclude either way); optional-ticker errors are ignored.
    """
    required_errors = [
        r for r in results if r["status"] == "fetch_error" and not r["optional"]
    ]
    if required_errors:
        return {
            "h2_verdict": "INCOMPLETE",
            "reason": f"fetch errors on required tickers: "
            f"{[r['ticker'] for r in required_errors]}",
        }
    bankruptcy_pass = any(
        r["kind"] == "bankruptcy" and r["verdict"] == "PASS" for r in results
    )
    merger_pass = any(
        r["kind"] == "cash_merger" and r["verdict"] == "PASS" for r in results
    )
    if bankruptcy_pass and merger_pass:
        return {
            "h2_verdict": "PASS",
            "reason": ">=1 bankruptcy ~ -100% AND >=1 cash merger at takeout price",
        }
    return {
        "h2_verdict": "FAIL",
        "reason": f"bankruptcy_pass={bankruptcy_pass}, merger_pass={merger_pass} "
        "(protocol requires both)",
    }


def fetch_sharadar_sep(
    ticker: str, api_key: str, timeout_s: float = 30.0
) -> list[PriceRow]:
    """Fetch the full SEP daily series for one ticker (paginates on cursor)."""
    rows: list[PriceRow] = []
    cursor: str | None = None
    while True:
        params: dict[str, str] = {
            "ticker": ticker,
            "qopts.columns": "ticker,date,close,closeadj",
            "api_key": api_key,
        }
        if cursor:
            params["qopts.cursor_id"] = cursor
        resp = requests.get(API_BASE, params=params, timeout=timeout_s)
        resp.raise_for_status()
        payload = resp.json()
        rows.extend(parse_datatable_response(payload))
        cursor = payload.get("meta", {}).get("next_cursor_id")
        if not cursor:
            break
    return sorted(rows, key=lambda r: r.date)


def render_markdown(report: dict[str, Any]) -> str:
    """Human-readable summary of the JSON report."""
    lines = [
        "# Gate-1 H2 delisting spot-check — Sharadar SEP",
        "",
        f"- Run (UTC): {report['run_at_utc']}",
        f"- **H2 verdict: {report['overall']['h2_verdict']}** — {report['overall']['reason']}",
        "",
        "| ticker | kind | verdict | extends through | terminal ok | detail |",
        "|---|---|---|---|---|---|",
    ]
    for r in report["results"]:
        lines.append(
            f"| {r['ticker']}{' (opt)' if r['optional'] else ''} | {r['kind']} "
            f"| {r['verdict']} | {r.get('extends_through_delisting', '-')} "
            f"| {r.get('terminal_captured', '-')} | {r.get('detail', r['status'])} |"
        )
    lines += [
        "",
        "Protocol: docs/equities_pivot/GATE1_RETAIL_DELISTING_SPOTCHECK_PROTOCOL.md",
        "Scope: resolves H2 only, on this vendor. Retail path remains partial on",
        "H4/H7 and single-vendor on H8 per the Gate-1 findings; WRDS stays preferred.",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    """CLI entry point.

    Returns:
        0 — spot-check ran and a report was written (verdict may be PASS,
            FAIL, or INCOMPLETE; the verdict lives in the report);
        1 — operational failure (no API key, or an unexpected error).
    """
    parser = argparse.ArgumentParser(description="Gate-1 H2 delisting spot-check (Sharadar)")
    parser.add_argument("--api-key", type=str, default=None, help="Nasdaq Data Link API key")
    parser.add_argument(
        "--include-optional", action="store_true", help="Also fetch optional tickers (ENE)"
    )
    parser.add_argument(
        "--out-dir", type=str, default=str(DEFAULT_OUT_DIR), help="Report output directory"
    )
    parser.add_argument("--dry-run", action="store_true", help="Show planned requests only")
    args = parser.parse_args()

    expectations = [e for e in EXPECTATIONS if args.include_optional or not e.optional]

    if args.dry_run:
        for exp in expectations:
            logger.info(
                "[dry-run] would fetch SHARADAR/SEP ticker=%s (%s, %s)",
                exp.ticker,
                exp.kind,
                exp.note,
            )
        return 0

    api_key = args.api_key or os.environ.get("NASDAQ_DATA_LINK_API_KEY")
    if not api_key:
        logger.error(
            "No API key. Pass --api-key or set NASDAQ_DATA_LINK_API_KEY in the "
            "project .env (a free Nasdaq Data Link account key)."
        )
        return 1

    results: list[dict[str, Any]] = []
    for exp in expectations:
        try:
            rows = fetch_sharadar_sep(exp.ticker, api_key)
            result = evaluate_ticker(exp, rows)
        except requests.RequestException as exc:
            logger.warning("fetch failed for %s: %s", exp.ticker, exc)
            result = {
                "ticker": exp.ticker,
                "kind": exp.kind,
                "optional": exp.optional,
                "status": "fetch_error",
                "verdict": "ERROR",
                "detail": str(exc),
            }
        logger.info("%s: %s", exp.ticker, result.get("detail", result["status"]))
        results.append(result)

    report = {
        "run_at_utc": datetime.now(timezone.utc).isoformat(),
        "vendor": "sharadar_sep_via_nasdaq_data_link",
        "protocol": "docs/equities_pivot/GATE1_RETAIL_DELISTING_SPOTCHECK_PROTOCOL.md",
        "results": results,
        "overall": overall_verdict(results),
    }

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    json_path = out_dir / f"h2_spotcheck_sharadar_{stamp}.json"
    md_path = out_dir / f"h2_spotcheck_sharadar_{stamp}.md"
    json_path.write_text(json.dumps(report, indent=2) + "\n")
    md_path.write_text(render_markdown(report))
    logger.info("Report written: %s / %s", json_path, md_path)
    logger.info("H2 VERDICT: %s", report["overall"]["h2_verdict"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
