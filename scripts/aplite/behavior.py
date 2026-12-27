"""
Headless behavior checks (Textual pilot) for the parts smoke.py / checks.py / keys_check.py don't drive: self-host
settings editing, host.yaml path/int editors, side lists, FilePicker and Generate GUI file trees, client colors (role
filter, hints table, Client Colors screen, glyph switch), generated-game pickers, the prompt relay, launcher cache,
selfhost helpers. Written as a baseline before the review-4 refactor; keep it passing.

Usage: <aplite venv python> scripts/aplite/behavior.py [name filter]
State files are backed up and restored (harness.protected_state); self-host uses a temp APLITE_SELFHOST_DIR.
"""
from __future__ import annotations

import asyncio
import os
import subprocess
import sys
import tempfile
import time
import traceback

if not sys.flags.optimize and not os.environ.get("APLITE_DEBUG"):  # optimized, as users run aplite (the launchers set
    os.execv(sys.executable, [sys.executable, "-O", *sys.argv])  # PYTHONOPTIMIZE); APLITE_DEBUG=1: developer mode
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from harness import REPO, protected_state  # noqa: E402

import shutil  # noqa: E402

os.environ["SKIP_REQUIREMENTS_UPDATE"] = "1"
os.environ["APLITE_NO_BACKGROUND"] = "1"  # load() would start a manager when the user has spares on
TMP = os.path.join(REPO, "ignore", "smoke", "behavior-tmp")  # not /tmp: the container's /tmp is the host's
shutil.rmtree(TMP, ignore_errors=True)
os.makedirs(TMP)
tempfile.tempdir = os.environ["TMPDIR"] = TMP
SELFHOST_DIR = tempfile.mkdtemp(prefix="behavior-selfhost-")
os.environ["APLITE_SELFHOST_DIR"] = SELFHOST_DIR
sys.path.insert(0, REPO)
os.chdir(REPO)

FAILED: list[str] = []
SIZE = (160, 40)


def check(label: str, cond: object, extra: object = "") -> None:
    print(("  ok   " if cond else "  FAIL ") + label + (f"  [{extra}]" if extra != "" else ""), flush=True)
    if not cond:
        FAILED.append(label)


def text(widget) -> str:
    return str(widget.content)


def record(app):
    """Collect app.notify messages in app.messages."""
    app.messages = []
    original = app.notify

    def notify(message, *args, **kwargs):
        app.messages.append(str(message))
        return original(message, *args, **kwargs)
    app.notify = notify
    return app


def tmp_tree() -> Path:
    d = Path(tempfile.mkdtemp(prefix="behavior-"))
    (d / "sub").mkdir()
    (d / "sub" / "inner.yaml").write_text("name: Inner\ngame: Ocarina of Time\n")
    (d / "a.yaml").write_text("name: Alpha\ngame: Ocarina of Time\n")
    (d / "bad.yaml").write_text("name: Bad\ngame: No Such Game\n")
    (d / "notes.txt").write_text("x")
    return d


def tree_names(tree) -> list[str]:
    names = []
    for i in range(tree.last_line + 1):
        node = tree.get_node_at_line(i)
        if node is not None and node.data is not None:
            names.append(node.data.path.name)
    return names


def goto_tree(tree, name: str) -> None:
    for i in range(tree.last_line + 1):
        node = tree.get_node_at_line(i)
        if node is not None and node.data is not None and node.data.path.name == name:
            tree.cursor_line = i
            return
    raise AssertionError(f"{name} not in tree: {tree_names(tree)}")


async def settle(pilot, seconds: float = 0.25) -> None:
    await pilot.pause()
    await pilot.pause(seconds)


async def selfhost_games_click() -> None:
    """Games list: a click only highlights (so a game can be picked to deactivate); a double click shows it."""
    from textual.app import App
    from aplite.selfhost.app import GamesList
    selected = []

    class ClickApp(App):
        def compose(self):
            yield GamesList("a", "b", "c", id="g")

        def on_option_list_option_selected(self, event) -> None:
            selected.append(event.option_index)

    async with ClickApp().run_test(size=SIZE) as pilot:
        await settle(pilot)
        games = pilot.app.query_one("#g")
        await pilot.click("#g", offset=(2, 2))
        await settle(pilot)
        check("selfhost games: click highlights", games.highlighted == 1, games.highlighted)
        check("selfhost games: click doesn't show", not selected, selected)
        await pilot.click("#g", offset=(2, 3), times=2)
        await settle(pilot)
        check("selfhost games: double click shows", selected == [2], selected)


async def command_suggester() -> None:
    """Tab completion of item/location names after !hint and Universal Tracker's commands."""
    from types import SimpleNamespace
    from aplite.tui import CommandSuggester
    names = {"G": {1: "Sword", 2: "Shield"}}
    ctx = SimpleNamespace(command_processor=SimpleNamespace(commands={"get_logical_path": None}), game="G",
                          item_names=names, location_names={"G": {1: "Cave Chest", 2: "Tower Top"}}, tracker_core=None)
    plain = CommandSuggester(SimpleNamespace(**{k: v for k, v in vars(ctx).items() if k != "tracker_core"}))
    got = await plain.get_suggestion("/ignore to")
    check("suggest: no UT names without tracker_core", got is None, got)
    got = await plain.get_suggestion("!hint sw")
    check("suggest: !hint without tracker_core", got == "!hint Sword", got)
    suggester = CommandSuggester(ctx)
    for value, want in [("!hint sw", "!hint Sword"), ("/manually_collect sh", "/manually_collect Shield"),
                        ("/get_logical_path to", "/get_logical_path Tower Top"), ("/explain ca", "/explain Cave Chest"),
                        ("/ignore to", "/ignore Tower Top"), ("/unignore ca", "/unignore Cave Chest"),
                        ("/get_logi", "/get_logical_path"), ("/inventory sw", None)]:
        got = await suggester.get_suggestion(value)
        check(f"suggest: {value!r}", got == want, got)


# --- self-host settings ---

async def selfhost_settings() -> None:
    from aplite import selfhost
    from aplite.master_detail import EditorApp
    from aplite.selfhost.app import ServerSettingsScreen as SettingsScreen
    saved = []
    screen = SettingsScreen(saved.append)
    app = record(EditorApp(screen, "t"))
    cert = Path(SELFHOST_DIR, "cert.pem")
    cert.write_text("x")
    async with app.run_test(size=SIZE) as pilot:
        await settle(pilot)
        rows = screen.query_one("#rows")
        check("selfhost: rows listed", rows.option_count == len(selfhost.editable_settings()), rows.option_count)
        check("selfhost: secret_key not editable", "secret_key" not in screen.values)
        check("selfhost: rows focused", screen.focused is rows)

        rows.highlighted = rows.get_option_index("port")
        await settle(pilot)
        await pilot.press("right")
        await settle(pilot)
        check("selfhost: right steps int", screen.values["port"] == selfhost.DEFAULTS["port"] + 1, screen.values["port"])
        check("selfhost: dirty after step", screen.dirty)
        check("selfhost: editor shows stepped", screen.query_one("#int").value == str(screen.values["port"]))
        await pilot.press("enter")
        await settle(pilot)
        check("selfhost: enter focuses int", screen.focused and screen.focused.id == "int")
        screen.query_one("#int").value = ""
        await pilot.press("enter")
        await settle(pilot)
        check("selfhost: empty int -> Not a number.", text(screen.query_one("#error")) == "Not a number.",
              text(screen.query_one("#error")))
        screen.query_one("#int").value = "9000"
        await pilot.press("enter")
        await settle(pilot)
        check("selfhost: int set + back to rows", screen.values["port"] == 9000 and screen.focused is rows)
        check("selfhost: row shows value", "9000" in str(rows.get_option("port").prompt))

        rows.highlighted = rows.get_option_index("public_address")
        await settle(pilot)
        await pilot.press("enter")
        await settle(pilot)
        check("selfhost: str editor", screen.focused and screen.focused.id == "str")
        screen.query_one("#str").value = "  example.org "
        await pilot.press("enter")
        await settle(pilot)
        check("selfhost: str set (stripped)", screen.values["public_address"] == "example.org")

        rows.highlighted = rows.get_option_index("cert")
        await settle(pilot)
        check("selfhost: path not set label", text(screen.query_one("#exists")) == "not set",
              text(screen.query_one("#exists")))
        await pilot.press("enter")
        await settle(pilot)
        check("selfhost: path editor", screen.focused and screen.focused.id == "path")
        screen.query_one("#path").value = str(cert)
        await pilot.press("enter")
        await settle(pilot)
        check("selfhost: path set", screen.values["cert"] == str(cert))
        check("selfhost: exists label", "exists" in text(screen.query_one("#exists"))
              and "doesn't" not in text(screen.query_one("#exists")), text(screen.query_one("#exists")))
        await pilot.press("enter")
        await settle(pilot)
        screen.query_one("#path").value = str(cert) + ".missing"
        await pilot.press("enter")
        await settle(pilot)
        check("selfhost: missing label", "doesn't exist" in text(screen.query_one("#exists")))
        await pilot.press("ctrl+o")
        await settle(pilot)
        from aplite.file_picker import FilePicker
        picker = app.screen
        check("selfhost: ctrl+o opens picker", isinstance(picker, FilePicker))
        if isinstance(picker, FilePicker):
            check("selfhost: picker in cert's folder", Path(picker.query_one("FilteredTree").path).resolve()
                  == Path(SELFHOST_DIR).resolve(), picker.query_one("FilteredTree").path)
            check("selfhost: picker files mode, shows all", not picker.folders and picker.show_all)
            await pilot.press("escape")
            await settle(pilot)
        check("selfhost: picker closed", app.screen is screen)
        screen.query_one("#path").value = str(cert)
        screen.query_one("#path").focus()
        await pilot.press("enter")
        await settle(pilot)

        before = list(app.messages)
        await pilot.press("ctrl+s")
        await settle(pilot)
        check("selfhost: cert without key refused", any("both cert and key" in m for m in app.messages[len(before):]),
              app.messages[len(before):])
        check("selfhost: nothing saved yet", not saved)
        rows.highlighted = rows.get_option_index("cert")
        await settle(pilot)
        await pilot.press("ctrl+r")
        await settle(pilot)
        check("selfhost: reset to default", screen.values["cert"] == "")

        rows.highlighted = rows.get_option_index("room_count")
        await settle(pilot)
        await pilot.press("left")
        await settle(pilot)
        before = list(app.messages)
        await pilot.press("ctrl+s")
        await settle(pilot)
        check("selfhost: room_count 0 refused", any("room_count" in m for m in app.messages[len(before):]))
        await pilot.press("right")
        await settle(pilot)

        await pilot.press("escape")
        await settle(pilot)
        check("selfhost: esc with unsaved warns, stays", app.screen is screen)
        await pilot.press("ctrl+s")
        await settle(pilot)
        check("selfhost: saved callback", len(saved) == 1 and saved[0]["port"] == 9000)
        check("selfhost: config.yaml written", selfhost.load_config()["public_address"] == "example.org")
        check("selfhost: clean after save", not screen.dirty)
        await pilot.press("escape")
        await settle(pilot)
        check("selfhost: esc closes when clean", app.screen is not screen)


