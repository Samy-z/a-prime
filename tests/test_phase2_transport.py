"""The phase-2 transport runner, tested against a fake transport.

No live server and no model: what phase 2 adds over the stub runner is the
production Ollama adapter, the cross-session pin guard, and a deliberate
exit-code map for scripted drivers — all testable with the adapter's
injectable transport. What cannot be tested here is a real server's pace and
payload; that was the live run's job, and it held
(docs/knowledge/transport-test-contract.md, Status).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "remote"))

import phase2_transport_runner as p2  # noqa: E402

MODEL = "phi4-mini:latest"


class FakeTransport:
    """Scriptable stand-in shared by all three arms (pass `lambda: fake`)."""

    def __init__(self, out_dir: Path, digest="sha256:aaa111", version="0.34.4",
                 stop_after: int | None = None, get_raises=False,
                 post_raises=False):
        self.out_dir = out_dir
        self.digest, self.version = digest, version
        self.stop_after = stop_after
        self.get_raises, self.post_raises = get_raises, post_raises
        self.posts = 0
        self.meta_at_post: list[bool] = []

    def get(self, url, timeout=30.0):
        if self.get_raises:
            raise OSError("connection refused")
        if url.endswith("/api/version"):
            return {"version": self.version}
        if url.endswith("/api/tags"):
            return {"models": [{"name": MODEL, "digest": self.digest}]}
        if url.endswith("/api/ps"):
            return {"models": [{"name": MODEL, "size": 100, "size_vram": 100}]}
        raise AssertionError(url)

    def post(self, url, payload, timeout=300.0):
        if self.post_raises:
            raise OSError("model fell over")
        self.posts += 1
        self.meta_at_post.append(
            any(self.out_dir.glob("real-transport.*.meta.json")))
        if self.stop_after is not None and self.posts == self.stop_after:
            (self.out_dir / "TRANSPORT.STOP").touch()
        return {
            "message": {"content": f"a real-looking answer no {self.posts}"},
            "eval_count": 9, "prompt_eval_count": 40, "done_reason": "stop",
        }


def _redirect(monkeypatch, tmp_path: Path) -> Path:
    monkeypatch.setattr(p2, "OUT_DIR", tmp_path)
    monkeypatch.setattr(p2, "STOP", tmp_path / "TRANSPORT.STOP")
    return tmp_path


def _run(tmp_path, fake, n=2, k=1, dry=False):
    return p2.run_recording(n=n, k=k, model=MODEL,
                            host="http://127.0.0.1:11434", num_predict=64,
                            dry_run=dry, transport_factory=lambda: fake)


def _files(tmp_path):
    (jsonl,) = tmp_path.glob("real-transport.*.jsonl")
    stem = jsonl.with_suffix("")
    return jsonl, Path(f"{stem}.meta.json"), Path(f"{stem}.report.json")


def test_fresh_run_writes_meta_before_the_first_tuple_then_report(monkeypatch, tmp_path):
    _redirect(monkeypatch, tmp_path)
    fake = FakeTransport(tmp_path)
    assert _run(tmp_path, fake, n=2, k=1) == 0

    jsonl, meta, report = _files(tmp_path)
    m = json.loads(meta.read_text(encoding="utf-8"))
    # The two keys the transport watcher reads verbatim, plus the pin.
    assert m["expected_samples"] == 2 * 1 * 3
    assert m["arms"] == ["A", "A_prime", "B"]
    assert m["pin"]["model_digest"] == "sha256:aaa111"
    # The serving split rides every meta, unhashed (ENG-013).
    assert m["serving"][0]["fully_on_gpu"] is True
    # Preflight (posts 1-3) runs before the sidecar exists; every recorded
    # call (post 4 on) sees it. "Meta before the first tuple", exactly.
    assert fake.meta_at_post[:3] == [False, False, False]
    assert all(fake.meta_at_post[3:])
    assert not list(tmp_path.glob("*.tmp")), "sidecar tmp must be renamed away"

    lines = [json.loads(ln) for ln in
             jsonl.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(lines) == 6
    seen = {(ln["input_id"], ln["sample_idx"], ln["arm"]) for ln in lines}
    assert len(seen) == 6, "no duplicate live tuples on a clean run"

    r = json.loads(report.read_text(encoding="utf-8"))
    assert r["samples"] == 6
    assert r["checkpoint_sha256"] == p2.sha256_file(jsonl)
    # Exit 0 certifies completion, not health; the report carries the census.
    assert r["errored_samples"] == 0
    assert r["dead_tuples"] == 0


def test_pause_and_resume_converges_without_duplicates(monkeypatch, tmp_path):
    _redirect(monkeypatch, tmp_path)
    # Preflight costs 3 posts; the stop flag lands as tuple 1 completes, so
    # the boundary check pauses the run with 3 recorded samples on disk.
    fake = FakeTransport(tmp_path, stop_after=6)
    assert _run(tmp_path, fake, n=2, k=2) == 2
    jsonl, meta, _ = _files(tmp_path)
    assert len(jsonl.read_text(encoding="utf-8").splitlines()) == 3
    first_started = json.loads(meta.read_text(encoding="utf-8"))["started_utc"]

    fake2 = FakeTransport(tmp_path)  # same digest: the resume is legitimate
    assert _run(tmp_path, fake2, n=2, k=2) == 0
    lines = [json.loads(ln) for ln in
             jsonl.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(lines) == 12
    seen = {(ln["input_id"], ln["sample_idx"], ln["arm"]) for ln in lines}
    assert len(seen) == 12, "resume must re-record nothing already live"
    # Meta is rewritten whole at every start. (run_id has second resolution,
    # so a same-second test resume cannot witness the rewrite through it;
    # started_utc carries microseconds.)
    assert json.loads(meta.read_text(encoding="utf-8"))["started_utc"] != first_started


def test_a_moved_stack_is_refused_not_resumed(monkeypatch, tmp_path):
    _redirect(monkeypatch, tmp_path)
    assert _run(tmp_path, FakeTransport(tmp_path), n=2, k=1) == 0
    jsonl, _, _ = _files(tmp_path)
    before = jsonl.read_bytes()

    moved = FakeTransport(tmp_path, digest="sha256:bbb222")
    assert _run(tmp_path, moved, n=2, k=1) == 5
    assert moved.posts == 0, "a refused run must not touch the model"
    assert jsonl.read_bytes() == before, "a refused run must not touch the file"


def test_an_unreadable_pin_is_refused_not_guessed(monkeypatch, tmp_path):
    """A torn meta beside a real checkpoint means the pin cannot be verified;
    the only honest move is refusal, preserving both files for a human."""
    _redirect(monkeypatch, tmp_path)
    assert _run(tmp_path, FakeTransport(tmp_path), n=2, k=1) == 0
    jsonl, meta, _ = _files(tmp_path)
    meta.write_text('{"torn', encoding="utf-8")
    before = jsonl.read_bytes()
    assert _run(tmp_path, FakeTransport(tmp_path), n=2, k=1) == 5
    assert jsonl.read_bytes() == before
    assert meta.read_text(encoding="utf-8") == '{"torn', "refusal edits nothing"


def test_a_dead_server_exits_3_and_writes_nothing(monkeypatch, tmp_path):
    _redirect(monkeypatch, tmp_path)
    fake = FakeTransport(tmp_path, get_raises=True)
    assert _run(tmp_path, fake, n=2, k=1) == 3
    assert fake.posts == 0
    assert list(tmp_path.iterdir()) == [], "exit 3 must leave the stem clean"


def test_a_failed_preflight_exits_4_and_writes_nothing(monkeypatch, tmp_path):
    """Phase 1's driver refuses a first start over ANY stem file, and it was
    built against a stub whose preflight could not fail — so a real failed
    first start must leave the directory exactly as the stub would have."""
    _redirect(monkeypatch, tmp_path)
    fake = FakeTransport(tmp_path, post_raises=True)
    assert _run(tmp_path, fake, n=2, k=1) == 4
    assert list(tmp_path.iterdir()) == [], "exit 4 on a fresh start writes nothing"


def test_a_stale_meta_without_checkpoint_self_heals(monkeypatch, tmp_path):
    """A meta sidecar with no checkpoint at the SAME stem is the remnant of a
    start that died between the sidecar write and the first append; a retry
    must proceed fresh (re-pinning) rather than refuse or deadlock."""
    _redirect(monkeypatch, tmp_path)
    assert _run(tmp_path, FakeTransport(tmp_path), n=2, k=1) == 0
    jsonl, meta, report = _files(tmp_path)
    jsonl.unlink()
    report.unlink()
    meta.write_text("{not even json", encoding="utf-8")  # worst case: torn too
    assert _run(tmp_path, FakeTransport(tmp_path, digest="sha256:ccc333"),
                n=2, k=1) == 0
    jsonl, meta, _ = _files(tmp_path)
    assert len(jsonl.read_text(encoding="utf-8").splitlines()) == 6
    m = json.loads(meta.read_text(encoding="utf-8"))
    assert m["pin"]["model_digest"] == "sha256:ccc333", "healed meta re-pins"


def test_usage_errors_do_not_wear_the_paused_exit_code(monkeypatch, tmp_path):
    # argparse's native exit is 2 — the documented "paused" code, which a
    # rerun-on-2 driver would wait on forever. Remapped to 64; --help stays 0.
    assert p2.main(["--k", "banana"]) == 64
    assert p2.main(["--help"]) == 0


def test_dry_run_touches_nothing(monkeypatch, tmp_path):
    _redirect(monkeypatch, tmp_path)
    fake = FakeTransport(tmp_path)
    assert _run(tmp_path, fake, n=2, k=1, dry=True) == 0
    assert fake.posts == 0
    assert list(tmp_path.iterdir()) == []


def test_sidecar_rename_retries_past_a_windows_reader(monkeypatch, tmp_path):
    """A reader holding the target refuses the rename with PermissionError on
    Windows (OpenFleet: 406/3,000 under a pause-less reader). The write must
    outwait a momentary hold, not fail a resume at its start."""
    real_replace = p2.os.replace
    refusals = {"left": 3}

    def flaky(src, dst):
        if refusals["left"]:
            refusals["left"] -= 1
            raise PermissionError(13, "held open by a reader")
        return real_replace(src, dst)

    monkeypatch.setattr(p2.os, "replace", flaky)
    monkeypatch.setattr(p2.time, "sleep", lambda s: None)
    target = tmp_path / "x.meta.json"
    p2._write_atomic(target, "{}")
    assert target.read_text(encoding="utf-8") == "{}"
    assert refusals["left"] == 0
    assert not (tmp_path / "x.meta.json.tmp").exists()
