"""APWorld Manager rows against the live index (network; installs stubbed, never written): table counts, beta rows,
synthetic Crossword/Witness/Aquaria rows (older-release [!], beta update, restart-pending), details, version picker.
Usage (repo root): SKIP_REQUIREMENTS_UPDATE=1 PYTHONPATH=. <aplite venv python> scripts/aplite/apworld_manager_check.py"""
import asyncio, os, sys, re, tempfile, urllib.request
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), REPO]; os.chdir(REPO)
os.environ["SKIP_REQUIREMENTS_UPDATE"] = "1"
from harness import protected_state
S = tempfile.mkdtemp(prefix="apwm-check-")
import atexit, shutil; atexit.register(shutil.rmtree, S, True)
os.makedirs(S + "/dl")
urllib.request.urlretrieve("https://github.com/jm771/apworld_crossword/releases/download/v0.1.6/crossword.apworld",
                           S + "/dl/apworld_crossword-crossword.apworld")  # Crossword "0.0.0.post2", the installed file

async def main():
    import logging, warnings; logging.disable(logging.CRITICAL); warnings.simplefilter("ignore")
    import settings; settings.skip_autosave = True
    import aplite.__main__ as m; m.load()
    from aplite.apworld_manager import ManagerApp, VersionPicker, remotes
    from textual.widgets import Static, OptionList
    app = ManagerApp(); mgr = app.manager
    installs = []
    mgr.install_world = lambda world: installs.append((world["id"], world["latest_version"].world_version))
    async with app.run_test(size=(170, 50)) as pilot:
        for _ in range(120):
            await pilot.pause(0.5)
            if app.worlds: break
        st = mgr.SortStages
        print("rows", len(app.worlds), "updates", sum(w["sort"] == st.UPDATE_AVAILABLE for w in app.worlds))
        betas = [w["title"] for w in app.worlds if "beta" in w["install_text"]]
        print("beta rows", len(betas), betas[:8])
        for w in app.worlds:
            if w["sort"] == st.UPDATE_AVAILABLE: print("  update:", w["title"], w["installed_version"], "->", w["latest_version"].world_version, "| older" if app.older_release(w) else "")
        def synth(wid, title, installed, latest, file=None, sort=st.UPDATE_AVAILABLE):
            listed = remotes(mgr, wid)
            return {"title": title, "id": wid, "installed": True, "installed_version": installed, "file": file,
                    "sort": sort, "install_text": "Update", "description": "Update available", "manifest": {},
                    "latest_version": listed[latest], "remotes": listed}
        cw = synth("crossword", "Crossword", "0.0.0.post2", "0.1.0", S + "/dl/apworld_crossword-crossword.apworld")
        wt = synth("witness", "The Witness", "9.0.1", "10b0")
        aq = synth("aquaria", "Aquaria", "1.5.2", "1.5.2.post7")
        for w in (cw, wt, aq):
            app.pick_latest(w, remotes(mgr, w["id"]))
            print("synth", w["title"], "|", w["install_text"], "|", w["description"], "| sort", w["sort"], "| older", app.older_release(w))
        app.worlds = [cw, wt, aq] + app.worlds
        app.pending["aquaria"] = "1.5.2.post7"; aq["install_text"] = "Installed 1.5.2.post7, restart to load"
        app.fill(); await pilot.pause(0.3)
        ol = app.query_one("#worlds", OptionList)
        for i in range(3):
            ol.highlighted = i; await pilot.pause(0.2)
            print("ROW", ol.get_option_at_index(i).prompt)
            print("  heading:", app.query_one("#heading", Static).content)
            print("  note:", app.query_one("#repo-note", Static).content)
        ol.highlighted = 0; await pilot.pause(0.1)
        await pilot.press("ctrl+y"); await pilot.pause(0.5)
        scr = app.screen
        print("picker:", type(scr).__name__)
        pol = scr.query_one(OptionList)
        for i in range(pol.option_count): print("  ", pol.get_option_at_index(i).prompt)
        await pilot.press("escape"); await pilot.pause(0.2)
        await pilot.press("enter"); await pilot.pause(0.1)
        ol.highlighted = 2; await pilot.pause(0.1); await pilot.press("enter"); await pilot.pause(0.2)
        print("status after Enter on pending:", app.query_one("#status", Static).content)
        print("stubbed installs:", installs)

with protected_state(False):
    asyncio.run(main())
