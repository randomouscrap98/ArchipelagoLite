"""Client fixes updates (aplite/fixes_update.py, aplite/client_fixes.py loading): no network, no user folder.
Downloads are faked, the installed copy goes to a temp dir. Usage (from repo root):
SKIP_REQUIREMENTS_UPDATE=1 PYTHONPATH=. <aplite venv python> scripts/aplite/fixes_update_check.py"""
import asyncio, logging, os, subprocess, sys, tempfile, types
sys.modules.setdefault("dolphin_memory_engine", types.ModuleType("dolphin_memory_engine"))  # not installable here
import CommonClient  # loads worlds
from aplite import client_fixes, fixes_update

ok = True
def check(label, cond):
    global ok; ok &= bool(cond); print("ok  " if cond else "FAIL", label)

temp = tempfile.mkdtemp(prefix="aplite-fixes-check-", dir=os.environ.get("TMPDIR"))  # run with TMPDIR=<scratchpad>
installed = os.path.join(temp, client_fixes.INSTALLED_NAME)
client_fixes.installed_path = lambda: installed
fixes_update.packaged = lambda: True
bundled = client_fixes.read_text(client_fixes.BUNDLED)
remote = {"text": bundled}
fixes_update.fetch = lambda: remote["text"]

def with_line(source, line="2099-01-01 test"):
    return source.replace("LOG = [\n", f"LOG = [\n    {line!r},\n", 1)

# reading the bundled file without running it
log = client_fixes.read_log(bundled)
entries = client_fixes.read_entries(bundled)
check("bundled LOG read", len(log) >= 2)
check("bundled entries read (4 games)", {"Warioworld", "Luigi's Mansion", "Donkey Kong Country", "Banjo-Tooie"} <= set(entries))
check("BT versions read", entries["Banjo-Tooie"].versions == ("4.13.1",))
check("installed BT is 4.13.1", client_fixes.world_version("Banjo-Tooie") == "4.13.1")
check("applies: listed version", client_fixes.applies(("4.13.1",), "Banjo-Tooie"))
check("applies: other version", not client_fixes.applies(("4.12.0",), "Banjo-Tooie"))
check("applies: no versions = all", client_fixes.applies((), "Banjo-Tooie"))

# install() loads the bundled file
client_fixes.install()
check("install loaded bundled fixes", set(entries) == set(client_fixes.FIXES))
from aplite import source_patches
patches = client_fixes.read_patches(bundled)
check("source patches loaded from fixes.py", len(source_patches.PATCHES) == len(patches) >= 5)
check("patch entries read", {"osu/Items.py", "burnout3/B3Client.py"} <= {p.why for p in patches})
check("LOG pre-populated (10 entries)", len(log) >= 10)

# version gating in apply
from worlds.banjo_tooie import BTClient
started = []
async def fake_patch_and_run(show_path): started.append(show_path)
BTClient.patch_and_run = fake_patch_and_run
async def gated():
    real = client_fixes.world_version
    client_fixes.world_version = lambda game: "9.9.9"
    try:
        bt = BTClient.BanjoTooieContext(None, None)
        await asyncio.sleep(0); await asyncio.sleep(0)
        check("other BT version: fix still applies (tab_items stand-in)", hasattr(bt, "tab_items"))
        check("other BT version: patch_and_run still started", started == [True])
    finally:
        client_fixes.world_version = real
asyncio.run(gated())

# crash -> game
try:
    BTClient.BanjoTooieItemTracker(types.SimpleNamespace(items_received=[], item_names=None))
except AttributeError as e:
    tb = e.__traceback__
check("game_for_traceback: BT crash", client_fixes.game_for_traceback(tb) == "Banjo-Tooie")
try:
    {}["x"]
except KeyError as e:
    check("game_for_traceback: non-world crash", client_fixes.game_for_traceback(e.__traceback__) is None)

