"""
Multi-slot client end to end (Textual pilot, in-process) against a local MultiServer running the 3-slot ChecksFinder
fixture (Alice, Bob, Cara) in ignore/multislot/game (made by this script if missing).

Usage: <aplite venv python> scripts/aplite/multislot_check.py [main|password|refusals|tracker]
State files are backed up and restored (harness.protected_state). Port 38391.
"""
from __future__ import annotations

import asyncio
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import time

if not sys.flags.optimize and not os.environ.get("APLITE_DEBUG"):
    os.execv(sys.executable, [sys.executable, "-O", *sys.argv])

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from harness import REPO, protected_state  # noqa: E402

os.environ["SKIP_REQUIREMENTS_UPDATE"] = "1"
os.environ["APLITE_NO_BACKGROUND"] = "1"
WORK = os.path.join(REPO, "ignore", "multislot")
TMP = os.path.join(WORK, "tmp")
os.makedirs(TMP, exist_ok=True)
tempfile.tempdir = os.environ["TMPDIR"] = TMP
sys.path.insert(0, REPO)
os.chdir(REPO)
PORT = 38391
ADDRESS = f"localhost:{PORT}"
YL_PORT = 38396
YL_ADDRESS = f"localhost:{YL_PORT}"
PW_PORT = 38392
PW_ADDRESS = f"localhost:{PW_PORT}"
PASSWORD = "secret"

FAILED: list[str] = []


def check(label: str, cond: object, extra: object = "") -> None:
    print(("  ok   " if cond else "  FAIL ") + label + (f"  [{extra}]" if extra != "" else ""), flush=True)
    if not cond:
        FAILED.append(label)


def fixture() -> str:
    out = os.path.join(WORK, "game")
    zips = [f for f in os.listdir(out) if f.endswith(".zip")] if os.path.isdir(out) else []
    if not zips:
        players = os.path.join(WORK, "players")
        os.makedirs(players, exist_ok=True)
        os.makedirs(out, exist_ok=True)
        for name in ("Alice", "Bob", "Cara"):
            with open(os.path.join(players, f"{name}.yaml"), "w") as f:
                f.write(f"name: {name}\ngame: ChecksFinder\nChecksFinder: {{}}\n")
        subprocess.run([sys.executable, "Generate.py", "--player_files_path", players, "--outputpath", out],
                       cwd=REPO, stdin=subprocess.DEVNULL, capture_output=True, check=True)
        zips = [f for f in os.listdir(out) if f.endswith(".zip")]
    game = os.path.join(out, zips[0])
    if os.path.exists(game[:-4] + ".apsave"):
        os.remove(game[:-4] + ".apsave")
    return game


def yamlless_fixture() -> str:
    """A Tunic + Witness room (worlds that UT regenerates from slot data, no YAML needed) in ignore/multislot/ylcheck."""
    out = os.path.join(WORK, "ylcheck", "game")
    zips = [f for f in os.listdir(out) if f.endswith(".zip")] if os.path.isdir(out) else []
    if not zips:
        players = os.path.join(WORK, "ylcheck", "players")
        os.makedirs(players, exist_ok=True)
        os.makedirs(out, exist_ok=True)
        for name, game in (("Tess", "TUNIC"), ("Wynn", "The Witness")):
            with open(os.path.join(players, f"{name}.yaml"), "w") as f:
                f.write(f"name: {name}\ngame: {game}\n{game}: {{}}\n")
        subprocess.run([sys.executable, "Generate.py", "--player_files_path", players, "--outputpath", out],
                       cwd=REPO, stdin=subprocess.DEVNULL, capture_output=True, check=True)
        zips = [f for f in os.listdir(out) if f.endswith(".zip")]
    game = os.path.join(out, zips[0])
    if os.path.exists(game[:-4] + ".apsave"):
        os.remove(game[:-4] + ".apsave")
    return game


def log_text(app, which: str) -> str:
    return "\n".join(text.plain for text in app.view(which))


