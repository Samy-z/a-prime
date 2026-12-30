"""The checkpoint tail repair (resume after external damage).

Found live by the transport test, not hypothesized: truncate a finished
checkpoint mid-line and resume, and the first new write glues onto the torn
fragment (one permanently unparseable line, exit 0); truncate it between a
tuple's lines and the orphan samples stay behind as shadowed near-duplicates
while their tuple re-records. The repair truncates to the last complete-tuple
boundary before any append — never rewriting earlier bytes — so after any
resume the file is a prefix of the damaged file cut at a tuple boundary,
followed by append-only growth. The folder-sync succession invariant
(transport-test contract, criterion 2) leans on exactly that.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "remote"))

from aprime.adapter import ARMS  # noqa: E402
from aprime.recorder import (  # noqa: E402
    iter_invocations,
    load_checkpoint,
    record,
    repair_checkpoint_tail,
)
from aprime.stub import build_arms  # noqa: E402


def _arms(ids, affected=frozenset()):
    a, ap, b = build_arms(list(ids), set(affected))
    return {"A": a, "A_prime": ap, "B": b}


def _record(tmp_path, ids, k=2, arms=None):
    cp = tmp_path / "run.jsonl"
    record(iter_invocations(ids), arms or _arms(ids), k=k, checkpoint=cp)
    return cp


def _whole_lines(cp: Path) -> list[bytes]:
    raw = cp.read_bytes()
    assert raw.endswith(b"\n")
    return raw.split(b"\n")[:-1]


def _offset_of(lines: list[bytes], j: int) -> int:
    return sum(len(ln) + 1 for ln in lines[:j])


def _distinct(cp: Path) -> set[tuple]:
    rows = [json.loads(ln) for ln in _whole_lines(cp)]
    return {(r["input_id"], r["sample_idx"], r["arm"]) for r in rows}


# ------------------------------------------------- the two live reproductions


def test_a_cut_inside_a_line_no_longer_glues_the_next_write(tmp_path):
    """Reproduction (i): a finished 18-sample checkpoint truncated mid-line.
    Before the repair, the resume appended straight after the torn fragment
    and left one permanently unparseable line while exiting 0."""
    ids = [f"i{n}" for n in range(3)]
    cp = _record(tmp_path, ids, k=2)
    lines = _whole_lines(cp)
    assert len(lines) == 18
    # Cut inside the 8th line (1-based): 7 whole lines + a torn fragment.
    cut = _offset_of(lines, 7) + len(lines[7]) // 2
    cp.write_bytes(cp.read_bytes()[:cut])

    rec = record(iter_invocations(ids), _arms(ids), k=2, checkpoint=cp)
    out_lines = _whole_lines(cp)
    assert len(out_lines) == 18, "no extra and no missing lines"
    for ln in out_lines:
        json.loads(ln)  # every line parses: nothing glued
    assert len(_distinct(cp)) == 18, "no shadowed duplicates"
    assert len(rec.samples) == 18


def test_an_orphan_sample_of_an_incomplete_tuple_is_truncated(tmp_path):
    """Reproduction (ii): a cut after 7 whole lines (one sample into a tuple)
    used to leave 19 samples of which 18 were distinct."""
    ids = [f"i{n}" for n in range(3)]
    cp = _record(tmp_path, ids, k=2)
    lines = _whole_lines(cp)
    cp.write_bytes(b"\n".join(lines[:7]) + b"\n")

    rep = repair_checkpoint_tail(cp, ARMS)
    assert rep.examined and rep.repaired
    assert rep.orphan_samples == 1 and not rep.torn_fragment
    assert rep.retruncated == ("i1", 0)
    assert len(_whole_lines(cp)) == 6, "truncated to the tuple boundary"

    rec = record(iter_invocations(ids), _arms(ids), k=2, checkpoint=cp)
    assert len(_whole_lines(cp)) == 18
    assert len(_distinct(cp)) == 18
    assert len(rec.samples) == 18


# --------------------------------------------------------------- guarantees


def test_a_clean_tail_is_a_byte_identical_no_op(tmp_path):
    ids = [f"i{n}" for n in range(3)]
    cp = _record(tmp_path, ids, k=2)
    before = hashlib.sha256(cp.read_bytes()).hexdigest()

    rep = repair_checkpoint_tail(cp, ARMS)
    assert rep.examined and not rep.repaired and rep.bytes_removed == 0
    assert hashlib.sha256(cp.read_bytes()).hexdigest() == before

    record(iter_invocations(ids), _arms(ids), k=2, checkpoint=cp)
    assert hashlib.sha256(cp.read_bytes()).hexdigest() == before, (
        "a complete recording resumed is a no-op")


def test_repair_is_idempotent_on_a_damaged_file(tmp_path):
    ids = [f"i{n}" for n in range(3)]
    cp = _record(tmp_path, ids, k=2)
    raw = cp.read_bytes()
    cp.write_bytes(raw[: len(raw) - 40])  # tear the final line

    first = repair_checkpoint_tail(cp, ARMS)
    assert first.repaired
    after_once = cp.read_bytes()
    second = repair_checkpoint_tail(cp, ARMS)
    assert not second.repaired
    assert cp.read_bytes() == after_once

    # And the repaired file is a prefix of the damaged one, cut on a boundary.
    assert raw.startswith(after_once)
    assert len(after_once) % 1 == 0 and after_once.endswith(b"\n")


def test_the_repair_works_on_a_roster_wider_than_the_trio(tmp_path):
    """The ENG-011 roster generalisation must inherit the repair: tuple
    boundaries are the roster's width, not three."""

    class _Relabel:
        def __init__(self, inner, arm):
            self.inner, self.arm = inner, arm

        def invoke(self, inv):
            return self.inner.invoke(inv)

    ids = ["i0", "i1"]
    extra, _, _ = build_arms(list(ids), set())
    arms4 = dict(_arms(ids))
    arms4["A_second"] = _Relabel(extra, "A_second")
    roster = ["A", "A_prime", "B", "A_second"]

    cp = tmp_path / "run.jsonl"
    record(iter_invocations(ids), arms4, k=2, checkpoint=cp)
    lines = _whole_lines(cp)
    assert len(lines) == 2 * 2 * 4
    # One complete 4-line tuple plus one orphan sample.
    cp.write_bytes(b"\n".join(lines[:5]) + b"\n")

    rep = repair_checkpoint_tail(cp, roster)
    assert rep.repaired and rep.orphan_samples == 1
    assert len(_whole_lines(cp)) == 4

    record(iter_invocations(ids), arms4, k=2, checkpoint=cp)
    out = _whole_lines(cp)
    assert len(out) == 16
    assert len(_distinct(cp)) == 16
    for ln in out:
        json.loads(ln)