# --- host.yaml editor ---

async def host_settings() -> None:
    from aplite import settings_editor
    from aplite.file_picker import FilePicker
    from aplite.master_detail import EditorApp
    screen = settings_editor.SettingsScreen()
    app = record(EditorApp(screen, "t"))
    tmp = tmp_tree()
    async with app.run_test(size=SIZE) as pilot:
        await settle(pilot)
        side = screen.query_one("#side-list")
        total = side.option_count
        check("settings: sections listed", total > 3, total)
        check("settings: filter focused", screen.focused and screen.focused.id == "side-filter")
        await pilot.press(*"gener")
        await settle(pilot)
        check("settings: filter narrows", 0 < side.option_count < total, side.option_count)
        wanted = side.highlighted_option.id
        await pilot.press("enter")
        await settle(pilot)
        check("settings: enter opens section + focuses rows", screen.section.key == wanted
              and screen.focused is screen.query_one("#rows"), screen.section.key)
        await pilot.press("ctrl+g")
        await settle(pilot)
        side_shown = screen.query_one("#side").display
        await pilot.press("ctrl+g")
        await settle(pilot)
        check("settings: ctrl+g toggles side list", side_shown != screen.query_one("#side").display)
        screen.query_one("#side").display = False
        screen.query_one("#rows").focus()
        await settle(pilot)
        await pilot.press("escape")
        await settle(pilot)
        check("settings: esc on rows shows side list + focuses filter", screen.query_one("#side").display
              and screen.focused is screen.query_one("#side-filter"))
        screen.query_one("#side").display = True
        screen.query_one("#side-filter").value = ""
        await settle(pilot)

        def find(kinds):
            for key, section in screen.sections.items():
                if section.editable:
                    for name, setting in section.settings.items():
                        if setting.kind in kinds:
                            return key, name
            raise AssertionError(f"no {kinds} setting")

        rows = screen.query_one("#rows")

        def footer_browse() -> bool:
            return any(widget.key == "ctrl+o" for widget in screen.query("FooterKey"))

        key, name = find({"bool"})
        screen.select_section(key)
        await settle(pilot)
        rows.highlighted = rows.get_option_index(name)
        await settle(pilot)
        check("settings: no Browse in footer on a non-path row", not footer_browse())
        key, name = find({"file"})
        screen.select_section(key)
        await settle(pilot)
        rows.highlighted = rows.get_option_index(name)
        await settle(pilot)
        setting = screen.section.settings[name]
        check("settings: Browse in footer on a path row", footer_browse())
        await pilot.press("enter")
        await settle(pilot)
        check("settings: path editor focused", screen.focused and screen.focused.id == "path", f"{key}.{name}")
        screen.query_one("#path").value = str(tmp / "a.yaml")
        await pilot.press("enter")
        await settle(pilot)
        check("settings: path set", setting.value == str(tmp / "a.yaml"), setting.value)
        check("settings: path exists label", "exists" in text(screen.query_one("#exists"))
              and "doesn't" not in text(screen.query_one("#exists")), text(screen.query_one("#exists")))
        check("settings: back to rows", screen.focused is rows)
        await pilot.press("enter")
        await settle(pilot)
        screen.query_one("#path").value = str(tmp / "nope.bin")
        await pilot.press("enter")
        await settle(pilot)
        check("settings: missing label", "doesn't exist" in text(screen.query_one("#exists")))
        check("settings: missing row note", "missing" in str(rows.get_option(name).prompt))
        screen.query_one("#path").value = str(tmp / "a.yaml")
        screen.query_one("#path").focus()
        await pilot.press("enter")
        await settle(pilot)
        from aplite import prefs
        prefs.put(screen.BROWSE_PREF, str(REPO))  # a saved folder mustn't beat the path's own
        await pilot.press("ctrl+o")
        await settle(pilot)
        picker = app.screen
        check("settings: ctrl+o opens picker", isinstance(picker, FilePicker))
        if isinstance(picker, FilePicker):
            check("settings: picker at path's folder", Path(picker.query_one("FilteredTree").path).resolve()
                  == tmp.resolve(), picker.query_one("FilteredTree").path)
            check("settings: picker shows all, files", picker.show_all and not picker.folders)
            await pilot.press("escape")
            await settle(pilot)
        await pilot.press("ctrl+r")
        await settle(pilot)
        check("settings: reset to default", setting.value == setting.default)

        key, name = find({"int"})
        screen.select_section(key)
        await settle(pilot)
        rows.highlighted = rows.get_option_index(name)
        await settle(pilot)
        setting = screen.section.settings[name]
        await pilot.press("enter")
        await settle(pilot)
        screen.query_one("#int").value = ""
        await pilot.press("enter")
        await settle(pilot)
        check("settings: empty int -> Not a number.", text(screen.query_one("#error")) == "Not a number.")
        screen.query_one("#int").value = "7"
        await pilot.press("enter")
        await settle(pilot)
        check("settings: int set", setting.value == 7 and text(screen.query_one("#error")) == "")

        key, name = find({"enum"})
        screen.select_section(key)
        await settle(pilot)
        rows.highlighted = rows.get_option_index(name)
        await settle(pilot)
        setting = screen.section.settings[name]
        values = [m.value for m in setting.cls]
        before = setting.value
        await pilot.press("right")
        await settle(pilot)
        expected = values[(values.index(before) + 1) % len(values)] if before in values else values[0]
        check("settings: right cycles enum", setting.value == expected, (before, setting.value))
        await pilot.press("left")
        await settle(pilot)
        check("settings: left cycles back", setting.value == before or before not in values)
        check("settings: dirty", screen.dirty)
        screen.changed.clear()  # never save


# --- options creator side list + choice/number ---

async def options_creator() -> None:
    from aplite.master_detail import EditorApp
    from aplite.options_creator import OptionsScreen, kind
    screen = OptionsScreen()
    app = record(EditorApp(screen, "t"))
    async with app.run_test(size=SIZE) as pilot:
        await settle(pilot)
        side = screen.query_one("#side-list")
        total = side.option_count
        await pilot.press(*"ocarina of t")
        await settle(pilot)
        check("options: filter narrows", 0 < side.option_count < total, side.option_count)
        await pilot.press("enter")
        await settle(pilot)
        check("options: enter picks game", screen.game == "Ocarina of Time", screen.game)
        rows = screen.query_one("#rows")
        check("options: rows focused", screen.focused is rows)
        await pilot.press("ctrl+g")
        await settle(pilot)
        shown = screen.query_one("#side").display
        await pilot.press("ctrl+g")
        await settle(pilot)
        check("options: ctrl+g toggles side", shown != screen.query_one("#side").display)
        check("options: shown side list gets focus", screen.focused.id == "side-filter")
        rows.focus()
        choice = next(k for k, o in screen.options.items() if kind(o) == "choice")
        rows.highlighted = rows.get_option_index(choice)
        await settle(pilot)
        names = list(screen.options[choice].name_lookup.values())
        before = screen.values[choice]
        await pilot.press("right")
        await settle(pilot)
        check("options: right cycles choice", screen.values[choice] == names[(names.index(before) + 1) % len(names)])
        check("options: choice list follows", screen.query_one("#choice").highlighted == names.index(screen.values[choice]))
        rng = next((k for k, o in screen.options.items() if kind(o) == "range"), None)
        if rng:
            rows.highlighted = rows.get_option_index(rng)
            await settle(pilot)
            await pilot.press("enter")
            await settle(pilot)
            screen.query_one("#int").value = ""
            await pilot.press("enter")
            await settle(pilot)
            check("options: empty number -> Not a number.", text(screen.query_one("#error")) == "Not a number.")
            option = screen.options[rng]
            screen.query_one("#int").value = str(option.range_end + 1)
            await pilot.press("enter")
            await settle(pilot)
            check("options: out of range error", "between" in text(screen.query_one("#error")))
            screen.query_one("#int").value = str(option.range_start)
            await pilot.press("enter")
            await settle(pilot)
            check("options: number set", screen.values[rng] == option.range_start)
        set_key = next((k for k, o in screen.options.items() if kind(o) == "set"), None)
        if set_key:
            rows.focus()
            rows.highlighted = rows.get_option_index(set_key)
            await settle(pilot)
            selection = screen.query_one("#selection")
            item = selection.get_option_at_index(0).value
            before = item in screen.values[set_key]
            selection.highlighted = 0
            selection.action_select()  # what a click does
            await settle(pilot)
            check("options: set click toggles value", (item in screen.values[set_key]) != before)
            check("options: set list agrees", (item in selection.selected) == (item in screen.values[set_key]))
            selection.action_select()
            await settle(pilot)
            check("options: set click toggles back", (item in screen.values[set_key]) == before)
        check("options: dirty", screen.dirty)
        screen.dirty = False
        # a multi-player file: Save writes the edited first player and keeps the others as they were
        import Utils
        multi, game = Path(TMP, "multi.yaml"), "Ocarina of Time"
        first, second = names[0], names[1]
        multi.write_text(f"name: One\ngame: {game}\n{game}:\n  {choice}: {first}\n---\n"
                         f"name: Two\ngame: {game}\n{game}:\n  {choice}: {second}\n---\nname: Three\ngame: {game}\n")
        screen.load_file(multi)
        await settle(pilot)
        check("options: multi loads first", screen.game == game and screen.query_one("#name").value == "One")
        screen.set_value(choice, second)
        screen.save_file(multi)
        await settle(pilot)
        with open(multi, encoding="utf-8") as f:
            docs = list(Utils.parse_yamls(f))
        check("options: multi save keeps others", [d.get("name") for d in docs] == ["One", "Two", "Three"],
              [d.get("name") for d in docs])
        check("options: multi save edits first only", docs[0][game][choice] == second
              and docs[1][game] == {choice: second} and game not in docs[2], docs[1:])


