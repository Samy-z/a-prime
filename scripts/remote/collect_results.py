"""Pull recording artifacts off a node and validate them (MTH-028 rule 4).

The trusted side PULLS; a node never holds credentials and never pushes.
Sources may be remote (``host:/path/dir``, fetched with rsync when present,
scp otherwise — ssh config is the user's own) or a plain directory path (an
OpenFleet shared folder behaves exactly like a local directory, so the same
validation covers both transports).

Validation per file, against the transport-test contract
(docs/knowledge/transport-test-contract.md):

- a ``.jsonl`` must be a valid JSONL *prefix*: every line parses up to at most
  one torn tail (a partial final line with no newline). A parse failure
  anywhere earlier is non-prefix corruption — a transport fault, not a torn
  write — and fails the pull.
- **tuple succession** versus the previous pull of the same file (state kept
  in ``<staging>/.collect-state.json``): every complete tuple of the previous
  version must stand byte-for-byte at the start of the new one. A new version
  that does not begin with the whole previous version is legal only as a
  **resume cut** — the divergence sits inside the previous version's final
  incomplete tuple (or torn tail), which is exactly what the recorder's tail
  repair produces — and is reported as such. Anything else is a lost or
  changed complete tuple and fails the pull. Raw line counts are displayed
  but carry no rule: a resume cut can legitimately lower them, and a cut
  that falls between two pulls can produce versions where neither is a
  line-level prefix of the other.
- tuple boundaries come from the ``arms`` list in the ``<stem>.meta.json``
  beside the file when present; without one, the final run of lines sharing
  (input_id, sample_idx) is conservatively treated as possibly incomplete.
- the sha256 is printed for comparison with the node side.

    python scripts/remote/collect_results.py --from box1:/home/u/aprime/results/study \
        --into staging/box1 [--glob "*.jsonl;*.json"]

Exit codes: 0 all valid, 1 regression or corruption, 2 fetch failed.
"""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

STATE_NAME = ".collect-state.json"


def validate_jsonl(path: str | Path) -> dict:
    """Prefix-validate one JSONL file.

    Returns {valid_lines, torn_tail, corrupt_at, sha256, bytes}. ``corrupt_at``
    is None unless a NON-final line failed to parse (transport corruption);
    ``torn_tail`` is True when only the final, newline-less fragment fails
    (an in-flight append caught mid-write — expected, and the valid prefix
    stands).
    """
    data = Path(path).read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    if not data:
        return {"valid_lines": 0, "torn_tail": False, "corrupt_at": None,
                "sha256": sha, "bytes": 0}
    ends_with_newline = data.endswith(b"\n")
    chunks = data.split(b"\n")
    if ends_with_newline:
        chunks = chunks[:-1]
    valid = 0
    torn = False
    corrupt_at = None
    for i, chunk in enumerate(chunks):
        if not chunk.strip():
            continue
        try:
            json.loads(chunk.decode("utf-8"))
            valid += 1
        except (UnicodeDecodeError, json.JSONDecodeError):
            is_final_fragment = (i == len(chunks) - 1) and not ends_with_newline
            if is_final_fragment:
                torn = True
            else:
                corrupt_at = i + 1
            break
    return {"valid_lines": valid, "torn_tail": torn, "corrupt_at": corrupt_at,
            "sha256": sha, "bytes": len(data)}


def arms_beside(path: Path) -> list[str] | None:
    """The roster, read from the ``<stem>.meta.json`` beside a ``.jsonl``."""
    p = Path(path)
    if not p.name.endswith(".jsonl"):
        return None
    meta = p.with_name(p.name[: -len(".jsonl")] + ".meta.json")
    if not meta.exists():
        return None
    try:
        arms = json.loads(meta.read_text(encoding="utf-8")).get("arms")
    except (ValueError, OSError):
        return None
    if (isinstance(arms, list) and arms
            and all(isinstance(a, str) for a in arms)):
        return arms
    return None


