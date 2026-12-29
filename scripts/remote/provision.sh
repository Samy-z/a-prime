#!/usr/bin/env bash
# Provision a Linux box to record a-prime cells (MTH-028).
#
# Idempotent: safe to rerun; every step checks before it acts. A box whose
# weights do not match the pinned digests REFUSES with exit 5 (the
# drift-control pattern): a wrong-weights machine must never record.
#
#   provision.sh --repo https://github.com/Samy-z/a-prime.git \
#       --models "granite4.2:8b=f586c02fdecdf151" [--ref main] \
#       [--dir "$HOME/aprime"] [--no-suite] [--plan]
#
# --models  comma-separated name=digest pairs; digest may be a prefix of the
#           full sha256 ollama reports (the repo pins 16-hex prefixes).
# --plan    print what would run, run nothing.
#
# Exit codes: 0 ready, 3 ollama server would not start, 5 digest mismatch,
# 1 anything else. No credentials are read, stored or needed: the repo is
# public and results leave this box by being PULLED from the trusted side
# (MTH-028 rule 4).

set -u

REPO=""
REF="main"
DIR="$HOME/aprime"
MODELS=""
RUN_SUITE=1
PLAN=0

while [ $# -gt 0 ]; do
    case "$1" in
        --repo)   REPO="$2"; shift 2 ;;
        --ref)    REF="$2"; shift 2 ;;
        --dir)    DIR="$2"; shift 2 ;;
        --models) MODELS="$2"; shift 2 ;;
        --no-suite) RUN_SUITE=0; shift ;;
        --plan)   PLAN=1; shift ;;
        -h|--help) grep '^#' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
        *) echo "unknown argument: $1" >&2; exit 1 ;;
    esac
done

[ -n "$REPO" ] || { echo "--repo is required" >&2; exit 1; }

say() { echo "[provision] $*"; }
plan_or_run() {
    # plan_or_run <description> <command...>
    local desc="$1"; shift
    if [ "$PLAN" -eq 1 ]; then
        say "PLAN: $desc"
        say "      $*"
        return 0
    fi
    say "$desc"
    "$@"
}

# ---- 1. ollama ------------------------------------------------------------
if command -v ollama >/dev/null 2>&1; then
    say "ollama present: $(ollama --version 2>/dev/null | head -n1)"
else
    plan_or_run "installing ollama (official script)" \
        bash -c 'curl -fsSL https://ollama.com/install.sh | sh' || exit 1
fi

server_up() { curl -fsS --max-time 3 http://localhost:11434/api/tags >/dev/null 2>&1; }

if server_up; then
    say "ollama server is up"
elif [ "$PLAN" -eq 1 ]; then
    say "PLAN: start 'ollama serve' in the background and wait up to 60 s"
else
    say "starting ollama server"
    nohup ollama serve >"$HOME/ollama-serve.log" 2>&1 &
    up=0
    for _ in $(seq 1 20); do
        sleep 3
        if server_up; then up=1; break; fi
    done
    if [ "$up" -ne 1 ]; then
        say "server did not come up within 60 s (see ~/ollama-serve.log)"
        exit 3
    fi
    say "server is up"
fi

# ---- 2. models, digest-verified -------------------------------------------
# MTH-028 rule 4: the pinned digest travels; a mismatch refuses, never warns.
verify_digest() {
    # verify_digest <name> <expected-prefix>
    python3 - "$1" "$2" <<'PYEOF'
import json, sys, urllib.request
name, expected = sys.argv[1], sys.argv[2].lower()
with urllib.request.urlopen("http://localhost:11434/api/tags", timeout=30) as r:
    models = json.loads(r.read().decode()).get("models", [])
for m in models:
    if m.get("name") == name or m.get("model") == name:
        actual = str(m.get("digest", "")).lower()
        if actual.startswith(expected):
            print(f"  {name}: digest {actual[:16]} matches pin {expected[:16]}")
            sys.exit(0)
        print(f"  {name}: digest {actual[:16]} does NOT match pin {expected[:16]}")
        sys.exit(5)
print(f"  {name}: not present after pull")
sys.exit(5)
PYEOF
}

if [ -n "$MODELS" ]; then
    OLDIFS="$IFS"; IFS=','
    for pair in $MODELS; do
        IFS="$OLDIFS"
        name="${pair%%=*}"
        digest="${pair#*=}"
        if [ -z "$name" ] || [ "$name" = "$digest" ]; then
            say "bad --models entry (want name=digest): $pair"; exit 1
        fi
        plan_or_run "pulling $name" ollama pull "$name" || exit 1
        if [ "$PLAN" -eq 1 ]; then
            say "PLAN: verify $name digest against pin $digest (exit 5 on mismatch)"
        else
            verify_digest "$name" "$digest"
            rc=$?
            if [ "$rc" -ne 0 ]; then
                say "REFUSING: weights on this box are not the pinned weights."
                say "Recording here would orphan every comparison (MTH-028)."
                exit 5
            fi
        fi
        IFS=','
    done
    IFS="$OLDIFS"
else
    say "no --models given: skipping model pull (stub-only box)"
fi

# ---- 3. repository ---------------------------------------------------------
if [ -d "$DIR/.git" ]; then
    plan_or_run "updating repo at $DIR to $REF" \
        git -C "$DIR" fetch --all --quiet || exit 1
    plan_or_run "checking out $REF" bash -c \
        "git -C '$DIR' checkout --quiet '$REF' && git -C '$DIR' pull --ff-only --quiet || true"
else
    plan_or_run "cloning $REPO at $REF into $DIR" \
        git clone --quiet --branch "$REF" "$REPO" "$DIR" || exit 1
fi

# ---- 4. venv + dependencies ------------------------------------------------
VENV="$DIR/.venv"
if [ -x "$VENV/bin/python" ]; then
    say "venv present"
else
    plan_or_run "creating venv" python3 -m venv "$VENV" || exit 1
fi
plan_or_run "installing requirements" \
    "$VENV/bin/pip" install --quiet -r "$DIR/requirements.txt" || {
        [ "$PLAN" -eq 1 ] || exit 1; }

# ---- 5. smoke: the fast suite ----------------------------------------------
if [ "$RUN_SUITE" -eq 1 ]; then
    plan_or_run "running the fast test suite" \
        "$VENV/bin/python" -m pytest "$DIR/tests/" -q || {
            [ "$PLAN" -eq 1 ] || { say "suite failed; box is not ready"; exit 1; }; }
else
    say "suite skipped (--no-suite)"
fi

say "READY. Record with scripts/remote/run_cell.sh; results are pulled from"
say "the trusted side with scripts/remote/collect_results.py. This box holds"
say "no credentials and pushes nothing."
exit 0