async def options_saves() -> None:
    """Saving YAMLs for another game in the same session doesn't carry the previous game's section along."""
    import Utils
    from aplite.master_detail import EditorApp
    from aplite.options_creator import OptionsScreen, kind
    screen = OptionsScreen()
    app = record(EditorApp(screen, "t"))

    def change_choice() -> tuple[str, object]:
        for key, option in screen.options.items():
            if kind(option) == "choice":
                names = list(option.name_lookup.values())
                if len(names) > 1:
                    return key, names[1] if screen.values[key] != names[1] else names[0]
        raise AssertionError("no choice option to edit")

    async with app.run_test(size=SIZE) as pilot:
        await settle(pilot)
        first, second = "Ocarina of Time", "A Link to the Past"
        if not {first, second} <= set(screen.worlds):
            first, second = sorted(screen.worlds)[:2]
        screen.query_one("#name").value = "Solo"
        await settle(pilot)
        screen.select_game(first)
        await settle(pilot)
        key, value = change_choice()
        screen.set_value(key, value)
        await settle(pilot)
        one = Path(TMP, "solo-one.yaml")
        screen.save_file(one)
        await settle(pilot)
        with open(one, encoding="utf-8") as f:
            docs_one = list(Utils.parse_yamls(f))
        check("saves: first file is the first game only",
              len(docs_one) == 1 and docs_one[0].get("game") == first and first in docs_one[0]
              and list(docs_one[0])[-1] == first, list(docs_one[0]))

        screen.select_game(second)
        await settle(pilot)
        key2, value2 = change_choice()
        screen.set_value(key2, value2)
        await settle(pilot)
        two = Path(TMP, "solo-two.yaml")
        screen.save_file(two)
        await settle(pilot)
        with open(two, encoding="utf-8") as f:
            docs_two = list(Utils.parse_yamls(f))
        check("saves: second file has only its game",
              len(docs_two) == 1 and docs_two[0].get("game") == second and second in docs_two[0]
              and list(docs_two[0])[-1] == second and first not in docs_two[0], list(docs_two[0]))
        check("saves: second game's edit written", docs_two[0][second][key2] == value2)

        screen.select_game(first)
        await settle(pilot)
        three = Path(TMP, "solo-three.yaml")
        screen.save_file(three)
        await settle(pilot)
        with open(three, encoding="utf-8") as f:
            docs_three = list(Utils.parse_yamls(f))
        check("saves: switching back drops the other game too",
              len(docs_three) == 1 and docs_three[0].get("game") == first
              and list(docs_three[0])[-1] == first and second not in docs_three[0], list(docs_three[0]))
        check("saves: first game's edit kept", docs_three[0][first][key] == value)


async def options_players() -> None:
    """Multi-player YAMLs (the user's 8-player example): tabs, raw players for games not installed, Ctrl+Y menu
    (export, remove, new, add), save keeps untouched players as loaded, weighted games ask on first show."""
    import Utils
    from textual.widgets import OptionList, Tabs, TextArea
    from aplite.master_detail import EditorApp
    from aplite.options_creator import RAW, MenuModal, OptionsScreen, SaveScreen
    example = Path(REPO, "records", "research", "20261107_multi-player-yaml-example.yaml")
    source = Path(TMP, "players.yaml")
    shutil.copy(example, source)
    with open(example, encoding="utf-8-sig") as f:
        originals = [d for d in Utils.parse_yamls(f) if d]
    screen = OptionsScreen()
    app = record(EditorApp(screen, "t"))

    async def menu(pilot, action: str) -> None:
        await pilot.press("ctrl+y")
        await settle(pilot)
        options = app.screen.query_one(OptionList)
        options.highlighted = [options.get_option_at_index(i).id for i in range(options.option_count)].index(action)
        await pilot.press("enter")
        await settle(pilot)

    def tabs_shown() -> bool:
        return screen.query_one("#players", Tabs).display

    async with app.run_test(size=SIZE) as pilot:
        await settle(pilot)
        check("players: one blank player, no tabs", len(screen.players) == 1 and screen.player.blank and not tabs_shown())
        screen.load_file(source)
        await settle(pilot, 0.5)
        raw = [d["name"] for d in originals if d["game"] not in screen.worlds]
        check("players: one per document", [p.name for p in screen.players] == [d["name"] for d in originals])
        check("players: tabs shown", tabs_shown() and screen.query_one("#players", Tabs).tab_count == len(originals))
        check("players: missing games raw", [p.name for p in screen.players if p.raw is not None] == raw, raw)
        check("players: shows the first installed", screen.player.raw is None and screen.game == originals[0]["game"])
        await pilot.press("ctrl+n")
        await settle(pilot)
        check("players: ctrl+n next", screen.index == 1 and screen.query_one("#name").value == originals[1]["name"])
        if screen.player.raw is not None:  # stealthmansion: Piranesi isn't installed
            rows = screen.query_one("#rows")
            check("players: raw has one YAML row", rows.option_count == 1 and rows.get_option_at_index(0).id == RAW)
            check("players: raw label", "(not installed)" in screen.player.label(2))
            check("players: raw keeps requires", "requires" in screen.player.raw and "name" not in screen.player.raw)
            await pilot.press("enter")
            await settle(pilot)
            area = screen.query_one("#yaml", TextArea)
            edited = dict(screen.player.raw, description="edited here")
            area.text = Utils.dump(edited, sort_keys=False)
            await settle(pilot)
            check("players: raw edit kept", screen.player.raw.get("description") == "edited here")
            check("players: raw edit marks tab", screen.player.dirty and "*" in screen.player.label(2))
            area.text = "- not a mapping"
            await settle(pilot)
            check("players: raw must be a mapping", "mapping" in text(screen.query_one("#error"))
                  and screen.player.raw.get("description") == "edited here")
            await pilot.press("escape")
        await pilot.press("ctrl+b")
        await settle(pilot)
        check("players: ctrl+b previous", screen.index == 0)
        check("players: ctrl+b focuses the editor", screen.focused is not None and screen.focused.id == "rows")
        screen.query_one("#players", Tabs).focus()
        await pilot.press("right")
        await settle(pilot)
        check("players: arrow on tabs switches", screen.index == 1)
        check("players: arrow keeps focus on tabs", screen.focused is screen.query_one("#players", Tabs), screen.focused)
        await pilot.press("left")
        await settle(pilot)
        check("players: arrow back", screen.index == 0 and screen.focused is screen.query_one("#players", Tabs))
        screen.query_one("#rows").focus()
        keys = {widget.key for widget in screen.query("FooterKey")}
        check("players: keys in footer", {"ctrl+y", "ctrl+n", "ctrl+b"} <= keys, sorted(keys))

        # export the shown player alone
        await menu(pilot, "export")
        check("players: export asks for a file", isinstance(app.screen, SaveScreen))
        exported = Path(TMP, "exported.yaml")
        app.screen.query_one("#path").value = str(exported)
        await pilot.press("enter")
        await settle(pilot)
        with open(exported, encoding="utf-8") as f:
            docs = list(Utils.parse_yamls(f))
        check("players: export writes one player", [d["name"] for d in docs] == [originals[0]["name"]])
        check("players: export keeps the rest", len(screen.players) == len(originals))

        # save all: untouched players exactly as loaded, the raw edit included
        out = Path(TMP, "players-out.yaml")
        screen.save_file(out)
        await settle(pilot)
        with open(out, encoding="utf-8") as f:
            docs = list(Utils.parse_yamls(f))
        check("players: save writes all", [d["name"] for d in docs] == [d["name"] for d in originals])
        same = [d["name"] for d, o in zip(docs, originals) if d == o]
        check("players: untouched saved as loaded", len(same) == len(originals) - (1 if raw[:1] == [originals[1]["name"]] else 0),
              [d["name"] for d, o in zip(docs, originals) if d != o])
        if raw[:1] == [originals[1]["name"]]:
            check("players: raw saved", docs[1]["description"] == "edited here" and docs[1]["requires"] == originals[1]["requires"])
        check("players: save clears marks", not screen.dirty and "*" not in screen.player.label(1))

        # remove down to one (single-player look), then to none (no YAML)
        while len(screen.players) > 1:
            await menu(pilot, "remove")
        await settle(pilot, 0.5)
        check("players: one left, no tabs", len(screen.players) == 1 and not tabs_shown())
        await menu(pilot, "remove")
        await settle(pilot, 0.5)
        check("players: none left = no YAML", len(screen.players) == 1 and screen.player.blank
              and not screen.query_one("#main").display and screen.loaded_path is None)

        # new player from a single one: tabs appear, the game list is focused
        screen.load_file(Path(TMP, "exported.yaml"))
        await settle(pilot, 0.5)
        await menu(pilot, "new")
        await settle(pilot, 0.5)
        check("players: new adds a tab", len(screen.players) == 2 and tabs_shown() and screen.index == 1)
        check("players: new shows the game list", screen.focused is not None and screen.focused.id == "side-filter")
        await menu(pilot, "remove")  # blank, not dirty: no confirmation
        await settle(pilot, 0.5)
        check("players: back to single", len(screen.players) == 1 and not tabs_shown())

        # add from a file: appended, unsaved; a duplicate name warns
        screen.add_file(Path(TMP, "exported.yaml"))
        await settle(pilot, 0.5)
        check("players: add appends", len(screen.players) == 2 and screen.players[1].dirty and tabs_shown())
        check("players: duplicate names warn", any("share a name" in str(n.message) for n in app._notifications))

        # a dirty player needs Remove twice
        await menu(pilot, "remove")
        check("players: dirty remove asks", len(screen.players) == 2)
        await menu(pilot, "remove")
        await settle(pilot, 0.5)
        check("players: dirty remove twice", len(screen.players) == 1)

        # one player, game not installed: raw, no tabs, saves
        single = Path(TMP, "missing.yaml")
        single.write_text("name: Solo\ngame: Not A Real Game\nNot A Real Game:\n  thing: 3\n")
        screen.load_file(single)
        await settle(pilot, 0.5)
        check("players: single missing is raw", screen.raw_mode and not tabs_shown() and screen.query_one("#main").display)
        screen.save_file(single)
        await settle(pilot)
        with open(single, encoding="utf-8") as f:
            docs = list(Utils.parse_yamls(f))
        check("players: single missing saved as is", docs == [{"name": "Solo", "game": "Not A Real Game",
                                                              "Not A Real Game": {"thing": 3}}], docs)

        # a weighting of two installed games: asks when shown; edits to both games are saved
        games = list(screen.worlds)[:2]
        weighted = Path(TMP, "weighted.yaml")
        weighted.write_text(f"name: Mix\ngame:\n  {games[0]}: 1\n  {games[1]}: 1\n")
        screen.load_file(weighted)
        await settle(pilot, 0.5)
        check("players: weighted asks", isinstance(app.screen, MenuModal))
        await pilot.press("enter")
        await settle(pilot, 0.5)
        check("players: weighted picked", screen.game == games[0])
        from aplite.options_creator import choice_names, kind

        def edit_a_choice() -> str:
            key = next(k for k, o in screen.options.items() if kind(o) == "choice" and len(choice_names(o)) > 1
                       and screen.values[k] in choice_names(o))
            names = choice_names(screen.options[key])
            screen.set_value(key, names[(names.index(screen.values[key]) + 1) % len(names)])
            return key
        some = next(iter(screen.options))
        screen.set_value(some, screen.values[some])  # same value: not an edit
        check("players: same value isn't an edit", not screen.dirty)
        first_key = edit_a_choice()
        screen.select_game(games[1])
        await settle(pilot)
        second_key = edit_a_choice()
        screen.save_file(weighted)
        await settle(pilot)
        with open(weighted, encoding="utf-8") as f:
            doc = list(Utils.parse_yamls(f))[0]
        check("players: weighted keeps game weights", doc["game"] == {games[0]: 1, games[1]: 1}, doc["game"])
        check("players: both games' sections saved", first_key in doc.get(games[0], {}) and second_key in doc.get(games[1], {}))
        screen.dirty = False


