"""Spike (2026-12-12, not a test): two UT TrackerGameContexts in one process sharing one launch multiworld, against the
multislot_check fixture (run that once first to make ignore/multislot/game). Port 38393.
Usage: <aplite venv python> -O scripts/aplite/ut_spike.py [yamlless]  (SKIP_REQUIREMENTS_UPDATE=1 PYTHONPATH=.)
"mixed": ignore/multislot/hv (ChecksFinder C1 [needs YAML] + Tunic, Satisfactory, OSRS, Mario Land 2), loop lag measured.
"yamlless": ignore/multislot/yl (Tunic T1, T2 + The Witness W1; both worlds regenerate from slot data), 3 cores."""
import asyncio, os, resource, socket, subprocess, sys, time
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
YL = "yamlless" in sys.argv
MIX = "mixed" in sys.argv
HERE = os.path.join(REPO, "ignore", "multislot", "yl" if YL else "hv" if MIX else "")
SLOTS = ("T1", "T2", "W1") if YL else ("C1", "T1", "S1", "O1", "M1") if MIX else ("Alice", "Bob")
GAMENAME = "TUNIC" if YL else "ChecksFinder"
sys.path.insert(0, os.path.join(REPO, "scripts", "aplite"))
sys.path.insert(0, REPO)
os.environ["SKIP_REQUIREMENTS_UPDATE"] = "1"; os.environ["APLITE_NO_BACKGROUND"] = "1"
os.chdir(REPO)
from harness import protected_state
PORT = 38393
GAME = [os.path.join(HERE, "game", f) for f in os.listdir(os.path.join(HERE, "game")) if f.endswith(".zip")][0]
PLAYERS = os.path.join(HERE, "players")
def rss(): return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024

