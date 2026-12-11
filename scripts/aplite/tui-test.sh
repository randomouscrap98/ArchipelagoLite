#!/bin/sh
# Drive an aplite client against a local test server, safely.
# Usage: tui-test.sh SCRIPT.txt "Component" [component args]   (SCRIPT format: see ptydrive.py)
# - moves custom_worlds/*.apworld aside (not approved to execute) and always restores them
# - starts MultiServer on GAME (env, default newest scratch zip) with free hints, kills it by pid
# Needs: setup-env.sh done, PYTE_PY = a python with pyte installed.
set -eu
REPO=$(cd "$(dirname "$0")/../.." && pwd)
SCRIPT=$1; shift
export PATH="$HOME/.local/bin:$PATH" APLITE_VENV="$REPO/ignore/.venv-aplite-container" SKIP_REQUIREMENTS_UPDATE=1
# persistent (not /tmp) so the user's apworlds survive a hard kill; refuse to run over leftovers
ASIDE="$REPO/ignore/smoke/aside"
if [ -n "$(ls -A "$ASIDE" 2>/dev/null)" ]; then
    echo "$ASIDE is not empty (interrupted run?). Move its .apworld files back to custom_worlds first." >&2
    exit 1
fi
mkdir -p "$ASIDE"
SERVER=""
cleanup() {
    [ -n "$SERVER" ] && kill "$SERVER" 2>/dev/null || true
    mv "$ASIDE"/*.apworld "$REPO/custom_worlds/" 2>/dev/null || true
}
trap cleanup EXIT INT TERM
mv "$REPO"/custom_worlds/*.apworld "$ASIDE/" 2>/dev/null || true

if [ -n "${GAME:-}" ]; then
    rm -f "${GAME%.zip}.apsave"  # savefile overrides server options like hint_cost
    (cd "$REPO" && exec "$APLITE_VENV/bin/python" MultiServer.py --port 38281 --hint_cost 0 "$GAME" </dev/null >/dev/null 2>&1) &
    SERVER=$!
    sleep 5
fi
cd "$REPO" && "$PYTE_PY" "$REPO/scripts/aplite/ptydrive.py" "$SCRIPT" -- ./aplite.sh "$@"
