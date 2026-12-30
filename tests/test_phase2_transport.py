"""The phase-2 transport runner, tested against a fake transport.

No live server and no model: what phase 2 adds over the stub runner is the
production Ollama adapter and the cross-session pin guard, and both are
testable with the adapter's injectable transport. What cannot be tested here
is a real server's pace and payload — that is the live run's job
(docs/knowledge/transport-test-contract.md).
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
                 stop_after: int | None = None):
        self.out_dir = out_dir
        self.digest, self.version = digest, version
        self.stop_after = stop_after
        self.posts = 0
        self.meta_existed_on_first_post: bool | None = None

    def get(self, url, timeout=30.0):
        if url.endswith("/api/version"):
            return {"version": self.version}
        if url.endswith("/api/tags"):
            return {"models": [{"name": MODEL, "digest": self.digest}]}
        raise AssertionError(url)

    def post(self, url, payload, timeout=300.0):
        self.posts += 1
        if self.meta_existed_on_first_post is None:
            self.meta_existed_on_first_post = any(
                self.out_dir.glob("real-transport.*.meta.json"))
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


def test_fresh_run_writes_meta_first_then_tuples_then_report(monkeypatch, tmp_path):
    _redirect(monkeypatch, tmp_path)
    fake = FakeTransport(tmp_path)
    assert _run(tmp_path, fake, n=2, k=1) == 0

    jsonl, meta, report = _files(tmp_path)
    m = json.loads(meta.read_text(encoding="utf-8"))
    # The two keys the transport watcher reads verbatim, plus the pin.
    assert m["expected_samples"] == 2 * 1 * 3
    assert m["arms"] == ["A", "A_prime", "B"]
    assert m["pin"]["model_digest"] == "sha256:aaa111"
    assert fake.meta_existed_on_first_post, "meta must precede the first call"

    lines = [json.loads(ln) for ln in
             jsonl.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(lines) == 6
    seen = {(ln["input_id"], ln["sample_idx"], ln["arm"]) for ln in lines}
    assert len(seen) == 6, "no duplicate live tuples on a clean run"

    r = json.loads(report.read_text(encoding="utf-8"))
    assert r["samples"] == 6
    assert r["checkpoint_sha256"] == p2.sha256_file(jsonl)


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


def test_dry_run_touches_nothing(monkeypatch, tmp_path):
    _redirect(monkeypatch, tmp_path)
    fake = FakeTransport(tmp_path)
    assert _run(tmp_path, fake, n=2, k=1, dry=True) == 0
    assert fake.posts == 0
    assert list(tmp_path.iterdir()) == []
