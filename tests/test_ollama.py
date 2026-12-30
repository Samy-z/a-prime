"""The Ollama adapter, tested against a fake transport.

No live server: the adapter's job is to enforce the pinning discipline D12
settled on, and that is testable without a GPU. What cannot be tested here is
whether a real server behaves as the fake does — flagged in
`docs/knowledge/systems.md` rather than assumed.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from aprime.adapter import Invocation  # noqa: E402
from aprime.systems.ollama import (  # noqa: E402
    OllamaConfig,
    OllamaSystem,
    PinMismatch,
    build_arms,
)


class FakeTransport:
    """Scriptable stand-in. `reply` is what /api/chat returns."""

    def __init__(self, version="0.34.4", digest="f586c02fdecdf151b65", reply=None):
        self.version, self.digest = version, digest
        self.reply = reply or {
            "message": {"content": "The claim was approved."},
            "eval_count": 7,
            "prompt_eval_count": 40,
            "done_reason": "stop",
        }
        self.calls: list[dict] = []

    def get(self, url, timeout=30.0):
        if url.endswith("/api/version"):
            return {"version": self.version}
        if url.endswith("/api/tags"):
            return {"models": [{"name": "granite4.2:8b", "digest": self.digest}]}
        raise AssertionError(url)

    def post(self, url, payload, timeout=300.0):
        self.calls.append(payload)
        return self.reply


def _cfg(**kw):
    base = dict(
        model="granite4.2:8b",
        system="You are a claims assessor. Answer in one paragraph.",
        num_ctx=8192,
        temperature=0.2,
        top_p=0.9,
        top_k=40,
        seed=7,
    )
    base.update(kw)
    return OllamaConfig(**base)


# ------------------------------------------------------- refusals by design ---


def test_an_empty_system_message_is_refused():
    """An absent system message does not mean no system prompt -- it means the
    vendor template supplies one, and one in the pool interpolates the date."""
    with pytest.raises(ValueError, match="system message"):
        OllamaSystem(_cfg(system="   "), "A", FakeTransport())


def test_every_sampling_parameter_is_sent_explicitly():
    """Vendor defaults differ across the pool (temperature 1.0 vs 0.15), so
    comparing defaults compares configs rather than models."""
    t = FakeTransport()
    s = OllamaSystem(_cfg(), "A", t)
    s.invoke(Invocation("i0", "Was the claim approved?"))
    opts = t.calls[0]["options"]
    for key in ("num_ctx", "temperature", "top_p", "top_k", "num_predict", "seed"):
        assert key in opts, key
    assert t.calls[0]["think"] is False


def test_the_system_message_is_actually_sent():
    t = FakeTransport()
    s = OllamaSystem(_cfg(), "A", t)
    s.invoke(Invocation("i0", "q"))
    roles = [m["role"] for m in t.calls[0]["messages"]]
    assert roles == ["system", "user"]
    assert "claims assessor" in t.calls[0]["messages"][0]["content"]


# -------------------------------------------------------------------- pinning ---


def test_pin_captures_version_digest_and_request_shape():
    s = OllamaSystem(_cfg(), "A", FakeTransport())
    p = s.pin()
    assert p["server_version"] == "0.34.4"
    # Bare hex, no "sha256:" prefix -- what a live 0.34.4 server actually
    # returns. The first version of this fake invented the prefix and the
    # live pass caught it.
    assert p["model_digest"] == "f586c02fdecdf151b65"
    assert "granite4.2:8b" in p["request_fingerprint"]


def test_a_missing_model_is_a_pin_failure_not_a_runtime_surprise():
    s = OllamaSystem(_cfg(model="nonexistent:8b"), "A", FakeTransport())
    with pytest.raises(PinMismatch, match="not present"):
        s.pin()


def test_a_server_version_change_mid_study_is_refused():
    """The observed incident: the client updated itself 0.32.5 -> 0.34.4
    unprompted. That is F4 provider drift injected by our own tooling."""
    t = FakeTransport(version="0.34.4")
    s = OllamaSystem(_cfg(), "A", t)
    s.verify_pin()          # first call pins
    t.version = "0.35.0"    # the stack moves underneath
    with pytest.raises(PinMismatch, match="server_version"):
        s.verify_pin()


def test_a_model_digest_change_is_refused():
    t = FakeTransport()
    s = OllamaSystem(_cfg(), "A", t)
    s.verify_pin()
    t.digest = "1922accd5827ebe6829"
    with pytest.raises(PinMismatch, match="model_digest"):
        s.verify_pin()


def test_an_unchanged_stack_verifies_quietly():
    t = FakeTransport()
    s = OllamaSystem(_cfg(), "A", t)
    s.verify_pin()
    s.verify_pin()  # must not raise


# ------------------------------------------------------ detected, not fixed ---


def test_empty_content_with_tokens_spent_is_flagged():
    """Qwen3.5 defaults thinking on and can spend the whole budget reasoning,
    returning nothing. That signature is indistinguishable from the F12
    truncation the harness injects deliberately, unless it is named."""
    t = FakeTransport(reply={
        "message": {"content": "", "thinking": "let me think about this..."},
        "eval_count": 150,
        "done_reason": "length",
    })
    r = OllamaSystem(_cfg(), "A", t).invoke(Invocation("i0", "q"))
    assert r.output == ""
    assert r.trace.extra["empty_output"] is True
    assert r.trace.extra["empty_with_tokens"] is True
    assert r.trace.extra["thinking_chars"] > 0


def test_empty_content_with_no_tokens_is_still_flagged():
    """Found on a live server: Ministral 3 under think=True returns an empty
    message with zero tokens and no thinking. An earlier version only flagged
    empty-with-tokens and let this through as a short answer."""
    t = FakeTransport(reply={"message": {"content": ""}, "eval_count": 0})
    r = OllamaSystem(_cfg(), "A", t).invoke(Invocation("i0", "q"))
    assert r.trace.extra["empty_output"] is True
    assert r.trace.extra["empty_with_tokens"] is False


def test_a_normal_short_answer_is_not_flagged():
    r = OllamaSystem(_cfg(), "A", FakeTransport()).invoke(Invocation("i0", "q"))
    assert "empty_output" not in r.trace.extra
    assert r.output == "The claim was approved."
    assert r.trace.finish_reason == "stop"


def test_tool_calls_land_in_the_trace():
    t = FakeTransport(reply={
        "message": {"content": "", "tool_calls": [
            {"function": {"name": "get_balance"}},
            {"function": {"name": "get_account"}},
        ]},
        "eval_count": 20,
    })
    r = OllamaSystem(_cfg(), "A", t).invoke(Invocation("i0", "q"))
    assert r.trace.tools_called == ("get_balance", "get_account")


def test_a_transport_failure_becomes_an_errored_sample_not_an_exception():
    """The recorder captures errored samples rather than aborting a multi-hour
    run, so the adapter must not raise on a transient server failure."""

    class Broken:
        def get(self, url, timeout=30.0):
            raise OSError("connection refused")

        def post(self, url, payload, timeout=300.0):
            raise OSError("connection refused")

    r = OllamaSystem(_cfg(), "A", Broken()).invoke(Invocation("i0", "q"))
    assert r.output == ""
    assert "connection refused" in r.trace.error


# ---------------------------------------------------------------------- arms ---


def test_baseline_and_decoy_share_one_configuration_exactly():
    """The decoy arm must be the same system, not a copy that could drift."""
    base, cand = _cfg(), _cfg(temperature=0.9)
    arms = build_arms(base, cand, FakeTransport)
    assert arms["A"].config is arms["A_prime"].config
    assert arms["B"].config is not base
    assert [arms[a].arm for a in ("A", "A_prime", "B")] == ["A", "A_prime", "B"]


def test_a_changed_sampling_parameter_changes_the_fingerprint():
    """Otherwise a study could change temperature and the pin would not notice."""
    assert _cfg().fingerprint() != _cfg(temperature=0.9).fingerprint()
    assert _cfg().fingerprint() != _cfg(num_ctx=4096).fingerprint()
    assert _cfg().fingerprint() != _cfg(system="different").fingerprint()
    assert _cfg().fingerprint() == _cfg().fingerprint()


# ------------------------------------------------- the serving split (ENG-013)


class PsTransport(FakeTransport):
    def __init__(self, models):
        super().__init__()
        self.models = models

    def get(self, url, timeout=30.0):
        if url.endswith("/api/ps"):
            return {"models": self.models}
        return super().get(url, timeout)


def test_serving_split_reads_the_gpu_cpu_placement():
    from aprime.systems.ollama import serving_split

    split = serving_split(transport=PsTransport([
        {"name": "granite4.2:8b", "size": 100, "size_vram": 91},
        {"name": "phi4-mini:latest", "size": 50, "size_vram": 50},
    ]))
    assert split[0]["fully_on_gpu"] is False  # the silent 39/41 case
    assert split[1]["fully_on_gpu"] is True


def test_serving_split_failure_never_kills_a_recording():
    """Observability is best-effort by contract: a dead /api/ps means an empty
    answer, not an exception inside a recording's start-up."""
    from aprime.systems.ollama import serving_split

    class DeadTransport:
        def get(self, url, timeout=30.0):
            raise OSError("down")

    assert serving_split(transport=DeadTransport()) == []


