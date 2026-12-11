"""Render aplite's apps headless (launcher/options/settings/client/picker/generate/docs/self-host/colors/apworld versions), list on-screen chars outside ASCII + thin lines + …↑↓ (strict: run with APLITE_GLYPHS=simple). SVGs to ignore/glyph-preview. Usage: <aplite venv python> scripts/aplite/glyphscan.py"""
import asyncio, collections, html, os, re, sys
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), REPO]
os.chdir(REPO)
os.environ["SKIP_REQUIREMENTS_UPDATE"] = "1"
import tempfile
os.makedirs(os.path.join(REPO, "ignore", "smoke"), exist_ok=True)
SELFHOST_DIR = tempfile.mkdtemp(prefix="glyphscan-selfhost-", dir=os.path.join(REPO, "ignore", "smoke"))
os.environ["APLITE_SELFHOST_DIR"] = SELFHOST_DIR  # never the user's self-host folder
import atexit, shutil
atexit.register(shutil.rmtree, SELFHOST_DIR, True)
from harness import protected_state
CP437_SYMBOLS = set("☺☻♥♦♣♠•◘○◙♂♀♪♫☼►◄↕‼¶§▬↨↑↓→←∟↔▲▼⌂…")
CP437_BLOCKS = "█▄▀▌▐░▒▓"  # thick/block borders; glyphs.SAFE_BORDERS allows them (but Debian/Ubuntu tty fonts lack ▀▄▌▐)
def unsafe(c): return ord(c) > 127 and c not in "─│┌┐└┘├┤┬┴┼…↑↓\xa0" + CP437_BLOCKS
found = collections.defaultdict(set)
OUT = os.path.join(REPO, "ignore", "glyph-preview"); os.makedirs(OUT, exist_ok=True)

def scan(name, app):
    svg = app.export_screenshot()
    open(f"{OUT}/{name}-{os.environ.get('APLITE_BORDER','solid')}.svg", "w").write(svg)
    for t in re.findall(r"<text[^>]*>(.*?)</text>", svg, re.S):
        for c in html.unescape(re.sub("<[^>]+>", "", t)):
            if unsafe(c): found[c].add(name)

async def run(name, app, steps=None):
    async with app.run_test(size=(160, 45)) as pilot:
        await pilot.pause(); await pilot.pause(0.5)
        if steps: await steps(app, pilot)
        scan(name, app)

def main():
    import logging, warnings; logging.disable(logging.CRITICAL); warnings.simplefilter("ignore")
    import settings; settings.skip_autosave = True
    import aplite.__main__ as m; m.load()
    from aplite.master_detail import EditorApp
    from aplite.options_creator import OptionsScreen
    from aplite.settings_editor import SettingsScreen
    from aplite.launcher import LauncherApp
    from aplite import components as comp
    from aplite.tui import ClientApp
    from aplite.file_picker import FilePicker
    from aplite.nav import AppliteApp
    from CommonClient import CommonContext

    async def opts(app, pilot):
        ed = app.editor
        ed.select_game("A Link to the Past"); await pilot.pause()
        ed.current = "start_hints"; await ed._build_editor_now(); await pilot.pause()
        ed.query_one("TextArea").focus(); await pilot.pause()
    asyncio.run(run("options", EditorApp(OptionsScreen(), "Options Creator"), opts))
    async def players(app, pilot):  # tabs: one per player of a multi-player YAML
        from pathlib import Path
        app.editor.load_file(Path(REPO, "records", "research", "20261107_multi-player-yaml-example.yaml")); await pilot.pause(0.5)
    asyncio.run(run("options-players", EditorApp(OptionsScreen(), "Options Creator"), players))
    asyncio.run(run("settings", EditorApp(SettingsScreen(), "Settings")))
    try:
        from worlds.LauncherComponents import components
        asyncio.run(run("launcher", LauncherApp(components)))
    except Exception as e: print("launcher:", e)
    async def client():
        ctx = CommonContext(None, None)
        async with ClientApp(ctx).run_test(size=(160, 45)) as pilot:
            await pilot.pause(0.5); scan("client", pilot.app)
    asyncio.run(client())
    class P(AppliteApp):
        def on_mount(self): self.push_screen(FilePicker("Pick", [".yaml"], "scan-pick", REPO))
    asyncio.run(run("picker", P()))

    from aplite.generate_gui import GenerateApp
    asyncio.run(run("generate", GenerateApp()))

    from aplite.docs_reader import DocsApp, Viewer
    asyncio.run(run("docs", DocsApp()))
    async def docs_table(app, pilot):  # the launcher's key table, bullets and a code block
        await app.screen.query_one(Viewer).go("#the-launcher"); await pilot.pause(0.3)
    asyncio.run(run("docs-table", DocsApp(), docs_table))

    from aplite import selfhost
    from aplite.selfhost.app import AlreadyLoaded, SelfHostApp
    game = {"room": "scan", "name": "AP_123", "source": "/x/AP_123.zip", "loaded": "2026-11-07 12:00:00",
            "players": [[1, "Me", "Clique"]]}
    selfhost.save_game(game)
    asyncio.run(run("selfhost", SelfHostApp()))
    async def games(app, pilot):
        await pilot.press("ctrl+g"); await pilot.pause(0.3)
    asyncio.run(run("selfhost-games", SelfHostApp(), games))
    async def loaded(app, pilot):
        app.push_screen(AlreadyLoaded(game)); await pilot.pause(0.3)
    asyncio.run(run("selfhost-loaded", SelfHostApp(), loaded))

    from aplite import colors
    from aplite.client_colors import ColorPicker
    class C(AppliteApp):
        def on_mount(self): self.open_client_colors()
    asyncio.run(run("colors", C()))
    async def color_picker(app, pilot):
        app.push_screen(ColorPicker(next(iter(colors.ROLES)))); await pilot.pause(0.3)
    asyncio.run(run("colors-picker", C(), color_picker))

    from aplite.apworld_manager import VersionPicker
    class V:  # stands in for the manager's ApWorldMetadata: no network
        def __init__(self, version, flags=(), digest=None):
            self.world_version, self.created_at, self.is_prerelease = version, "2026-01-11T00:00:00Z", "prerelease" in flags
            self.data = {"size": 18251, "hash_sha256": digest or version}
    from packaging.version import Version
    import types
    class M(AppliteApp):
        def on_mount(self):
            self.push_screen(VersionPicker("Balatro", [V("0.1.9.post3", digest="a"), V("0.1.9.post2", digest="a"),
                                                       V("0.1.9rc0"), V("0.1.8", ("prerelease",))],
                                           Version("0.1.8"), types.SimpleNamespace(parse_version=Version)))
    asyncio.run(run("apworld-versions", M()))
    for c, where in sorted(found.items()): print(repr(c), hex(ord(c)), sorted(where))
    print("done,", len(found), "unsafe")

if os.environ.get("GLYPHSCAN_PROTECTED"):  # checks.py already backed up the state files
    main()
else:
    with protected_state(False):
        main()
