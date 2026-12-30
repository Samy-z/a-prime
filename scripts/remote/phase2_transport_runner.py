"""Phase 2 of the OpenFleet transport test: a real model through the real recorder.

Same skeleton, file names and validator as phase 1's stub runner — tuple-atomic
appends, meta sidecar before the first tuple, report after the last,
``results/transport/TRANSPORT.STOP`` to pause — with the stub arms replaced by
the production Ollama adapter (``src/aprime/systems/ollama.py``, D12 pinning
discipline included). The transport layer now chases a file whose lines carry
real model payloads at real pace, which is the one thing phase 1 could not
exercise. Runs on the recording machine only; the recovering side needs
nothing from this script. Phase 2 HELD 2026-12-30 (contract doc, Status).

    python scripts/remote/phase2_transport_runner.py --dry-run
    python scripts/remote/phase2_transport_runner.py
    python scripts/remote/phase2_transport_runner.py --validate <copy.jsonl> --against <prev.jsonl>

Record mode writes under results/transport/ (gitignored: transport artifacts
are regenerable, never study data):

    real-transport.<config_hash>.jsonl        appended one tuple at a time
    real-transport.<config_hash>.meta.json    written BEFORE the first tuple,
                                              rewritten whole (new run_id) at
                                              every resume; carries
                                              expected_samples, arms, and the
                                              model pin (digest + server)
    real-transport.<config_hash>.report.json  written after the last tuple,
                                              with the node-side sha256 and
                                              the error census

Sidecars are written to ``<name>.tmp`` and atomically renamed into place, so
a publisher snapshot can never catch a torn sidecar; a directory scanner
should ignore the transient ``*.tmp``. The model pin is deliberately OUTSIDE
the config hash: a moved serving stack must not silently open a fresh stem
while the publisher watches the old one. The pin is stored in the meta
sidecar at first start, and a resume re-pins and refuses when the model
digest or server version has moved — D12's rule, enforced across sessions.

Exit codes (each deliberate exit says its code on stdout; an exit 1 is an
unhandled crash, never a verdict):

    0    done; report written
    2    paused at a tuple boundary (rerun the same command to resume)
    3    server or model unreachable/absent at the pin step; nothing written
    4    the system under test failed (preflight, or repeated all-arm
         errors); a fresh start writes nothing, a resume keeps the checkpoint
    5    serving stack moved under a resumed run, or its stored pin is
         unreadable (D12: re-pin deliberately, never silently)
    64   usage error (argparse); nothing ran
    130  interrupted at the console

Contract and acceptance criteria: docs/knowledge/transport-test-contract.md.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from aprime.provenance import capture, corpus_fingerprint  # noqa: E402
from aprime.recorder import (  # noqa: E402
    RecordingFailed,
    RunPaused,
    checkpoint_health,
    iter_invocations,
    preflight,
    record,
    stop_requested,
)
from aprime.systems.ollama import (  # noqa: E402
    HttpTransport,
    OllamaConfig,
    PinMismatch,
    build_arms,
    serving_split,
)

OUT_DIR = ROOT / "results" / "transport"
STOP = OUT_DIR / "TRANSPORT.STOP"

# The decoy arm is the null: a pinned sampling seed would collapse it, so there
# is no --seed flag on purpose (MTH-023 — arms mirror the deployment's seed
# policy, and this deployment's policy is "none").
BASE_SYSTEM = (
    "You are a concise general assistant. Answer in one short paragraph of "
    "plain prose, no headings and no lists."
)
# B differs from A by a real prompt edit, so the three arms produce genuinely
# distinct payloads rather than three copies of one distribution.
CANDIDATE_SYSTEM = BASE_SYSTEM + (
    " End every answer with one further question the reader should ask next."
)

PROMPTS = [
    "Why do suspension bridges use towers instead of simply thicker cables?",
    "What makes sourdough rise without commercial yeast?",
    "Explain why the sky is dark at night if the universe holds so many stars.",
    "How does a refrigerator move heat from a cold place to a warm one?",
    "Why do some languages read right to left?",
    "What causes the smell after rain on dry ground?",
    "How do noise-cancelling headphones cancel noise?",
    "Why does ice float on water when most solids sink in their liquid?",
    "What keeps a satellite in orbit instead of falling back to Earth?",
    "Why are manhole covers round?",
    "How does a vaccine teach the immune system without causing the disease?",
    "Why do we see lightning before we hear thunder?",
    "What makes a violin and a flute sound different on the same note?",
    "How can a ship made of steel float?",
    "Why do onions make people cry when cut?",
    "What limits how tall a tree can grow?",
    "How does GPS know where a phone is?",
    "Why does metal feel colder than wood at the same temperature?",
    "What causes tides, and why are there two per day?",
    "How do bees communicate the location of flowers?",
    "Why is it harder to balance on a bicycle moving slowly than quickly?",
    "What makes popcorn pop?",
    "How does soap clean what plain water cannot?",
    "Why do airliners fly at around ten kilometres of altitude?",
    "What causes a rainbow to be curved?",
    "How does a bat navigate in complete darkness?",
    "Why does bread go stale, and is that the same as drying out?",
    "What keeps the Earth's core hot after billions of years?",
    "How do glasses correct short-sightedness?",
    "Why do cats purr?",
    "What makes stainless steel stainless?",
    "How does a seed know which way is up?",
    "Why do we get dizzy after spinning?",
    "What causes the colours in a soap bubble?",
    "How does a lithium battery store energy?",
    "Why is yawning contagious?",
    "What makes glue stick?",
    "How do migrating birds find their way?",
    "Why does hot water sometimes freeze faster than cold?",
    "What causes an echo, and why do some rooms have none?",
]


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _rel(path: Path) -> Path:
    """Repo-relative when possible, absolute otherwise (a redirected OUT_DIR
    must not crash a progress print)."""
    try:
        return path.relative_to(ROOT)
    except ValueError:
        return path


def _write_atomic(path: Path, text: str) -> None:
    """Write-and-rename, so a publisher snapshot can never catch a torn
    sidecar and a disk-full partial write cannot wedge later resumes.

    On Windows the rename is refused with a PermissionError while ANY
    program holds the target open, even for reading (OpenFleet measured 406
    refusals in 3,000 renames under a pause-less reader; an antivirus can do
    the same once). A refused rename here would fail a resume at its start,
    so it retries for up to ~5 seconds before giving up."""
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    for attempt in range(50):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            if attempt == 49:
                raise
            time.sleep(0.1)


def build_configs(model: str, host: str, num_predict: int) -> tuple[OllamaConfig, OllamaConfig]:
    common = dict(
        model=model,
        num_ctx=4096,
        temperature=0.7,
        top_p=0.9,
        top_k=40,
        seed=None,
        num_predict=num_predict,
        think=False,
        host=host,
        keep_alive="10m",
    )
    return (
        OllamaConfig(system=BASE_SYSTEM, **common),
        OllamaConfig(system=CANDIDATE_SYSTEM, **common),
    )


def run_recording(
    n: int,
    k: int,
    model: str,
    host: str,
    num_predict: int,
    dry_run: bool = False,
    transport_factory=HttpTransport,
) -> int:
    n = max(1, min(n, len(PROMPTS)))
    ids = [f"in{i:03d}" for i in range(n)]
    texts = dict(zip(ids, PROMPTS[:n]))
    invocations = iter_invocations(ids, texts)
    baseline, candidate = build_configs(model, host, num_predict)
    arms = build_arms(baseline, candidate, transport_factory)
    roster = ["A", "A_prime", "B"]

    prov = capture(
        # The revision that matters (the model digest) lives in the meta
        # sidecar, not here: in the hash it would silently open a fresh stem
        # when the stack moves, instead of refusing loudly below.
        instruments={"system": f"ollama/{model}@pinned-in-meta"},
        params={
            "n": n, "k": k, "model": model, "num_predict": num_predict,
            "system": BASE_SYSTEM, "system_candidate": CANDIDATE_SYSTEM,
            "num_ctx": 4096, "temperature": 0.7, "top_p": 0.9, "top_k": 40,
            "seed": None, "think": False,
            "purpose": "openfleet-transport-test-phase2",
        },
        corpus=corpus_fingerprint(ids, texts),
        notes={"purpose": "OpenFleet transport test phase 2 (HANDOFF §29); "
                          "regenerable, never study data"},
        warn_if_dirty=False,
    )
    stem = OUT_DIR / f"real-transport.{prov.config_hash}"
    checkpoint = Path(f"{stem}.jsonl")
    meta = Path(f"{stem}.meta.json")
    report = Path(f"{stem}.report.json")

    expected = n * k * len(roster)
    est_min = expected * 3.0 / 60  # ~3 s/call is the contract's phi4-mini figure
    print(f"phase-2 transport recording: n={n} k={k} model={model} "
          f"({expected} calls, ~{est_min:.0f} min at ~3 s/call)")
    print(f"  checkpoint: {_rel(checkpoint)}")
    print(f"  pause: create {_rel(STOP)}")
    if dry_run:
        print("dry run: no server contact, nothing written. The publisher "
              f"should watch the three files of stem {_rel(stem)}.*")
        return 0

    # ------------------------------------------------------------- pin guard
    try:
        pin = arms["A"].pin()  # digest + server version; raises when absent
    except (PinMismatch, OSError, ValueError) as exc:
        print(f"UNREACHABLE OR ABSENT (exit 3): {type(exc).__name__}: {exc}")
        print("nothing was written; start again when the server serves the "
              "pinned model")
        return 3

    if checkpoint.exists() and meta.exists():
        try:
            prev = json.loads(meta.read_text(encoding="utf-8")).get("pin", {})
        except ValueError:
            print("REFUSED (exit 5): the meta sidecar does not parse, so the "
                  "stored pin cannot be verified against the serving stack. "
                  "Restore or remove it deliberately, then rerun.")
            return 5
        moved = {
            key: (prev.get(key), pin.get(key))
            for key in ("model_digest", "server_version")
            if prev.get(key) != pin.get(key)
        }
        if moved:
            print("REFUSED (exit 5): the serving stack moved under this "
                  "recording (D12). Re-pin deliberately by removing the stale "
                  "meta, or restore the pinned stack.")
            for key, (was, now) in moved.items():
                print(f"  {key}: {was!r} -> {now!r}")
            return 5
    elif meta.exists():
        print("stale meta sidecar from a start that never recorded a tuple; "
              "rewriting it fresh")

    # Preflight by hand, BEFORE the meta sidecar exists, so a failed first
    # start leaves nothing on disk for a freshness-checking driver to trip on.
    result = preflight(arms, invocations[0], roster)
    print(f"preflight: {result.summary()}")
    if not result.ok:
        print("PREFLIGHT FAILED (exit 4): the system under test cannot "
              "answer. Nothing was recorded this session.")
        return 4

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if STOP.exists():
        STOP.unlink()
        print("cleared a leftover stop flag")

    # After preflight, so the model is loaded and /api/ps can see its split
    # (ENG-013: the GPU/CPU layer split is a silent regime variable).
    serving = serving_split(host, arms["A"].transport)

    _write_atomic(meta, json.dumps({
        "run_id": prov.run_id, "config_hash": prov.config_hash,
        "params": prov.params,
        # The transport watcher reads these two keys verbatim (contract doc):
        # tuple arithmetic must survive rosters wider than the trio.
        "expected_samples": expected, "arms": roster,
        "started_utc": prov.created_utc, "host": prov.notes.get("hostname"),
        "gpu": prov.notes.get("gpu"),
        "serving": serving,
        "pin": {"server_version": pin.get("server_version"),
                "model": pin.get("model"),
                "model_digest": pin.get("model_digest")},
    }, indent=2))

    try:
        record(invocations, arms, k=k, checkpoint=checkpoint,
               progress_every=5, should_stop=stop_requested(STOP),
               check_arms_first=False)
    except RunPaused as paused:
        print(f"PAUSED: {paused}. Rerun with the same arguments to resume.")
        return 2
    except RecordingFailed as exc:
        print(f"RECORDING FAILED (exit 4): {exc}")
        print("the checkpoint keeps everything recorded so far; dead tuples "
              "re-record on the next run")
        return 4

    sha = sha256_file(checkpoint)
    lines = sum(1 for ln in checkpoint.read_text(encoding="utf-8").splitlines()
                if ln.strip())
    health = checkpoint_health(checkpoint, arms=roster)
    _write_atomic(report, json.dumps({
        "run_id": prov.run_id, "config_hash": prov.config_hash,
        "samples": lines, "checkpoint_sha256": sha,
        # Exit 0 certifies completion, not health: a run whose arms kept
        # erroring still completes, and these two counts are how a driver
        # tells that apart without parsing the checkpoint.
        "errored_samples": health["errored"],
        "dead_tuples": health["dead_triples"],
        "finished_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }, indent=2))
    print(f"done: {lines} samples; errored {health['errored']}, dead tuples "
          f"{health['dead_triples']}; node-side sha256 {sha}")
    print("compare the recovered copy with: --validate <copy> "
          "(expect the same hash once the node is done)")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--n", type=int, default=40,
                    help=f"inputs, at most {len(PROMPTS)}")
    ap.add_argument("--k", type=int, default=6, help="samples per input per arm")
    ap.add_argument("--model", default="phi4-mini:latest")
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--num-predict", type=int, default=256)
    ap.add_argument("--dry-run", action="store_true",
                    help="print the stem, file plan and estimate; touch nothing")
    ap.add_argument("--validate", metavar="FILE",
                    help="validate a recovered copy instead of recording "
                         "(the shared phase-1 validator, unchanged)")
    ap.add_argument("--against", metavar="PREV",
                    help="with --validate: an earlier recovered copy; checks "
                         "the tuple-succession invariant between the two")
    try:
        args = ap.parse_args(argv)
    except SystemExit as exc:
        # argparse exits 2 on a usage error — the same code as "paused", which
        # a rerun-on-2 driver would wait on forever. Remap to 64 (EX_USAGE);
        # --help keeps its clean 0.
        return 0 if not exc.code else 64
    try:
        if args.validate:
            from stub_transport_runner import run_validate
            return run_validate(args.validate, args.against)
        return run_recording(args.n, args.k, args.model, args.host,
                             args.num_predict, dry_run=args.dry_run)
    except KeyboardInterrupt:
        print("INTERRUPTED (exit 130): the checkpoint keeps every complete "
              "tuple; rerun the same command to resume")
        return 130


if __name__ == "__main__":
    sys.exit(main())
