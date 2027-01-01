"""Generate new Proposer batch IDs before they enter prompts or batch records."""

from uuid import uuid4

from agents.proposer.prompt_builder import audit_prompt_for_leakage


_MAX_ATTEMPTS = 8


def new_batch_id() -> str:
    """Return the first UUID4 that passes the existing prompt audit.

    Hyphens can make a random four-digit UUID group match a protected year.
    Discard only unassigned candidates. Bound the draws so a faulty source
    fails before any batch starts. Each runner still audits the full prompt.
    """
    for _ in range(_MAX_ATTEMPTS):
        candidate = str(uuid4())
        if not audit_prompt_for_leakage(candidate):
            return candidate
    raise RuntimeError("Could not generate a batch ID that passes the prompt audit")