def test_midfile_damage_is_warned_about_and_left_untouched(tmp_path):
    """Unparseable lines before the tail are not tail damage: the guarantee
    never licenses rewriting history, and load_checkpoint has always skipped
    them. The incomplete tuple they leave behind re-records by appending."""
    ids = [f"i{n}" for n in range(3)]
    cp = _record(tmp_path, ids, k=2)
    lines = _whole_lines(cp)
    lines[4] = b"{this is not json"
    cp.write_bytes(b"\n".join(lines) + b"\n")
    damaged = cp.read_bytes()

    rep = repair_checkpoint_tail(cp, ARMS)
    assert rep.examined and not rep.repaired
    assert rep.midfile_invalid == 1
    assert cp.read_bytes() == damaged, "mid-file bytes are never rewritten"

    with pytest.warns(RuntimeWarning, match="before the tail"):
        rec = record(iter_invocations(ids), _arms(ids), k=2, checkpoint=cp)
    assert cp.read_bytes().startswith(damaged), "append-only past the damage"
    assert len(rec.samples) == 18
    kept, done, _ = load_checkpoint(cp)
    assert len(done) == 6 and len(kept) == 18


def test_a_file_that_is_only_a_torn_fragment_restarts_clean(tmp_path):
    cp = tmp_path / "run.jsonl"
    cp.write_bytes(b'{"input_id": "i0", "arm": "A"')
    rep = repair_checkpoint_tail(cp, ARMS)
    assert rep.repaired and rep.torn_fragment
    assert cp.read_bytes() == b""


