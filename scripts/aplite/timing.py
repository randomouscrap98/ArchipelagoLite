"""
Measure user-visible startup: launcher visible, launcher list filled, direct launch TUI visible.
Usage: python3 scripts/aplite/timing.py [runs] [--cold]   (--cold clears the apworld bytecode cache first)
Runs with whatever is in custom_worlds (executes those apworlds). Bootstraps like smoke.py.
"""
import os
import shutil
import statistics
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
SMOKE_VENV = os.path.join(REPO, "ignore", ".venv-smoke")
try:
    import pyte  # noqa: F401
except ImportError:
    py = os.path.join(SMOKE_VENV, "bin", "python")
    if os.environ.get("SMOKE_BOOTSTRAPPED"):  # already re-exec'd into the venv and pyte is still missing
        raise
    if not os.path.exists(py):
        subprocess.run(["uv", "venv", "--quiet", "--clear", "--python", "3.13", SMOKE_VENV], check=True)
    subprocess.run(["uv", "pip", "install", "--quiet", "--python", py, "pyte"], check=True)
    os.environ["SMOKE_BOOTSTRAPPED"] = "1"
    os.execv(py, [py, *sys.argv])

sys.path.insert(0, HERE)
from ptydrive import Term  # noqa: E402
from smoke import CLIENT_MARKER, ENV, LAUNCHER_MARKER  # noqa: E402


def time_until(cmd: list[str], *markers: str) -> list[float]:
    """Seconds until each marker appears in turn; a marker starting with "!" waits until that text is gone."""
    term = Term(cmd, env=ENV)
    start = time.perf_counter()
    times = []
    try:
        for marker in markers:
            if marker.startswith("!"):
                deadline = time.time() + 60
                while marker[1:] in term.text() and time.time() < deadline:
                    term.pump(0.05)
                if marker[1:] in term.text():
                    raise RuntimeError(f"{marker[1:]!r} never went away:\n{term.text()}")
            elif not term.wait_for(marker, 60):
                raise RuntimeError(f"{marker!r} never appeared:\n{term.text()}")
            times.append(time.perf_counter() - start)
        term.key("ctrl+q")
        term.wait_exit(20)
    finally:
        term.kill()
    return times


def main() -> None:
    os.chdir(REPO)
    runs = int(next((a for a in sys.argv[1:] if a.isdigit()), 3))
    if "--cold" in sys.argv:
        cache = os.path.expanduser("~/.cache/Archipelago/aplite/bytecode")
        shutil.rmtree(cache, ignore_errors=True)
        print("cleared bytecode cache (first run is cold)")
    launcher_shown, list_shown, launcher_loaded, direct = [], [], [], []
    for i in range(runs):
        # the list shows from the launcher cache before the worlds finish loading
        shown, listed, loaded = time_until(["./aplite.sh"], LAUNCHER_MARKER, "Clients", "!Loading worlds")
        launcher_shown.append(shown)
        list_shown.append(listed)
        launcher_loaded.append(loaded)
        direct.extend(time_until(["./aplite.sh", "Text Client"], CLIENT_MARKER))
        print(f"run {i + 1}: launcher shown {shown:.2f}s, list shown {listed:.2f}s, worlds loaded {loaded:.2f}s, "
              f"direct Text Client {direct[-1]:.2f}s", flush=True)
    if runs > 1:
        print(f"median: launcher shown {statistics.median(launcher_shown):.2f}s, "
              f"list shown {statistics.median(list_shown):.2f}s, worlds loaded {statistics.median(launcher_loaded):.2f}s, "
              f"direct {statistics.median(direct):.2f}s")


if __name__ == "__main__":
    main()