async def main():
    from worlds.tracker.TrackerClient import TrackerGameContext
    from aplite.tracker import Page, Label, LABELS

    class Ctx(TrackerGameContext):
        want_slot_data = True
        def __init__(self, name):
            super().__init__(f"localhost:{PORT}", None)
            self.items_handling = 0b111
            self.input_task = asyncio.create_task(asyncio.sleep(3600))  # keeps aplite's fallback TUI away
            self.slot_name_ = name
            self.tracker_page = Page()
            for n in LABELS: setattr(self, f"tracker_{n}_label", Label())
            self.tracker_core.set_get_ut_color(lambda g: g)
        async def server_auth(self, password_requested=False):
            self.auth = self.slot_name_
            await self.send_connect(game="")

    from CommonClient import CommonContext, server_loop
    class Player(CommonContext):
        game = GAMENAME
        items_handling = 0b111
        async def server_auth(self, password_requested=False):
            self.auth = SLOTS[0]
            await self.send_connect()
    lag = [0.0]
    async def lag_monitor():
        while True:
            t0 = time.monotonic(); await asyncio.sleep(0.05); lag[0] = max(lag[0], time.monotonic() - t0 - 0.05)
    mon = asyncio.create_task(lag_monitor())
    cores = [Ctx(n) for n in SLOTS]
    a, b = cores[0], cores[1]
    print("rss before gen MB", rss())
    t = time.monotonic()
    a.tracker_core.player_folder_override = PLAYERS
    a.run_generator()
    print(f"launch gen {time.monotonic()-t:.2f}s, rss {rss()}MB, gen_error={a.tracker_core.gen_error!r}")
    lm = a.tracker_core.launch_multiworld
    print("launch worlds:", {n: (i, lm.worlds[i].game) for n, i in lm.world_name_lookup.items()} if lm else None)
    for c in cores[1:]:
        for attr in ("launch_multiworld", "output_format", "hide_excluded", "use_split", "enable_glitched_logic",
                     "sorting_priorities", "sorting_method", "enforce_deferred_connections", "player_folder_override"):
            setattr(c.tracker_core, attr, getattr(a.tracker_core, attr))
    async def wait(cond, to=60):
        end = time.monotonic() + to
        while time.monotonic() < end and not cond(): await asyncio.sleep(0.05)
        return cond()
    for c in cores:  # one at a time: each core's init is synchronous generation on the shared loop
        t = time.monotonic()
        c.server_task = asyncio.create_task(server_loop(c), name="server loop")
        lag[0] = 0.0
        ok = await wait(lambda: c.tracker_page.lines or c.tracker_core.gen_error)
        print(f"{c.slot_name_}: initialised {ok} in {time.monotonic()-t:.2f}s, rss {rss()}MB, "
              f"max loop stall {lag[0]:.2f}s, gen_error={c.tracker_core.gen_error[:200]!r}")
    await asyncio.sleep(1)
    print("multiworld ids:", [id(c.tracker_core.multiworld) % 100000 for c in cores],
          "player ids:", [c.tracker_core.player_id for c in cores], "slots", [c.slot for c in cores])
    from worlds.tracker.TrackerCore import TrackerCore
    print("T1 core still on launch multiworld:", a.tracker_core.multiworld is lm, "| cache sizes:",
          len(TrackerCore.cached_multiworlds), len(TrackerCore.cached_slot_data),
          "| cached slot_data:", [list(d)[:3] if isinstance(d, dict) else d for d in TrackerCore.cached_slot_data][:3])
    for c in cores:
        print(c.slot_name_, "game", c.game, "lines", len(c.tracker_page.lines), "avail", len(c.tracker_core.locations_available),
              "summary", [getattr(c, f"tracker_{n}_label").text for n in LABELS][:2], c.tracker_page.lines[:1])
    # independence: Alice checks the first available location; Bob must not change
    before_b = list(b.tracker_page.lines); before_b_avail = list(b.tracker_core.locations_available)
    before_w = [(list(c.tracker_page.lines), list(c.tracker_core.locations_available)) for c in cores[1:]]
    loc = a.tracker_core.locations_available[0]
    print("alice checks", loc, a.location_names.lookup_in_game(loc) if hasattr(a.location_names, "lookup_in_game") else "")
    p = Player(f"localhost:{PORT}", None)
    p.input_task = asyncio.create_task(asyncio.sleep(3600))
    p.server_task = asyncio.create_task(server_loop(p), name="server loop")
    await wait(lambda: p.slot is not None)
    await p.send_msgs([{"cmd": "LocationChecks", "locations": [loc]}])
    await wait(lambda: loc in a.checked_locations)
    await asyncio.sleep(1.5)
    print("alice avail now", len(a.tracker_core.locations_available), "lines", len(a.tracker_page.lines))
    print("bob received", [b.item_names.lookup_in_game(i.item, GAMENAME) for i in b.items_received],
          "alice received", [a.item_names.lookup_in_game(i.item, GAMENAME) for i in a.items_received])
    print("bob lines before/after:", len(before_b), len(b.tracker_page.lines), "avail", len(before_b_avail), len(b.tracker_core.locations_available))
    print("others unchanged:", [(c.tracker_page.lines == l and c.tracker_core.locations_available == av) for c, (l, av) in zip(cores[1:], before_w)])
    print("alice checked has loc:", loc in a.checked_locations, "| bob checked:", len(b.checked_locations))
    # shutdown: leftover tasks
    for c in (*cores, p):
        await c.shutdown()
    await asyncio.sleep(0.5)
    left = [t.get_name() for t in asyncio.all_tasks() if t is not asyncio.current_task()]
    print("tasks left after shutdown:", left)

with protected_state(move_custom=False):
    import aplite.__main__ as am
    am.load()
    srv = subprocess.Popen([sys.executable, "MultiServer.py", "--port", str(PORT), "--hint_cost", "0", GAME], cwd=REPO,
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        end = time.monotonic() + 90
        while time.monotonic() < end:
            try: socket.create_connection(("127.0.0.1", PORT), 1).close(); break
            except OSError: time.sleep(0.5)
        asyncio.run(main())
    finally:
        srv.terminate(); srv.wait(10)
