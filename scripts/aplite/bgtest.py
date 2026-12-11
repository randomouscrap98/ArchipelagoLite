"""
Keep in background (aplite/background.py) end to end on Linux: starts a manager by hand (aplite.yaml untouched), then
opens aplite in ptys through aplite.sh and checks that spares take them over.
Usage: python3 scripts/aplite/bgtest.py   (from the repo root; not at the same time as smoke/checks)
Runs the apworlds in custom_worlds (spares load them). Bootstraps like smoke.py.
"""
import os
import subprocess
import sys
import tempfile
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
from smoke import APLITE_VENV, CLIENT_MARKER, ENV, LAUNCHER_MARKER  # noqa: E402

PY = os.path.join(APLITE_VENV, "bin", "python")
ENV = {k: v for k, v in ENV.items() if k != "APLITE_NO_BACKGROUND"}  # smoke's opt-out
PENV = {**os.environ, **ENV, "PYTHONPATH": REPO}
results: list[tuple[bool, str, str]] = []


def check(ok: bool, name: str, detail: str = "") -> None:
    results.append((ok, name, detail))
    print(f"  {'ok  ' if ok else 'FAIL'}  {name}  {detail}", flush=True)


def bg(code: str) -> str:
    return subprocess.run([PY, "-c", f"from aplite import background as b; {code}"], env=PENV, cwd=REPO,
                          capture_output=True, text=True).stdout.strip()


def status() -> dict | None:
    out = bg("print(b.request({'op': 'status'}))")
    return eval(out) if out.startswith("{") else None


def wait_loaded(count: int, timeout: float = 90) -> dict | None:
    end = time.time() + timeout
    while time.time() < end:
        s = status()
        if s and len([1 for _, loaded, up in s["spares"] if loaded and up]) >= count:
            return s
        time.sleep(0.5)
    return status()


def open_term(*args: str) -> tuple[Term, float]:
    return Term(["./aplite.sh", *args], env=ENV), time.perf_counter()


def main() -> None:
    os.chdir(REPO)
    if status():
        sys.exit("a background manager is already running for this install; stop it first")
    log = os.path.join(tempfile.mkdtemp(prefix="bgtest-"), "manager.log")
    subprocess.Popen([PY, "-m", "aplite.background", "1", log], env=PENV, cwd=REPO, start_new_session=True,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        s = wait_loaded(1)
        check(bool(s and s["spares"]), "manager up, spare loaded", str(s))

        term, start = open_term()
        shown = term.wait_for(LAUNCHER_MARKER, 20)
        t_shown = time.perf_counter() - start
        loaded = shown and term.wait_for("Clients", 5) and "Loading worlds" not in term.text()
        check(shown and loaded, "launcher from a warm spare", f"shown {t_shown:.2f}s, worlds already loaded: {loaded}")
        term.key("ctrl+q")
        code = term.wait_exit(15)
        check(code == 0, "quit: exit code through the thin client", f"exit {code}")
        term.kill()

        s = wait_loaded(1)
        check(bool(s and s["active"] == 0), "next spare loaded, nothing active", str(s))

        term, start = open_term("Text Client")
        up = term.wait_for(CLIENT_MARKER, 20)
        check(up, "direct launch Text Client", f"{time.perf_counter() - start:.2f}s")
        wait_loaded(1)  # the spare for coming back
        term.key("ctrl+l")
        back = term.wait_for(LAUNCHER_MARKER, 20)
        check(back, "ctrl+l back to the launcher (next spare)", term.text()[-200:] if not back else "")
        term.key("ctrl+q")
        code = term.wait_exit(15)
        check(code == 0, "quit after coming back", f"exit {code}")
        term.kill()

        wait_loaded(1)
        term, _ = open_term("NoSuchComponent")
        code = term.wait_exit(20)
        check(code == 1 and "Unknown component" in term.text(), "error exit code + message", f"exit {code}")
        term.kill()

        wait_loaded(1)
        os.utime(os.path.join(REPO, "aplite", "background_ui.py"))  # aplite "changed": the spare is stale
        term, start = open_term()
        shown = term.wait_for(LAUNCHER_MARKER, 30)
        t_shown = time.perf_counter() - start
        loading = "Loading worlds" in term.text()
        end = time.time() + 60
        while "Loading worlds" in term.text() and time.time() < end:
            term.pump(0.2)
        done = "Loading worlds" not in term.text()
        check(shown and done, "stale spare replaced; launcher shown while the new one loads",
              f"shown {t_shown:.2f}s, was loading: {loading}")
        term.key("ctrl+q")
        term.wait_exit(15)
        term.kill()

        s = wait_loaded(1)
        old_manager = s["pid"] if s else None
        os.utime(os.path.join(REPO, "aplite", "background.py"))  # aplite updated under the running manager
        term, start = open_term()
        shown = term.wait_for(LAUNCHER_MARKER, 30)
        loading = "Loading worlds" in term.text()
        time.sleep(1)
        now = status()
        gone = now is None or now["pid"] != old_manager  # (it's our child: /proc keeps the zombie)
        check(shown and loading and gone, "manager steps down after an update; the open loads normally",
              f"loading: {loading}, old manager gone: {gone}")
        term.wait_for("Clients", 60)
        end = time.time() + 60
        while "Loading worlds" in term.text() and time.time() < end:
            term.pump(0.2)
        term.key("ctrl+q")
        term.wait_exit(15)
        term.kill()
        # with background_spares on in aplite.yaml, that normal open started a new manager after its load

        bg("b.configure(0)")
        time.sleep(2)
        check(status() is None, "configure(0) stops the manager")
        left = subprocess.run(["pgrep", "-f", "aplite --spar[e]"], capture_output=True, text=True).stdout.split()
        check(not left, "no spares left", " ".join(left))
    finally:
        bg("b.configure(0)")
        print(f"manager log: {log}")
        with open(log) as f:
            print(f.read()[-1500:])
    failed = [r for r in results if not r[0]]
    print(f"{len(results) - len(failed)} ok, {len(failed)} failed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