# --- file picker ---

async def file_picker() -> None:
    from textual.app import App
    from aplite import prefs
    from aplite.file_picker import FilePicker
    tmp = tmp_tree()
    results = []

    class T(App):
        def __init__(self, picker):
            super().__init__()
            self.picker = picker

        def on_mount(self):
            self.push_screen(self.picker, results.append)

    prefs.put("zz_behavior_dir", str(tmp / "sub"))
    picker = FilePicker("Pick", [".yaml"], "zz_behavior_dir", str(tmp))
    async with T(picker).run_test(size=SIZE) as pilot:
        await settle(pilot, 0.5)
        tree = picker.query_one("FilteredTree")
        check("picker: starts in pref folder", Path(tree.path).resolve() == (tmp / "sub").resolve(), tree.path)
        label = picker.query_one("FolderLabel")
        check("picker: folder line = folder", label.folder == str((tmp / "sub").resolve()), label.folder)
        check("picker: header has no path", str(tmp) not in text(picker.query_one("#folder")))
        check("picker: '..' listed first (root line hidden)", tree_names(tree)[:1] == [".."], tree_names(tree))
        check("picker: cursor starts past '..'", tree.cursor_node.data.path.name != "..", tree.cursor_node.label)
        goto_tree(tree, "..")
        await pilot.press("enter")
        await settle(pilot, 0.5)
        check("picker: '..' goes up", Path(tree.path).resolve() == tmp.resolve(), tree.path)
        check("picker: folder line follows", label.folder == str(tmp.resolve()), label.folder)
        rendered = str(label.render())
        check("picker: folder line fits, cut from the left", len(rendered) <= label.content_size.width
              and rendered.endswith(tmp.name) and (rendered == label.folder or rendered.startswith("…")), rendered)
        names = tree_names(tree)
        check("picker: suffix filter", "a.yaml" in names and "notes.txt" not in names, names)
        goto_tree(tree, "sub")
        await pilot.press("space")
        await settle(pilot, 0.5)
        check("picker: space expands in place", tree.cursor_node.is_expanded
              and Path(tree.path).resolve() == tmp.resolve(), tree.path)
        await pilot.press("space")
        await settle(pilot)
        await pilot.press("enter")
        await settle(pilot, 0.5)
        check("picker: enter shows the folder", Path(tree.path).resolve() == (tmp / "sub").resolve()
              and label.folder == str((tmp / "sub").resolve()), tree.path)
        await pilot.press("backspace")
        await settle(pilot, 0.5)
        await pilot.press("ctrl+t")
        await settle(pilot, 0.5)
        check("picker: ctrl+t shows all", "notes.txt" in tree_names(tree))
        check("picker: label says all files", "all files" in text(picker.query_one("#folder")))
        await pilot.press("ctrl+t")
        await settle(pilot, 0.5)
        goto_tree(tree, "a.yaml")
        await settle(pilot)
        check("picker: highlight fills path", picker.query_one("PathInput").value == str((tmp / "a.yaml").resolve()))
        goto_tree(tree, "sub")
        await pilot.press("backspace")
        await settle(pilot, 0.5)
        check("picker: backspace -> parent", Path(tree.path).resolve() == tmp.parent.resolve())
        path_input = picker.query_one("PathInput")
        path_input.value = str(tmp / "sub")
        path_input.focus()
        await pilot.press("enter")
        await settle(pilot, 0.5)
        check("picker: typed folder shown", Path(tree.path).resolve() == (tmp / "sub").resolve())
        check("picker: tree focused after", picker.focused is tree)
        path_input.value = str(tmp / "missing.yaml")
        path_input.focus()
        await pilot.press("enter")
        await settle(pilot)
        check("picker: typed missing stays", not results)
        path_input.value = str(tmp / "a.yaml")
        await pilot.press("enter")
        await settle(pilot)
        check("picker: typed file chosen", results == [(tmp / "a.yaml").resolve()], results)
        check("picker: pref = file's folder", prefs.get("zz_behavior_dir") == str(tmp.resolve()))

    results.clear()
    picker = FilePicker("Pick", [".yaml"], "zz_behavior_dir", str(tmp), start=str(tmp / "sub"))
    async with T(picker).run_test(size=SIZE) as pilot:
        await settle(pilot, 0.5)
        tree = picker.query_one("FilteredTree")
        check("picker: start overrides pref", Path(tree.path).resolve() == (tmp / "sub").resolve())
        check("picker: no ctrl+l in file mode", not picker.check_action("use_folder", ()))
        from textual import events
        tree.post_message(events.Paste(f"'{tmp / 'a.yaml'}'"))  # pastes go to the focused widget
        await settle(pilot)
        check("picker: dropped file chosen", results == [(tmp / "a.yaml").resolve()], results)

    results.clear()
    picker = FilePicker("Folder", [], "zz_behavior_dir", str(tmp), folders=True, start=str(tmp))
    async with T(picker).run_test(size=SIZE) as pilot:
        await settle(pilot, 0.5)
        await pilot.press("ctrl+l")
        await settle(pilot)
        check("picker: ctrl+l picks folder", results == [tmp.resolve()], results)
    results.clear()
    picker = FilePicker("Folder", [], "zz_behavior_dir", str(tmp), folders=True, start=str(tmp))
    async with T(picker).run_test(size=SIZE) as pilot:
        await settle(pilot, 0.5)
        path_input = picker.query_one("PathInput")
        path_input.value = str(tmp / "sub")
        path_input.focus()
        await pilot.press("enter")
        await settle(pilot)
        check("picker: typed folder picked (folders)", results == [(tmp / "sub").resolve()], results)
    results.clear()
    picker = FilePicker("Folder", [], "zz_behavior_dir", str(tmp), folders=True, start=str(tmp))
    async with T(picker).run_test(size=SIZE) as pilot:
        await settle(pilot, 0.5)
        from textual import events
        picker.query_one("PathInput").post_message(events.Paste(str(tmp / "sub")))
        await settle(pilot)
        check("picker: folder dropped on path input picked", results == [(tmp / "sub").resolve()], results)


# --- generate gui ---

async def generate_gui() -> None:
    from aplite import prefs
    from aplite.generate_gui import GenerateApp, GenerateScreen
    tmp = tmp_tree()
    (tmp / "b.yaml").write_text("name: Alpha\ngame: Ocarina of Time\n")
    prefs.put("generate_dir", str(tmp))
    app = record(GenerateApp())
    async with app.run_test(size=SIZE) as pilot:
        await settle(pilot, 0.5)
        screen = app.screen
        check("generate: screen", isinstance(screen, GenerateScreen))
        tree = screen.query_one("FilteredTree")
        path_input = screen.query_one("PathInput")
        log = screen.query_one("#log")
        yamls = screen.query_one("#yamls")

        def log_text() -> str:
            return "\n".join(strip.text for strip in log.lines)
        check("generate: starts in pref folder", Path(tree.path).resolve() == tmp.resolve(), tree.path)
        folder_line = screen.query_one("FolderLabel")
        check("generate: folder line = folder", folder_line.folder == str(tmp.resolve()), folder_line.folder)
        names = tree_names(tree)
        check("generate: yaml filter", "a.yaml" in names and "notes.txt" not in names, names)
        goto_tree(tree, "a.yaml")
        await settle(pilot)
        check("generate: highlight fills path", path_input.value == str((tmp / "a.yaml").resolve()))
        await pilot.press("enter")
        await settle(pilot)
        check("generate: enter adds yaml", len(screen.entries) == 1 and yamls.option_count == 1)
        check("generate: logged Added", "Added a.yaml: Alpha (Ocarina of Time)" in log_text(), log_text()[-200:])
        await pilot.press("enter")
        await settle(pilot)
        check("generate: duplicate refused", len(screen.entries) == 1 and "already in the list" in log_text())
        goto_tree(tree, "b.yaml")
        await pilot.press("enter")
        await settle(pilot)
        check("generate: duplicate slot name warned", "used more than once" in log_text())
        goto_tree(tree, "bad.yaml")
        await pilot.press("enter")
        await settle(pilot)
        check("generate: bad game problem", "isn't installed" in log_text() and screen.entries[-1].problems)
        await pilot.press("ctrl+g")
        await settle(pilot)
        check("generate: refuses with problems", "Fix or remove first: bad.yaml" in log_text())
        check("generate: no modal", app.screen is screen)
        yamls.focus()
        await pilot.press("down")
        await pilot.press("delete")
        await settle(pilot)
        check("generate: delete removes", len(screen.entries) == 2, len(screen.entries))
        await pilot.press("backspace")
        await settle(pilot)
        check("generate: backspace removes too", len(screen.entries) == 1)
        tree.focus()
        await pilot.press("ctrl+t")
        await settle(pilot, 0.5)
        check("generate: ctrl+t shows all", "notes.txt" in tree_names(tree))
        await pilot.press("ctrl+t")
        await settle(pilot, 0.5)
        goto_tree(tree, "sub")
        await pilot.press("backspace")
        await settle(pilot, 0.5)
        check("generate: backspace -> parent", Path(tree.path).resolve() == tmp.parent.resolve())
        check("generate: folder line follows", folder_line.folder == str(tmp.parent.resolve()), folder_line.folder)
        path_input.value = str(tmp / "sub")
        path_input.focus()
        await pilot.press("enter")
        await settle(pilot, 0.5)
        check("generate: typed folder shown", Path(tree.path).resolve() == (tmp / "sub").resolve())
        check("generate: tree focused", screen.focused is tree)
        goto_tree(tree, "..")
        await pilot.press("enter")
        await settle(pilot, 0.5)
        check("generate: '..' goes up", Path(tree.path).resolve() == tmp.resolve(), tree.path)
        path_input.value = str(tmp / "sub" / "inner.yaml")
        path_input.focus()
        await pilot.press("enter")
        await settle(pilot)
        check("generate: typed file added", screen.entries[-1].path == (tmp / "sub" / "inner.yaml").resolve())
        check("generate: pref = last folder", prefs.get("generate_dir") == str((tmp / "sub").resolve()))
        path_input.value = str(tmp / "zzz")
        await pilot.press("enter")
        await settle(pilot)
        check("generate: typed missing logged", "Not found:" in log_text())