# ------------------------------------------------- the transport runner meta


def test_transport_meta_carries_the_roster_fields(tmp_path, monkeypatch):
    """The watcher on the recovering side reads `expected_samples` and `arms`
    verbatim; n*k*3 computed on its side breaks with any other roster."""
    import stub_transport_runner as st

    monkeypatch.setattr(st, "OUT_DIR", tmp_path)
    monkeypatch.setattr(st, "STOP", tmp_path / "TRANSPORT.STOP")
    rc = st.run_recording(n=2, k=1, delay=0.0, seed=1)
    assert rc == 0
    meta = json.loads(next(tmp_path.glob("*.meta.json")).read_text(
        encoding="utf-8"))
    assert meta["expected_samples"] == 2 * 1 * 3
    assert meta["arms"] == list(ARMS)


# --------------------------------------------- E2: a partial retry set behind
# a complete all-error set of the same tuple (OpenFleet's reviewer, 2026-12-30)


def _e2_file(tmp_path, retry_lines=2):
    """A checkpoint whose final (only) tuple is complete but all-error, with
    `retry_lines` whole lines of its killed retry appended directly behind."""
    cp = _record(tmp_path, ["i0"], k=1)       # one healthy tuple, 3 lines
    rows = [json.loads(ln) for ln in _whole_lines(cp)]
    originals = [dict(r, error="connection refused", output="") for r in rows]
    retry = [dict(r, session=r["session"] + 1, order=r["order"] + 3)
             for r in rows[:retry_lines]]
    cp.write_bytes(b"".join(json.dumps(r).encode() + b"\n"
                            for r in originals + retry))
    return cp


def test_a_partial_retry_behind_an_all_error_set_is_cut(tmp_path):
    """Arm coverage over the whole key-run cannot see this: the all-error set
    covers every arm, so the two killed retry lines used to survive repair,
    and load_checkpoint's last-write-wins then built a tuple whose good arms
    came from one session and whose errored arm from the one before."""
    cp = _e2_file(tmp_path, retry_lines=2)
    before = cp.read_bytes()

    rep = repair_checkpoint_tail(cp, ARMS)
    assert rep.orphan_samples == 2
    assert rep.retruncated == ("i0", 0)
    assert before.startswith(cp.read_bytes()), "truncation, never a rewrite"
    assert len(_whole_lines(cp)) == 3, "the complete all-error set stays"

    _, done, _ = load_checkpoint(cp)
    assert done == set(), "the tuple reads dead, so a resume redoes it whole"

    assert not repair_checkpoint_tail(cp, ARMS).repaired, "idempotent"


def test_a_single_retry_line_behind_an_all_error_set_is_cut(tmp_path):
    cp = _e2_file(tmp_path, retry_lines=1)
    rep = repair_checkpoint_tail(cp, ARMS)
    assert rep.orphan_samples == 1
    assert len(_whole_lines(cp)) == 3


def test_a_complete_retry_behind_an_all_error_set_is_kept(tmp_path):
    """The committed doubled-triples shape (the k=6 banking-agent checkpoint
    holds three): both sets whole, nothing cut, the retry's arms win whole."""
    cp = _e2_file(tmp_path, retry_lines=3)
    before = cp.read_bytes()
    assert not repair_checkpoint_tail(cp, ARMS).repaired
    assert cp.read_bytes() == before

    rows, done, _ = load_checkpoint(cp)
    assert done == {("i0", 0)}
    assert all(not r.error for r in rows), "the retry's arms win whole"
    assert len({r.session for r in rows}) == 1, "no tuple mixed across sessions"


