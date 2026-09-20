"""Conservative text-request bounds and settlement shared by agent runners."""
from __future__ import annotations

import json
from typing import Any

from agents.orchestrator.budget_ledger import BudgetLedger


def input_token_bound(request: dict[str, Any]) -> int:
    """Bound text-only tokenization by UTF-8 bytes plus framing allowance.

    No chars/token average is a safety bound. Serialize the actual request,
    including role/system framing; one byte per token plus 1024 framing tokens
    is deliberately conservative for this pinned text-only Sonnet contract.
    Tools, images, caching and other billing modes require a separate bound.
    """
    return len(json.dumps(request, ensure_ascii=False).encode("utf-8")) + 1024


def settle_reservation(
    ledger: BudgetLedger, row_id: str, *, actual_cost_usd: float,
    billing_status: str = "confirmed", input_tokens: int | None = None,
    output_tokens: int | None = None,
) -> None:
    """Release only confirmed billing; uncertain sends retain the pre-charge."""
    if billing_status == "unknown":
        # Remains pending: a successful retry does not prove a timed-out
        # earlier request was free. Retain the entire retry-inclusive bound.
        return
    ledger.finalize(row_id, actual_cost_usd=actual_cost_usd,
                    input_tokens=input_tokens, output_tokens=output_tokens)