async def docs_reader() -> None:
    """Documentation: opens the README, Ctrl+O lists links (.md opens here, web goes to the browser, missing is
    reported), Backspace goes back, Ctrl+T toggles the contents. The real docs' relative links must all exist."""
    from aplite import docs_reader as reader
    real = reader.home()
    check("docs: real README exists", real.is_file(), str(real))
    broken = [href for _, href in reader.LINK.findall(real.read_text(encoding="utf-8")) if not reader.is_web(href)
              and not (real.parent / href.split("#")[0]).is_file()] if real.is_file() else []
    check("docs: real relative links resolve", not broken, broken)
    tmp = tmp_tree()
    (tmp / "README.md").write_text("# Home\n\n[Second](page2.md) [Site](https://example.com) [Gone](nope.md)\n")
    (tmp / "page2.md").write_text("# Second page\n\n[Home](README.md)\n")
    original_home, original_open = reader.home, reader.open_link
    opened = []
    reader.home = lambda: tmp / "README.md"
    reader.open_link = lambda _, url: opened.append(url)
    try:
        app = record(reader.DocsApp())
        async with app.run_test(size=SIZE) as pilot:
            await settle(pilot, 0.5)
            screen = app.screen

            def page() -> str:
                return screen.page().name
            check("docs: opens README", page() == "README.md", page())
            check("docs: contents hidden", not screen.query_one(reader.Viewer).show_table_of_contents)
            await pilot.press("ctrl+o")
            await settle(pilot)
            check("docs: links modal", isinstance(app.screen, reader.LinksModal)
                  and len(app.screen.links) == 3, app.screen)
            await pilot.press("enter")
            await settle(pilot, 0.5)
            check("docs: .md link opens here", page() == "page2.md", page())
            await pilot.press("backspace")
            await settle(pilot, 0.5)
            check("docs: back", page() == "README.md", page())
            await pilot.press("ctrl+o", "down", "enter")
            await settle(pilot)
            check("docs: web link -> browser", opened == ["https://example.com"] and page() == "README.md", opened)
            await pilot.press("ctrl+o", "down", "down", "enter")
            await settle(pilot)
            check("docs: missing page stays", page() == "README.md" and app.screen is screen, page())
            await pilot.press("ctrl+t")
            await settle(pilot)
            check("docs: ctrl+t shows contents", screen.query_one(reader.Viewer).show_table_of_contents)
            await pilot.press("escape")
            await settle(pilot)
            check("docs: escape does nothing alone", app.screen is screen and app.is_running)
        from aplite import launcher
        app = launcher.LauncherApp([reader.component()])
        async with app.run_test(size=SIZE) as pilot:
            await settle(pilot)
            await pilot.press("enter")
            await settle(pilot, 0.5)
            check("docs: launcher shows it in place", isinstance(app.screen, reader.DocsScreen) and app.is_running,
                  app.screen)
            keys = {key for key, active in app.screen.active_bindings.items() if active.enabled}
            check("docs: no launcher keys underneath", not {"ctrl+f", "ctrl+l"} & keys, keys)
            await pilot.press("escape")
            await settle(pilot)
            check("docs: escape back to launcher", not isinstance(app.screen, reader.DocsScreen) and app.is_running,
                  app.screen)
    finally:
        reader.home, reader.open_link = original_home, original_open


async def generate_players() -> None:
    """Ctrl+O: appends what Generate.py would read from host.yaml's player files folder (any extension; not dotfiles,
    .ini, the meta/weights files or subfolders), skipping ones already listed."""
    import settings
    import types
    from aplite import prefs
    from aplite.generate_gui import GenerateApp
    tmp = tmp_tree()
    players = tmp / "players"
    (players / "Templates").mkdir(parents=True)
    (players / "Templates" / "t.yaml").write_text("name: T\ngame: Ocarina of Time\n")
    for name, slot in (("p1.yaml", "P1"), ("p2.yml", "P2"), ("p3.txt", "P3")):
        (players / name).write_text(f"name: {slot}\ngame: Ocarina of Time\n")
    for name in (".hidden.yaml", "x.ini", "meta.yaml", "weights.yaml"):
        (players / name).write_text("name: X\ngame: Ocarina of Time\n")
    prefs.put("generate_dir", str(players))
    original = settings.get_settings
    generator = types.SimpleNamespace(player_files_path=players, meta_file_path="meta.yaml",
                                      weights_file_path="weights.yaml")
    settings.get_settings = lambda: types.SimpleNamespace(generator=generator)
    try:
        app = record(GenerateApp())
        async with app.run_test(size=SIZE) as pilot:
            await settle(pilot, 0.5)
            screen = app.screen
            goto_tree(screen.query_one("FilteredTree"), "p1.yaml")
            await pilot.press("enter")
            await settle(pilot)
            await pilot.press("ctrl+o")
            await settle(pilot)
            names = [entry.path.name for entry in screen.entries]
            check("players: Generate.py's files appended", names == ["p1.yaml", "p2.yml", "p3.txt"], names)
            log = "\n".join(strip.text for strip in screen.query_one("#log").lines)
            check("players: summary logged", "Added 2 from players (1 already listed)." in log, log[-300:])
            await pilot.press("ctrl+o")
            await settle(pilot)
            check("players: again adds nothing", len(screen.entries) == 3, len(screen.entries))
            generator.player_files_path = tmp / "missing"
            await pilot.press("ctrl+o")
            await settle(pilot)
            log = "\n".join(strip.text for strip in screen.query_one("#log").lines)
            check("players: missing folder logged", "No player files folder" in log, log[-200:])
    finally:
        settings.get_settings = original


async def generate_folder() -> None:
    """Ctrl+A: appends every .yaml/.yml in the browsed folder (not dotfiles, other extensions or subfolders), skipping
    ones already listed; listed before Ctrl+O in the footer."""
    from aplite import prefs
    from aplite.generate_gui import GenerateApp
    tmp = tmp_tree()
    folder = tmp / "picked"
    (folder / "sub").mkdir(parents=True)
    (folder / "sub" / "s.yaml").write_text("name: S\ngame: Ocarina of Time\n")
    for name, slot in (("a.yaml", "A"), ("b.YML", "B"), ("c.txt", "C"), (".d.yaml", "D")):
        (folder / name).write_text(f"name: {slot}\ngame: Ocarina of Time\n")
    (tmp / "empty").mkdir()
    prefs.put("generate_dir", str(folder))
    app = record(GenerateApp())
    async with app.run_test(size=SIZE) as pilot:
        await settle(pilot, 0.5)
        screen = app.screen
        keys = [widget.key for widget in screen.query("FooterKey")]
        check("folder: ctrl+a before ctrl+o", "ctrl+a" in keys and keys.index("ctrl+a") < keys.index("ctrl+o"), keys)
        goto_tree(screen.query_one("FilteredTree"), "a.yaml")
        await pilot.press("enter")
        await settle(pilot)
        await pilot.press("ctrl+a")
        await settle(pilot)
        names = [entry.path.name for entry in screen.entries]
        check("folder: YAMLs appended", names == ["a.yaml", "b.YML"], names)
        log = "\n".join(strip.text for strip in screen.query_one("#log").lines)
        check("folder: summary logged", "Added 1 from picked (1 already listed)." in log, log[-300:])
        screen.query_one("FilteredTree").go_to(tmp / "empty")
        await settle(pilot)
        await pilot.press("ctrl+a")
        await settle(pilot)
        log = "\n".join(strip.text for strip in screen.query_one("#log").lines)
        check("folder: empty folder logged", "No YAMLs in empty" in log and len(screen.entries) == 2, log[-200:])


async def generate_meta() -> None:
    """The meta line under the YAML list: hidden, host.yaml's meta, a picked one (replacing it), two picked."""
    from aplite import generate_gui, prefs
    from aplite.generate_gui import GenerateApp
    tmp = tmp_tree()
    meta_text = "meta_description: {}\nA Link to the Past:\n  goal: ganon\n"
    (tmp / "host_meta.yaml").write_text(meta_text.format("HOSTDESC"))
    (tmp / "m1.yaml").write_text(meta_text.format("PICK1"))
    (tmp / "m2.yaml").write_text(meta_text.format("PICK2"))
    prefs.put("generate_dir", str(tmp))
    original, host = generate_gui.host_meta, [None]
    generate_gui.host_meta = lambda: host[0]
    try:
        app = record(GenerateApp())
        async with app.run_test(size=SIZE) as pilot:
            await settle(pilot, 0.5)
            screen = app.screen
            label = screen.query_one("#meta")

            def text() -> str:
                return str(label.render()) if label.display else ""
            check("meta: hidden without one", not label.display)
            host[0] = tmp / "host_meta.yaml"
            screen.update_meta()
            check("meta: host.yaml one shown", "(from host.yaml): HOSTDESC" in text(), text())
            screen.add(tmp / "m1.yaml")
            await settle(pilot)
            check("meta: picked replaces host", "m1.yaml, replaces host.yaml's host_meta.yaml: PICK1" in text(), text())
            screen.add(tmp / "m2.yaml")
            await settle(pilot)
            check("meta: two refused", text() == "Only one meta file allowed", text())
            host[0] = None
            screen.entries.pop()
            screen.update_meta()
            check("meta: picked alone", text() == "Meta: m1.yaml: PICK1", text())
            screen.entries.clear()
            screen.update_meta()
            check("meta: hidden again", not label.display)
    finally:
        generate_gui.host_meta = original


