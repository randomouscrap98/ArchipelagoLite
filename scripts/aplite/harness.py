"""
Shared by smoke.py and checks.py (standard library only: they run in different venvs).
Results: thread-safe ok / xfail / FAIL rows with an expected-failure table. protected_state(): backs up the shared
state files (and optionally parks custom_worlds/*.apworld) and always restores them; the one place that moves user
files around.
"""
import contextlib
import os
import shutil
import signal
import sys
import threading
import typing

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
WORK = os.path.join(REPO, "ignore", "smoke")
STATE_FILES = ["_persistent_storage.yaml", "host.yaml", "aplite.yaml"]
"""The user's live files that runs may write (prefs, favorites, host.yaml autosave)."""


class Results:
    """Thread-safe: checks run in parallel. `expected` maps a row name to why it's expected to fail. Failure details
    (screens, tracebacks) are saved as <name>.txt in `details_dir`. Without `show_ok`, only other rows are printed."""

    def __init__(self, expected: dict[str, str], details_dir: str, show_ok: bool = True) -> None:
        self.expected = expected
        self.show_ok = show_ok
        self.details_dir = details_dir
        self.rows: list[tuple[str, str, str]] = []
        self.lock = threading.Lock()
        os.makedirs(details_dir, exist_ok=True)

    def add(self, name: str, ok: bool, detail: str = "", details: str = "") -> None:
        with self.lock:
            if name in self.expected and not ok:
                status, detail = "xfail", self.expected[name]
            elif name in self.expected:
                status, detail = "XPASS", "expected to fail; update the expected failures"
            else:
                status = "ok" if ok else "FAIL"
            self.rows.append((status, name, detail))
            if status != "ok" or self.show_ok:
                print(f"  {status:5} {name}  {detail}", flush=True)
            if status in ("FAIL", "XPASS") and details:
                with open(os.path.join(self.details_dir, f"{name.replace('/', '_')}.txt"), "w") as f:
                    f.write(details)

    def count(self, *statuses: str) -> int:
        return sum(status in statuses for status, _, _ in self.rows)

    def failed(self) -> bool:
        return self.count("FAIL", "XPASS") > 0

    def summary(self, seconds: float) -> str:
        return (f"{self.count('ok')} ok, {self.count('xfail')} expected failures, "
                f"{self.count('FAIL', 'XPASS')} unexpected, {seconds:.0f}s")


@contextlib.contextmanager
def protected_state(move_custom: bool) -> typing.Iterator[None]:
    """Back up STATE_FILES (restored, or removed if they didn't exist) and, with `move_custom`, park the user's
    custom apworlds in ignore/smoke/aside (persistent, so they survive a hard kill; never deleted)."""
    aside = os.path.join(WORK, "aside")
    if os.path.isdir(aside) and os.listdir(aside):
        sys.exit(f"{aside} is not empty (interrupted run?). Move its files back (.apworld to custom_worlds, "
                 f"{', '.join(STATE_FILES)} to the repo) first.")
    os.makedirs(aside, exist_ok=True)
    custom = os.path.join(REPO, "custom_worlds")
    moved = [f for f in os.listdir(custom) if f.endswith(".apworld")] if move_custom and os.path.isdir(custom) else []
    backups = {f: os.path.exists(os.path.join(REPO, f)) for f in STATE_FILES}
    previous = signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))  # so finally still restores
    try:
        for f, existed in backups.items():
            if existed:
                shutil.copy2(os.path.join(REPO, f), os.path.join(aside, f))
        for f in moved:
            shutil.move(os.path.join(custom, f), aside)
        yield
    finally:
        for f, existed in backups.items():
            path = os.path.join(REPO, f)
            if existed:
                shutil.move(os.path.join(aside, f), path)
            elif os.path.exists(path):
                os.remove(path)
        for f in moved:
            shutil.move(os.path.join(aside, f), custom)
        signal.signal(signal.SIGTERM, previous)
