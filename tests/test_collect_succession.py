"""The collector's tuple-succession invariant (transport contract, criterion 2).

Raw line counts carry no rule: a resume cut that falls between two pulls can
legitimately produce a 7-line version and then a 9-line version whose seventh
line differs, so neither is a line-level prefix of the other. What must hold
instead: every complete tuple of the previous version stands byte-for-byte at
the start of every later one, and a version that does not begin with the whole
previous version is legal only as one resume cut whose divergence sits inside
the previous version's final incomplete tuple (or torn tail) — the one shape
the recorder's tail repair produces.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "remote"))

from collect_results import (  # noqa: E402
    arms_beside,
    check_succession,
    jsonl_tuple_view,
    validate_jsonl,
)

TRIO = ["A", "A_prime", "B"]


def _line(iid, idx, arm, salt=""):
    return (json.dumps({"input_id": iid, "sample_idx": idx, "arm": arm,
                        "output": "x" + salt}) + "\n").encode()


def _tuple(iid, idx, salt=""):
    return b"".join(_line(iid, idx, arm, salt) for arm in TRIO)


def _state(data: bytes, arms=TRIO) -> dict:
    view = jsonl_tuple_view(data, arms)
    return {"bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "stable_bytes": view["stable_bytes"],
            "stable_sha256": view["stable_sha256"]}


def test_the_unseen_cut_sequence_is_legal_and_ordinary_growth_is_an_extension():
    # Version A: two complete tuples and one orphan line (7 lines).
    a = _tuple("i0", 0) + _tuple("i0", 1) + _line("i1", 0, "A")
    view_a = jsonl_tuple_view(a, TRIO)
    assert view_a["stable_bytes"] == len(_tuple("i0", 0) + _tuple("i0", 1))
    assert view_a["final_run"]["lines"] == 1

    # Version B: the cut happened between pulls — the orphan was truncated and
    # its tuple re-recorded with different bytes. 9 lines; line 7 differs.
    b = _tuple("i0", 0) + _tuple("i0", 1) + _tuple("i1", 0, salt="2")
    assert not b.startswith(a), "line-level prefix fails by design here"
    assert check_succession(_state(a), b) == "resume_cut"

    # Version C: plain growth on top of B.
    c = b + _tuple("i1", 1)
    assert check_succession(_state(b), c) == "extension"

    # A torn tail on top of the previous version is still an extension.
    assert check_succession(_state(b), b + b'{"torn') == "extension"


def test_a_lost_or_changed_complete_tuple_is_a_violation():
    b = _tuple("i0", 0) + _tuple("i0", 1)
    c = b + _tuple("i1", 0)
    mutated = c[:10] + b"Z" + c[11:]
    assert check_succession(_state(b), mutated) == "violation"
    shorter = b[: len(b) // 2]
    assert check_succession(_state(b), shorter) == "violation"


def test_old_state_schemas_and_first_pulls_start_fresh():
    b = _tuple("i0", 0)
    assert check_succession({}, b) == "first"
    assert check_succession({"valid_lines": 3, "sha256": "x"}, b) == "first"


def test_without_a_roster_the_final_run_is_conservatively_unstable():
    b = _tuple("i0", 0) + _tuple("i0", 1)
    with_arms = jsonl_tuple_view(b, TRIO)
    assert with_arms["stable_bytes"] == len(b)
    assert with_arms["final_run"] is None
    without = jsonl_tuple_view(b, None)
    assert without["stable_bytes"] == len(_tuple("i0", 0))
    assert without["final_run"]["lines"] == 3


def test_arms_are_read_from_the_meta_beside_the_file(tmp_path):
    cp = tmp_path / "stub-transport.abc123.jsonl"
    cp.write_bytes(_tuple("i0", 0))
    assert arms_beside(cp) is None
    meta = tmp_path / "stub-transport.abc123.meta.json"
    meta.write_text(json.dumps({"arms": TRIO, "expected_samples": 3}),
                    encoding="utf-8")
    assert arms_beside(cp) == TRIO
    meta.write_text(json.dumps({"arms": "not-a-list"}), encoding="utf-8")
    assert arms_beside(cp) is None


def test_validate_jsonl_still_owns_corruption_and_torn_tails(tmp_path):
    f = tmp_path / "x.jsonl"
    f.write_bytes(_tuple("i0", 0) + b'{"torn')
    v = validate_jsonl(f)
    assert v["valid_lines"] == 3 and v["torn_tail"] and v["corrupt_at"] is None
    f.write_bytes(_line("i0", 0, "A") + b"junk\n" + _line("i0", 0, "B"))
    v = validate_jsonl(f)
    assert v["corrupt_at"] == 2


def test_a_partial_retry_behind_an_all_error_set_is_not_stable():
    """E2 (OpenFleet's reviewer, 2026-12-30): a tuple whose arms all errored
    is complete on disk and retried by append; a kill mid-retry leaves a
    partial second set of the same key. Arm coverage over the whole key-run
    called that tail settled, so the repair's legal cut of the retry lines
    would then have read as a violation. The set-walk draws the boundary
    where the recorder's repair and the publisher both do."""
    prefix = _tuple("i0", 0) + _tuple("i0", 1)
    full = prefix + _tuple("i0", 2)                      # the all-error set
    e2 = (full
          + _line("i0", 2, "A", salt="retry")
          + _line("i0", 2, "A_prime", salt="retry"))     # killed mid-retry
    view = jsonl_tuple_view(e2, TRIO)
    assert view["stable_bytes"] == len(full), "the retry lines are not settled"
    assert view["final_run"]["lines"] == 2
    assert view["final_run"]["arms"] == ["A", "A_prime"]

    # Next version: repair cut the two retry lines, the tuple re-recorded
    # whole with different bytes. A legal resume cut, never a violation.
    repaired = full + _tuple("i0", 2, salt="redone")
    assert check_succession(_state(e2), repaired) == "resume_cut"

    # A doubled COMPLETE set stays fully settled (the committed shape:
    # the k=6 banking-agent checkpoint holds three such).
    assert jsonl_tuple_view(repaired, TRIO)["stable_bytes"] == len(repaired)
    assert jsonl_tuple_view(repaired, TRIO)["final_run"] is None


def test_sessions_disambiguate_a_legacy_stray_from_a_partial_tail():
    """The pull side mirrors the repair's end-anchored rule: when lines
    carry sessions, a whole same-session final set settles the run even
    with an old stray line inside it (nothing to re-record, nothing for a
    publisher to stop over); a mixed-session tail stays unsettled."""
    def sline(iid, idx, arm, ses, salt=""):
        return (json.dumps({"input_id": iid, "sample_idx": idx, "arm": arm,
                            "output": "x" + salt, "session": ses})
                + "\n").encode()

    def sset(iid, idx, ses, salt=""):
        return b"".join(sline(iid, idx, arm, ses, salt) for arm in TRIO)

    legacy = (sset("i0", 0, 0) + sset("i1", 0, 0, salt="err")
              + sline("i1", 0, "A", 1, salt="stray") + sset("i1", 0, 2))
    view = jsonl_tuple_view(legacy, TRIO)
    assert view["stable_bytes"] == len(legacy)
    assert view["final_run"] is None

    tail_mixed = sset("i0", 0, 0) + sset("i1", 0, 0) + sline("i1", 0, "A", 1)
    view = jsonl_tuple_view(tail_mixed, TRIO)
    assert view["stable_bytes"] == len(sset("i0", 0, 0) + sset("i1", 0, 0))
    assert view["final_run"]["lines"] == 1
