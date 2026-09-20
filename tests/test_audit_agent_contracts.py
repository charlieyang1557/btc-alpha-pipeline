"""Offline regressions for request budgets and immutable attempt provenance."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import anthropic
import pytest

from agents.orchestrator.budget_ledger import BudgetLedger
from agents.proposer.interface import BatchContext
from agents.proposer.sonnet_backend import SonnetProposerBackend, compute_cost_usd
from agents.critic.d7b_live import LiveSonnetD7bBackend
from agents.critic.batch_context import BatchContext as CriticContext
from agents.critic.replay import _load_response_text
from factors.registry import get_registry
from strategies.dsl import StrategyDSL


def dsl():
    return StrategyDSL(name="audit_regression", description="Trend continuation hypothesis",
        entry=[{"conditions": [{"factor": "return_24h", "op": ">", "value": 0.02}]}],
        exit=[{"conditions": [{"factor": "return_24h", "op": "<", "value": 0.0}]}],
        position_sizing="full_equity", max_hold_bars=24)


def context():
    return BatchContext(batch_id="audit", position=1, batch_size=1,
        allowed_factors=tuple(get_registry().list_names()),
        allowed_operators=("<", ">"), theme_slot=0)


def response(text=None):
    return SimpleNamespace(content=[SimpleNamespace(text=text or dsl().model_dump_json())],
        usage=SimpleNamespace(input_tokens=800, output_tokens=150), stop_reason="end_turn")


def test_sdk_retry_owner_is_application(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "offline-sentinel")
    for backend in (SonnetProposerBackend(raw_payload_dir=None), LiveSonnetD7bBackend()):
        client = backend._get_client()
        assert client.max_retries == 0
        client.close()


def test_proposer_reservation_covers_request_and_every_attempt():
    backend = SonnetProposerBackend(raw_payload_dir=None, max_output_tokens=2300, max_retries=2)
    text = backend._build_prompt(context()).all_text()
    # UTF-8 bytes dominate text tokens; reserve all three allowed sends.
    assert hasattr(backend, "reservation_cost_usd")
    assert backend.reservation_cost_usd(context()) >= 3 * compute_cost_usd(len(text.encode()), 2300)


def test_transactional_reservation_never_exceeds_cap(tmp_path):
    ledger = BudgetLedger(tmp_path / "budget.db")
    assert hasattr(ledger, "reserve")
    def reserve(_):
        return ledger.reserve(batch_id="shared", api_call_kind="proposer",
            backend_kind="d6_proposer", call_role="propose", estimated_cost_usd=0.6,
            batch_cap_usd=1, monthly_cap_usd=1)
    with ThreadPoolExecutor(max_workers=2) as pool:
        ids = list(pool.map(reserve, range(2)))
    assert len([value for value in ids if value is not None]) == 1
    assert ledger.batch_spent_usd("shared") == pytest.approx(0.6)


def test_successful_retry_metadata_selects_original_success_bytes(tmp_path):
    backend = SonnetProposerBackend(raw_payload_dir=tmp_path, max_retries=1, backoff_base_seconds=0)
    backend._client = MagicMock()
    backend._client.messages.create.side_effect = [anthropic.APITimeoutError(request=MagicMock()), response()]
    output = backend.generate(context())
    assert output.telemetry.get("selected_response_path") == "attempt_0001_retry_1_response.txt"
    selected = tmp_path / "batch_audit" / output.telemetry["selected_response_path"]
    assert output.telemetry["selected_response_sha256"] == hashlib.sha256(selected.read_bytes()).hexdigest()
    assert output.telemetry["billing_status"] == "unknown"
    assert _load_response_text("audit", 1, tmp_path) == dsl().model_dump_json()
    assert (selected.parent / "attempt_0001_response.txt").read_text().startswith("[infrastructure]")


def test_selected_response_hash_is_enforced(tmp_path):
    from agents.proposer import response_artifacts
    path = tmp_path / "attempt_0001_response.txt"
    path.write_text("tampered")
    with pytest.raises(ValueError, match="hash|digest"):
        response_artifacts.load_response_text(tmp_path, 1, {
            "selected_response_path": path.name, "selected_response_sha256": "a" * 64})
    with pytest.raises(ValueError, match="outside|relative|escape"):
        response_artifacts.load_response_text(tmp_path, 1, {
            "selected_response_path": "../escape.txt", "selected_response_sha256": "a" * 64})


def test_legacy_retry_selection_uses_numeric_order(tmp_path):
    batch = tmp_path / "batch_audit"
    batch.mkdir()
    (batch / "attempt_0001_response.txt").write_text("[infrastructure] timeout")
    (batch / "attempt_0001_retry_2_response.txt").write_text("[infrastructure] timeout")
    (batch / "attempt_0001_retry_10_response.txt").write_text(dsl().model_dump_json())
    assert _load_response_text("audit", 1, tmp_path) == dsl().model_dump_json()


def test_critic_calls_do_not_overwrite_artifacts(tmp_path):
    backend = LiveSonnetD7bBackend(raw_payload_dir=tmp_path, retry_base_seconds=0)
    backend._client = MagicMock()
    backend._client.messages.create.return_value = response('{"malformed": true}')
    ctx = CriticContext(prior_factor_sets=(), prior_hashes=(), batch_position=1, theme_hints={}, default_momentum_factors=(), theme_anchor_factors={})
    from agents.critic.orchestrator import run_critic
    with patch("agents.critic.d7b_live.run_leakage_audit", return_value=None):
        first = run_critic(dsl(), "momentum", ctx, backend)
        before = Path(first.d7b_raw_response_path).read_bytes()
        backend._client.messages.create.return_value = response('{"different": true}')
        second = run_critic(dsl(), "momentum", ctx, backend)
    assert first.d7b_raw_response_path != second.d7b_raw_response_path
    assert Path(first.d7b_raw_response_path).read_bytes() == before


def test_existing_critic_artifact_rejected_before_send(tmp_path):
    backend = LiveSonnetD7bBackend(raw_payload_dir=tmp_path)
    backend._client = MagicMock()
    backend._client.messages.create.return_value = response('{"malformed": true}')
    path = tmp_path / "critic" / "call_0001_prompt.txt"
    path.parent.mkdir()
    path.write_text("sealed prompt")
    ctx = CriticContext(prior_factor_sets=(), prior_hashes=(), batch_position=1, theme_hints={}, default_momentum_factors=(), theme_anchor_factors={})
    with patch("agents.critic.d7b_live.run_leakage_audit", return_value=None):
        with pytest.raises(FileExistsError):
            backend.score(dsl(), "momentum", ctx)
    assert path.read_text() == "sealed prompt"
    backend._client.messages.create.assert_not_called()


def test_unknown_proposer_billing_retains_reserved_budget(tmp_path, monkeypatch):
    from agents.proposer import stage2d_batch as stage
    monkeypatch.setattr(stage, "STAGE2D_BATCH_SIZE", 1)
    backend = SonnetProposerBackend(raw_payload_dir=tmp_path / "raw", max_retries=0)
    backend._client = MagicMock()
    backend._client.messages.create.side_effect = anthropic.APITimeoutError(request=MagicMock())
    stage.run_stage2d(dry_run=True, _backend=backend, _ledger_path=tmp_path / "budget.db",
        _payload_dir=tmp_path / "raw", _batch_id="audit")
    entry = BudgetLedger(tmp_path / "budget.db").list_entries()[0]
    assert entry.actual_cost is None
    assert entry.estimated_cost > 0


def test_near_cap_proposer_request_not_sent(tmp_path, monkeypatch):
    from agents.proposer import stage2d_batch as stage
    monkeypatch.setattr(stage, "STAGE2D_BATCH_SIZE", 1)
    ledger = BudgetLedger(tmp_path / "budget.db")
    ledger.write_pending(batch_id="audit", api_call_kind="proposer", backend_kind="d6_proposer",
        call_role="propose", estimated_cost_usd=19.98)
    backend = SonnetProposerBackend(raw_payload_dir=tmp_path / "raw", max_retries=0)
    backend._client = MagicMock()
    backend._client.messages.create.return_value = response()
    result = stage.run_stage2d(dry_run=True, _backend=backend, _ledger_path=ledger.db_path,
        _payload_dir=tmp_path / "raw", _batch_id="audit")
    assert result["hypotheses_attempted"] == 0
    backend._client.messages.create.assert_not_called()


def test_successful_retry_survives_batch_ingest_and_replay(tmp_path, monkeypatch):
    from agents.proposer import stage2d_batch as stage
    from agents.critic.replay import reconstruct_batch_context_at_position
    from agents.hypothesis_hash import hash_dsl
    monkeypatch.setattr(stage, "STAGE2D_BATCH_SIZE", 1)
    backend = SonnetProposerBackend(raw_payload_dir=tmp_path / "raw", max_retries=1, backoff_base_seconds=0)
    backend._client = MagicMock()
    backend._client.messages.create.side_effect = [anthropic.APITimeoutError(request=MagicMock()), response()]
    summary = stage.run_stage2d(dry_run=True, _backend=backend,
        _ledger_path=tmp_path / "budget.db", _payload_dir=tmp_path / "raw", _batch_id="audit")
    call = summary["calls"][0]
    assert call["selected_response_path"] == "attempt_0001_retry_1_response.txt"
    assert call["cardinality"] == "single_object"
    replay_dsl, _, _ = reconstruct_batch_context_at_position("audit", 1,
        stage2d_artifacts_root=tmp_path / "raw")
    assert replay_dsl == dsl()
    assert hash_dsl(replay_dsl) == call["hypothesis_hash"]


def test_unknown_critic_billing_retains_reservation(tmp_path, monkeypatch):
    from agents.proposer import stage2d_batch as stage
    monkeypatch.setattr(stage, "STAGE2D_BATCH_SIZE", 1)
    proposer = SonnetProposerBackend(raw_payload_dir=tmp_path / "raw", max_retries=0)
    proposer._client = MagicMock()
    proposer._client.messages.create.return_value = response()
    critic = LiveSonnetD7bBackend(raw_payload_dir=tmp_path / "raw", batch_id="audit", retry_base_seconds=0)
    critic._client = MagicMock()
    critic._client.messages.create.side_effect = anthropic.APITimeoutError(request=MagicMock())
    with patch("agents.critic.d7b_live.run_leakage_audit", return_value=None):
        summary = stage.run_stage2d(dry_run=True, with_critic=True, live_critic=True,
            _backend=proposer, _d7b_backend=critic, _ledger_path=tmp_path / "budget.db",
            _payload_dir=tmp_path / "raw", _batch_id="audit")
    entry = next(entry for entry in BudgetLedger(tmp_path / "budget.db").list_entries()
                 if entry.backend_kind == "d7b_critic")
    assert entry.actual_cost is None
    assert entry.estimated_cost > 0
    assert len(list((tmp_path / "raw" / "batch_audit" / "critic").glob("*_error.txt"))) == 2
    assert summary["calls"][0]["critic_result"]["d7b_billing_status"] == "unknown"


def test_sdk_critic_transport_attempts_match_application_policy(tmp_path, monkeypatch):
    import httpx
    sends = []
    def transport(request):
        sends.append(request)
        return httpx.Response(500, json={"type": "error", "error": {"type": "api_error", "message": "offline failure"}})
    real_client = anthropic.Anthropic
    http_client = httpx.Client(transport=httpx.MockTransport(transport))
    monkeypatch.setattr(anthropic, "Anthropic", lambda **kwargs:
        real_client(api_key="offline-sentinel", http_client=http_client, **kwargs))
    backend = LiveSonnetD7bBackend(raw_payload_dir=tmp_path, retry_base_seconds=0)
    ctx = CriticContext(prior_factor_sets=(), prior_hashes=(), batch_position=1,
        theme_hints={}, default_momentum_factors=(), theme_anchor_factors={})
    from agents.critic.orchestrator import run_critic
    with patch("agents.critic.d7b_live.run_leakage_audit", return_value=None):
        result = run_critic(dsl(), "momentum", ctx, backend)
    assert len(sends) == 2
    assert result.d7b_billing_status == "unknown"
    http_client.close()


def test_monthly_atomic_cap_spans_batches(tmp_path):
    ledger = BudgetLedger(tmp_path / "budget.db")
    kwargs = dict(api_call_kind="proposer", backend_kind="d6_proposer", call_role="propose",
        estimated_cost_usd=0.6, monthly_cap_usd=1)
    assert ledger.reserve(batch_id="one", **kwargs) is not None
    assert ledger.reserve(batch_id="two", **kwargs) is None
    assert len(ledger.list_entries()) == 1


def test_api_error_artifacts_strip_sentinel_credentials(tmp_path):
    backend = SonnetProposerBackend(raw_payload_dir=tmp_path, max_retries=0)
    backend._client = MagicMock()
    sentinel = "OFFLINE_SECRET_E71F"
    backend._client.messages.create.side_effect = RuntimeError(f"request failed https://vendor.invalid/messages?api_key={sentinel}")
    output = backend.generate(context())
    assert sentinel not in json.dumps(output.telemetry)
    assert all(sentinel not in file.read_text() for file in tmp_path.rglob("*.txt"))


def test_resolver_discovers_and_validates_summary_manifest(tmp_path):
    from agents.proposer.response_artifacts import load_response_text
    path = tmp_path / "attempt_0001_response.txt"
    path.write_text("tampered")
    (tmp_path / "stage2d_summary.json").write_text(json.dumps({"calls": [{
        "position": 1, "selected_response_path": path.name,
        "selected_response_sha256": "0" * 64}]}))
    with pytest.raises(ValueError, match="hash|digest"):
        load_response_text(tmp_path, 1)


def test_scoped_reservation_protects_stage_cap_without_counting_proposer(tmp_path):
    ledger = BudgetLedger(tmp_path / "budget.db")
    ledger.write_pending(batch_id="source", api_call_kind="proposer", backend_kind="d6_proposer",
        call_role="propose", estimated_cost_usd=1.0)
    kwargs = dict(batch_id="source", api_call_kind="critic", backend_kind="d7b_critic",
        call_role="critique", estimated_cost_usd=.06, budget_scope="critic_stage_b", scope_cap_usd=.1)
    assert ledger.reserve(**kwargs) is not None
    assert ledger.reserve(**kwargs) is None
    assert ledger.batch_spent_usd("source") == pytest.approx(1.06)


@pytest.mark.parametrize("stage_letter", ["b", "c", "d"])
def test_dedicated_critic_runner_rejects_before_send_at_shared_cap(tmp_path, monkeypatch, stage_letter):
    import importlib
    stage = importlib.import_module(f"scripts.run_d7_stage2{stage_letter}_batch")
    batch_id = getattr(stage, f"STAGE2{stage_letter.upper()}_BATCH_UUID")
    template = tmp_path / "template.py"
    template.write_text("offline template")
    ledger = BudgetLedger(tmp_path / "budget.db")
    ledger.write_pending(batch_id=batch_id, api_call_kind="prior", backend_kind="d6_proposer",
        call_role="propose", estimated_cost_usd=19.99)
    backend = LiveSonnetD7bBackend(raw_payload_dir=tmp_path / "raw", batch_id=batch_id)
    backend._client = MagicMock()
    config = SimpleNamespace(prompt_template_path=template, stub=False,
        per_call_record_dir=tmp_path / "records",
        raw_payload_root=tmp_path / "raw", backend_factory=lambda **kwargs: backend,
        reconstruct_fn=lambda *args, **kwargs: (dsl(), "momentum", CriticContext(
            prior_factor_sets=(), prior_hashes=(), batch_position=1,
            theme_hints={}, default_momentum_factors=(), theme_anchor_factors={})),
        api_call_kind_override="critic_test", now_iso_fn=lambda: "2026-09-17T00:00:00Z")
    kwargs = dict(config=config, candidate={"position": 1, "firing_order": 1, "theme": "momentum", "hypothesis_hash": "abc", "d7a_b_relationship_label": "neutral", "universe_b_label": "neutral"},
        startup_prompt_template_sha256=hashlib.sha256(template.read_bytes()).hexdigest(),
        ledger=ledger, inter_call_sleep_elapsed_seconds=0)
    if stage_letter == "d":
        kwargs["call_index"] = 1
    else:
        kwargs["cumulative_cost_usd"] = 0
    with pytest.raises(Exception, match="budget|cap|afford"):
        stage._run_one_call(**kwargs)
    assert len(ledger.list_entries()) == 1
    backend._client.messages.create.assert_not_called()