def test_a_legacy_stray_line_mid_run_does_not_cost_the_good_set(tmp_path):
    """The publisher author's case (2026-12-30): the OLD repair left one
    stray retry line behind, and a later resume re-recorded the tuple whole
    — x whole, y all-error, one stray y line, y whole and good: 10 lines.
    A front-counted walk reads the good set as misaligned and re-records it
    (and a publisher that already released it must stop). Sessions
    disambiguate — two attempts never share one, a tuple never spans one —
    so the end-anchored walk keeps all 10, and the stray stays mid-run
    junk, shadowed by last-write-wins like any mid-file damage."""
    cp = _record(tmp_path, ["x", "y"], k=1)        # 6 healthy lines
    rows = [json.loads(ln) for ln in _whole_lines(cp)]
    x, y = rows[:3], rows[3:]
    y_err = [dict(r, error="boom", output="") for r in y]
    stray = [dict(y[0], session=1)]                # arm A alone, old leftover
    y_good = [dict(r, session=2) for r in y]
    cp.write_bytes(b"".join(json.dumps(r).encode() + b"\n"
                            for r in x + y_err + stray + y_good))

    before = cp.read_bytes()
    assert not repair_checkpoint_tail(cp, ARMS).repaired
    assert cp.read_bytes() == before

    rows_, done, _ = load_checkpoint(cp)
    assert done == {("x", 0), ("y", 0)}
    y_live = [r for r in rows_ if r.input_id == "y"]
    assert all(not r.error for r in y_live)
    assert {r.session for r in y_live} == {2}, "the good set wins whole"


def test_a_failed_set_plus_a_lone_stray_line_still_cuts_to_the_set(tmp_path):
    """The same legacy shape without the good set behind it: the stray IS
    the tail and goes; the all-error set stays and reads dead."""
    cp = _record(tmp_path, ["x", "y"], k=1)
    rows = [json.loads(ln) for ln in _whole_lines(cp)]
    x, y = rows[:3], rows[3:]
    y_err = [dict(r, error="boom", output="") for r in y]
    stray = [dict(y[0], session=1)]
    cp.write_bytes(b"".join(json.dumps(r).encode() + b"\n"
                            for r in x + y_err + stray))

    rep = repair_checkpoint_tail(cp, ARMS)
    assert rep.orphan_samples == 1
    assert len(_whole_lines(cp)) == 6
    _, done, _ = load_checkpoint(cp)
    assert done == {("x", 0)}, "y reads dead and re-records whole"


def test_a_session_that_wrote_only_a_dead_tuple_still_counts(tmp_path):
    """next_session comes from every line on disk, dead tuples included.
    Computed over kept lines it reuses the dead set's number, the retry then
    shares a session with the set it replaces, and the repair's same-session
    disambiguator reads [err, err, good] as a whole tuple at the tail (the
    reviewer's fuzz, seed 1009)."""
    cp = _record(tmp_path, ["x"], k=1)             # session 0, healthy
    rows = [json.loads(ln) for ln in _whole_lines(cp)]
    dead = [dict(r, input_id="y", error="boom", output="", session=1)
            for r in rows]
    cp.write_bytes(cp.read_bytes()
                   + b"".join(json.dumps(r).encode() + b"\n" for r in dead))

    _, done, nxt = load_checkpoint(cp)
    assert done == {("x", 0)}
    assert nxt == 2, "session 1 happened, even though only a dead tuple shows"


def test_e2_end_to_end_a_resume_rerecords_the_tuple_whole(tmp_path):
    cp = _e2_file(tmp_path, retry_lines=2)
    record(iter_invocations(["i0"]), _arms(["i0"]), k=1, checkpoint=cp)

    rows, done, _ = load_checkpoint(cp)
    assert done == {("i0", 0)}
    assert all(not r.error for r in rows)
    assert len({r.session for r in rows}) == 1
    # The all-error original is still byte-present behind it (append-only);
    # only the partial retry was cut.
    assert len(_whole_lines(cp)) == 6
