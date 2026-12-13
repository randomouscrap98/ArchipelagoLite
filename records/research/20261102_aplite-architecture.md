# aplite architecture (as of 2026-11-29)

<!-- Migrated from ignore/claude/design/architecture.md on 2026-12-11. Links rewritten; content kept; see the file for later notes. -->

Terminal frontend for Archipelago, living in the `aplite/` package of this fork. Entry: `./aplite.sh` (uv venv,
kivy-free deps) -> `python -m aplite`. Upstream edits are minimal: see [Upstream core hooks](20261102_upstream-core-hooks.md) (the only places merges
can conflict, plus every runtime patch).

## Modules
- `aplite/release.sh` — next v<upstream>-lite.N tag (clean tree, y/N), push, rm dist, build_dist.sh. `aplite --list` lists components.
- `aplite/version.py` — version <upstream>-lite.N from tags `v*-lite.*` (git describe) or `_version.txt` (dist).
- `aplite.sh` — finds uv, makes the py3.13 venv (`APLITE_VENV`, default `.venv-aplite`), installs Archipelago's
  requirements minus kivy (`aplite/requirements.py`) + `aplite/requirements.txt` + every built-in world's
  requirements (per-package fallback), re-syncs when any of those or the script change; sets PYTHONPATH, execs.
