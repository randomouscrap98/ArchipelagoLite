#!/bin/sh
# Container setup after reset: installs uv, then lets aplite.sh build the container's venv (py3.13, kivy-free).
# Uses its own venv because .venv-aplite is the user's host venv (python symlinks differ per machine).
# Container is Arch (glibc, bash, cc) since 2026-11; it was Alpine/musl before (dolphin-memory-engine couldn't build).
# Use: export APLITE_VENV=<repo>/ignore/.venv-aplite-container before ./aplite.sh;
#      export SKIP_REQUIREMENTS_UPDATE=1 if calling its bin/python directly.
set -eu
REPO=$(cd "$(dirname "$0")/../.." && pwd)
export PATH="$HOME/.local/bin:$PATH"
export APLITE_VENV="$REPO/ignore/.venv-aplite-container"
command -v uv >/dev/null || curl -LsSf https://astral.sh/uv/install.sh | sh
"$REPO/aplite.sh" --sync
rm -rf "$REPO/ignore/.venv-smoke"  # its python symlink breaks too; smoke.py/bgtest.py/timing.py rebuild it
