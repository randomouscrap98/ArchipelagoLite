# TUI frontend viability (2026-11-02)

<!-- Migrated from ignore/claude/research/tui-viability.md on 2026-12-11. Links rewritten; content kept; see the file for later notes. -->

- CommonClient already supports headless: `--nogui` (Utils.gui_enabled, Utils.py:1006), stdin loop `console_loop` (CommonClient.py:1167).
- UI attached via `CommonContext.make_gui()` -> kvui.GameManager, `run_gui()` (CommonClient.py:819-840). `ctx.ui` is optional.
- Launcher: components in worlds/LauncherComponents.py; `Launcher.py <component name> args` runs directly. Components registered during `import worlds`.
- Coupling: 24 files import kvui, 23 touch ctx.ui/self.ui, 6 override make_gui.
- Measured (py3.14 scratch venv, ModuleUpdate stubbed): `import worlds` 3.2s cold / 0.8s warm (74 worlds, 8 failed due to missing deps). Utils+NetUtils 0.07s. Kivy import NOT measured.
- System python is 3.14; repo requires 3.12-3.13 (ModuleUpdate.py:15). No uv/pyenv installed.

## Case study: melee.apworld 2.0.1 (PinkSwitch) — typical custom-apworld client
- Component func -> `launch_subprocess(launch, ...)` (multiprocessing). multiprocessing closes child stdin (process.py `_close_stdin`), so a TUI cannot run in the child -> must run in-process. Melee binds `launch_subprocess` by name at import, so the fix must be inside LauncherComponents.launch_subprocess itself (flag), not monkeypatching.
- `launch(connect=None, password=None)`: no argparse; positional args only. Relies on `gui_enabled` (sys.argv "--nogui").
- Direct kivy use: `ctx.ui.connect_layout.add_widget(kvui Label)`, guarded by `if ctx.ui:`. => TUI should NOT occupy ctx.ui; keep ctx.ui None so guarded kivy code is skipped, and route core's few ctx.ui calls (CommonClient.py:511,568,613,634) to a separate hook.
- Extra dep: dolphin_memory_engine (apworld deps not bundled).

## Custom-window survey (2026-11-02)
- KEY: 17 clients override `run_gui` entirely (old pattern, build own GameManager) -> hooking CommonContext.run_gui misses them.
  Better hook: terminal mode forces gui_enabled=False (set Utils.gui_enabled before CommonClient import) and replaces `console_loop` with the Textual app (run_cli and direct console_loop callers both go through it). ctx.ui stays None.
  Civ6 calls neither run_cli nor console_loop -> no input in TUI (edge case).
- Title/extra log tabs only (`logging_pairs`/`base_title`): tww, gl, bizhawk, melee, kh1, kh2, ladx, civ6, ahit, factorio, ChecksFinder, Adventure, MMBN3, OoT, SNI, Undertale, Zelda1.
- Real custom widgets (lost in TUI, all guarded by `if ui` unless noted): sc2 (mission tracker), wargroove (tracker), zillion (map), jak&daxter (log panels; `_markup_panels` unguarded? check), marioland2/mm2/mm3/factorio (EnergyLink label), melee (trophy label), messenger (kvui ButtonsPrompt setup popup).
- Unsupported: apquest (game rendered in Kivy; raises without gui).
- Timings py3.13 venv: textual import 0.28s cold / 0.11s warm; `import worlds` 3.16s / 0.87s.
- Env (at the time; Arch/glibc since 2026-11): container was musl (Alpine), no bash, no cc -> kivy excluded. Setup: scripts/aplite/setup-env.sh (uv, py3.13, ignore/venv).
