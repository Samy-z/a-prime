#!/usr/bin/env bash
# Run one recording unattended on a provisioned box, pausable from outside.
#
#   run_cell.sh <repo_dir> <log_file> -- <command ...>
#   run_cell.sh <repo_dir> --stop
#
# The command runs under nohup with output appended to <log_file>; the PID
# lands beside it in <log_file>.pid. --stop touches the study stop flag, so
# the recorder exits cleanly at the next tuple (exit 2) and resumes later —
# the owner stops runs, timers do not.

set -u

[ $# -ge 2 ] || { grep '^#' "$0" | sed 's/^# \{0,1\}//'; exit 1; }

DIR="$1"; shift
[ -d "$DIR" ] || { echo "no such repo dir: $DIR" >&2; exit 1; }
STOP="$DIR/results/study/STUDY.STOP"

if [ "$1" = "--stop" ]; then
    mkdir -p "$(dirname "$STOP")"
    : > "$STOP"
    echo "stop requested: $STOP exists. The run ends at the next tuple."
    exit 0
fi

LOG="$1"; shift
[ "$1" = "--" ] || { echo "expected -- before the command" >&2; exit 1; }
shift

if [ -e "$STOP" ]; then
    echo "REFUSING: a stop flag is already present at $STOP."
    echo "Remove it (or run the study runner's --clear-stop) before starting."
    exit 4
fi

mkdir -p "$(dirname "$LOG")"
cd "$DIR" || exit 1
nohup "$@" >>"$LOG" 2>&1 &
PID=$!
echo "$PID" > "$LOG.pid"
echo "started pid $PID"
echo "  tail:  tail -f '$LOG'"
echo "  pause: $0 '$DIR' --stop   (clean exit at the next tuple; rerun to resume)"
exit 0