# --- colors ---

class FakeCtx:
    slot = 1
    team = 0
    game = "Ocarina of Time"

    def slot_concerns_self(self, slot):
        return slot == 1


async def colors_and_hints() -> None:
    from rich.segment import Segment
    from NetUtils import HintStatus
    from aplite import colors, glyphs
    from aplite.nav import AppliteApp
    from aplite.client_colors import ColorPicker, ClientColorsScreen

    parser = colors.make_parser(FakeCtx())
    statuses = {HintStatus.HINT_FOUND: "hint_found", HintStatus.HINT_UNSPECIFIED: "hint_unspecified",
                HintStatus.HINT_NO_PRIORITY: "hint_no_priority", HintStatus.HINT_AVOID: "hint_avoid",
                HintStatus.HINT_PRIORITY: "hint_priority"}
    for status, role in statuses.items():
        out = parser.handle_node({"type": "hint_status", "hint_status": status, "text": "x"})
        check(f"colors: parser hint {role}", colors.escape(role) in out)
    for flags, role in {0b001: "item_progression", 0b010: "item_useful", 0b100: "item_trap", 0: "item_filler",
                        0b011: "item_progression", 0b110: "item_useful"}.items():
        out = parser.handle_node({"type": "item_name", "text": "x", "flags": flags})
        check(f"colors: parser item flags {flags:03b} -> {role}", colors.escape(role) in out)

    class T(AppliteApp):
        pass
    app = record(T())
    async with app.run_test(size=SIZE) as pilot:
        await settle(pilot)
        app.theme = "textual-dark"
        await settle(pilot)
        flt = next(f for f in app._filters if isinstance(f, colors.RoleFilter))
        seg = Segment("x", colors.style("location"))
        out = flt.apply([seg], None)[0]
        check("colors: dark role color", out.style.color.triplet.hex.upper() == colors.color("location", "dark"))
        colors.save("location", {"dark": "#123456", "light": None})
        colors.refresh(app)
        out = flt.apply([seg], None)[0]
        check("colors: override after refresh", out.style.color.triplet.hex.upper() == "#123456")
        app.theme = "textual-light"
        await settle(pilot)
        out = flt.apply([seg], None)[0]
        check("colors: light role color", out.style.color.triplet.hex.upper() == colors.color("location", "light"))
        colors.reset_all()
        colors.refresh(app)

        mode = glyphs.mode
        other = "simple" if mode == "fancy" else "fancy"
        glyphs.set_mode(app, other)
        await settle(pilot)
        check("glyphs: switched", glyphs.mode == other and glyphs.symbol("on") == ("+" if other == "simple" else "●"))
        from aplite.selfhost.app import GamesScreen
        label = GamesScreen.label({"name": "x", "players": [], "loaded": "2026"}, True).plain
        check("glyphs: self-host games use symbols", label.startswith(glyphs.symbol("on") + " "), label)
        glyphs.set_mode(app, mode)

        app.theme = "textual-dark"
        app.open_client_colors()
        await settle(pilot)
        explorer = app.screen
        check("explorer: open", isinstance(explorer, ClientColorsScreen))
        table = explorer.query_one("DataTable")
        check("explorer: one row per role", table.row_count == len(colors.ROLES))
        table.move_cursor(row=list(colors.ROLES).index("entrance"))
        await pilot.press("enter")
        await settle(pilot)
        picker = app.screen
        check("explorer: enter opens picker", isinstance(picker, ColorPicker) and picker.role == "entrance")
        check("explorer: dark field focused", picker.focused and picker.focused.id == "input-dark")
        from aplite.client_colors import color_note
        check("explorer: color note matches terminal",
              bool(picker.query("#color-note")) == bool(color_note(app.console.color_system)), app.console.color_system)
        check("explorer: color note per system", not color_note("truecolor") and "256" in color_note("256")
              and "16" in color_note("standard"))
        await pilot.press("right")
        await settle(pilot)
        grid_value = picker.query_one("#input-dark").value
        check("explorer: arrow picks grid color", colors.normalize(grid_value) is not None, grid_value)
        picker.query_one("#input-dark").value = "#abcdef"
        await pilot.click("#save")
        await settle(pilot)
        check("explorer: saved", app.screen is explorer and colors.color("entrance", "dark") == "#ABCDEF")
        check("explorer: marked custom", "*" in str(table.get_row_at(list(colors.ROLES).index("entrance"))[1]))
        await pilot.press("r")
        await settle(pilot)
        check("explorer: r resets role", not colors.is_custom("entrance", "dark"))
        colors.save("location", {"dark": "#111111"})
        await pilot.press("R")
        await settle(pilot)
        check("explorer: R resets all", not colors.is_custom("location", "dark"))
        await pilot.press("escape")
        await settle(pilot)


async def client_log_select() -> None:
    """Mouse drag selects text in the client's log tabs (SelectableLog) and Ctrl+C copies it, styles kept."""
    from rich.text import Text
    from CommonClient import CommonContext
    from aplite import tui
    ctx = CommonContext(None, None)
    setattr(ctx, tui.RUNNING, True)
    app = tui.ClientApp(ctx)
    copied = []
    app.copy_to_clipboard = copied.append
    async with app.run_test(size=SIZE) as pilot:
        await settle(pilot, 0.5)
        log = app.query_one("#log-archipelago", tui.SelectableLog)
        log.clear()
        log.write(Text("first line here", style="red"))
        log.write(Text("second line"))
        await settle(pilot)
        await pilot.mouse_down(log, offset=(6, 0))
        await pilot.hover(log, offset=(6, 1))
        await pilot.mouse_up(log, offset=(6, 1))
        await settle(pilot)
        check("log select: selected text", app.screen.get_selected_text() == "line here\nsecond ",
              repr(app.screen.get_selected_text()))
        strip = log.render_line(0)
        sel = app.screen.get_component_rich_style("screen--selection")
        styled = [seg for seg in strip if seg.text.strip() and seg.style and seg.style.bgcolor == sel.bgcolor]
        check("log select: highlighted", any("line" in seg.text for seg in styled), [s.text for s in styled])
        plain = [seg for seg in log.render_line(1) if "second" in seg.text]
        check("log select: plain text readable", plain and plain[0].style.bgcolor == sel.bgcolor
              and plain[0].style.color != plain[0].style.bgcolor, [(s.text, str(s.style)) for s in plain])
        check("log select: color kept", any(seg.style.color and seg.style.color.name == "red" for seg in strip
                                           if seg.text.strip()))
        await pilot.press("ctrl+c")
        await settle(pilot)
        check("log select: ctrl+c copies", copied == ["line here\nsecond "], copied)
        check("log select: still running", app.is_running)
        log.write("short")
        await settle(pilot)
        await pilot.mouse_down(log, offset=(12, 0))  # past the end of "short", and starting past "second line"
        await pilot.hover(log, offset=(30, 2))
        await pilot.mouse_up(log, offset=(30, 2))
        await settle(pilot)
        check("log select: past short line ends", app.is_running and app.screen.get_selected_text() == "ere\nsecond line\nshort",
              repr(app.screen.get_selected_text()))
        await pilot.mouse_down(log, offset=(20, 1))
        await pilot.hover(log, offset=(30, 2))
        await pilot.mouse_up(log, offset=(30, 2))
        await settle(pilot)
        check("log select: start past line end", app.is_running, repr(app.screen.get_selected_text()))
        for n in range(200):
            log.write(f"line {n:03}")
        await settle(pilot)
        log.scroll_end(animate=False, immediate=True)
        await settle(pilot)
        top = int(log.scroll_y)
        await pilot.mouse_down(log, offset=(0, 0))
        await pilot.hover(log, offset=(7, 0))
        await pilot.mouse_up(log, offset=(7, 0))
        await settle(pilot)
        expected = log.lines[top].text.rstrip()
        check("log select: scrolled log", top > 0 and app.screen.get_selected_text() == expected,
              (top, app.screen.get_selected_text(), expected))