def _guard(tmp_path, vram, accept=False):
    from aprime.systems.ollama import guard_serving_split

    t = PsTransport([{"name": "m", "size": 100, "size_vram": vram}])
    return guard_serving_split(tmp_path / "x.serving.jsonl", "http://h", "m",
                               transport=t, accept_change=accept)


def test_guard_accepts_the_first_split_as_baseline(tmp_path):
    _guard(tmp_path, 100)
    lines = (tmp_path / "x.serving.jsonl").read_text().splitlines()
    assert len(lines) == 1
    first = json.loads(lines[0])
    assert first["accepted"] is True
    assert first["split"]["size_vram"] == 100

    _guard(tmp_path, 100)  # the same split passes and is logged, not accepted
    lines = (tmp_path / "x.serving.jsonl").read_text().splitlines()
    assert len(lines) == 2
    assert json.loads(lines[1])["accepted"] is False


def test_guard_refuses_a_moved_split_and_writes_nothing(tmp_path):
    from aprime.systems.ollama import ServingSplitMoved

    _guard(tmp_path, 100)
    before = (tmp_path / "x.serving.jsonl").read_text()
    with pytest.raises(ServingSplitMoved):
        _guard(tmp_path, 91)  # the silent 39/41 regime appears mid-recording
    assert (tmp_path / "x.serving.jsonl").read_text() == before


def test_guard_override_records_a_dated_new_baseline(tmp_path):
    _guard(tmp_path, 100)
    _guard(tmp_path, 91, accept=True)
    _guard(tmp_path, 91)  # the accepted split is now the baseline
    lines = [json.loads(x)
             for x in (tmp_path / "x.serving.jsonl").read_text().splitlines()]
    assert [e["accepted"] for e in lines] == [True, True, False]


def test_guard_proceeds_unguarded_when_the_split_is_unreadable(tmp_path):
    """A dead server is a preflight problem, not a regime change: the guard
    warns, logs null, and lets the recorder's own preflight decide."""
    from aprime.systems.ollama import guard_serving_split

    class DeadTransport:
        def post(self, url, payload, timeout=300.0):
            raise OSError("down")

        def get(self, url, timeout=30.0):
            raise OSError("down")

    with pytest.warns(RuntimeWarning):
        guard_serving_split(tmp_path / "x.serving.jsonl", "http://h", "m",
                            transport=DeadTransport())
    entry = json.loads((tmp_path / "x.serving.jsonl").read_text())
    assert entry["split"] is None and entry["accepted"] is False
