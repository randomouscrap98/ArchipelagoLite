"""
Every way aplite.__main__.run() can end, in-process with the component and relaunch stubbed: normal return, sys.exit
(0, nonzero, ctrl+q status), an exception; with and without come_back. Checks it pauses, relaunches or re-raises as
it should. Usage: SKIP_REQUIREMENTS_UPDATE=1 PYTHONPATH=. <aplite venv python> scripts/aplite/run_paths.py
(smoke.py runs it). Exit 1 and a line per failure if any case is wrong.
"""
import contextlib
import io
import os
import sys

os.environ["SKIP_REQUIREMENTS_UPDATE"] = "1"
os.environ["APLITE_NO_BACKGROUND"] = "1"

import aplite  # noqa: E402
import aplite.__main__ as main  # noqa: E402
from aplite import background, bytecode_cache, components, nav  # noqa: E402


class Relaunched(BaseException):
    pass


def relaunch():
    raise Relaunched


def outcome(raises: BaseException | None, come_back: bool, pauses: bool) -> tuple[str, bool]:
    """(how run() ended: "returned", "relaunched" or the re-raised exception's repr, whether it paused)"""
    paused = []

    def component_run(*_):
        if raises:
            raise raises

    nav.next_step = None
    components.run, components.pauses_after = component_run, lambda _: pauses
    aplite.wait_for_enter = lambda *_: paused.append(True)
    background.relaunch, background.in_spare = relaunch, False
    bytecode_cache.flush = lambda: None
    main.report_crash = lambda _: None
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            main.run(object(), (), come_back)
        ended = "returned"
    except Relaunched:
        ended = "relaunched"
    except BaseException as e:
        ended = repr(e)
    return ended, bool(paused)


CASES = [  # (component raises, come_back, pauses_after) -> (ended, paused)
    ((None, True, False), ("relaunched", False)),
    ((None, True, True), ("relaunched", True)),
    ((None, False, True), ("returned", False)),
    ((SystemExit(0), True, False), ("relaunched", False)),  # cli scripts (Generate (old)) always sys.exit
    ((SystemExit(0), True, True), ("relaunched", True)),
    ((SystemExit(None), True, False), ("relaunched", False)),
    ((SystemExit(2), True, False), ("relaunched", True)),  # an error status: keep its output on screen
    ((SystemExit("message"), True, False), ("relaunched", True)),
    ((SystemExit(2), False, False), ("SystemExit(2)", False)),
    ((SystemExit(aplite.QUIT_STATUS), True, False), ("SystemExit(0)", False)),  # ctrl+q quits aplite
    ((ValueError("x"), True, False), ("relaunched", True)),
    ((ValueError("x"), False, False), ("ValueError('x')", False)),
]

failures = []
for (raises, come_back, pauses), expected in CASES:
    got = outcome(raises, come_back, pauses)
    if got != expected:
        failures.append(f"raises={raises!r} come_back={come_back} pauses={pauses}: got {got}, expected {expected}")
print("\n".join(failures) or f"all {len(CASES)} run() paths ok")
sys.exit(1 if failures else 0)
