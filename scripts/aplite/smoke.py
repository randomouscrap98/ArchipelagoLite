"""
aplite smoke test: every runnable client opens the TUI and quits; launcher hands off; Text Client connects and hints.
Usage: python3 scripts/aplite/smoke.py [name filter]   (SMOKE_JOBS=N: checks run at once, default up to 16)
Bootstraps ignore/.venv-smoke (pyte) via uv. Uses APLITE_VENV (default ignore/.venv-aplite-container).
Safety: harness.protected_state moves custom_worlds/*.apworld aside (keeps runs deterministic) and backs up shared
state files; always restores. Deeper in-process sweeps (options, editors, settings): checks.py.
Failure screens are saved in ignore/smoke/last/.
"""
import concurrent.futures
import functools
import json
import os
import shutil
import subprocess
import sys
import time
import typing

HERE = os.path.dirname(os.path.abspath(__file__))
SMOKE_VENV = os.path.join(HERE, "..", "..", "ignore", ".venv-smoke")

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
from harness import REPO, WORK, Results, protected_state  # noqa: E402
from ptydrive import Term  # noqa: E402

APLITE_VENV = os.environ.get("APLITE_VENV", os.path.join(REPO, "ignore", ".venv-aplite-container"))
APLITE_PY = os.path.join(APLITE_VENV, "bin", "python")
ENV = {"APLITE_VENV": APLITE_VENV, "SKIP_REQUIREMENTS_UPDATE": "1", "APLITE_NO_BACKGROUND": "1",
       "PATH": os.path.expanduser("~/.local/bin") + os.pathsep + os.environ["PATH"]}
CLIENT_MARKER = "Tab completes."  # input placeholder, shown once the client TUI is up
LAUNCHER_MARKER = "Search. Enter launches"
JOBS = int(os.environ.get("SMOKE_JOBS") or min(16, os.cpu_count() or 4))

SKIP = {
    "The Messenger": "downloads and installs the game",
    "Saving Princess Client": "downloads and installs the game",
}
EXPECTED_FAIL = {
    "ChecksFinder Client": "can't detect game path in this container",
    "MMBN3 Client": "needs the ROM (prompt cancelled by the test)",
    "Factorio Client": "needs the Factorio executable (prompt cancelled by the test)",
    "Wargroove Client": "can't detect save folder in this container",
}


def run_env() -> dict[str, str]:
    return {**os.environ, **ENV}


def client_components() -> list[str]:
    code = ("import sys, json; sys.path.insert(0, '.');"
            "import worlds.LauncherComponents as L; from aplite.launcher import runnable;"
            "print(json.dumps([c.display_name for c in L.components if c.type == L.Type.CLIENT and runnable(c)]))")
    out = subprocess.run([APLITE_PY, "-c", code], cwd=REPO, env=run_env(), capture_output=True, text=True, check=True)
    return json.loads(out.stdout.strip().splitlines()[-1])


def ensure_game() -> str:
    out = os.path.join(WORK, "game")
    zips = [f for f in os.listdir(out) if f.endswith(".zip")] if os.path.isdir(out) else []
    if not zips:
        players = os.path.join(WORK, "players")
        os.makedirs(players, exist_ok=True)
        os.makedirs(out, exist_ok=True)
        for name in ("Tester", "Other"):
            with open(os.path.join(players, f"{name}.yaml"), "w") as f:
                f.write(f"name: {name}\ngame: ChecksFinder\nChecksFinder: {{}}\n")
        subprocess.run([APLITE_PY, "Generate.py", "--player_files_path", players, "--outputpath", out],
                       cwd=REPO, env=run_env(), stdin=subprocess.DEVNULL, capture_output=True, check=True)
        zips = [f for f in os.listdir(out) if f.endswith(".zip")]
    game = os.path.join(out, zips[0])
    apsave = game[:-4] + ".apsave"
    if os.path.exists(apsave):
        os.remove(apsave)  # savefile overrides server options like hint_cost
    return game


PROMPT_MARKER = "Ctrl+C) to cancel"  # aplite/prompts.py's plain fallback prompt for a missing ROM/folder
PICKER_MARKER = "Show all files"  # the full-screen picker (aplite/pick_file.py) prompts.py normally shows