async def wait_for(pilot, cond, timeout: float = 20.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if cond():
            return True
        await pilot.pause(0.1)
    return bool(cond())


async def scenario() -> None:
    from rich.text import Text
    from aplite import multislot, tui
    root = logging.getLogger()
    root.setLevel(logging.INFO)  # aplite's main does this through Utils.init_logging
    handler = multislot.MultiLog()
    root.addHandler(handler)
    root.removeHandler(tui.log_buffer)
    app = multislot.MultiClientApp(handler)
    async with app.run_test(size=(160, 45)) as pilot:
        await pilot.pause(0.3)
        check("starts empty", not app.contexts and "No slots" in str(app.query_one("#status").content))
        check("input off in All slots", app.query_one(tui.CommandInput).disabled)
        app.query_one("#address").value = ADDRESS
        app.query_one("#address").focus()
        await pilot.press("enter")  # no slots yet: connecting asks for the first slot
        await pilot.pause(0.3)
        modal = app.screen if isinstance(app.screen, multislot.AddSlotModal) else None
        labels = [str(b.label) for b in modal.query("Button")] if modal else []
        check("enter on address: Connect as dialog", labels == ["Disconnect", "Connect"], labels)
        if modal:
            shots = os.path.join(REPO, "ignore", "screenshots")
            os.makedirs(shots, exist_ok=True)
            app.save_screenshot("connect-as.svg", shots)
            modal.query_one("#slot-name").value = "Nobody"
            started = time.monotonic()
            await pilot.press("enter")
            ok = await wait_for(pilot, lambda: "No such slot" in str(modal.query_one("#slot-status").content), 20)
            print(f"  info wrong first slot answered in {time.monotonic() - started:.1f}s", flush=True)
            await pilot.pause(0.3)
            check("first slot checked: wrong name refused in the dialog", ok and app.screen is modal,
                  str(modal.query_one("#slot-status").content))
            app.save_screenshot("connect-as-wrong.svg", shots)
            check("wrong name not added", not app.contexts and not app.session.slots and not app.pending)
            check("wrong name's log dropped", not any(l.slot == "Nobody" for l in handler.lines))
            await pilot.click("#slot-cancel")
            await pilot.pause(0.2)
        app.action_add_slot()
        await pilot.pause(0.3)
        labels = [str(b.label) for b in app.screen.query("Button")] if isinstance(app.screen, multislot.AddSlotModal) else []
        check("Ctrl+Y: Add slot dialog", labels == ["Cancel", "Add"], labels)
        await pilot.press("escape")
        await pilot.pause(0.2)
        app.query_one("#slots").focus()
        await pilot.press("escape")
        await pilot.pause(0.1)
        check("esc in All slots does nothing", app.focused is app.query_one("#slots"), app.focused)
        app.action_add_slot()
        await pilot.pause(0.3)
        await pilot.press("escape")
        await pilot.pause(0.2)
        check("apply connection", app.apply_connection() and app.session.address == ADDRESS)
        app.add_slot("Alice")
        app.add_slot("Bob")
        ok = await wait_for(pilot, lambda: all(c.slot for c in app.contexts.values()))
        check("two slots connect", ok, {n: (c.slot, c.error) for n, c in app.contexts.items()})
        await pilot.pause(1.0)
        check("seed stored", bool(app.session.seed_name))
        app.refresh_state()
        rows = [str(app.slot_prompt(n)) for n in app.contexts]
        check("slot rows: game + checks", all("ChecksFinder" in r and "/" in r for r in rows), rows)
        check("status 2/2", "2/2 connected" in str(app.query_one("#status").content))
        everything = log_text(app, "all")
        check("merged: room info once", everything.count("Room Information:") == 1, everything.count("Room Information:"))
        check("merged: tags", "[Alice]" in everything)
        check("room players offer Cara", [n for n, _ in app.room_players()] == ["Cara"], app.room_players())
        app.action_add_slot()
        await pilot.pause(0.3)
        modal = app.screen if isinstance(app.screen, multislot.AddSlotModal) else None
        if modal:
            modal.query_one("#slot-name").value = "Zed"
            await pilot.press("enter")
            await pilot.pause(0.3)
            status = str(modal.query_one("#slot-status").content)
            check("room known: wrong name refused at once", "No slot named Zed" in status and app.screen is modal, status)
            modal.players = [("Bobby", "X"), ("Bob", "Y")]
            modal.query_one("#slot-name").value = "Bob"
            await pilot.pause(0.2)
            players = modal.query_one("#players")
            picked = players.get_option_at_index(players.highlighted).id if players.highlighted is not None else None
            check("add slot: exact name highlighted before a longer match", picked == "Bob", picked)
            modal.players = app.room_players()
            modal.query_one("#slot-name").value = "alice"  # not offered (already in): no list pick
            await pilot.press("enter")
            await pilot.pause(0.3)
            status = str(modal.query_one("#slot-status").content)
            check("room known: other case of an added slot", "Alice is already in this session" in status, status)
            check("room known: nothing added", list(app.contexts) == ["Alice", "Bob"])
            await pilot.click("#slot-cancel")
            await pilot.pause(0.2)
        else:
            check("room known: dialog opens", False)

        # chat as Alice: every socket gets it, merged shows it once
        app.select_row("Alice")
        await pilot.pause(0.2)
        command = app.query_one(tui.CommandInput)
        check("input on for a slot", not command.disabled
              and command.placeholder.startswith("Alice (ChecksFinder): /help"), command.placeholder)
        command.focus()
        command.value = "/he"
        command.cursor_position = 3
        await pilot.pause(0.3)
        await pilot.press("tab")
        await pilot.pause(0.1)
        check("tab completes a suggestion", command.value == "/help" and app.focused is command, command.value)
        command.value = ""
        await pilot.pause(0.2)
        await pilot.press("tab")
        await pilot.pause(0.1)
        check("tab with nothing to complete moves focus", app.focused is not command, app.focused)
        app.query_one("#slots").focus()
        await pilot.press("escape")
        await pilot.pause(0.1)
        check("esc jumps to the input", app.focused is command, app.focused)
        command.focus()
        command.value = "hello from alice"
        await pilot.press("enter")
        ok = await wait_for(pilot, lambda: "hello from alice" in log_text(app, "chat"))
        check("chat in Alice's Chat tab", ok)
        app.select_row("Bob")
        await pilot.pause(0.2)
        check("Bob's log has the chat", "hello from alice" in log_text(app, "all"))
        check("Bob's view untagged", "[Bob]" not in log_text(app, "all"))
        app.select_row(None)
        await pilot.pause(0.2)
        check("merged: chat once", log_text(app, "chat").count("hello from alice") == 1, log_text(app, "chat"))
        check("merged: chat tagged [broadcast]", "[broadcast] Alice: hello from alice" in log_text(app, "chat"),
              log_text(app, "chat"))
        everything = log_text(app, "all")
        check("merged: per-slot lines keep the slot tag",  # whichever slot's copy came first
              "[Alice] Room Information:" in everything or "[Bob] Room Information:" in everything)

        # items: Cara (a real player, not in the session) checks locations -> ItemSend to the whole team
        from CommonClient import CommonContext, server_loop

        class Player(CommonContext):
            game = "ChecksFinder"
            items_handling = 0b111

            async def server_auth(self, password_requested: bool = False) -> None:
                self.auth = "Cara"
                await self.send_connect()

            def on_print_json(self, args: dict) -> None:
                pass  # not part of the session: keep its copies out of the logs under test
        cara = Player(ADDRESS, None)
        setattr(cara, tui.RUNNING, True)
        cara.server_task = asyncio.create_task(server_loop(cara))
        ok = await wait_for(pilot, lambda: bool(cara.slot and cara.missing_locations))
        check("Cara connects", ok)
        locations = sorted(cara.missing_locations)[:4]
        await cara.check_locations(locations)
        await wait_for(pilot, lambda: len([l for l in handler.lines if l.kind == "ItemSend" and l.slot]) >= 2 * len(locations))
        await pilot.pause(0.5)
        sends = [l for l in handler.lines if l.kind == "ItemSend" and l.slot]
        check("ItemSend on both sockets", len(sends) == 2 * len(locations), len(sends))
        merged = [l for l in sends if l.merged]
        check("merged: each send once", locations and len(merged) == len(locations), (len(merged), len(locations)))
        all_text = log_text(app, "archipelago")
        sample = merged[0].text.plain if merged else "?"
        check("merged view shows a send once", all_text.count(sample) == 1, sample)
        for box in multislot.ITEM_CLASSES:
            app.query_one(f"#items-{box}").value = False
        await pilot.pause(0.3)
        check("item filter hides sends", sample not in log_text(app, "archipelago"))
        for box in multislot.ITEM_CLASSES:
            app.query_one(f"#items-{box}").value = True
        await pilot.pause(0.3)
        check("item filter back", sample in log_text(app, "archipelago"))

        # hints: Alice hints an item; merged table has it once even if Bob's ctx also stores it
        app.select_row("Alice")
        await pilot.pause(0.2)
        app.run_command("!hint Map Width")
        ok = await wait_for(pilot, lambda: app.query_one("#hints").row_count >= 1, 10)
        check("hint shows for Alice", ok)
        app.select_row(None)
        await pilot.pause(0.6)
        app.refresh_hints()
        hint_rows = app.query_one("#hints").row_count
        check("merged hints", hint_rows >= 1, hint_rows)

        # a wrong slot name
        app.add_slot("Nobody")
        ok = await wait_for(pilot, lambda: app.contexts["Nobody"].error is not None, 10)
        check("unknown slot: error on its row", ok and "No such slot" in str(app.slot_prompt("Nobody")),
              str(app.slot_prompt("Nobody")))
        await pilot.pause(1.0)
        check("unknown slot: no reconnect", app.contexts["Nobody"].autoreconnect_task is None)
        app.select_row("Nobody")
        app.action_close_slot()
        app.action_close_slot()
        await pilot.pause(0.3)
        check("close slot (twice to confirm)", "Nobody" not in app.contexts and "Nobody" not in app.session.slots)

        # save, then load it back (auto-connects)
        path = os.path.join(TMP, "session.yaml")
        if os.path.exists(path):
            os.remove(path)
        from pathlib import Path
        app.save_file(Path(path))
        saved = multislot.Session.read(Path(path))
        check("save", saved.slots == ["Alice", "Bob"] and saved.address == ADDRESS and saved.seed_name, saved)
        check("saved: not dirty", not app.dirty)
        app.load_file(Path(path))
        await pilot.pause(0.5)
        ok = await wait_for(pilot, lambda: len(app.contexts) == 2 and all(c.slot for c in app.contexts.values()))
        check("load reconnects", ok)

        # a different room at the address: stop before Connect
        app.session.seed_name = "not-this-room"
        app.connect_slot("Bob")
        ok = await wait_for(pilot, lambda: app.contexts["Bob"].error == "Different room", 10)
        check("different room refused", ok, app.contexts["Bob"].error)
        app.refresh_state()
        check("different room: session status", "Different room" in str(app.query_one("#status").content))
        await pilot.pause(1.0)
        check("different room: no reconnect", app.contexts["Bob"].autoreconnect_task is None
              and not app.contexts["Bob"].slot)

        # disconnect all / connect all
        app.session.seed_name = saved.seed_name
        for name in app.contexts:
            app.disconnect_slot(name)
        ok = await wait_for(pilot, lambda: not any(multislot.connected(c) for c in app.contexts.values()), 10)
        check("disconnect all", ok)
        app.dirty = False
        contexts = list(app.contexts.values()) + [cara]
    for ctx in contexts:
        await multislot.MultiClientApp.close_context(ctx)
    root.removeHandler(handler)


async def passwords() -> None:
    """Room password dialog (tui.install_password_prompt): one dialog for every slot of a session, wrong password
    asked again, Disconnect stops without reconnecting; the single-slot ClientApp gets the same dialog."""
    from textual.widgets import Static
    from aplite import multislot, tui
    from CommonClient import CommonContext
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    handler = multislot.MultiLog()
    root.addHandler(handler)
    app = multislot.MultiClientApp(handler)

    def modals():
        return [s for s in app.screen_stack if isinstance(s, tui.PasswordModal)]

    async with app.run_test(size=(160, 45)) as pilot:
        await pilot.pause(0.3)
        check("pw: no password box", not app.query("#password"))
        app.query_one("#address").value = PW_ADDRESS
        app.apply_connection()
        app.add_slot("Alice")
        app.add_slot("Bob")
        ok = await wait_for(pilot, lambda: bool(modals()), 15)
        await pilot.pause(1.0)
        check("pw: one dialog for two slots", ok and len(modals()) == 1, len(modals()))
        if modals():
            shots = os.path.join(REPO, "ignore", "screenshots")
            os.makedirs(shots, exist_ok=True)
            await pilot.pause(0.5)
            app.save_screenshot("password-multislot.svg", shots)
            check("pw: dialog asks", "needs a password" in str(modals()[0].query_one(Static).content))
        modal = modals()[0] if modals() else None
        if modal:
            modal.query_one("#password-input").value = "nope"
            await pilot.press("enter")
            ok = await wait_for(pilot, lambda: bool(modals()) and modals()[0] is not modal, 10)
            check("pw: wrong password asks again", ok and "Wrong password" in str(modals()[0].query_one(Static).content))
            await pilot.pause(1.0)
            check("pw: still one dialog", len(modals()) == 1, len(modals()))
            modals()[0].query_one("#password-input").value = PASSWORD
            await pilot.press("enter")
        ok = await wait_for(pilot, lambda: all(c.slot for c in app.contexts.values()), 15)
        check("pw: both slots connect", ok, {n: (c.slot, c.error) for n, c in app.contexts.items()})
        check("pw: session keeps it", app.session.password == PASSWORD and app.dirty)
        # a new slot uses the session's password: no dialog
        app.add_slot("Cara")
        ok = await wait_for(pilot, lambda: bool(app.contexts["Cara"].slot), 10)
        check("pw: next slot asks nothing", ok and not modals())
        # Disconnect in the dialog
        app.close_slot("Cara")
        app.session.password = None
        app.add_slot("Cara")
        ok = await wait_for(pilot, lambda: bool(modals()), 10)
        check("pw: dialog for a slot without one", ok)
        if ok:
            await pilot.click("#password-disconnect")
        ok = await wait_for(pilot, lambda: app.contexts["Cara"].error == "No password given", 10)
        await pilot.pause(1.5)
        cara = app.contexts["Cara"]
        check("pw: Disconnect stops the slot", ok and not cara.slot and not multislot.connected(cara)
              and cara.autoreconnect_task is None and not modals(), cara.error)
        check("pw: Disconnect shown on its row", "No password given" in str(app.slot_prompt("Cara")))
        app.dirty = False
        contexts = list(app.contexts.values())
    for ctx in contexts:
        await multislot.MultiClientApp.close_context(ctx)
    root.removeHandler(handler)

    # the normal client screen
    class TextContext(CommonContext):
        tags = CommonContext.tags | {"TextOnly"}
        game = ""
        items_handling = 0b111

        async def server_auth(self, password_requested: bool = False):
            if password_requested and not self.password:
                await super().server_auth(password_requested)
            await self.get_username()
            await self.send_connect(game="")
    tui.log_buffer.attach()  # aplite's main attaches it; the first scenario removed it
    ctx = TextContext(None, None)
    ctx.username = "Alice"
    setattr(ctx, tui.RUNNING, True)
    client = tui.ClientApp(ctx)

    def client_modals():
        return [s for s in client.screen_stack if isinstance(s, tui.PasswordModal)]
    async with client.run_test(size=(140, 40)) as pilot:
        await pilot.pause(0.3)
        client.query_one("#address").value = PW_ADDRESS
        await pilot.click("#connect")
        ok = await wait_for(pilot, lambda: bool(client_modals()), 15)
        check("client pw: dialog", ok)
        if ok:
            await pilot.pause(0.5)
            client.save_screenshot("password-client.svg", os.path.join(REPO, "ignore", "screenshots"))
            await pilot.press("escape")
        await pilot.pause(1.5)
        check("client pw: Esc disconnects, no reconnect", not ctx.slot and ctx.server is None
              and ctx.autoreconnect_task is None and not client_modals())
        check("client pw: logged", any("no password given" in m for _, m in tui.log_buffer.records[-20:]))
        await pilot.click("#connect")
        ok = await wait_for(pilot, lambda: bool(client_modals()), 15)
        if ok:
            client_modals()[0].query_one("#password-input").value = PASSWORD
            await pilot.click("#password-connect")
        # then the Text Client asks the slot name in its input, as always (Connect clears it)
        await wait_for(pilot, lambda: ctx.input_requests > 0, 10)
        command = client.query_one(tui.CommandInput)
        command.focus()
        command.value = "Alice"
        await pilot.press("enter")
        ok = await wait_for(pilot, lambda: bool(ctx.slot), 15)
        check("client pw: Connect logs in", ok, [m for _, m in tui.log_buffer.records[-5:]])
        client.query_one("#log-archipelago").focus()
        await pilot.press("escape")
        await pilot.pause(0.1)
        check("client: esc jumps to the input", client.focused is client.query_one(tui.CommandInput), client.focused)
    tui.log_buffer.sink = None  # console_loop does this when the app closes
    await ctx.shutdown()


def tracker_texts(app) -> list[str]:
    """What the Tracker tab's list shows."""
    from aplite import tracker
    options = app.query_one(tracker.TrackerPane).query_one("#tracker-list")
    return [options.get_option_at_index(i).prompt.plain for i in range(options.option_count)]


async def tracker_scenario() -> None:
    """Universal Tracker per slot: the Tracker tab follows the selected slot (YAML'd ChecksFinder slots sharing one
    launch generation; YAML-less Tunic / Witness slots from slot data alone)."""
    from aplite import multislot, tracker, tui
    from textual.widgets import TabbedContent
    from worlds.tracker import TrackerWorld
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    handler = multislot.MultiLog()
    root.addHandler(handler)
    root.removeHandler(tui.log_buffer)
    empty = os.path.join(TMP, "no-players")
    os.makedirs(empty, exist_ok=True)
    TrackerWorld.settings.player_files_path = os.path.join(WORK, "players")
    app = multislot.MultiClientApp(handler)
    async with app.run_test(size=(160, 45)) as pilot:
        await pilot.pause(0.3)
        check("tracker: tab exists", bool(app.query("#tab-tracker")))
        check("tracker: In Logic hints column", "In Logic" in [str(c.label) for c in app.query_one("#hints").columns.values()])
        app.query_one("#address").value = ADDRESS
        app.apply_connection()
        app.add_slot("Alice")
        app.select_row("Alice")
        seen: dict[str, object] = {}
        original_prepare = app.prepare_tracker

        def watching_prepare(ctx):  # what the screen shows when UT's (blocking) generation starts
            if ctx.slot_name == "Alice":
                seen["page"] = list(ctx.feed.page.lines)
                seen["tab"] = tracker_texts(app)
            original_prepare(ctx)
        app.prepare_tracker = watching_prepare
        app.add_slot("Bob")
        ok = await wait_for(pilot, lambda: all(c.slot and c.tracker_core.multiworld for c in app.contexts.values()), 40)
        alice, bob = app.contexts["Alice"], app.contexts["Bob"]
        check("tracker: both slots fill their page", ok, {n: len(c.feed.page.lines) for n, c in app.contexts.items()})
        check("tracker: 'Generating' shown before UT generates", seen.get("page") == [multislot.GENERATING] and
              multislot.GENERATING in " ".join(seen.get("tab") or []), seen)
        check("tracker: 'Generating' gone after", not any(multislot.GENERATING in c.feed.page.lines
                                                          for c in app.contexts.values()))
        check("tracker: packets queued meanwhile are replayed", all(c.tracker_queue is None for c in app.contexts.values()))
        check("tracker: slots keep their own pages", alice.feed is not bob.feed and alice.feed.page is not bob.feed.page)
        check("tracker: one launch generation shared", app.tracker_source is not None and
              alice.tracker_core.launch_multiworld is bob.tracker_core.launch_multiworld is not None)
        check("tracker: each core has its slot", {alice.tracker_core.player_id, bob.tracker_core.player_id} == {1, 2},
              (alice.tracker_core.player_id, bob.tracker_core.player_id))
        check("tracker: no gen error", not alice.tracker_core.gen_error and not bob.tracker_core.gen_error,
              (alice.tracker_core.gen_error, bob.tracker_core.gen_error))
        app.query_one(TabbedContent).active = "tab-tracker"
        app.select_row(None)
        await pilot.pause(0.6)
        check("tracker: All slots shows the placeholder", tracker_texts(app) == ["Pick a slot on the left to see its tracker."],
              tracker_texts(app))
        app.select_row("Alice")
        await pilot.pause(0.6)
        shown = tracker_texts(app)
        check("tracker: Alice's locations", len(shown) == len(alice.feed.page.lines) and "Tile 1" in " ".join(shown), shown[:3])
        summary = str(app.query_one("#tracker-summary").content)
        check("tracker: summary", "Locations:" in summary, summary)
        app.save_screenshot("multislot-tracker.svg", os.path.join(REPO, "ignore", "screenshots"))
        bob.feed.page.addLine("[color=default]Bob only[/color]")
        app.select_row("Bob")
        await pilot.pause(0.6)
        check("tracker: Bob's own list", "Bob only" in " ".join(tracker_texts(app)))
        app.select_row("Alice")
        await pilot.pause(0.6)
        check("tracker: Alice's list has no Bob lines", "Bob only" not in " ".join(tracker_texts(app)))
        await pilot.press("ctrl+f")
        await pilot.pause(0.2)
        check("tracker: Ctrl+F focuses the tracker filter", app.focused is app.query_one("#tracker-filter"), app.focused)
        app.query_one(TabbedContent).active = "tab-archipelago"
        await pilot.press("ctrl+f")
        await pilot.pause(0.2)
        check("tracker: Ctrl+F elsewhere goes to hints", app.query_one(TabbedContent).active == "tab-hints")
        suggester = app.query_one(tui.CommandInput).suggester
        check("tracker: UT commands complete", "/get_logical_path" in suggester.local and
              suggester.arg_kinds.get("/get_logical_path") == "location")
        watcher = bob.watcher_task
        check("tracker: watcher task running", watcher is not None and not watcher.done())
        app.close_slot("Bob")
        await pilot.pause(0.5)
        check("tracker: closing a slot ends its watcher", watcher.done())
        app.close_slot("Alice")
        await pilot.pause(0.3)
        check("tracker: no slots: generation forgotten", app.tracker_source is None)
        # no YAML for the slot: UT's own message, the slot stays connected
        TrackerWorld.settings.player_files_path = empty
        app.add_slot("Alice")
        ok = await wait_for(pilot, lambda: app.contexts["Alice"].slot and
                            any("not able" in line for line in app.contexts["Alice"].feed.page.lines), 30)
        alice = app.contexts["Alice"]
        app.select_row("Alice")
        await pilot.pause(0.6)
        message = " ".join(tracker_texts(app))
        check("tracker: no YAML: UT's message", ok and ("YAML" in message or "yaml" in message), message[:200])
        check("tracker: no YAML: still connected", bool(alice.slot) and multislot.connected(alice))
        app.dirty = False
        contexts = list(app.contexts.values())
    for ctx in contexts:
        await multislot.MultiClientApp.close_context(ctx)

    # YAML-less worlds: the room's slots regenerate from slot data, with no player files at all
    app = multislot.MultiClientApp(handler)
    async with app.run_test(size=(160, 45)) as pilot:
        await pilot.pause(0.3)
        app.query_one("#address").value = YL_ADDRESS
        app.apply_connection()
        app.add_slot("Tess")
        app.add_slot("Wynn")
        ok = await wait_for(pilot, lambda: all(c.slot and c.tracker_core.multiworld for c in app.contexts.values()), 60)
        tess, wynn = app.contexts["Tess"], app.contexts["Wynn"]
        check("tracker yamlless: both fill their page", ok, {n: len(c.feed.page.lines) for n, c in app.contexts.items()})
        check("tracker yamlless: own games", (tess.game, wynn.game) == ("TUNIC", "The Witness"), (tess.game, wynn.game))
        app.query_one(TabbedContent).active = "tab-tracker"
        app.select_row("Tess")
        await pilot.pause(0.6)
        tunic = " ".join(tracker_texts(app))
        app.select_row("Wynn")
        await pilot.pause(0.6)
        witness = " ".join(tracker_texts(app))
        check("tracker yamlless: Tunic and Witness lists differ", tunic != witness and "Chest" in tunic, (tunic[:60], witness[:60]))
        app.dirty = False
        contexts = list(app.contexts.values())
    for ctx in contexts:
        await multislot.MultiClientApp.close_context(ctx)

    # Universal Tracker missing: no tab, no column, the client works as before
    multislot.context_class.cache_clear()
    original = tracker.available
    tracker.available = lambda: False
    try:
        app = multislot.MultiClientApp(handler)
        async with app.run_test(size=(160, 45)) as pilot:
            await pilot.pause(0.3)
            check("no UT: no tab", not app.query("#tab-tracker"))
            check("no UT: no column", "In Logic" not in [str(c.label) for c in app.query_one("#hints").columns.values()])
            app.query_one("#address").value = ADDRESS
            app.apply_connection()
            app.add_slot("Alice")
            ok = await wait_for(pilot, lambda: bool(app.contexts["Alice"].slot), 20)
            check("no UT: slot connects", ok and not hasattr(app.contexts["Alice"], "tracker_core"))
            app.dirty = False
            contexts = list(app.contexts.values())
        for ctx in contexts:
            await multislot.MultiClientApp.close_context(ctx)
    finally:
        tracker.available = original
        multislot.context_class.cache_clear()
    root.removeHandler(handler)


async def refusals() -> None:
    """The Add slot check ends as soon as an attempt ends, whatever the reason (a fake server refusing with
    IncompatibleVersion, which sets no ctx.error; a closed port), and times out only on silence."""
    import websockets
    from NetUtils import encode
    from aplite import multislot
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    handler = multislot.MultiLog()
    root.addHandler(handler)
    room_info = {"cmd": "RoomInfo", "version": {"major": 0, "minor": 6, "build": 8, "class": "Version"},
                 "generator_version": {"major": 0, "minor": 6, "build": 8, "class": "Version"}, "tags": ["AP"],
                 "password": False, "permissions": {}, "hint_cost": 10, "location_check_points": 1, "games": [],
                 "datapackage_checksums": {}, "seed_name": "fake", "time": 0}

    async def refusing(socket):
        await socket.send(encode([room_info]))
        async for _ in socket:
            await socket.send(encode([{"cmd": "ConnectionRefused", "errors": ["IncompatibleVersion"]}]))

    async def silent(socket):
        async for _ in socket:
            pass
    app = multislot.MultiClientApp(handler)
    original_timeout = multislot.CHECK_TIMEOUT
    multislot.CHECK_TIMEOUT = 2.0
    try:
        async with websockets.serve(refusing, "127.0.0.1", 38393), websockets.serve(silent, "127.0.0.1", 38394):
            async with app.run_test(size=(160, 45)) as pilot:
                await pilot.pause(0.3)
                for address, expect, label, limit in (
                        ("127.0.0.1:38393", "incompatible", "refusal without ctx.error", 3),
                        ("127.0.0.1:38395", "Connection refused", "closed port", 3),
                        ("127.0.0.1:38394", "No answer from server.", "silent server times out", 6)):
                    app.query_one("#address").value = address
                    app.apply_connection()
                    started = time.monotonic()
                    error = await app.try_slot("Alice")
                    took = time.monotonic() - started
                    check(f"check: {label}", error and expect.casefold() in error.casefold() and took < limit,
                          f"{error!r} in {took:.1f}s")
                    check(f"check: {label}: nothing added", not app.contexts and not app.session.slots)
                app.dirty = False
    finally:
        multislot.CHECK_TIMEOUT = original_timeout
        root.removeHandler(handler)


def main() -> None:
    import aplite.__main__ as aplite_main
    game = fixture()
    with protected_state(move_custom=False):
        aplite_main.load()
        from worlds.tracker import TrackerWorld  # UT's launch generation must not read the user's Players folder
        TrackerWorld.settings.player_files_path = os.path.join(WORK, "players")
        server = subprocess.Popen([sys.executable, "MultiServer.py", "--port", str(PORT), "--hint_cost", "0", game],
                                  cwd=REPO, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                  stderr=subprocess.DEVNULL)
        pw_game = os.path.join(TMP, "pw-" + os.path.basename(game))  # a copy: each server keeps its own .apsave
        shutil.copy(game, pw_game)
        pw_server = subprocess.Popen([sys.executable, "MultiServer.py", "--port", str(PW_PORT), "--password",
                                      PASSWORD, pw_game], cwd=REPO, stdin=subprocess.DEVNULL,
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            import socket
            for port in (PORT, PW_PORT):
                deadline = time.monotonic() + 90
                while time.monotonic() < deadline:
                    try:
                        socket.create_connection(("127.0.0.1", port), 1).close()
                        break
                    except OSError:
                        time.sleep(0.5)
                else:
                    sys.exit(f"server on {port} never listened")
            only = sys.argv[1] if len(sys.argv) > 1 else ""
            if only in ("", "tracker"):
                yl_game = yamlless_fixture()
                yl_server = subprocess.Popen([sys.executable, "MultiServer.py", "--port", str(YL_PORT), yl_game],
                                             cwd=REPO, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                             stderr=subprocess.DEVNULL)
                deadline = time.monotonic() + 90
                while time.monotonic() < deadline:
                    try:
                        socket.create_connection(("127.0.0.1", YL_PORT), 1).close()
                        break
                    except OSError:
                        time.sleep(0.5)
            if only in ("", "main"):
                asyncio.run(scenario())
            if only in ("", "password"):
                asyncio.run(passwords())
            if only in ("", "refusals"):
                asyncio.run(refusals())
            if only in ("", "tracker"):
                asyncio.run(tracker_scenario())
        finally:
            for proc in (server, pw_server, *([yl_server] if only in ("", "tracker") else [])):
                proc.terminate()
                proc.wait(10)
    print(f"\n{'FAILED: ' + ', '.join(FAILED) if FAILED else 'all passed'}")
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