# notice
remote["text"] = bundled
check("notice: same file -> none", fixes_update.notice_for("Banjo-Tooie") is None)
remote["text"] = with_line(bundled)
check("notice: newer but same BT fix -> none", fixes_update.notice_for("Banjo-Tooie") is None)
changed = with_line(bundled).replace('null_attrs=("tab_items",)', 'null_attrs=("tab_items", "x")')
remote["text"] = changed
message = fixes_update.notice_for("Banjo-Tooie")
check("notice: changed BT fix -> message", message and "Client fixes" in message)
remote["text"] = changed.replace('versions=("4.13.1",)', 'versions=("4.14.0",)')
check("notice: fix for another version -> none", fixes_update.notice_for("Banjo-Tooie") is None)
remote["text"] = with_line(bundled).replace('FIXES = {\n', 'FIXES = {\n    "Blasphemous": Fix("new"),\n', 1)
check("notice: new game fix", fixes_update.notice_for("Blasphemous") is not None)
check("notice: unrelated game -> none", fixes_update.notice_for("Banjo-Tooie") is None)
new_patch = with_line(bundled).replace("PATCHES = [\n", 'PATCHES = [\n    Patch("banjo_tooie/BTClient.py", "test", old="a", new="b"),\n', 1)
remote["text"] = new_patch
check("notice: new source patch for the game -> message", fixes_update.notice_for("Banjo-Tooie") is not None)
check("notice: new source patch for another game -> none", fixes_update.notice_for("Warioworld") is None)
remote["text"] = new_patch.replace('new="b")', 'new="b", versions=("1.0.0",))')
check("notice: source patch for another version -> none", fixes_update.notice_for("Banjo-Tooie") is None)
fixes_update.packaged = lambda: False
remote["text"] = changed
check("notice (source checkout): says git pull", "git pull" in fixes_update.notice_for("Banjo-Tooie"))
fixes_update.packaged = lambda: True

# on_error: a logged BT exception inside the loop logs the notice to Client, once
async def logged():
    records = []
    handler = logging.Handler(); handler.emit = records.append
    logging.getLogger("Client").addHandler(handler)
    logging.getLogger("Client").setLevel(logging.INFO)  # the app's root is INFO; here it's WARNING
    remote["text"] = changed
    fixes_update._checked.clear()
    record = logging.LogRecord("Client", logging.ERROR, __file__, 1, "boom", None, (AttributeError, None, tb))
    fixes_update.on_error(record); fixes_update.on_error(record)
    for _ in range(50):
        await asyncio.sleep(0.02)
        if records: break
    await asyncio.sleep(0.1)
    logging.getLogger("Client").removeHandler(handler)
    check("on_error: notice logged once", len(records) == 1 and "Banjo-Tooie" in records[0].getMessage())
asyncio.run(logged())

# install / active_path / uninstall
try:
    fixes_update.install(bundled); check("install: same as bundled refused", False)
except ValueError:
    check("install: same as bundled refused", True)
broken = with_line(bundled).replace('Fix("new")', '').replace('null_ui=True),\n', 'null_ui=True, unknown_field=1),\n', 1)
try:
    fixes_update.install(broken); check("install: file that doesn't load refused", False)
except ValueError as e:
    check("install: file that doesn't load refused", "doesn't load" in str(e) and not os.path.exists(installed))
check("install: no temp files left", os.listdir(temp) == [])
fixes_update.install(changed)
check("install: written", os.path.isfile(installed))
check("active_path: installed (longer LOG)", client_fixes.active_path() == installed)
check("load_file: installed loads", "tab_items" in str(client_fixes.load_file(installed)[0]["Banjo-Tooie"].null_attrs))
check("uninstall", fixes_update.uninstall() and not os.path.exists(installed))
with open(installed, "w") as f:
    f.write(bundled)  # as if a release now bundles what was downloaded
check("active_path: bundled when not longer", client_fixes.active_path() == client_fixes.BUNDLED)
check("active_path: stale download deleted", not os.path.exists(installed))
with open(installed, "w") as f:
    f.write(broken)
real_bundled_loader = client_fixes.load_file
fixes = client_fixes._load_active()[0]
check("installed copy that doesn't load: bundled fixes used", set(fixes) == set(entries))
os.remove(installed)

# check.sh logic, with git show faked
real_run = subprocess.run
def fake_run(shown_text):
    def run(cmd, **kw):
        if cmd[:3] == ["git", "-C", cmd[2]] and "show" in cmd:
            return types.SimpleNamespace(returncode=0, stdout=shown_text)
        return real_run(cmd, **kw)
    return run
cases = [("unchanged", bundled, 0), ("changed, LOG grew", bundled.replace("LOG = [\n", "LOG = [\n", 1), 0)]
subprocess.run = fake_run(bundled)
check("check: unchanged passes", client_fixes._check(["x"]) == 0)
subprocess.run = fake_run(bundled.replace("Fix(", "Fix( ", 1))  # differs, same LOG
check("check: changed without LOG line fails", client_fixes._check(["x"]) == 1)
lines = bundled.split("LOG = [\n", 1)
shorter = lines[0] + "LOG = [\n" + lines[1].split("\n", 1)[1]  # one LOG line fewer
subprocess.run = fake_run(shorter)
check("check: changed with a new LOG line passes", client_fixes._check(["x"]) == 0)
subprocess.run = real_run

os.rmdir(temp)
print("ALL OK" if ok else "FAILED")