def cancel_prompts(term: Term, answered: int) -> int:
    """Cancel a file picker / prompt on screen (missing ROMs etc.); returns the updated count of plain prompts."""
    text = term.text()
    if PICKER_MARKER in text:
        term.key("escape")
        term.pump(1)
    elif text.count(PROMPT_MARKER) > answered:
        answered = text.count(PROMPT_MARKER)
        term.key("enter")  # empty answer = cancel
    return answered


def wait_for_tui(term: Term, timeout: float) -> bool:
    """Wait for the client TUI, cancelling any file prompts along the way."""
    end = time.time() + timeout
    answered = 0
    while time.time() < end:
        if term.wait_for(CLIENT_MARKER, 1) and PICKER_MARKER not in term.text():
            return True
        answered = cancel_prompts(term, answered)
        if term.poll() is not None:
            return False
    return False


def quit_client(term: Term, timeout: float) -> int | None:
    """Ctrl+Q, cancelling any file prompt that pops up meanwhile; exit code or None."""
    term.pump(1.5)  # some clients ask for files right after the TUI appears (SNI's folder)
    answered = cancel_prompts(term, 0)
    term.key("ctrl+q")
    end = time.time() + timeout
    while time.time() < end:
        status = term.wait_exit(1)
        if status is not None:
            return status
        before = answered, PICKER_MARKER in term.text()
        answered = cancel_prompts(term, answered)
        if before != (answered, False):  # something was cancelled: quit again
            term.key("ctrl+q")
    return None


def check_client(results: Results, name: str) -> None:
    term = Term(["./aplite.sh", name], env=ENV)
    try:
        if not wait_for_tui(term, 45):
            results.add(name, False, f"no TUI (exit {term.poll()})", term.text())
            return
        status = quit_client(term, 20)
        if status is None:
            results.add(name, False, "didn't exit after ctrl+q", term.text())
        else:
            results.add(name, True, "" if status == 0 else f"exit {status} after quit")
    finally:
        term.kill()


def check_launcher(results: Results) -> None:
    term = Term(["./aplite.sh"], env=ENV)
    try:
        if not term.wait_for(LAUNCHER_MARKER, 45):
            results.add("launcher", False, "launcher didn't open", term.text())
            return
        term.type("text cl")
        term.key("enter")
        if not term.wait_for(CLIENT_MARKER, 30):
            results.add("launcher", False, "no handoff to Text Client", term.text())
            return
        term.key("ctrl+q")
        status = term.wait_exit(20)
        results.add("launcher", status == 0, f"exit {status}", term.text())
    finally:
        term.kill()


def check_multislot(results: Results) -> None:
    """The multi-slot client opens empty and Ctrl+Q quits it (connections: multislot_check.py)."""
    term = Term(["./aplite.sh", "Text Client (Multi-Slot)"], env=ENV)
    try:
        if not term.wait_for("Pick a slot on the left", 45):
            results.add("multislot", False, "client never opened", term.text())
            return
        term.key("ctrl+q")
        status = term.wait_exit(20)
        results.add("multislot", status == 0, f"opens, exit {status} after quit", term.text())
    finally:
        term.kill()


def check_patch(results: Results) -> None:
    """Open Patch from the launcher with a dummy civ6 patch, quit the client, expect the launcher back."""
    import zipfile
    patches = os.path.join(WORK, "patches")
    os.makedirs(patches, exist_ok=True)
    patch = os.path.join(patches, "test.apcivvi")
    zipfile.ZipFile(patch, "w").close()  # civ6 accepts an empty zip
    term = Term(["./aplite.sh"], env=ENV)
    try:
        if not term.wait_for(LAUNCHER_MARKER, 45):
            results.add("open patch", False, "launcher didn't open", term.text())
            return
        term.type("open patch")
        term.key("enter")
        if not term.wait_for(PICKER_MARKER, 45):  # after the worlds finish loading
            results.add("open patch", False, "patch picker didn't open", term.text())
            return
        term.key("tab")
        term.type(patch)
        term.key("enter")
        if not term.wait_for(CLIENT_MARKER, 45):
            results.add("open patch", False, "client didn't start from patch", term.text())
            return
        term.key("ctrl+l")
        if not term.wait_for(LAUNCHER_MARKER, 45):
            results.add("open patch", False, "didn't return to launcher", term.text())
            return
        term.key("ctrl+q")
        status = term.wait_exit(20)
        results.add("open patch", status == 0, "picker -> client -> back to launcher", term.text())
    finally:
        term.kill()


