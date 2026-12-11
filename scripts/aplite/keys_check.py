import asyncio, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
os.chdir(REPO); sys.path.insert(0, REPO); sys.path.insert(0, HERE)
import checks; checks.load_worlds()
from aplite.master_detail import EditorApp
from aplite.options_creator import OptionsScreen
ok = True
def check(label, cond, extra=""):
    global ok; ok &= bool(cond); print("ok  " if cond else "FAIL", label, extra)
async def main():
    app = EditorApp(OptionsScreen(), "Options Creator")
    async with app.run_test(size=(160, 40)) as pilot:
        ed = app.editor
        P = pilot.pause
        await P()
        f = lambda: ed.focused.id if ed.focused else None
        await pilot.press(*"ocarina of t"); await P()
        side = ed.query_one("#side-list")
        check("filter highlights first", side.highlighted == 0)
        await pilot.press("down"); await P()
        check("down moves list, focus stays", side.highlighted == 1 and f() == "side-filter", side.get_option_at_index(1).id)
        want = side.get_option_at_index(1).id
        await pilot.press("up", "pagedown", "pageup"); await P()
        check("pgup/pgdn keep focus", f() == "side-filter")
        await pilot.press("escape"); await P()
        check("esc clears filter", ed.query_one("#side-filter").value == "")
        await pilot.press(*"ocarina of t", "down", "enter"); await P(); await P()
        check("enter picks highlighted", ed.game == want, ed.game)
        ed.select_game("Ocarina of Time"); await P()
        rows = ed.query_one("#rows")
        def goto(key):
            rows.highlighted = rows.get_option_index(key)
        goto("progression_balancing"); await P()
        v = ed.values["progression_balancing"]
        if isinstance(v, int):
            await pilot.press("right"); await P()
            check("right steps range", ed.values["progression_balancing"] == v + 1, ed.values["progression_balancing"])
            await pilot.press("shift+right"); await P()
            check("shift+right +10", ed.values["progression_balancing"] == v + 11)
        await pilot.pause(0.5)
        check("editor shows stepped value", ed.query_one("#int").value == str(ed.values["progression_balancing"]))
        await pilot.press("enter"); await P()
        check("enter -> first value widget (special list)", f() == "special", f())
        await pilot.press("escape"); await P()
        check("esc -> rows", f() == "rows", f())
        goto("logic_rules"); await P()
        names = list(ed.options["logic_rules"].name_lookup.values())
        before = ed.values["logic_rules"]
        await pilot.press("right"); await P()
        check("right cycles choice", ed.values["logic_rules"] == names[(names.index(before) + 1) % len(names)], ed.values["logic_rules"])
        await pilot.press("left"); await P()
        check("left back", ed.values["logic_rules"] == before)
        await pilot.press("space"); await P()
        check("space -> choice list (not Random)", f() == "choice", f())
        await pilot.press("down", "enter"); await P()
        check("enter sets + back to rows", f() == "rows" and ed.values["logic_rules"] != before, ed.values["logic_rules"])
        # tab order
        await pilot.press("enter"); await P(); await pilot.press("tab"); await P()
        check("tab after value -> Random", f() == "random", f())
        await pilot.press("escape"); await P()
        # set option
        sets = [k for k in ed.options if __import__("aplite.options_creator", fromlist=["kind"]).kind(ed.options[k]) == "set"]
        key = sets[0]; goto(key); await P()
        await pilot.press("enter"); await P()
        check("enter -> set filter", f() == "filter", f"{key} {f()}")
        sel = ed.query_one("#selection")
        first = sel.get_option_at_index(0).value
        start = list(ed.values[key])
        await pilot.press("enter"); await P()
        check("enter toggles", (first in ed.values[key]) != (first in start), ed.values[key][:3])
        if first not in ed.values[key]:
            await pilot.press("enter"); await P()
        await pilot.press("shift+down", "shift+down"); await P()
        third = sel.get_option_at_index(2).value
        check("shift+down paints", all(sel.get_option_at_index(i).value in ed.values[key] for i in range(3)) and sel.highlighted == 2)
        check("list shows marks", all(sel.get_option_at_index(i).value in sel.selected for i in range(3)))
        await pilot.press("ctrl+a"); await P()
        check("ctrl+a all", len(ed.values[key]) == sel.option_count, f"{len(ed.values[key])}/{sel.option_count}")
        await pilot.press("ctrl+a"); await P()
        check("ctrl+a none", ed.values[key] == [])
        await pilot.press(*"zzzqqq"); await P()
        await pilot.press("escape"); await P()
        check("esc clears set filter first", f() == "filter" and ed.query_one("#filter").value == "")
        await pilot.press("escape"); await P()
        check("esc again -> rows", f() == "rows")
        await pilot.press("shift+tab"); await P()
        check("shift+tab rows -> name", f() == "name", f())
        await pilot.press("shift+tab"); await P()
        check("shift+tab name -> side filter", f() == "side-filter", f())
asyncio.run(main())

from aplite import settings_editor
async def settings_main():
    app = EditorApp(settings_editor.SettingsScreen(), "Settings")
    async with app.run_test(size=(160, 40)) as pilot:
        ed = app.editor
        await pilot.pause()
        for key, section in ed.sections.items():
            b = [n for n, s in section.settings.items() if s.kind == "bool"] if section.editable else []
            if b: break
        ed.select_section(key); await pilot.pause()
        rows = ed.query_one("#rows"); rows.highlighted = rows.get_option_index(b[0]); await pilot.pause()
        before = section.settings[b[0]].value
        await pilot.press("right"); await pilot.pause()
        check("settings bool step", section.settings[b[0]].value == (not before), f"{key}.{b[0]}")
        ed.changed.clear()  # don't save
asyncio.run(settings_main())

from aplite.file_picker import FilePicker
from textual.app import App
import tempfile, pathlib
d = pathlib.Path(tempfile.mkdtemp()); (d/"sub").mkdir(); (d/"sub"/"a.yaml").write_text("x"); (d/"b.yaml").write_text("x")
class T(App):
    def on_mount(self): self.push_screen(FilePicker("t", [".yaml"], "zz_test_pref", str(d), start=str(d)))
async def picker():
    app = T()
    async with app.run_test(size=(100, 30)) as pilot:
        await pilot.pause(0.5)
        tree = app.screen.query_one("FilteredTree")
        lines = lambda: [str(n.data.path.name) for n in [tree.get_node_at_line(i) for i in range(tree.last_line + 1)] if n and n.data]
        print("    tree:", lines(), "cursor", tree.cursor_node.data.path.name if tree.cursor_node and tree.cursor_node.data else None)
        sub = next(i for i in range(tree.last_line+1) if tree.get_node_at_line(i).data and tree.get_node_at_line(i).data.path.name == "sub")
        tree.cursor_line = sub; await pilot.pause()
        await pilot.press("right"); await pilot.pause(0.3)
        check("right expands", tree.cursor_node.is_expanded)
        await pilot.press("right"); await pilot.pause()
        check("right again -> child", tree.cursor_node.data.path.name == "a.yaml", tree.cursor_node.data.path.name)
        await pilot.press("left"); await pilot.pause()
        check("left -> parent node", tree.cursor_node.data.path.name == "sub")
        await pilot.press("left"); await pilot.pause()
        check("left collapses", not tree.cursor_node.is_expanded)
        await pilot.press("left"); await pilot.pause(0.3)
        check("left at top -> parent folder", pathlib.Path(tree.path).resolve() == d.parent, tree.path)
asyncio.run(picker())
print("ALL OK" if ok else "SOME FAILED")