- `build_dist.sh` — dist/ AppImage + tar.gz from one AppDir (build/aplite-dist): uv-downloaded glibc python-build-standalone
  3.13, deps cross-installed with `uv pip install --target --python-platform x86_64-manylinux_2_28` (wheels only;
  per-package source fallback for pure-python sdists like mpyq), git-tracked source + Players/Templates/meta.yaml +
  manifest.json, compileall (read-only image), top-level `aplite` = aplite/dist-launcher.sh, AppImage AppRun = link to it, not in the tar.gz (exec line; without a tty and without args it reopens itself ($APPIMAGE or aplite) in a terminal; with args it runs in place for tools:
  $TERMINAL -e, xdg-terminal-exec, x-terminal-emulator -e, then ptyxis/kgx/gnome-terminal/konsole/xfce4/mate/terminator/
  alacritty/kitty/foot/wezterm/xterm; none -> zenity/kdialog/notify-send/xmessage; in a terminal it opened, an error
  exit waits for Enter; APLITE_NO_TERMINAL=1 skips), mksquashfs zstd + static type2
  runtime. Runs on musl (nothing built is executed). Container testing (old Alpine container): mksquashfs via `apk fetch
  -R squashfs-tools` extracted (MKSQUASHFS wrapper with LD_LIBRARY_PATH); couldn't run the glibc python, so tested by
  extracting and running app/ with the container venv from another cwd (cwd on sys.path shadows it), chmod -R a-w, fake
  HOME. The container is Arch/glibc since 2026-11 (mksquashfs not installed; untested whether the bundled python runs).
  AppImage home folder = ~/.local/share/Archipelago, shared with the official Archipelago AppImage.
  tar.gz data folder = the top folder (the aplite script exports APLITE_DATA_DIR=$HERE when $APPIMAGE is unset; aplite/datadir.py),
  so it drops into an official tar.gz folder (`--strip-components=1`). build_dist writes app/aplite/_files.txt (shipped
  files); on the first run (no `.aplite-manifest.json` in the data folder) datadir.migrate moves every other file in
  app/ up (never overwrites; app/worlds/*.apworld -> custom_worlds), and the launcher shows MovedModal (direct launch:
  printed + Enter). Windows zip: same (aplite.exe sets APLITE_DATA_DIR to its folder; build_dist `shipped` for both trees).
  Windows zip (launcher: aplite.exe from aplite/launcher_win.c, zig + icon .rc; aplite/aplite_fallback.cmd, CRLF, for when AV/SmartScreen blocks the exe): same python_tree() with cpython-3.13-windows-x86_64-none + x86_64-pc-windows-msvc wheels (uv's
  python -> python.exe link is absolute: skipped when zipping). aplite.exe: relaunches in Windows Terminal only when
  alone in a fresh console with console stdio (double-click; GetConsoleProcessList), unless WT_SESSION/APLITE_NO_WT;
  otherwise runs in place (tools: exit code, pipes); waits for Enter on an error exit in its own console. Both loops while aplite exits 75
  (APLITE_RELAUNCH), which __main__ uses on win32 instead of os.execve (exec there spawns + exits, racing the shell
  for the console); without APLITE_RELAUNCH it nests via subprocess.call.
- Exit codes between aplite processes: only `aplite.RELAUNCH` (75) and `aplite.QUIT_STATUS` (86), both in
  `aplite/__init__.py` with every parent that acts on them (launcher_win.c / aplite_fallback.cmd keep a literal 75).
  Unifying the four relaunch paths into one Python supervisor was considered and rejected 2026-11-08 (extra Windows
  process, re-testing the exe, for duplication of ~3 lines).
- `__main__.py` — bootstrap order matters: lite requirements swap -> ModuleUpdate -> `Utils.gui_enabled=False` ->
  bytecode cache -> terminal prompts -> (load(): CommonClient/worlds, console_loop patch, fallback, run_in_process,
  extra components). Direct launch vs launcher (`launch_from_launcher`: returns via `os.execve` fresh process).
- `components.py` — THE place for component behavior: `Override` table (run/picker/picked/pauses/returns/supported; supported=False greys out kivy-only ones like APQuest) keyed by
  upstream func or script_name; `runner()` decides how anything runs (func in-process; cli scripts in a child via
  `aplite.script`; client scripts via runpy). Rule: clients quit on exit, everything else returns to the launcher
  (Open Patch returns too); `pauses` = "Press Enter" before returning. `_run_func` joins threads a func started if it
  returned <1s (Minecraft Dig's run_client_threaded), and runs a multiprocessing.Process the func itself starts
  in-process instead (Burnout 3; the child's stdin is /dev/null, so no TUI). "SNIClient" override falls back to bundled app/SNI.
- `nav.py` — AppliteApp base for every app (its run() wraps quiet_terminal, its on_mount binds the theme; also
  quiet_terminal/terminal_handlers, on_app_thread, quit_if_requested(status) for aplite.QUIT_STATUS (86), LAUNCHER_KEY=False hides ctrl+l): ctrl+q = quit aplite, ctrl+l = launcher (hidden in the launcher via
  check_action), ctrl+p palette labelled "Options" (show=False; Footer shows it at the right). register_themes: the
  high-contrast theme + adjusted ansi-dark/ansi-light; custom theme variables aplite-outline (glyphs: unfocused block
  outlines) and aplite-dim (RoleFilter swaps dim for it); patches OptionList's unfocused-highlight color rule. Sets nav.next_step;
  __main__.run() relaunches the launcher if next_step == "launcher" or (come_back and next_step != "quit").
  MasterDetailApp.can_leave = unsaved guard (confirm_twice). nav.Confirm = the one "press again to confirm" (CONFIRM_SECONDS, keyed; editors, APWorld Manager, self-host Games). Client address focus is ctrl+t.
- `launcher.py` — Textual launcher; loads worlds in a thread (`pick(load)`), generic picker flow from Override.
  List rows have no ids (display names can repeat): `listed` holds each row's component; highlight kept by name.
  Cosmetic cache: `Cached` entries from ~/.cache/Archipelago/aplite/launcher.json listed while loading (groups by
  Type *name*: importing worlds.LauncherComponents loads every world); Enter while loading remembers the highlighted
  name and launches it once real components arrive (notice if gone); cache rewritten after each load.
- `tui.py` — client TUI replacing `CommonClient.console_loop` (ctx.ui stays None so kivy code is skipped); owns
  `log_buffer`; tabs (Archipelago/All/per-logger/Hints), status bar, hints table (polled, change-checked),
  autocomplete; `install_fallback` starts the TUI for clients that never call run_cli (civ6). Hints tab (`HintsPane`):
  kvui-style "New hint" box (substring item matches, Enter sends !hint) and Enter on a row opens `HintStatusModal`
  (ctx.update_hint; own unfound items only, server enforces). Log tabs are `SelectableLog` (RichLog + mouse
  selection; Textual only gives Log that): highlight is background-only (screen--selection's rich style is fg = bg),
  spans clamped (lines aren't padded). The state timer calls `poll_state`, which ignores NoMatches during teardown.
- `multislot.py` — Text Client (Multi-Slot): N `SlotContext`s (the Text Client's context, never prompts; refuses
  before Connect when RoomInfo's seed isn't the session's) on one loop in `MultiClientApp`. Each slot's tasks start in
  its own contextvars copy (SLOT), so `MultiLog` (root handler while it runs; replaces log_buffer + terminal handlers)
  tags records from upstream's global loggers. Every socket gets full text; merged view = per-(slot, key) counts vs
  shown counts (key = PrintJSON args via encode, else logger+text). `TABS` maps log tabs to line predicates; `view()`
  returns what a tab shows (tests use it: Textual defers writes to hidden tabs). No password box: slots ask through the shared
  dialog, the answer is stored in the session. With UT installed `SlotContext` is built on `TrackerGameContext` (aplite.manual's trick); `prepare_tracker` runs UT's launch generation once (first Connected) and `tracker.share_generation` copies it + the settings to the other cores; `stop_tracker` cancels UT's GameWatcher; the Tracker tab binds the selected slot's `tracker.Feed`. Sessions = YAML in
  user_path("multisessions") (prefs multisession_dir, multislot_items, multislot_bell). Add slot dialog checks names first (`try_slot`: room
  known -> slot_info names; else connects unlisted in `pending` until Connected / an ended attempt (closed_count) /
  CHECK_TIMEOUT). `BROADCAST_TYPES` tag server-wide PrintJSON as [broadcast] in All slots. Slot pane 30% (min 30,
  max 60); logs min_width=20 and rebuilt on width change. Reuses tui's CommandInput,
  CommandSuggester, HintsPane, HintStatusModal, options_creator.SaveScreen. Test: `scripts/aplite/multislot_check.py`.
- Room password (tui.py): `install_password_prompt` (from __main__._load) wraps CommonContext.server_auth: when a
  password is needed and the ctx has `aplite_ask_password(ctx, wrong)` (set by a running ClientApp / MultiClientApp),
  `PasswordModal` asks instead of the console prompt (`PasswordAsker`: one dialog per app, concurrent askers share
  it). wrong = asked again on the same Endpoint (upstream re-asks after InvalidPassword). Disconnect/Esc -> raises
  `PasswordCancelled` with disconnected_intentionally (no reconnect); wrapped handle_connection_loss logs it in one
  line. Clients with their own server_auth that never call the base one keep their own prompt.
- `tracker.py` — Tracker tab for Universal Tracker (any ctx with tracker_core): list refresh keeps highlight + top line on their entry (find_nearest); stand-ins for UT's duck-typed
  ctx.tracker_page / ctx.tracker_*_label, [color=group] markup -> Rich, FilterInput (Ctrl+F). ctx.ui stays None.
- `manual.py` — aplite's Manual Client, replacing every bundled ManualForArchipelago copy (components override on
  script_name "ManualClient"). Context on UT's TrackerGameContext when installed. Game: .apmanual, else the room's
  Manual_* games (RoomInfo via prepare_data_package; numbered prompt, last used first). Manual tab via the
  ctx.aplite_tabs() hook in tui.py (two Trees by category, search on Ctrl+F through the `.tab-search` class). UT
  blocking (out-of-logic presses, goal) only once UT has reported locations; /send bypasses.
- `client_fixes.py` — machinery for per-world fixes for clients assuming kivy (the FIXES table itself is
  `fixes/fixes.py`: NullUI ctx.ui, GUI-made attrs, on_start, scoped kvui stand-in during one module's import,
  instance-level no-op). `fixes_update.py`: updates between releases, crash notice, "Client fixes" menu
  ([Client fixes updates](20261115_client-fixes-updates.md)). Check: `scripts/aplite/client_fixes_check.py` (needs
  SKIP_REQUIREMENTS_UPDATE=1). Which worlds and why: [World GUI tabs](20261105_world-gui-tabs.md).
- `background.py` — Keep in background (pref `background_spares` 0-3, ctrl+p "Background spares", `background_ui.py`
  modal with measured memory per spare): manager (`python -m aplite.background`, stdlib only) keeps N spare processes
  (`python -m aplite --spare`) loading one at a time; `__main__` calls `try_handoff` before heavy imports, a spare takes
  the open (Windows: AttachConsole to the opener's console; Linux: tty fds over the unix socket + signal forwarding),
  adopts cwd/env/argv, refreshes prefs + glyph mode. Back to the launcher in a spare = exit RELAUNCH (75), the thin
  client asks for the next spare. A spare hands off mid-load (launcher shows its cached list). Stale (custom_worlds,
  worlds/, aplite/*.py, host.yaml changed) -> replaced. Normal open with the pref on + no manager (after reboot) starts
  it after load. Launcher status line: `60 components · 2/3 spares ready` (polled every 2s; `spares not running` =
  pref on, no manager). APLITE_NO_BACKGROUND=1 opts out (smoke, behavior, checks set it: they call load()). Details: [Keep in background](20261107_keep-in-background.md).
- `startup_log.py` — two INFO lines in the aplite log after load(): aplite version + install type (source / Linux
  tar.gz / AppImage / Windows zip) + _speedups (compiled / pyximport build / pure Python); then total, world-import sum, apworld code cache
  hits/compiles, 5 slowest worlds (upstream's WorldSource.time_taken). Ask slow-start reporters for it.
- `source_patches.py` — exact-snippet source patches for zipped apworld modules, applied in bytecode_cache's
  zipimport hook before the digest; a patch turns itself off when its snippet no longer matches exactly once.
  Match the whole block being replaced. Current patches: `PATCHES` (each with its why). Prefer client_fixes'
  runtime stand-ins when a world's GUI calls are spread out (they survive updates); source patches for one block.
- `colors.py` — client color roles (items by flag, players, location, entrance, hint statuses): dark/light defaults =
  Textual's Monokai/Alabaster for upstream's ANSI names, overrides in aplite.yaml `colors`. RoleParser emits marker
  colors, RoleFilter (line filter) resolves them at draw time (ANSI themes: upstream's ANSI name). Also tracker
  (UT STYLES), echo and connected/not connected roles. `client_colors.py`
  — ctrl+p "Client Colors": roles table + sample lines + ColorPicker (Endesga 64 | BLK NX64 grid, arrows in the hex fields pick; dark/light
  hex fields, Default/Cancel/Save), r / R reset.
- `combo.py` — FilterInput: combobox keys for filter+list pairs (launcher, editor side lists, set filter); keys: [Keyboard rules](20261103_keyboard-rules.md).
  keep_scroll(options): call before refilling a list in place (launcher, apworld manager, generate, settings external edit).
- `master_detail.py` — MasterDetailScreen, base for the editors (side list / rows / detail; debounced editor; fitted
  rows; confirm_twice; can_leave). Owns the shared pieces: side_pane/detail_pane/heading/yaml_editor builders, side-list
  filter+open (side_entries/open_side hooks), #int/#str handlers, path editor (#path + #exists, Ctrl+O browse; hooks
  resolved_path/path_note/picks_folder, BROWSE_PREF/MISSING_NOTE/STRIP_TEXT), action_reset (default_of), cycle(). A Screen: full editors run in `EditorApp(screen, title)` (pushes it: a default
  screen's CSS isn't loaded); `closable=True` (self-host settings, pushed over Self-host): Esc on the rows closes
  (unsaved guard). Row keys bind `screen.step/edit`. Screen attribute names can clash (Screen.selections broke
  OptionsScreen.selections -> selection_items). nav.AppliteApp.can_leave asks the topmost screen with can_leave. `options_creator.py` (YAMLs; load/save keeps unrelated content) and `settings_editor.py`
  (host.yaml via upstream Group.update + Settings.save, keeps comments).
- `docs_reader.py` — Documentation launcher entry (Override.screen: pushed over the launcher, no relaunch; Esc closes): MarkdownViewer on docs/aplite/README.md (Utils.local_path, ships in
  every build); Viewer subclass routes link clicks (web -> desktop.open_link, .md -> in-reader); Ctrl+O LinksModal
  (keyboard access: Markdown links are mouse-only), Backspace back, Ctrl+T contents. End-user docs live in docs/aplite/.
- `generate_gui.py` — Generate Seed (launcher name; was Generate GUI; upstream Generate = "Generate (old)" via components.RENAMED): tree + YAML list + log; Generate.py child in a modal; file prompts relayed; meta_plan() decides the meta file once (a picked `meta_description` YAML, else host_meta(): host.yaml meta_file_path resolved against the real player folder); the modal copies it in as `meta.yaml`; `--meta_file_path` always passed; `#meta` line shows which (update_meta)
  over its pipes (prompts.RELAY_ENV). Default screen CSS must live on the App.
- `apworld_manager.py` — Textual UI for the optional APWorld Manager apworld (override on its launch_client), see [APWorld Manager](20261106_apworld-manager.md).
- `webhost.py` — Host on Archipelago: POST output zip to <webhost_url>/uploads (requests), success = redirect to
  /seed/<id> (opened, user clicks Create New Room so their browser owns the room), errors = flashed user-message.
  UploadModal shared with Generate GUI (button after a successful generate); launcher entry picks from output/.
- `web_options.py` — upstream's real options pages via a stand-in `WebHostLib` package (flask only), served in a
  Textual screen.
- `selfhost/` — Self-host (upstream's WebHost, our games only): `__init__.py` (config.yaml, server.json pid/status,
  start detached (new session / DETACHED_PROCESS) + stop (SIGTERM; server SIGINTs its hosters so rooms save); games
  kept in one DB (data/ap.db3) forever, games/<room>.json info each, active.json = hosted ones (<= room_count, ports
  game_port..+room_count-1, no random fallback); activate (clears a pending /exit, wakes) / deactivate (/exit if
  running) / delete (sqlite rows + log + info); sqlite access for state/wake/commands/timeouts; load_game = child
  `server load` into the DB (server may run), prints `room: <id>`), `server.py` (`serve` / `load FILE`, cwd data/;
  see core-hooks.md), `app.py` (TUI: server bar, buttons, Tabs per active game (shown when >1; rebuilt async,
  numbered), room text + owner link, console tail + command Input; GamesScreen (activate/deactivate/delete,
  Delete twice), SettingsScreen = MasterDetailScreen + ModalScreen; work in a thread with `busy`; 1s poll). New game
  activates if a room is free and starts a stopped server. Generate modal "Host here" pushes SelfHostScreen. Root:
  APLITE_SELFHOST_DIR > user_path("selfhost"). Spawned hosters import server.py: keep its top level free of worlds.
- `file_picker.py` — FilePicker screen + FileBrowser (FolderLabel + FilteredTree in one .tree-box, over PathInput;
  posts Opened; FilteredTree posts FolderChanged, PathInput posts Dropped) shared with Generate GUI; tree hides its
  root ("..": top line), Enter opens a folder, Space expands; start_folder(pref, default, start).
- `site_pages.py` — page(title, body) wrapper template + to_official_site() redirect, for Web Options and self-host pages.
- `pick_file.py`: prompts.py's full-screen FilePicker as a child process (`python -m aplite.pick_file OUT TITLE
  file|folder SUGGEST SUFFIX...`, result in OUT). Child because callers block synchronously, often on the client's
  event-loop thread, and Textual can't run off the main thread (signal handlers). Plain input() prompt = fallback.
  Smoke cancels it via PICKER_MARKER "Show all files" + Escape.
- `spinner.py` — rainbow `- + * +` Spinner widget (animates only while shown) + `frame(n)` for text rows (APWorld
  Manager install row); used by launcher, Generate modal, upload modal, self-host server line.
- `glyphs.py` — console-safe glyphs, fancy/simple modes (APLITE_GLYPHS > pref "glyphs" > auto), patches Textual on
  import of nav; ctrl+p "Glyphs: switch to ..." (AppliteApp.get_system_commands). Coverage data: [Console glyphs](20261103_console-glyphs.md).
- `file_picker.py` (+ `patch_picker.py`), `prompts.py` (terminal replacement for Utils file dialogs; suspends the
  client TUI), `bytecode_cache.py` (zipimport code cache for .apworlds: one file for all, apworld-code.bin, keyed by apworld
  path + the zip directory's CRC32+size so hits skip decompression; flush() after load, before relaunch, atexit), `prefs.py` (aplite.yaml; holds only what was saved, defaults come from DEFAULTS),
  `desktop.py` (quiet xdg-open; open_link notifies when there's no browser), `script.py` (child runner for Generate/Host; `--gui` for the tkinter Adjusters: no terminal prompts), `__init__.py` (REPO, child_env (sets
  SKIP_REQUIREMENTS_UPDATE for every child/relaunch), wait_for_enter).

## Key facts / gotchas learned
- aplite runs Python optimized (PYTHONOPTIMIZE=1, set by aplite.sh, dist-launcher.sh, aplite.exe, aplite_fallback.cmd;
  APLITE_DEBUG=1 skips it), like official builds (setup.py cx_Freeze optimize=1). Unoptimized is Archipelago's
  developer mode: `if __debug__` turns failed accessibility checks (BaseClasses.fulfills_accessibility) and
  Utils.deprecate into exceptions. Found via a SADX expert_dc_logic YAML (2026-11-15). Dist precompiles with
  compileall -o 1; bytecode_cache keys on sys.flags.optimize; behavior.py/checks.py re-exec with -O.
- Buttons (standard, 2026-11-15): screen rows use `nav.ButtonRow` (style from `nav.ROW_BUTTONS_COMPACT`), left-aligned, main action
  first and the only `primary`, `error` for destructive/cancelling, no keys in labels (footer shows them). Dialogs that
  ask for a decision use `nav.DialogButtons` (full-height, right-aligned, confirming action last). Inline bars (client
  connect bar, self-host room bar) keep their own compact buttons.
- pyximport building `_speedups` (when no compiled module: now built by aplite/build_speedups.sh) resets the root logger to WARNING via
  setuptools -> load() restores the level after `import CommonClient`; smoke's connected check runs /help to catch it.
- Upstream CommonContext.shutdown awaits server_task before answering input_requests: deadlock on quit at a slot/
  password prompt -> tui._release_input_requests (close socket, answer None until server_task ends, 5s cap).
- `aplite/pack_worlds.py` (build_dist): core world folders -> .apworld like setup.py (non_apworlds parsed from
  setup.py stay folders), source not .pyc; game name from archipelago.json or an AST `game = "..."` (none found ->
  stays a folder: shapez). 70 packed. Same load time on Linux, ~1000 fewer file opens + ~385 fewer listdirs (Windows).
  Zipped core worlds load in the apworld phase, so a newer user .apworld wins as in official builds.
- `aplite/build_speedups.sh` compiles `_speedups` with Cython + zig via uvx (pinned; no system compiler):
  build_dist for linux-gnu.2.17 (.so) and windows-gnu (.pyd vs python313.lib), aplite.sh on dependency sync (native,
  `.pyx` in the stamp; failure only warns). Saves ~0.15s/start; the .pyx still ships (pyximport fallback).
- build_dist (Windows) puts the msvc-runtime wheel's VC++ DLLs (msvcp140*, concrt140, ...; pinned URL + sha256, cache
  build/vcrt-dl) next to python.exe: fresh Windows lacks them (dolphin_memory_engine failed). Upstream's installer
  runs vc_redist.x64.exe instead.
- build_dist bundles SNI (SNI_VERSION pinned like upstream setup.py; cache build/sni-dl). SNI binary needs glibc:
  couldn't run in the old musl container (stand-in SNI/sni script); untested on the Arch container.
- Debug hangs in pty tests: PYTHONPATH=<dir with sitecustomize.py> registering SIGUSR1 faulthandler / SIGUSR2
  asyncio task dump; signal by scanning /proc cmdlines (pkill -f also matches the Bash tool's own shell).
- multiprocessing closes child stdin -> components must run in-process (core hook `run_in_process`).
- Generate.py refuses to run if worlds are already loaded -> cli scripts run in a child process.
- issubclass on Option classes is ABC-slow (~2.8ms first call) -> options_creator.kind() uses the MRO.
- .apworld code is recompiled every start (no .pyc in zips) -> bytecode cache (4.1s -> 2.45s world load with 32 apworlds); 2026-11-07 one file per apworld instead of per
  module (1234 -> 39 files; many small files are slow on Windows/AV) and no decompression: 2.52 -> 2.24s here.
- Importing NetUtils costs ~150ms -> keep it off the launcher's startup path.
- Textual: alt+digit unreliable (ESC 3 = pound key); OptionList wraps prompts (rows fitted by hand); DirectoryTree
  `..` needs the private `_directory_content` override; Input.Submitted bubbles to the App (event.stop()).
- uv's Pythons use libedit readline ("bind ^I rl_complete").
- settings: normal getattr on a missing required path PROMPTS; read raw values; Settings has atexit autosave.

## Testing (container)
- Setup after reset: `scripts/aplite/setup-env.sh`; always `APLITE_VENV=<repo>/ignore/.venv-aplite-container`
  (never touch `.venv-aplite`, the user's host venv). Container: Arch (glibc, bash, cc, pacman) since 2026-11; was Alpine/musl before, so older notes saying musl/apk are stale.
- `scripts/aplite/behavior.py` (headless pilot, aplite venv, ~50s, 170+ checks; review-4 baseline): self-host settings, host.yaml
  path/int/enum editing, side lists, FilePicker + Generate trees, colors/hints/tracker/Client Colors/glyph switch,
  game pickers, selfhost helpers, prompt relay (+ Generate modal), web pages, launcher cache. Run after UI changes.
- `scripts/aplite/smoke.py` (pty black-box suite incl. picker child exit codes, parallel, ~20s; SMOKE_JOBS; run after changes/upstream
  merges). `scripts/aplite/checks.py` (in-process, aplite venv python, ~67s; groups options/editors/settings/glyphs, --game, --jobs):
  every Options Creator value saved+loaded with its real code (player_yaml/loaded_values) and rolled by upstream
  roll_settings; every option editor built headlessly per value; host.yaml editor: every setting editor, unedited save
  byte-identical to upstream's save, one edit per kind round-trips, no prompts. Includes custom apworlds (loaded, never
  moved); workers forked after one world load. Run after upstream merges, Textual bumps, editor changes. Both share
  `scripts/aplite/harness.py` (Results with expected-failure table, protected_state backups/aside). Never run smoke and checks at the
  same time (shared aside folder). `scripts/aplite/keys_check.py`: headless keyboard-rule test (ad-hoc). Mutation-tested once, `scripts/aplite/tui-test.sh` (ad-hoc), `scripts/aplite/ptydrive.py` (pty +
  pyte driver), `worldcheck.py` (apworld load report), `timing.py` (startup), `bgtest.py` (keep in background end to end, Linux: starts its own manager, aplite.yaml untouched).
  Headless editor tests were ad-hoc
  scratchpad scripts (Textual run_test pilot).
- The repo is the user's real install: back up/restore `host.yaml`, `_persistent_storage.yaml`, `aplite.yaml`,
  `Players/Templates` around tests (smoke does the first three). User apworlds in `custom_worlds/` (32, user
  authorized loading them); scripts park them in `ignore/smoke/aside`, never delete.
- The container's /tmp is the host's /tmp (scratchpad lives there): files I create there are owned by the
  container uid and block the host user (stale /tmp/aplite-requirements.txt broke the user's AppImage). Never use fixed
  /tmp names in aplite code; keep test files in the scratchpad.
- Never `pkill -f`/grep-kill patterns that appear in your own command line (killed the shell twice).
- Tests that open file pickers write `prompt_dir`/`options_dir` into `aplite.yaml` (the user HAS one now: options_dir +
  theme): run anything outside smoke/checks inside a backup/restore (once wrote prompt_dir=/etc; restored).
- Editor widget handlers use master_detail.editor_event (drops events from widgets a rebuild removed, and events
  while _editor_lock is held: Select.Changed on mount arrives mid-build, before its siblings exist); editor builds
  hold _editor_lock. Timer callbacks run in the timer's task, so the screen handles messages during a build.
- Picker drag and drop = bracketed paste only (dropped_path); terminals that *type* the path (xfce4-terminal) aren't
  supported (user chose not to). PathInput Tab: common prefix, then cycles matches. Launcher has a fixed #status line.
- Prompt/client SIGINT: prompts swap in default_int_handler so Ctrl+C cancels only the prompt (asyncio.run's handler
  would cancel the client). Ctrl+Q in the prompt picker child -> exit aplite.QUIT_STATUS (86) -> full quit.
- Textual OptionList caches row heights and only clears them on Resize (not when the scrollbar appears) -> launcher list keeps overflow-y: scroll so wrapped rows keep their lines.
- Textual OptionList ignores Rich Text no_wrap/overflow; use CSS text-wrap: nowrap + text-overflow: ellipsis on the list.
- Textual OptionList defaults to max-height 100% of its parent: under a sibling (filter Input) give it height: 1fr or its last rows hide.
- Textual spins at 100% CPU on stdin EOF (closed terminal, SIGHUP ignored): nav.AppliteApp.check_terminal + SIGHUP reset in __main__. pty.fork master fds are inheritable (ptydrive marks them).
- Gotcha: Utils.persistent_store caches the value object; always pass a copy of mutable values (favorites bug 2026-11-04).