def check_options_creator(results: Results) -> None:
    """Open from the launcher, pick a game, change a choice, quit twice (unsaved guard), expect the launcher back."""
    term = Term(["./aplite.sh"], env=ENV)
    try:
        if not term.wait_for(LAUNCHER_MARKER, 45):
            results.add("options creator", False, "launcher didn't open", term.text())
            return
        term.type("options cr")
        term.key("enter")
        if not term.wait_for("Filter games", 45):
            results.add("options creator", False, "didn't open", term.text())
            return
        term.type("ocarina of t")  # the game filter has focus first
        term.key("enter")
        if not term.wait_for("Progression Balancing", 15):
            results.add("options creator", False, "game options didn't show", term.text())
            return
        term.key("down")
        term.pump(0.5)
        term.key("enter")  # into the value list, pick the next value, back to the row
        term.key("down")
        term.key("enter")
        term.key("ctrl+l")
        if not term.wait_for("Unsaved changes", 10):
            results.add("options creator", False, "no unsaved-changes guard", term.text())
            return
        term.key("ctrl+l")
        if not term.wait_for(LAUNCHER_MARKER, 45):
            results.add("options creator", False, "didn't return to launcher", term.text())
            return
        term.key("ctrl+q")
        status = term.wait_exit(20)
        results.add("options creator", status == 0, "game, edit, unsaved guard, back to launcher", term.text())
    finally:
        term.kill()


def check_web_options(results: Results) -> None:
    """Open Web Options from the launcher, fetch a page from the shown link, stop, expect the launcher back."""
    import re
    import urllib.request
    term = Term(["./aplite.sh"], env=ENV)
    try:
        if not term.wait_for(LAUNCHER_MARKER, 45):
            results.add("web options", False, "launcher didn't open", term.text())
            return
        term.type("web options")
        term.key("enter")
        if not term.wait_for("running at", 45):
            results.add("web options", False, "server screen didn't show", term.text())
            return
        match = re.search(r"http://127\.0\.0\.1:\d+", term.text())
        try:
            with urllib.request.urlopen(f"{match.group(0)}/games/Ocarina%20of%20Time/weighted-options", timeout=30) as r:
                ok_page = r.status == 200 and b"Ocarina of Time" in r.read()
        except Exception as e:
            results.add("web options", False, f"fetching page failed: {e}", term.text())
            return
        term.key("ctrl+l")
        if not term.wait_for(LAUNCHER_MARKER, 45):
            results.add("web options", False, "didn't return to launcher", term.text())
            return
        term.key("ctrl+q")
        status = term.wait_exit(20)
        results.add("web options", ok_page and status == 0, "served weighted page, back to launcher", term.text())
    finally:
        term.kill()


def check_settings(results: Results) -> None:
    """Open host.yaml editor from the launcher, look at a section, ctrl+q unchanged: expect aplite to quit fully."""
    host = os.path.join(REPO, "host.yaml")
    before = open(host, "rb").read() if os.path.exists(host) else None
    term = Term(["./aplite.sh"], env=ENV)
    try:
        if not term.wait_for(LAUNCHER_MARKER, 45):
            results.add("settings", False, "launcher didn't open", term.text())
            return
        term.type("open host")
        term.key("enter")
        if not term.wait_for("Filter sections", 45):
            results.add("settings", False, "editor didn't open", term.text())
            return
        term.type("server")
        term.key("enter")
        if not term.wait_for("hint_cost", 10):
            results.add("settings", False, "server section didn't show", term.text())
            return
        term.key("ctrl+q")
        status = term.wait_exit(20)
        if status is None:
            results.add("settings", False, "ctrl+q didn't quit aplite", term.text())
            return
        unchanged = before is None or open(host, "rb").read() == before
        results.add("settings", status == 0 and unchanged,
                    "section shown, host.yaml unchanged, ctrl+q quit fully" if unchanged else "host.yaml changed!",
                    term.text())
    finally:
        term.kill()