async def client_hints() -> None:
    """The client's hints table colors statuses by role (through the role filter)."""
    from NetUtils import HintStatus
    from CommonClient import CommonContext
    from aplite import colors, tui
    ctx = CommonContext(None, None)
    setattr(ctx, tui.RUNNING, True)  # or tui's fallback starts a real client app on this terminal after 1 s
    ctx.slot, ctx.team, ctx.game = 1, 0, None
    ctx.auth = "Me"
    ctx.hint_points = 0
    from NetUtils import NetworkSlot, SlotType
    ctx.slot_info = {1: NetworkSlot("Me", "Ocarina of Time", SlotType.player),
                     2: NetworkSlot("You", "Ocarina of Time", SlotType.player)}
    ctx.player_names = {1: "Me", 2: "You"}
    ctx.jsontotextparser = colors.make_parser(ctx)
    ctx.stored_data["_read_hints_0_1"] = [
        {"receiving_player": 1, "finding_player": 1, "item": 1, "location": 1, "entrance": "", "found": False,
         "item_flags": 1, "status": HintStatus.HINT_PRIORITY},
        {"receiving_player": 2, "finding_player": 1, "item": 1, "location": 1, "entrance": "Door", "found": True,
         "item_flags": 0, "status": HintStatus.HINT_FOUND},
        {"receiving_player": 1, "finding_player": 2, "item": 1, "location": 1, "entrance": "", "found": False,
         "item_flags": 1, "status": HintStatus.HINT_UNSPECIFIED},
    ]
    class FakeTracker:
        locations_available = [1]

        def set_get_ut_color(self, func):
            self.color = func
    ctx.tracker_core = FakeTracker()
    app = tui.ClientApp(ctx)
    async with app.run_test(size=SIZE) as pilot:
        await settle(pilot, 0.7)
        ctx.tracker_page.addLine("[color=in_logic]Chest[/color]")
        ctx.tracker_total_locs_label.text = "Total: 1"
        await pilot.press("ctrl+f")
        await settle(pilot, 0.7)
        check("tracker: ctrl+f focuses filter", app.focused and app.focused.id == "tracker-filter")
        tracker_list = app.query_one("#tracker-list")
        check("tracker: line shown", tracker_list.option_count == 1
              and str(tracker_list.get_option_at_index(0).prompt) == "Chest")
        check("tracker: summary shown", "Total: 1" in text(app.query_one("#tracker-summary")))
        await pilot.press("escape")
        await settle(pilot)
        check("tracker: esc -> command input", type(app.focused).__name__ == "CommandInput", app.focused)
        table = app.query_one("#hints")
        check("hints: three rows", table.row_count == 3, table.row_count)
        first, second = table.get_row_at(0), table.get_row_at(2)  # found sorts last
        check("hints: priority first", first[5].plain == "Priority", first[5].plain)
        check("hints: priority role style", first[5].style.color == colors.marker("hint_priority"), first[5].style)
        check("hints: own non-found underlined", any("underline" in str(span.style) for span in first[5].spans))
        check("hints: found role", (second[5].style.color if second[5].style else None) == colors.marker("hint_found"),
              second[5].style)
        check("hints: entrance role", second[4].style.color == colors.marker("entrance"))
        check("hints: vanilla entrance", first[4].plain == "Vanilla")
        check("hints: UT adds In Logic column", [str(c.label) for c in table.columns.values()][-1] == "In Logic",
              [str(c.label) for c in table.columns.values()])
        check("hints: in logic", first[6].plain == "In Logic"
              and first[6].style.color == colors.marker("tracker_hinted_in_logic"), first[6])
        check("hints: found logic cell", second[6].plain == "Found", second[6].plain)
        other = table.get_row_at(1)
        check("hints: other world unknown", other[6].plain == "???" and other[6].style.dim, other[6])
        ctx.tracker_core.locations_available = []
        await settle(pilot, 0.7)
        first = table.get_row_at(0)
        check("hints: logic change re-renders", first[6].plain == "Not Found"
              and first[6].style.color == colors.marker("tracker_out_of_logic"), first[6])
        sent = []
        ctx.update_hint = lambda location, player, status: sent.append((location, player, status))
        await pilot.press("ctrl+n")  # Tracker -> Hints
        await settle(pilot)
        table.focus()
        table.move_cursor(row=2)
        await pilot.press("enter")
        await settle(pilot)
        check("hints: found row has no popup", not isinstance(app.screen, tui.HintStatusModal), app.screen)
        table.move_cursor(row=0)
        await pilot.press("enter")
        await settle(pilot)
        check("hints: enter opens priority popup", isinstance(app.screen, tui.HintStatusModal), app.screen)
        if isinstance(app.screen, tui.HintStatusModal):
            check("hints: popup highlights current", app.screen.query_one("OptionList").highlighted == 1)
            await pilot.press("down", "enter")
            await settle(pilot)
            check("hints: avoid sent", sent == [(1, 1, HintStatus.HINT_AVOID)], sent)
            check("hints: popup closed", not isinstance(app.screen, tui.HintStatusModal), app.screen)
        commands = []
        app.run_command = commands.append
        app.query_one(tui.CommandInput).suggester.names = lambda kind: ["Bow", "Hookshot", "Longshot",
                                                                         "Progressive Hookshot"]
        await pilot.press("ctrl+f")
        await settle(pilot)
        check("new hint: ctrl+f focuses input", app.focused and app.focused.id == "hint-input", app.focused)
        matches = app.query_one("#hint-matches")
        await pilot.press("h", "o")
        await settle(pilot)
        check("new hint: hidden under 3 chars", not matches.display)
        await pilot.press("o")
        await settle(pilot)
        check("new hint: substring matches, prefix first", matches.display and
              [o.id for o in matches.options] == ["Hookshot", "Progressive Hookshot"], [o.id for o in matches.options])
        check("new hint: nothing highlighted", matches.highlighted is None, matches.highlighted)
        await pilot.press("enter")
        await settle(pilot)
        check("new hint: enter sends typed text", commands == ["!hint hoo"], commands)
        check("new hint: input cleared", app.focused.value == "" and not matches.display)
        await pilot.press(*"shot", "down", "down", "enter")
        await settle(pilot)
        check("new hint: picked match sent", commands[-1] == "!hint Longshot", commands)
        await pilot.press(*"zzz")
        await settle(pilot)
        check("new hint: no matches row", matches.option_count == 1 and matches.options[0].disabled)
        await pilot.press("escape", "escape")
        await settle(pilot)
        check("new hint: esc esc -> command input", type(app.focused).__name__ == "CommandInput", app.focused)


# --- generated-game pickers ---

async def game_pickers() -> None:
    from aplite import webhost
    from aplite.file_picker import FilePicker
    from aplite.selfhost.app import SelfHostApp
    picker = webhost.picker()
    check("webhost: picker suffixes", tuple(picker.suffixes) == (".zip", ".archipelago"))
    check("webhost: picker pref", picker.pref_key == "host_dir")
    app = SelfHostApp()
    async with app.run_test(size=SIZE) as pilot:
        await settle(pilot)
        await pilot.press("ctrl+o")
        await settle(pilot)
        picker = app.screen
        check("selfhost: new game picker", isinstance(picker, FilePicker))
        if isinstance(picker, FilePicker):
            check("selfhost: picker suffixes", tuple(picker.suffixes) == (".zip", ".archipelago"))
            check("selfhost: picker pref", picker.pref_key == "host_dir")
            await pilot.press("escape")
            await settle(pilot)
        await pilot.press("ctrl+g")
        await settle(pilot)
        check("selfhost: games screen", type(app.screen).__name__ == "GamesScreen")
        await pilot.press("escape")
        await settle(pilot)
        await pilot.press("ctrl+e")
        await settle(pilot)
        check("selfhost: settings screen", type(app.screen).__name__ == "ServerSettingsScreen")
        await pilot.press("escape")
        await settle(pilot)
        # New game with a zip that's already loaded: asks first (Cancel focused), a copy elsewhere matches by name
        from aplite import selfhost
        from aplite.selfhost.app import AlreadyLoaded
        main, loaded = app.screen, []
        main.new_game = loaded.append
        zip_path = os.path.join(SELFHOST_DIR, "AP_123.zip")
        selfhost.save_game({"room": "dup", "name": "AP_123", "source": zip_path, "loaded": "2026-11-07 12:00:00",
                            "players": []})
        try:
            main.picked_game(os.path.join(SELFHOST_DIR, "other", "AP_123.zip"))
            await settle(pilot)
            check("selfhost: already loaded asks", isinstance(app.screen, AlreadyLoaded))
            check("selfhost: already loaded cancel focused", app.screen.focused and app.screen.focused.id == "loaded-cancel")
            await pilot.press("enter")
            await settle(pilot)
            check("selfhost: cancel loads nothing", app.screen is main and loaded == [])
            main.picked_game(zip_path)
            await settle(pilot)
            await pilot.click("#loaded-again")
            await settle(pilot)
            check("selfhost: load another copy", app.screen is main and loaded == [zip_path], loaded)
            main.picked_game(os.path.join(SELFHOST_DIR, "AP_456.zip"))
            await settle(pilot)
            check("selfhost: new zip loads directly", app.screen is main and len(loaded) == 2, loaded)
        finally:
            os.remove(selfhost.root("games", "dup.json"))
        # Ctrl+N / Ctrl+B switch room tabs (shown with two or more active games), like the client's tabs
        from textual.widgets import Input
        for room in ("ra", "rb"):
            selfhost.save_game({"room": room, "name": room, "source": "/x", "loaded": "2026", "players": [],
                                "seed": "s", "tracker": "t", "owner": "o"})
        selfhost._save_active(["ra", "rb"])
        try:
            main.refresh_tabs()
            await settle(pilot, 0.5)
            first = main.selected
            await pilot.press("ctrl+n")
            await settle(pilot)
            check("selfhost: ctrl+n next room", main.selected == "rb" and first == "ra", (first, main.selected))
            await pilot.press("ctrl+b")
            await settle(pilot)
            check("selfhost: ctrl+b previous room", main.selected == "ra", main.selected)
            keys = {widget.key for widget in main.query("FooterKey")}
            check("selfhost: room keys in footer", {"ctrl+n", "ctrl+b"} <= keys, sorted(keys))
            main.query_one(Input).focus()  # the console: its own ctrl keys win there
            await settle(pilot)
            await pilot.press("ctrl+n")
            await settle(pilot)
            check("selfhost: ctrl+n from the console", main.selected == "rb", main.selected)
            await pilot.press("ctrl+e")
            await settle(pilot)
            print(f"  info selfhost: ctrl+e in the console opens {type(app.screen).__name__}")
            if app.screen is not main:
                await pilot.press("escape")
                await settle(pilot)
        finally:
            selfhost._save_active([])
            for room in ("ra", "rb"):
                os.remove(selfhost.root("games", f"{room}.json"))


# --- selfhost helpers ---