def jsonl_tuple_view(data: bytes, arms: list[str] | None = None) -> dict:
    """Where the complete-tuple prefix of a recording copy ends.

    Returns ``{stable_bytes, stable_sha256, final_run}``. ``stable_bytes`` is
    the byte offset of the last complete-tuple boundary: everything before it
    is settled and may never change in a later version; everything at or after
    it (an incomplete trailing tuple, a torn tail) may legally be truncated by
    one resume cut and re-recorded. With ``arms``, the final run of lines
    sharing (input_id, sample_idx) is walked back in SETS of len(arms): a
    dead tuple retried on resume appends its second set directly behind its
    first, so arm coverage over the whole run would call a complete all-error
    set plus a torn retry "settled" and later misread the repair's legal cut
    as a violation (E2, OpenFleet's reviewer, 2026-12-30). Settled ends at
    the last whole set that covers every arm. Without ``arms`` the final run
    is always treated as possibly incomplete, which is conservative in the
    safe direction (more divergences read as resume cuts, none as silent
    corruption misread as fine).
    """
    entries: list[tuple] = []
    pos = 0
    while True:
        nl = data.find(b"\n", pos)
        if nl == -1:
            break
        line = data[pos:nl]
        if line.strip():
            try:
                row = json.loads(line.decode("utf-8"))
                entries.append((pos, nl + 1,
                                (row["input_id"], row["sample_idx"]),
                                row["arm"], row.get("session")))
            except (ValueError, TypeError, KeyError, UnicodeDecodeError):
                break  # validate_jsonl owns corruption verdicts; stop here
        pos = nl + 1

    stable = 0
    final_run = None
    if entries:
        last_key = entries[-1][2]
        run = []
        for e in reversed(entries):
            if e[2] != last_key:
                break
            run.append(e)
        run.reverse()
        roster = set(arms) if arms is not None else None
        keep = 0
        if roster:
            # The same walk as repair_checkpoint_tail, so both sides draw one
            # boundary: end-anchored on same-session covering sets when every
            # line carries a session (two attempts never share one, a tuple
            # never spans one), front-counted sets otherwise.
            n = len(roster)
            keep = len(run)
            if all(e[4] is not None for e in run):
                while keep:
                    if keep >= n:
                        tail = run[keep - n:keep]
                        if (len({e[4] for e in tail}) == 1
                                and roster <= {e[3] for e in tail}):
                            break
                    keep -= 1
            else:
                while keep:
                    partial = keep % n
                    if partial == 0:
                        if roster <= {e[3] for e in run[keep - n:keep]}:
                            break
                        partial = n
                    keep -= partial
        if keep == len(run):
            stable = run[-1][1]          # the file ends on a set boundary
        else:
            stable = run[keep][0] if keep else run[0][0]
            final_run = {"input_id": last_key[0], "sample_idx": last_key[1],
                         "lines": len(run) - keep,
                         "arms": sorted({e[3] for e in run[keep:]})}
    return {"stable_bytes": stable,
            "stable_sha256": hashlib.sha256(data[:stable]).hexdigest(),
            "final_run": final_run}


def check_succession(prev: dict, new_data: bytes) -> str:
    """'first' | 'extension' | 'resume_cut' | 'violation'.

    ``prev`` is the stored state of the previous pull: ``bytes`` and
    ``sha256`` of the whole file, ``stable_bytes`` and ``stable_sha256`` of
    its complete-tuple prefix. Extension: the new version begins with the
    whole previous version. Resume cut: it does not, but the previous
    version's complete-tuple prefix stands byte-for-byte — the divergence
    sits inside the previous final incomplete tuple or torn tail, the one
    shape the recorder's tail repair produces. Violation: a complete tuple
    of the previous version was lost or changed.
    """
    if not prev or "stable_bytes" not in prev or "bytes" not in prev:
        return "first"  # no previous pull, or pre-upgrade state schema
    pb = prev["bytes"]
    if (len(new_data) >= pb
            and hashlib.sha256(new_data[:pb]).hexdigest() == prev["sha256"]):
        return "extension"
    sb = prev["stable_bytes"]
    if (len(new_data) >= sb
            and hashlib.sha256(new_data[:sb]).hexdigest()
            == prev["stable_sha256"]):
        return "resume_cut"
    return "violation"


def _is_remote(src: str) -> bool:
    # host:/path — but not a Windows drive letter like C:\ or C:/.
    if ":" not in src:
        return False
    head = src.split(":", 1)[0]
    return len(head) > 1  # 'C' -> drive letter, 'box1' -> host