def check_generate(results: Results) -> None:
    """Generate through aplite (a cli script: runs in a fresh process; must not see worlds already loaded)."""
    out = os.path.join(WORK, "generate-out")
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    ensure_game()  # makes sure the test players exist
    proc = subprocess.run(["./aplite.sh", "Generate", "--player_files_path", os.path.join(WORK, "players"),
                           "--outputpath", out], cwd=REPO, env=run_env(), stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, timeout=300)
    made = [f for f in os.listdir(out) if f.endswith(".zip")]
    results.add("generate", proc.returncode == 0 and bool(made),
                "game generated" if made else f"exit {proc.returncode}", proc.stdout[-3000:] + proc.stderr[-3000:])


def check_run_paths(results: Results) -> None:
    """Every way a launched component can end (return, sys.exit, crash) pauses/relaunches/re-raises right."""
    proc = subprocess.run([APLITE_PY, os.path.join(HERE, "run_paths.py")], cwd=REPO,
                          env={**run_env(), "PYTHONPATH": REPO}, capture_output=True, text=True, timeout=120)
    results.add("run paths", proc.returncode == 0, proc.stdout.strip().splitlines()[-1] if proc.stdout.strip()
                else f"exit {proc.returncode}", proc.stdout[-3000:] + proc.stderr[-3000:])


def check_pyright(results: Results) -> None:
    """pyright on aplite/ with only its high-signal rules (possibly unbound / undefined names): pyright-aplite.json."""
    proc = subprocess.run(["uvx", "pyright@1.1.392.post0", "-p", os.path.join(HERE, "pyright-aplite.json")],
                          cwd=REPO, env=run_env(), capture_output=True, text=True, timeout=300)
    summary = next((line for line in reversed(proc.stdout.splitlines()) if " errors, " in line), f"exit {proc.returncode}")
    results.add("pyright", proc.returncode == 0, summary.strip(), proc.stdout[-3000:] + proc.stderr[-3000:])


def check_connected(results: Results, game: str) -> None:
    server = subprocess.Popen([APLITE_PY, "MultiServer.py", "--port", "38281", "--hint_cost", "0", game], cwd=REPO,
                              env=run_env(), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL)
    term = None
    try:
        time.sleep(5)
        term = Term(["./aplite.sh", "Text Client", "--name", "Tester"], env=ENV)
        if not term.wait_for(CLIENT_MARKER, 45):
            results.add("connected", False, "client never opened", term.text())
            return
        term.type("/help")  # INFO logs reach the TUI (pyximport building _speedups used to reset the level)
        term.key("enter")
        if not term.wait_for("/disconnect", 10):
            results.add("connected", False, "/help printed nothing (log level?)", term.text())
            return
        term.key("ctrl+t")  # connect bar: focus, clear, type, Enter
        term.key("ctrl+a")
        term.key("ctrl+k")
        term.type("localhost:38281")
        term.key("enter")
        if not term.wait_for("● Connected", 45) or "Disconnect" not in term.text():
            results.add("connected", False, "connect bar didn't connect", term.text())
            return
        term.wait_for("ChecksFinder", 10)  # game appears once slot info arrives
        term.type("!hint Map W")
        term.key("tab")
        term.key("enter")
        term.pump(2)
        term.key("ctrl+n")
        term.key("ctrl+n")
        if not term.wait_for("Map Width", 10) or "Receiving" not in term.text():
            results.add("connected", False, "hint not shown in Hints tab", term.text())
            return
        term.type("/disconnect")
        term.key("enter")
        if not term.wait_for("○ Not connected", 10):
            results.add("connected", False, "/disconnect didn't show in the connect bar", term.text())
            return
        term.key("ctrl+q")
        status = term.wait_exit(20)
        results.add("connected", status == 0,
                    "/help, connect bar, hint autocomplete + Hints tab, disconnect" if status == 0 else f"exit {status}",
                    term.text())
    finally:
        if term:
            term.kill()
        server.kill()
        server.wait()