def selfhost_helpers() -> None:
    from aplite import selfhost
    import yaml
    os.remove(selfhost.root("config.yaml"))
    config = selfhost.load_config()
    check("selfhost: secret generated", len(config["secret_key"]) == 64)
    with open(selfhost.root("config.yaml")) as f:
        check("selfhost: secret saved", yaml.safe_load(f)["secret_key"] == config["secret_key"])
    check("selfhost: same secret next load", selfhost.load_config()["secret_key"] == config["secret_key"])
    check("selfhost: base_url default", selfhost.base_url(config) == f"http://localhost:{config['port']}")
    check("selfhost: base_url status host", selfhost.base_url(config, {"host_address": "1.2.3.4"})
          == f"http://1.2.3.4:{config['port']}")
    check("selfhost: base_url public_address", selfhost.base_url({**config, "public_address": "h"}, {"host_address": "x"})
          == f"http://h:{config['port']}")
    check("selfhost: base_url public_url", selfhost.base_url({**config, "public_url": "https://x/y/"}) == "https://x/y")
    check("selfhost: game ports", selfhost.game_ports({**config, "room_count": 3}) == [38281, 38282, 38283])
    # remembered ports outside the range are forgotten (a game hosted when room_count was 2)
    import sqlite3
    import uuid as uuid_module
    os.makedirs(selfhost.data(), exist_ok=True)
    rooms = {name: uuid_module.uuid4() for name in ("in", "out", "failed", "other")}
    with sqlite3.connect(selfhost.data(selfhost.DB_FILE)) as db:
        db.execute("CREATE TABLE IF NOT EXISTS Room (id BLOB PRIMARY KEY, last_port INTEGER)")
        db.execute("DELETE FROM Room")
        for name, port in (("in", 38281), ("out", 38282), ("failed", -1), ("other", 40000)):
            db.execute("INSERT INTO Room VALUES (?, ?)", (rooms[name].bytes, port))

    def ports() -> dict[str, int]:
        with sqlite3.connect(selfhost.data(selfhost.DB_FILE)) as db:
            by_id = {bytes(i): p for i, p in db.execute("SELECT id, last_port FROM Room")}
        return {name: by_id[room.bytes] for name, room in rooms.items()}
    one = {**config, "game_port": 38281, "room_count": 1}
    check("selfhost: stray port, one room only", selfhost.clear_stray_ports(one, {"room": str(rooms["out"])}) == 1
          and ports() == {"in": 38281, "out": 0, "failed": -1, "other": 40000}, ports())
    check("selfhost: stray ports, all", selfhost.clear_stray_ports(one) == 1
          and ports() == {"in": 38281, "out": 0, "failed": -1, "other": 0}, ports())
    os.remove(selfhost.data(selfhost.DB_FILE))
    selfhost._save_active(["a", "b"])
    check("selfhost: active drops missing games", selfhost.active() == [])
    selfhost.save_game({"room": "a"})
    check("selfhost: active keeps known", selfhost.active() == ["a"])
    os.remove(selfhost.root("games", "a.json"))
    # wait_for_server: gives up 15 s after start when the server never shows; fast when it's there
    calls = {"n": 0}
    original_status, original_sleep, original_clock = selfhost.server_status, selfhost.time.sleep, selfhost.time.monotonic
    clock = {"t": 1000.0}
    try:
        selfhost.time.sleep = lambda s: clock.__setitem__("t", clock["t"] + s)
        selfhost.time.monotonic = lambda: clock["t"]
        selfhost.server_status = lambda: None
        start = clock["t"]
        check("selfhost: wait gives up", selfhost.wait_for_server(60) is None)
        check("selfhost: after ~15s", 14.5 <= clock["t"] - start <= 15.5, clock["t"] - start)

        def status():
            calls["n"] += 1
            return {"serving": calls["n"] > 3}
        selfhost.server_status = status
        check("selfhost: wait sees serving", selfhost.wait_for_server(60) == {"serving": True})
        seq = iter([{"serving": False}, None])
        selfhost.server_status = lambda: next(seq, None)
        start = clock["t"]
        check("selfhost: wait stops when it exits", selfhost.wait_for_server(60) is None and clock["t"] - start < 1)
        selfhost.server_status = lambda: {"serving": False}
        start = clock["t"]
        check("selfhost: wait times out", selfhost.wait_for_server(30) is None and 29 <= clock["t"] - start <= 31)
    finally:
        selfhost.server_status, selfhost.time.sleep, selfhost.time.monotonic = original_status, original_sleep, original_clock


# --- prompt relay ---

def prompt_relay() -> None:
    import aplite
    from aplite import prompts
    script = Path(tempfile.mkdtemp(prefix="behavior-relay-"), "ask.py")
    script.write_text("import Utils\n"
                      "print('GOT', Utils.open_filename('Pick ROM', [('ROM', ['.sfc', '.smc'])], '/x/y.sfc'))\n"
                      "print('DIR', Utils.open_directory('Pick dir', ''))\n")
    env = {**aplite.child_env(), prompts.RELAY_ENV: "1", "PYTHONUNBUFFERED": "1"}
    proc = subprocess.Popen([sys.executable, "-m", "aplite.script", str(script)], stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, text=True)
    line = proc.stdout.readline()
    check("relay: request line", line.startswith(prompts.RELAY_MARK), line)
    request = prompts.relay_request(line[len(prompts.RELAY_MARK):])
    check("relay: fields", request == ("Pick ROM", False, (".sfc", ".smc"), "/x/y.sfc"), request)
    proc.stdin.write("/tmp/z.sfc\n")
    proc.stdin.flush()
    line = proc.stdout.readline()
    check("relay: answer returned", line.strip() == "GOT /tmp/z.sfc", line)
    line = proc.stdout.readline()
    request = prompts.relay_request(line[len(prompts.RELAY_MARK):])
    check("relay: folder request", request == ("Pick dir", True, (), ""), request)
    proc.stdin.write("\n")
    proc.stdin.flush()
    out = proc.stdout.read()
    check("relay: empty answer = None", "DIR None" in out, out[-200:])
    proc.wait(10)


# --- generate modal relays prompts to the file picker ---

async def generate_relay() -> None:
    from textual.app import App
    from aplite import prompts
    from aplite.file_picker import FilePicker
    from aplite.generate_gui import GenerateModal

    original_mount = GenerateModal.on_mount
    GenerateModal.on_mount = lambda self: setattr(self, "proc", Proc())  # no Generate child

    class Stdin:
        written = []

        def write(self, text):
            self.written.append(text)

        def flush(self):
            pass

    class Proc:
        stdin = Stdin()

        def poll(self):
            return 0  # "ended": nothing to stop when the modal goes

    modal = GenerateModal([])

    class T(App):
        def on_mount(self):
            self.push_screen(modal)
    app = T()
    tmp = tmp_tree()
    async with app.run_test(size=SIZE) as pilot:
        await settle(pilot)
        line = prompts.RELAY_MARK + __import__("json").dumps(["Pick ROM", False, [".yaml"], str(tmp / "a.yaml")])
        modal.ask(line[len(prompts.RELAY_MARK):])
        await settle(pilot, 0.5)
        picker = app.screen
        check("relay: picker shown", isinstance(picker, FilePicker))
        if isinstance(picker, FilePicker):
            check("relay: picker title/suffixes", picker.title_text == "Pick ROM" and list(picker.suffixes) == [".yaml"])
            check("relay: picker starts at suggestion", Path(picker.query_one("FilteredTree").path).resolve() == tmp.resolve())
            picker.dismiss(tmp / "a.yaml")
            await settle(pilot)
        check("relay: answer written", Stdin.written == [f"{tmp / 'a.yaml'}\n"], Stdin.written)
    GenerateModal.on_mount = original_mount
    if modal.folder:
        shutil.rmtree(modal.folder, ignore_errors=True)


# --- pages served with upstream's templates ---

def web_pages() -> None:
    import uuid
    from aplite import web_options
    from aplite.selfhost import server
    app = web_options.create_app()
    client = app.test_client()
    page = client.get("/games").get_data(as_text=True)
    check("web: games page", "<title>Options (local)</title>" in page and "Options for installed games" in page
          and "Ocarina of Time" in page and page.rstrip().endswith("</html>"))
    response = client.get("/faq/en")
    check("web: other pages -> official site", response.status_code == 302
          and response.headers["Location"] == "https://archipelago.gg/faq/en", response.headers.get("Location"))
    with app.test_request_context():
        from flask import render_template_string
        page = render_template_string(server.INDEX_PAGE, games=[], UUID=uuid.UUID)
    check("selfhost: index page", "<title>Games</title>" in page and "No game is hosted here right now." in page
          and "markdown" in page and page.rstrip().endswith("</html>"))


# --- launcher cache ---

def launcher_cache() -> None:
    from aplite import launcher
    import aplite.__main__ as aplite_main
    comps = [c for c in aplite_main.load() if c.type.name != "HIDDEN"]
    original = launcher.cache_file
    path = os.path.join(tempfile.mkdtemp(prefix="behavior-cache-"), "launcher.json")
    launcher.cache_file = lambda: path
    try:
        launcher.save_cache(comps)
        cached = launcher.load_cache()
        check("launcher: cache round trip", [c.display_name for c in cached] == [c.display_name for c in comps])
        check("launcher: no tmp left", os.listdir(os.path.dirname(path)) == ["launcher.json"])
    finally:
        launcher.cache_file = original


async def launcher_duplicates() -> None:
    """Two components with one display name (a user apworld reusing a client's name): both listed, each launchable."""
    from aplite import launcher
    from worlds.LauncherComponents import Component, Type
    first = Component("Same Name", func=lambda: None, component_type=Type.TOOL, description="first")
    second = Component("Same Name", func=lambda: None, component_type=Type.TOOL, description="second")
    app = launcher.LauncherApp([first, second])
    async with app.run_test(size=SIZE) as pilot:
        await settle(pilot)
        check("launcher: duplicate names listed", app.listed.count(first) + app.listed.count(second) == 2)
        check("launcher: first selected", app.selected() is first)
        await pilot.press("down")
        await settle(pilot)
        check("launcher: second selectable", app.selected() is second)
        app.rebuild()
        check("launcher: highlight kept by name", app.selected() is first)


def prefs_defaults() -> None:
    """Saving one pref doesn't write the defaults into aplite.yaml."""
    import yaml
    from aplite import prefs
    original = prefs.path
    path = os.path.join(tempfile.mkdtemp(prefix="behavior-prefs-"), "aplite.yaml")
    prefs.path = lambda: path
    prefs.reset()
    try:
        check("prefs: default read", prefs.get("theme") == prefs.DEFAULTS["theme"])
        prefs.put("theme", prefs.DEFAULTS["theme"])
        check("prefs: default not saved", not os.path.exists(path))
        prefs.put("glyphs", "simple")
        with open(path, encoding="utf-8") as f:
            check("prefs: only the saved key", yaml.safe_load(f) == {"glyphs": "simple"})
    finally:
        prefs.path = original
        prefs.reset()


TESTS = {
    "selfhost_settings": selfhost_settings, "command_suggester": command_suggester, "selfhost_games_click": selfhost_games_click, "host_settings": host_settings, "options_creator": options_creator,
    "options_saves": options_saves, "options_players": options_players,
    "file_picker": file_picker, "generate_gui": generate_gui, "generate_meta": generate_meta, "generate_players": generate_players, "generate_folder": generate_folder, "docs_reader": docs_reader, "colors": colors_and_hints, "hints": client_hints, "log_select": client_log_select,
    "game_pickers": game_pickers, "selfhost_helpers": selfhost_helpers, "prompt_relay": prompt_relay,
    "launcher_cache": launcher_cache, "launcher_duplicates": launcher_duplicates, "prefs_defaults": prefs_defaults,
    "generate_relay": generate_relay, "web_pages": web_pages,
}


def main() -> None:
    wanted = sys.argv[1] if len(sys.argv) > 1 else ""
    with protected_state(move_custom=False):
        import logging
        import warnings
        logging.disable(logging.CRITICAL)
        warnings.simplefilter("ignore")
        import settings
        settings.skip_autosave = True
        import aplite.__main__ as aplite_main
        aplite_main.load()
        start = time.time()
        for name, test in TESTS.items():
            if wanted not in name:
                continue
            print(name, flush=True)
            try:
                if asyncio.iscoroutinefunction(test):
                    asyncio.run(test())
                else:
                    test()
            except Exception:
                traceback.print_exc()
                FAILED.append(f"{name}: crashed")
        print(f"{'ALL OK' if not FAILED else f'{len(FAILED)} FAILED: ' + ', '.join(FAILED)}  ({time.time() - start:.0f}s)")
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