def fetch(src: str, into: Path, patterns: list[str]) -> list[Path]:
    """Copy matching files from src into ``into``; returns copied paths."""
    into.mkdir(parents=True, exist_ok=True)
    if _is_remote(src):
        src_spec = src if src.endswith("/") else src + "/"
        if shutil.which("rsync"):
            cmd = ["rsync", "-az", "--partial"]
            for p in patterns:
                cmd += ["--include", p]
            cmd += ["--include", "*/", "--exclude", "*", src_spec, str(into)]
        else:
            cmd = ["scp", "-q", "-r", src_spec + ".", str(into)]
        r = subprocess.run(cmd)
        if r.returncode != 0:
            print(f"fetch failed ({' '.join(cmd[:1])} rc={r.returncode}) from {src}")
            sys.exit(2)
    else:
        src_dir = Path(src)
        if not src_dir.is_dir():
            print(f"no such directory: {src}")
            sys.exit(2)
        for f in sorted(src_dir.iterdir()):
            if f.is_file() and any(fnmatch.fnmatch(f.name, p) for p in patterns):
                shutil.copy2(f, into / f.name)
    return [f for f in sorted(into.iterdir())
            if f.is_file() and f.name != STATE_NAME
            and any(fnmatch.fnmatch(f.name, p) for p in patterns)]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--from", dest="sources", action="append", required=True,
                    help="host:/path/dir or a local/shared directory; repeatable")
    ap.add_argument("--into", required=True, help="staging directory")
    ap.add_argument("--glob", default="*.jsonl;*.json",
                    help="semicolon-separated filename patterns")
    args = ap.parse_args()

    staging = Path(args.into)
    patterns = [p.strip() for p in args.glob.split(";") if p.strip()]
    state_path = staging / STATE_NAME
    state = {}
    if state_path.exists():
        state = json.loads(state_path.read_text(encoding="utf-8"))

    failures = 0
    rows = []
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    for src in args.sources:
        for f in fetch(src, staging, patterns):
            prev = state.get(f.name, {})
            if f.suffix == ".jsonl":
                v = validate_jsonl(f)
                data = f.read_bytes()
                view = jsonl_tuple_view(data, arms_beside(f))
                succ = check_succession(prev, data)
                delta = v["valid_lines"] - prev.get("valid_lines", 0)
                status = "ok"
                failed = False
                if v["corrupt_at"] is not None:
                    status = f"CORRUPT at line {v['corrupt_at']}"
                    failed = True
                elif succ == "violation":
                    status = ("TUPLE REGRESSION (a complete tuple of the "
                              "previous pull was lost or changed)")
                    failed = True
                elif succ == "resume_cut":
                    status = "ok (resume cut at a tuple boundary)"
                elif v["torn_tail"]:
                    status = "ok (torn tail, prefix kept)"
                if failed:
                    # Keep the last good state, so the next pull is judged
                    # against it rather than against the bad copy.
                    failures += 1
                else:
                    state[f.name] = {
                        "valid_lines": v["valid_lines"],
                        "sha256": v["sha256"], "bytes": v["bytes"],
                        "stable_bytes": view["stable_bytes"],
                        "stable_sha256": view["stable_sha256"],
                        "resume_cuts": (prev.get("resume_cuts", 0)
                                        + (1 if succ == "resume_cut" else 0)),
                        "pulled_utc": now}
            else:
                data = f.read_bytes()
                ok = True
                try:
                    json.loads(data.decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError):
                    ok = False
                v = {"valid_lines": 1 if ok else 0, "torn_tail": False,
                     "corrupt_at": None if ok else 1,
                     "sha256": hashlib.sha256(data).hexdigest(),
                     "bytes": len(data)}
                delta = v["valid_lines"] - prev.get("valid_lines", 0)
                status = "ok"
                if not ok:
                    status = "CORRUPT (does not parse)"
                    failures += 1
                else:
                    state[f.name] = {"valid_lines": v["valid_lines"],
                                     "sha256": v["sha256"],
                                     "pulled_utc": now}
            rows.append((f.name, v["valid_lines"], delta, v["sha256"][:16],
                         status))

    staging.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps(state, indent=2, sort_keys=True),
                          encoding="utf-8")

    w = max([len(r[0]) for r in rows] or [4])
    print(f"{'file':<{w}}  {'lines':>6}  {'delta':>6}  {'sha16':<16}  status")
    for name, lines, delta, sha, status in rows:
        print(f"{name:<{w}}  {lines:>6}  {delta:>+6}  {sha:<16}  {status}")
    if not rows:
        print("nothing matched; check --glob and the source path")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