PICKER_CASES = [  # (name, keys or ("type", text), expected exit status, expected path written)
    ("ctrl+q quits aplite", ["ctrl+q"], 86, ""),
    ("palette Quit quits aplite", ["ctrl+p", ("type", "quit"), "enter"], 86, ""),
    ("escape cancels", ["escape"], 0, ""),
    ("typed path is picked", ["tab", ("type", "/etc/hosts"), "enter"], 0, "/etc/hosts"),
    # ctrl+t: show all files (completion offers only what the tree shows; the picker is for .yaml)
    ("ctrl+space completes", ["ctrl+t", "tab", ("type", "/etc/hostn"), "ctrl+space", "enter"], 0, "/etc/hostname"),
    # Tab must move focus, not complete: completing would make it /etc/hostnamee (focusing selects all: End first)
    ("tab moves focus", ["ctrl+t", "tab", ("type", "/etc/hostnam"), "tab", "shift+tab", "end", ("type", "e"), "enter"],
     0, "/etc/hostname"),
]


def check_picker(results: Results) -> None:
    """prompts.py's picker child (aplite/pick_file.py): exit statuses and the path it writes; no ctrl+l in its footer
    (its caller isn't done)."""
    problems = []
    details = []
    for name, keys, status_wanted, path_wanted in PICKER_CASES:
        out = os.path.join(WORK, f"picker-{os.getpid()}.txt")
        term = Term([APLITE_PY, "-m", "aplite.pick_file", out, "Pick", "file", "", ".yaml"],
                    env={**ENV, "PYTHONPATH": REPO})
        try:
            if not term.wait_for(PICKER_MARKER, 30):
                problems.append(f"{name}: picker didn't show")
                details.append(term.text())
                continue
            if "Launcher" in term.text():
                problems.append("ctrl+l Launcher shown in the footer")
            for key in keys:
                if isinstance(key, tuple):
                    term.type(key[1])
                else:
                    term.key(key)
                term.pump(0.4)
            status = term.wait_exit(15)
            path = open(out).read() if os.path.exists(out) else None
            if status != status_wanted or path != path_wanted:
                problems.append(f"{name}: exit {status} path {path!r}, wanted exit {status_wanted} path {path_wanted!r}")
                details.append(term.text())
        finally:
            term.kill()
            if os.path.exists(out):
                os.remove(out)
    results.add("picker", not problems, "; ".join(dict.fromkeys(problems)) or
                f"{len(PICKER_CASES)} cases: exit statuses + written path, no ctrl+l", "\n\n".join(details))


def check_hangup(results: Results) -> None:
    """Terminal closed while SIGHUP is ignored (inherited from some launchers): aplite must still die, not spin on
    stdin EOF at 100% CPU (user reports). Launcher: __main__ resets SIGHUP; picker child (no __main__): the tty check."""
    problems = []
    details = []
    out = os.path.join(WORK, f"hangup-{os.getpid()}.txt")
    cases = [("launcher", ["./aplite.sh"], ENV, LAUNCHER_MARKER),
             ("picker", [APLITE_PY, "-m", "aplite.pick_file", out, "Pick", "file", "", ".yaml"],
              {**ENV, "PYTHONPATH": REPO}, PICKER_MARKER)]
    for name, cmd, env, marker in cases:
        term = Term(["sh", "-c", 'trap "" HUP; exec "$@"', "sh", *cmd], env=env)
        try:
            if not term.wait_for(marker, 45):
                problems.append(f"{name}: didn't show")
                details.append(term.text())
                continue
            os.close(term.fd)  # the terminal window closes
            end = time.time() + 10
            while time.time() < end and term.poll() is None:
                time.sleep(0.2)
            if term.poll() is None:
                problems.append(f"{name}: still running 10s after the terminal closed")
        finally:
            term.kill()
            if os.path.exists(out):
                os.remove(out)
    results.add("hangup", not problems, "; ".join(problems) or "launcher + picker die with SIGHUP ignored",
                "\n\n".join(details))


def selfhost_pages(folder: str, room_path: str) -> str:
    """The running self-host server's other pages (no redirect is followed: one goes to archipelago.gg). Returns
    what's wrong, or ""."""
    import http.client

    def get(path: str) -> tuple[int, str, str]:
        connection = http.client.HTTPConnection("localhost", 18181, timeout=30)
        connection.request("GET", path)
        response = connection.getresponse()
        return response.status, response.getheader("Location") or "", response.read().decode("utf-8", "replace")

    status, location, _ = get("/")
    if status != 302 or not location.endswith(room_path):
        return f"/ with one active game: {status} {location} (expected a redirect to {room_path})"
    status, location, _ = get("/start-playing")
    if status != 302 or location != "https://archipelago.gg/start-playing":
        return f"/start-playing: {status} {location} (expected the official site)"
    active = os.path.join(folder, "active.json")
    with open(active) as f:
        saved = f.read()
    try:
        with open(active, "w") as f:
            f.write("[]")
        status, _, body = get(room_path)
        if status != 200 or "isn't hosted right now" not in body or "Multiworld Tracker" not in body:
            return f"inactive game's room page: {status} {body[:300]!r}"
    finally:
        with open(active, "w") as f:
            f.write(saved)
    return ""


