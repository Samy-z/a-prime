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
- line counts must be monotone versus the previous pull of the same file
  (state kept in ``<staging>/.collect-state.json``); a regression fails.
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
    for src in args.sources:
        for f in fetch(src, staging, patterns):
            if f.suffix == ".jsonl":
                v = validate_jsonl(f)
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
            prev = state.get(f.name, {})
            delta = v["valid_lines"] - prev.get("valid_lines", 0)
            status = "ok"
            if v["corrupt_at"] is not None:
                status = f"CORRUPT at line {v['corrupt_at']}"
                failures += 1
            elif f.suffix == ".jsonl" and delta < 0:
                status = f"REGRESSION ({prev.get('valid_lines')} -> {v['valid_lines']})"
                failures += 1
            elif v["torn_tail"]:
                status = "ok (torn tail, prefix kept)"
            rows.append((f.name, v["valid_lines"], delta, v["sha256"][:16], status))
            state[f.name] = {"valid_lines": v["valid_lines"],
                             "sha256": v["sha256"],
                             "pulled_utc": time.strftime(
                                 "%Y-%m-%dT%H:%M:%SZ", time.gmtime())}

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