def check_selfhost(results: Results, game: str) -> None:
    """Self-host with a game: the detached server starts, the room page is served, a console command answers,
    Ctrl+R stops the server (nothing left running)."""
    import re
    import signal
    import urllib.parse
    import urllib.request
    folder = os.path.join(WORK, "selfhost")
    shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(folder)
    with open(os.path.join(folder, "config.yaml"), "w") as f:  # ports apart from check_connected's server
        f.write("port: 18181\ngame_port: 38382\npublic_address: localhost\n")
    term = Term(["./aplite.sh", "Self-host", game], env={**ENV, "APLITE_SELFHOST_DIR": folder})
    try:
        if not term.wait_for("● Running", 90) or not term.wait_for("localhost:38382  awake", 30):
            results.add("self-host", False, "server or room didn't start", term.text())
            return
        match = re.search(r"(http://localhost:18181/owner/\S+)", term.text())
        try:
            with urllib.request.urlopen(match.group(1), timeout=30) as r:
                ok_page = r.status == 200 and b"/connect localhost:38382" in r.read()
                room_path = urllib.parse.urlparse(r.geturl()).path
        except Exception as e:
            results.add("self-host", False, f"fetching the room page failed: {e}", term.text())
            return
        pages = selfhost_pages(folder, room_path)
        if pages:
            results.add("self-host", False, pages, term.text())
            return
        term.key("shift+tab")  # from the first button back around to the command input, the last focusable
        term.type("/players")
        term.key("enter")
        if not term.wait_for("players of 2 connected", 30):
            results.add("self-host", False, "console command got no answer", term.text())
            return
        term.key("ctrl+r")
        if not term.wait_for("○ Stopped", 30):
            results.add("self-host", False, "server didn't stop", term.text())
            return
        term.key("ctrl+q")
        status = term.wait_exit(20)
        left = os.path.exists(os.path.join(folder, "server.json"))
        results.add("self-host", ok_page and status == 0 and not left,
                    f"started, room page served ({ok_page}), index/redirect/not-hosted pages, console command answered, stopped (exit {status}, "
                    f"server left running: {left})", term.text())
    finally:
        term.kill()
        try:  # a failed run must not leave the detached server behind
            with open(os.path.join(folder, "server.json")) as f:
                os.kill(json.load(f)["pid"], signal.SIGTERM)
        except (OSError, ValueError, KeyError):
            pass


def main() -> None:
    name_filter = sys.argv[1].casefold() if len(sys.argv) > 1 else ""
    with protected_state(move_custom=True):
        results = Results(EXPECTED_FAIL, os.path.join(WORK, "last"))
        start = time.time()
        checks: list[typing.Callable[[], None]] = []
        if not name_filter:
            # alone first: it checks host.yaml is unchanged, which clients running meanwhile could break
            check_settings(results)
            game = ensure_game()
            checks += [lambda: check_launcher(results), lambda: check_patch(results),
                       lambda: check_options_creator(results), lambda: check_web_options(results),
                       lambda: check_generate(results), lambda: check_run_paths(results),
                       lambda: check_pyright(results),
                       lambda: check_connected(results, game),
                       lambda: check_picker(results), lambda: check_hangup(results),
                       lambda: check_selfhost(results, game), lambda: check_multislot(results)]
        for name in client_components():
            if name_filter and name_filter not in name.casefold():
                continue
            if name in SKIP:
                print(f"  skip  {name}  {SKIP[name]}", flush=True)
                continue
            checks.append(functools.partial(check_client, results, name))
        with concurrent.futures.ThreadPoolExecutor(JOBS) as pool:
            for future in [pool.submit(check) for check in checks]:
                future.result()  # re-raise a crashed check
        print(results.summary(time.time() - start))
    sys.exit(1 if results.failed() else 0)


if __name__ == "__main__":
    main()
