# Archipelago Lite initial terminal frontend

<!-- Migrated from ignore/claude/changelog and history.md on 2026-12-11. Links rewritten; content kept as a historical record. -->

**Date:** 2026-11-02  
**Status:** complete


## Summary

Initial delivery: TUI, launcher, packaging and the first client support.

## Work log

The entries below are the dated work-log records from the retired notes wiki. The complete raw log is [Pre-records history](../research/20261102_pre-records-history.md).

### 2026-11-02

- Researched viability of a terminal (TUI) frontend for clients, then launcher. Notes: [research/20261102_tui-viability.md](../research/20261102_tui-viability.md). Awaiting decisions on plan.

- Analyzed melee.apworld client: plan changes (TUI in-process, keep ctx.ui None). See research note.

- Chose Textual. Installed uv + py3.13 venv via scripts/aplite/setup-env.sh (kivy excluded: musl, no cc). Surveyed custom-window clients; hook point moved to console_loop (see research).

- Decided: hybrid (aplite/ package + minimal core hooks), in-process launcher->client handoff, quit on client exit. Plan recorded.

- Packaging approach decided: uv-from-source primary, python-appimage secondary, ModuleUpdate wrapper; added to plan.

- Built first slice: aplite/ (__main__.py entry, tui.py Textual console_loop replacement) + launch_subprocess hook. See [research/20261102_upstream-core-hooks.md](../research/20261102_upstream-core-hooks.md).
  - Tested via scripts/aplite/ptydrive.py (pty + pyte) against local MultiServer (2x ChecksFinder): Text Client connect/help/hint/chat/history/quit OK; KH1 (old run_gui override + slot-name input) OK; Civ6 runs in-process but no TUI (never calls console_loop, known edge case).
  - aplite passes args after target straight through (no `--`), rewrites sys.argv, drops args for zero-arg component funcs.
  - Melee test blocked by permission classifier (running downloaded apworld code); needs user approval or user-side test. dolphin-memory-engine unbuildable on musl.
  - setup-env.sh now installs world requirements (per-package fallback) + requests (undeclared upstream dep of ffmq/messenger/osrs/sm).

- Added aplite.sh (packaging tier 1): finds uv (prints install cmd if missing), py3.13 venv at .venv-aplite, kivy-free deps + world reqs (per-package fallback) re-synced when requirements/script cksum changes, sets SKIP_REQUIREMENTS_UPDATE, execs python -m aplite. `--sync` forces reinstall. Named .sh because `aplite` collides with aplite/ dir. Fresh install 7.5s (warm uv cache), later launches 1.6s. setup-env.sh now just installs uv + `aplite.sh --sync`; ignore/venv removed.

- aplite.sh: APLITE_VENV override. Container venv now ignore/.venv-aplite-container (host and container were clobbering .venv-aplite: python symlinks are per-machine).

- Fallback TUI for clients that never call run_cli/console_loop (civ6): CommonContext.__init__ wrapper starts app after 1s. Tested civ6 + text client OK.

- Client support survey: 20 CommonContext client programs + Text Client already got the TUI (BizHawk covers 11 games, SNI 9); civ6 was the only built-in without input. apquest unsupported (kivy game). User confirmed melee works on host.

- Melee lives in custom_worlds/ (user-requested); move aside during my test runs (classifier blocked running it).

- Preferences: aplite/prefs.py, single aplite.yaml at Utils.user_path (next to host.yaml); get/set API, defaults dict. Theme loaded on mount, saved via theme_changed_signal. Tested (palette change -> file -> reload). aplite.yaml not in upstream .gitignore (shows untracked; user's call).

- ptydrive: all ctrl+letter keys. Don't `pkill -f` patterns that match my own shell command (killed my shell, exit 144).

- Interface polish: tabs (Archipelago = Client+StreamLog loggers, All, auto tab per other top-level logger e.g. SNES/JakClient, Hints), status bar (connection/slot/game/hint points), hints DataTable (change-checked every 0.5s, keeps cursor/scroll, kvui status names/colors/sort), Textual inline Suggester (Tab/→ accepts). Tab keys ctrl+n/ctrl+b (alt+digit unreliable: Textual reads ESC 3 as pound key). No kivy shim (15/20 logging_pairs are just the standard tab).

- BUG FOUND+FIXED: script-based components (OoT, Zelda1, ChecksFinder, Zillion, MMBN3, Adventure, SNI, Undertale; Generate/Host) were launched by Launcher as new processes without aplite patches (tried kivy). aplite now runs them in-process via runpy; GUI-only tools (Options Creator, adjusters) exit with a message. Earlier "all clients work" claim was wrong until this fix.

- .gitignore: added /aplite.yaml (user-approved upstream edit).

- Test helper scripts/aplite/tui-test.sh: moves custom_worlds apworlds aside (trap restore), optional GAME server w/ free hints (deletes .apsave, which overrides server options), kills server by pid. Use it; never grep/pkill by patterns that appear in my own command line.

- Tested: Text Client (hints, autocomplete, tabs), SNI (SNES tab; fails later only because SNI not installed), Undertale, Civ6, Jak (JakClient tab). ChecksFinder errors on game path detection (environmental, same upstream).

- Terminal launcher (aplite/launcher.py): `./aplite.sh` with no args. Search (name+description), ↑/↓, Enter launches, ctrl+f favorite; groups Favorites/Clients/Tools/Adjusters/Misc; non-runnable greyed "(needs full GUI)"; favorites shared with kivy launcher via Utils.persistent_store("launcher","favorites"). Handoff: app.exit(component) then __main__.run() in-process. archipelago:// : 0 matching clients -> Text Client, 1 -> it, more -> launcher filtered to them + Text Client. Theme helper prefs.bind_theme shared by both apps. Stream log handlers detached while launcher shows.
  - Tested: search, favorites (file restored after), multi-line descriptions flattened, launcher -> Text Client handoff exit 0. archipelago:// picker path not tested.
  - Test note: _persistent_storage.yaml in repo root is shared with user; back up/restore around tests.

- User verified on host: colors OK, launcher OK, direct launch OK, Options Creator refuses (expected).

- Smoke test: scripts/aplite/smoke.py (self-bootstraps ignore/.venv-smoke with pyte; generates ignore/smoke/game; moves custom_worlds apworlds aside + backs up _persistent_storage.yaml/host.yaml/aplite.yaml, always restores). Checks launcher handoff, connected Text Client (status bar, hint autocomplete, Hints tab), and every runnable client opens TUI + quits on ctrl+q. `smoke.py <filter>` runs matching clients only. Failure screens -> ignore/smoke/last/. ptydrive.py refactored into importable Term class.
  - Result: 18 ok, 6 xfail (APQuest kivy; ChecksFinder/Wargroove path detect; MMBN3 ROM / Factorio exe need file dialog; TWW dme), 0 unexpected, ~64s.
  - Found: missing required files (ROMs, exes) are asked for via settings Path.browse -> kdialog/zenity/tkinter file dialog; none in container. KH2 shutdown crashes off-Windows (upstream bug, kh2_client_settings_join only set with %localappdata%).

- User added 32 custom apworlds to custom_worlds (user-authorized to load in tests now). Test aside folder moved to ignore/smoke/aside (persistent; scripts refuse to run if non-empty).
  - scripts/aplite/worldcheck.py: per-world import time, failures, components. 29/32 loaded; albw (glibc .so) and luigismansion (dme) fail only in container; fftii needed docutils (stray import) -> added to aplite.sh.
  - Measured: worlds load 0.93s -> 4.1s with custom apworlds. Profile: ~1.85s is zipimport recompiling apworld source every start (no .pyc in zips).

- aplite/bytecode_cache.py: patches zipimport._compile_source to cache marshalled code in Utils.cache_path("aplite","bytecode"), key sha256(MAGIC+path+source), atomic writes. import worlds 4.1s -> 2.45s (~13MB cache). No pruning yet.

- Background world loading: __main__ split into load(); launcher.pick(load) runs it in a Textual thread worker, shows "Loading worlds…"; Enter during loading queues launch of top match. launcher.py no longer imports worlds at module import.
  - scripts/aplite/timing.py: launcher shown 0.21s, list loaded ~2.8s, direct Text Client ~2.8s (median of 4, with 32 apworlds, warm cache).
  - Smoke: 18 ok, 6 xfail, 0 unexpected.

- Open Patch (aplite/patch_picker.py): launcher intercepts the Open Patch component (func is open_patch) and pushes a Textual screen: DirectoryTree filtered to client patch suffixes (ctrl+t show all), path Input (Tab; Enter opens file or navigates to folder), Backspace parent, Esc back to launcher. Start dir: last patch folder (aplite.yaml patch_dir) else Utils.local_path(). After the patch's client exits, aplite re-execs itself (os.execv, fresh process) back into the launcher (user request; other launches still quit on exit). Launcher returns (component, args, come_back).
  - Bug fixed: picker's Input.Submitted bubbled to the launcher app and opened a second picker (event.stop()).
  - Bug fixed: aplite.sh only worked when run from the repo folder (`-m aplite`); now sets PYTHONPATH=$REPO (no cd, so relative patch paths still work).
  - smoke.py: added "open patch" check (dummy empty-zip .apcivvi -> civ6 client -> back to launcher). Suite: 19 ok, 6 xfail, 0 unexpected.

- Options Creator (aplite/options_creator.py), user's priorities: load YAMLs, no lag in big games, long hints never overflow.
  - Built-in has NO load (only Export); lag likely from building widgets for every option up front (biggest: SoH 166 opts, Pokemon Crystal 165, OoT 150 w/ ~1000 choice entries, SC2 option w/ 2604 valid_keys).
  - Design: games list | options list (plain text rows, fitted to width by hand since OptionList wraps) | detail (editor for highlighted option only, built 60ms after highlight settles + wrapped scrollable doc). Options = get_option_groups(world, Visibility.complex_ui) (website advanced page). Editors: choice/textchoice OptionList(+custom), range/namedrange Input(+specials), text Input, set SelectionList+filter, list/counter/dict/weighted -> per-option YAML TextArea w/ validation; Random checkbox; Ctrl+R reset.
  - Load (Ctrl+O, FilePicker .yaml, pref options_dir, default Players/): first document, multi-game weights -> pick, {x:50,y:0} collapsed, YAML bools -> names, real weights kept; save keeps all unrelated content (requires/triggers/other games/unknown keys). Comments dropped (PyYAML; user OK). Save (Ctrl+S) path prompt, overwrite confirm. Per-game edits kept across game switches; unsaved-changes guard on Ctrl+Q.
  - Perf: issubclass on Option classes is ABC-slow (~2.8ms first call/option: walks thousands of subclasses) -> kind() uses MRO membership (all 4709 options/111 games in 17ms, 0 mismatches). Switch game ~37ms; row move ~= pilot baseline.
  - Launcher: Options Creator entry now runnable (aplite's own), returns to launcher on exit. aplite/file_picker.py generalized from patch picker. load() made idempotent.
  - Smoke: added options creator check. 20 ok, 6 xfail, 0 unexpected.

- Options Creator: Ctrl+G toggles the games list; below 140 columns picking a game hides it automatically (rows refitted after layout change).

- File picker: ".." entry at top of the root folder (overrides private DirectoryTree._directory_content; _load_directory is a @work worker so can't be overridden); path box Tab = shell-style completion (common prefix, folders get "/", lists candidates when ambiguous; respects suffix filter), Shift+Tab leaves. ptydrive: shift+tab key.

- Web Options (aplite/web_options.py): local copy of archipelago.gg player-options + weighted-options pages using upstream's real routes/templates/JS via a stand-in WebHostLib package (no pony/bokeh/caching; only flask added to aplite.sh). Werkzeug server on 127.0.0.1 random port in a thread inside a Textual screen (link + request log, Ctrl+O reopen browser, Ctrl+Q stop); browser opened via xdg-open with output silenced. Local /games page lists installed games (109 incl. custom). Generate Game button -> 501 "use Export". Launcher entry "Web Options" (aplite_tool -> returns to launcher; direct launch quits). Export = browser download as on the website (user's choice).
  - Prototype numbers: app builds in 75ms; pages 200 for player/weighted/presets (SC2 page 12MB, same as upstream generates).
  - Shared tui.quiet_terminal() context manager (used by launcher and web options).
  - Noticed: 6 user apworlds lack valid manifests ("stop working with 0.7.0"): custom_robo, ff4fe, jakii, ksp1, mm_recomp, signalis; celeste_open_world.apworld skipped because the game is already loaded.
  - Smoke: added web options check (fetches a page from the shown link). 21 ok, 6 xfail, 0 unexpected.

- Terminal file prompts (aplite/prompts.py): missing ROMs/game folders (settings Path.browse), Install APWorld, Host without a file etc. now ask in the terminal instead of kdialog/zenity/tk. Before the TUI: plain prompt; during the client TUI: App.suspend() around the prompt (call_from_thread when off the app thread). Tab completion via readline; uv's Pythons use libedit (needs "bind ^I rl_complete"). Tested MMBN3 (startup) and SNI (sni_path while TUI up; TUI restored). host.yaml restored after tests.

- Options Creator: Ctrl+O with unsaved edits warns first, second Ctrl+O loads.

- smoke.py cancels file prompts (empty answer) while waiting for client TUIs. 21 ok, 6 xfail, 0 unexpected.

- BUG (user report): Generate raised "Worlds system should not be loaded before logging init" (Generate.py:84) because aplite ran it in-process after loading worlds. Fix: cli scripts (Generate, Host) run in a fresh child process in the same terminal via aplite/script.py (installs bytecode cache + terminal prompts, SKIP_REQUIREMENTS_UPDATE). Smoke only covered clients -> added "generate" check.

- Prompts: a cancelled prompt isn't asked again that run (SNI re-asked for sni_path on every reconnect; smoke caught Ctrl+Q landing in the 2nd prompt). Smoke: 22 ok, 6 xfail, 0 unexpected.

- Return rule (user): clients quit on exit; everything else returns to the launcher (Open Patch keeps returning, per earlier request). "Press Enter to return to the launcher" pause after tools with terminal output (cli scripts, Install APWorld, Export, Templates).

- Install APWorld via launcher FilePicker (.apworld, pref apworld_dir, default ~); relaunch reloads worlds so the new world appears. Tested with an identical copy of jigsaw.apworld (checksum unchanged).

- Export Datapackage / Generate Template Options: aplite versions print the output path and open it quietly if a desktop opener exists (aplite/desktop.py open_path; upstream's export asserted without xdg-open). Players/Templates had 113 user files: backed up/restored around test.

- smoke: quit_client() settles and cancels late file prompts around Ctrl+Q (SNI race). 22 ok, 6 xfail, 0 unexpected (SNI 5/5).

- Settings editor (aplite/settings_editor.py) replaces "Open host.yaml" in aplite (user: replace; show leftover sections read-only; warn-but-allow missing paths). Same master-detail layout as the Options Creator (reuses fit/describe/EDITOR_DELAY/NARROW). 58 sections / 146 settings; kinds from type hints: file 53, bool 44, str 24, folder 10, int 7, enum 4, yaml 4. Raw values read via __dict__/class attrs (normal getattr on a missing required path triggers the prompt). Edits kept locally until Ctrl+S, then Group.update (upstream type conversion) + Settings.save (keeps docstring comments; output identical to upstream's own save). Settings' atexit autosave can't pick up unsaved edits. Paths: PathInput w/ Tab completion, Ctrl+B FilePicker (new folders=True mode, Ctrl+L "use this folder"), live exists check, "missing" marker in rows, save warns listing missing paths. Ctrl+E opens $VISUAL/$EDITOR (fallback sensible-editor/nano/vim/vi) in the foreground via App.suspend, then reloads. Unsaved guard, Ctrl+G sections toggle, narrow auto-collapse.
  - PathInput now standalone (completion filter attribute set by FilePicker).
  - Tested: headless round trip (int/bool/enum/path types correct after reload), visual check, smoke "settings" check (host.yaml unchanged). 23 ok, 6 xfail, 0 unexpected. host.yaml backed up/restored around all tests.

- Maintainability refactor (user review items 1-5):
  1. aplite/components.py owns all component handling: Override(run, picker, picked, pauses, returns) table keyed by upstream func (or script_name), runner()/run()/runnable() share one decision (no more runnable restating run's branches), returns_to_launcher/pauses_after, extra_components (Web Options). Launcher's two hard-coded pickers became one generic flow. New: direct `aplite.sh "Open Patch" <file>` runs the patch's client (upstream would start the kivy launcher).
  2. aplite/master_detail.py: MasterDetailApp base (fitted rows, debounced editor, side-pane collapse/toggle, parse_yaml, confirm_twice, quit_unless_unsaved) + shared CSS/constants/fit/describe/to_yaml. Both editors use ids #side/#side-filter/#side-list/#rows/#detail/#editor/#doc.
  3. tui owns log_buffer (attach/detach), prompts.around(app) owns active_app, load() uses an explicit _loaded flag (no globals() trick), RUNNING marker attribute on ctx replaces id() set.
  4. settings_editor: Setting dataclass (path_exists/missing_path methods) replaces string-keyed dicts.
  5. Kind groups as named frozensets (CHOICE_KINDS, RANGE_KINDS, LIST_KINDS, MAPPING_KINDS, PATH_KINDS).
  - pyflakes clean (installed in .venv-smoke). Headless editor tests + smoke 23 ok / 6 xfail / 0 unexpected.

- Small review items (6-13):
  - aplite/__init__.py: REPO + child_env() (PYTHONPATH for relaunch via execve and cli scripts); sys.path hacks removed from __main__/script.
  - aplite/requirements.py: the single "no kivy" rule (stdlib only), used by aplite.sh (`$PY aplite/requirements.py`) and __main__'s ModuleUpdate swap. aplite/requirements.txt holds aplite's extra deps with reasons; aplite.sh installs it and includes both files in its stamp.
  - tui: hint status tables (copied from kvui.py, comment says keep in sync) built lazily by hint_status_display(); a first version imported NetUtils at module level and regressed launcher first paint 0.21s -> 0.41s (NetUtils import ~150ms, measured), fixed. STATE_REFRESH constant; prompts imported at top.
  - FilePicker/FilteredTree explicit show_all (was the [""] trick); PathInput takes `shows` in its constructor.
  - prefs.set -> prefs.put (shadowed builtin); PatchPicker -> patch_picker(); settings_editor.run() takes no args; web_options.component() tidy.
  - master_detail: SIDE_WIDTH/SIDE_TEXT_WIDTH/MIN_ROW_WIDTH/MIN_VALUE_WIDTH constants (CSS built from SIDE_WIDTH).
  - Checks: pyflakes clean, editor round trips, smoke 23 ok / 6 xfail / 0 unexpected, timing launcher 0.21s.

- Wrap-up: [todo.md](../todo.md) trimmed to pending work only; design decisions, module map, gotchas and test rules moved to [research/20261102_aplite-architecture.md](../research/20261102_aplite-architecture.md); memory pointer updated. Main repo clean (user commits their own work).

- Fixed host.yaml editor crash (IsADirectoryError) on nested Groups with an empty UserFilePath (luigismansion dolphin_settings.path: ""): settings_editor.plain() used Group.as_dict(), whose getattr resolves+validates paths ("" -> AP dir). Now reads raw __dict__/class values recursively (also stops nested paths being shown/saved as absolute). Smoke 23 ok / 6 xfail.

- Client TUI connect bar (kvui-style, always visible): address Input (pre-filled from ctx.suggested_address = last_server_address) + Connect/Disconnect button + status on one line; Enter/button connects, disabled while connected (shows server address), ctrl+l focuses it and selects the port. Smoke's connected check now connects via the bar and checks /disconnect.

- Options Creator random variants for Range/NamedRange: when Random is ticked, a row with bias Select (Even/Low/Middle/High) + optional from/to bounds writes random[-range][-bias][-min-max]; parsed back when loading. Validates bounds within the option range (negative bounds rejected: upstream splits on "-"). Headless Pilot test + pty check; smoke 23 ok / 6 xfail.

- Packaging tier 2: aplite/build_dist.sh builds dist/ArchipelagoLite_<ver>-<commit>_x86_64.AppImage (95MB) and _linux-x86_64.tar.gz (104MB) from one AppDir in ~20s (warm caches). DIY instead of the python-appimage tool (it runs glibc python at build time). Decisions: built-in world reqs included; upstream home-folder fallback (~/.local/share/Archipelago, shared with official AppImage); no runtime pip like upstream frozen builds (apworlds vendor their deps). Found+fixed: untracked Players/ crashed user_path's first-run copy. Verified by extracting + running app/ read-only with the container python; real glibc run untested.

- Launcher cosmetic cache: last load's component list (name/description/type/runnable) in cache_path("aplite","launcher.json") shows instantly while worlds load; "Loading worlds…" line on top; Enter while loading launches the highlighted entry once loaded (error notice if it vanished). User felt launcher got slower; container measured 2.79s list load (same as 2.8s baseline), not reproduced. After: list shown ~0.5s, worlds loaded ~2.8s. timing.py now reports list shown vs worlds loaded ("!text" = wait until gone). Smoke 23 ok / 6 xfail.

- Windows dist: build_dist.sh refactored (shared source stage + python_tree()) and now also makes _windows-x86_64.zip (~98MB) from Linux: Windows python-build-standalone via uv, win_amd64 wheels cross-installed (pywin32, colorama included; 0 linux .so). aplite.cmd prefers Windows Terminal (user: WT first, then conhost; APLITE_NO_WT opt-out) and runs a relaunch loop on exit code 75; __main__ uses that on win32 instead of os.execve. No Wine here: Windows side entirely untested.

- File picker drag and drop: terminals paste a dropped file's path (plain / quoted / backslash-escaped / file:// URI; first of several). file_picker.dropped_path() parses it (absolute + existing only, else a normal paste); PathInput._on_paste (Input stops Paste, so it must be handled there) and FilePicker.on_paste (list focused) call FilePicker.open(): file -> chosen immediately, folder -> shown (or chosen in folder pickers). Settings editor's path field gets the cleaned path. pty tests with bracketed paste: list/input/URI all load a YAML in Options Creator. Smoke 23 ok / 6 xfail.

- Keys made consistent (user): ctrl+q always quits aplite fully (tools used to go back), ctrl+l = back to the launcher from anything (also from a directly started client; ctrl+b kept for client prev tab / settings Browse, ctrl+m impossible = Enter), ctrl+p labelled "Options". New aplite/nav.py AppliteApp base + nav.next_step read by __main__.run(); unsaved guards on both keys; client address focus ctrl+l -> ctrl+t; Web Options' "Stop server" ctrl+q is now plain quit. Smoke updated (open patch/options/web options back via ctrl+l, settings checks ctrl+q full quit, connect bar ctrl+t): 23 ok / 6 xfail. "exit 1 after quit" for OoT/Zelda1/Adventure/SNI/KH2 is upstream (no emulator connection), same on HEAD.

- Adjusters: LttP/OoT Adjuster (script components, were "(needs full GUI)") now run as a child `python Script.py` (no aplite prompts, so tkinter dialogs; SKIP_REQUIREMENTS_UPDATE) and wait for the window; every ADJUSTER (incl. DKC Manager, which user confirmed works) prints "<name> is open in its own window. Close it to return to the launcher." A failing tool (e.g. no display) waits for Enter so the error stays visible. Container: reaches Tk() then "no $DISPLAY" as expected; windows themselves untested.

- Prompt Ctrl+C crash (user, TTYD's Dolphin prompt): asyncio.run's SIGINT handler cancelled the client's main task while the terminal prompt kept reading; after Enter the client died with CancelledError/KeyboardInterrupt. prompts._prompt now swaps in default_int_handler (main thread only) so Ctrl+C cancels just the prompt. Reproduced + verified with a stand-in asyncio script (TTYD itself needs dolphin-memory-engine). Smoke 23 ok / 6 xfail.

- File prompts are now the full-screen FilePicker (user: better UX): prompts.py runs aplite/pick_file.py as a child process while the client TUI is suspended (tree, Tab completion, drag and drop, remembered folder pref "prompt_dir", caller's suggestion as start via new FilePicker(start=)); plain prompt stays as fallback if the child fails. Tried a Textual app in a helper thread first: fails ("signal only works in main thread"). Verified: stand-in event-loop client picks /etc/hosts and Esc cancels; SNI's folder picker over the live TUI, Esc restores it. Smoke helpers cancel_prompts() handle picker (Esc) + plain prompt. Smoke 23 ok / 6 xfail.

- Ctrl+Q in file pickers quits aplite fully: in-app pickers (Load, Open Patch, Browse) already did (app binding). The prompt picker child (pick_file) exits nav.QUIT_STATUS=86; prompts then sets nav.next_step="quit" and exits the active client TUI, or raises SystemExit(86) without one (caught in __main__.run -> exit 0; cli script children propagate it, components._child_status turns it into a quit). Tested: SNI picker over TUI ctrl+q exits; launcher -> Host -> picker ctrl+q exits (no launcher); Esc still cancels (Host then pauses, Enter -> launcher). Smoke 23 ok / 6 xfail.

- Footer under pushed screens: AppliteApp.check_action hides/disables the app's own keys while another screen is on top (file pickers, save dialog, game picker), i.e. only actions from the subclass's own BINDINGS (nav._own_actions; a whitelist broke Tab, which is a screen binding running app.focus_next); launcher combines it with hiding ctrl+l. Smoke's open patch check now waits for the picker (raced the world load when slow). User report: Options Creator's Load picker showed Games/Load/Save/Reset that acted on the hidden screen. Smoke 23 ok / 6 xfail.

- Smoke parallelized (user: too slow on a 24-core box): host.yaml check runs alone first (it asserts host.yaml unchanged), test game generated up front, everything else in a ThreadPoolExecutor (SMOKE_JOBS, default min(16, cpus)); Results is locked. 127s -> 18-19s, 4 clean runs in a row. Launcher cache now writes a per-pid temp file (two aplites starting at once shared ".tmp").

- Tried typed-drop support for xfce4-terminal (it seems to type a dropped path as keystrokes, not paste): typed_drop() on Input.Changed + list keystrokes redirected to the path input + dismiss-once guard. Got fiddly (keys of a burst arrive before focus moves). User: overcomplicated, drop it; keep paste-only drag and drop (user reverts aplite/file_picker.py themselves). Drag and drop therefore doesn't work in xfce4-terminal.

- PathInput Tab: completes the common part, then further Tabs cycle through the matches in place (zsh-style); the toast listing matches covered the input (user). No matches = terminal bell.

- Launcher: fixed status line (Static) between search and list: "Loading worlds…" / "will launch X" / load error, else "N components" or "M of N components" while searching. The loading line used to be the list's first row, so the list shifted when loading finished (user). Smoke 23 ok / 6 xfail.

- 2026-11-02: Discussed Windows distribution (single exe like upstream? upstream is actually cx_Freeze folder + Inno installer). Ideas saved in [research/20261102_windows-distribution.md](../research/20261102_windows-distribution.md) (7-Zip SFX, Inno via wine, zig-built C launcher exe replacing aplite.cmd); nothing built, plan has "maybe different Windows distribution".

- 2026-11-02: User rebased the fork onto upstream tag 0.6.8 (54803be0; was main 2026-10-23 = 0.6.8 + 14 commits, "0.6.9" dev bump). Smoke 23 ok / 6 xfail after.

- 2026-11-02: Versioning: <upstream>-lite.N from git tags v<upstream>-lite.N (user tags; git describe -> 0.6.8-lite.1-3-gabc on later commits; no tag -> 0.6.8-lite.0-g<hash>). aplite/version.py (reads aplite/_version.txt first, written by build_dist.sh, gitignored); dist filenames use it; shown right side of launcher status line and `--version`. No dirty/untagged refusal (user). Checked --nogui: harmless, client still opens TUI.

- 2026-11-02: `aplite --list` (loads worlds, ~3.2s): runnable non-hidden components grouped by type, script-name alias, patch suffixes (wrapped). --help expanded (--list, --version, <component> --help); usage text fixed (game names were never accepted by identify()).

- 2026-11-02: Launcher rows are a 2-column Rich Table.grid (description wraps under itself). Bug found: Textual 8.2.8 OptionList caches row heights and only clears them on Resize; the scrollbar appearing narrows the content without a Resize, so wrapped rows lost lines. Fix: OptionList overflow-y: scroll (scrollbar always shown). Checked at 60-100 cols.

- 2026-11-02: Options Creator game list truncates long names with … (CSS text-wrap: nowrap; text-overflow: ellipsis on #side-list; Rich Text no_wrap is ignored by Textual 8 OptionList).

- 2026-11-02: aplite/release.sh: refuses dirty tree / already-tagged HEAD, fetches tags, picks v<upstream>-lite.(max+1), asks y/N, tags + pushes (REMOTE, default origin), rm -rf dist, runs build_dist.sh. Only syntax + tag-numbering checked (no git actions run by Claude).

- 2026-11-02: Wrap-up (third). Fork now based on upstream 0.6.8.

- 2026-11-02: Code review #3 (since bd0ade58): interaction/deps/duplication findings reported (unpinned textual/flask with private-API use, Options Creator missing quiet_terminal, bind_theme x6, app-thread dispatch x3, QUIT_STATUS x3, Press-Enter x2, SKIP_REQUIREMENTS_UPDATE x3, PickerApp re-declares nav keys, '..' handling x2, range validation x2).

- 2026-11-02: Review #3 fixes (all 12 + nits): pinned textual==8.2.8 / flask>=3.1,<3.2; private APIs listed in core-hooks.md; nav.AppliteApp now owns theme binding (on_mount) and quiet_terminal (run()), which fixes Options Creator printing logs over its screen; nav.on_app_thread (prompts x2, tui), nav.quit_requested (prompts, components, __main__), LAUNCHER_KEY flag (launcher, picker); pick_file.PickerApp is an AppliteApp (palette Quit now also exits 86); aplite.wait_for_enter; child_env sets SKIP_REQUIREMENTS_UPDATE (relaunches too; aplite.sh already exported it); components._script; FilePicker '..' uses action_parent; options_creator.range_error. pyflakes clean, smoke 23 ok / 6 xfail, picker child pty-tested (ctrl+q/palette 86, Esc 0, typed path picked, ctrl+l hidden), theme headless-tested. Container venv rebuilt after reset; pyflakes now in it.

- 2026-11-02: Deep checks (user approved design: separate from smoke, custom apworlds included, every choice name, lock fix). New scripts/aplite/harness.py (shared Results + protected_state), smoke uses it + new "picker" check (pick_file exit statuses/path, no ctrl+l). New scripts/aplite/checks.py: options (save/load round trip with real code + upstream roll_settings; default == left-out default), editors (every option editor per value, headless), settings (every setting editor; unedited save byte-identical to upstream save; one edit per kind round-trips; no prompts; real host.yaml untouched). 109 games / 4686 options, 33s with 16 forked workers. aplite refactors: options_creator.player_yaml / loaded_values / valid_keys extracted.
  - Bugs found + fixed: (1) concurrent editor builds -> DuplicateIds (asyncio lock); (2) stale editor events from removed widgets crashed random_variant_changed / could edit the wrong row -> master_detail.editor_event on every editor handler; (3) editor timer firing during app shutdown -> guard; (4) KSP1 set options with str-enum valid_keys stored enum members -> Save wrote unreadable YAML (valid_keys() gives plain values); (5) host.yaml editor crashed on list-subclass settings (sc2 button colors, saving princess launch command): plain() downcasts + recurses; (6) Random offered for plain Option subclasses that can't parse "random" (Pokemon Platinum exp_multiplier): can_randomize limited to choice/range kinds.
  - Every check group mutation-tested (normalize, build_editor, plain, Group.update, picker expectation): each caught. Final: smoke 24 ok / 6 xfail, checks 221 ok / 0 fail, pyflakes clean.
  - Mistake: an unprotected picker mutation run wrote prompt_dir=/etc into the user's aplite.yaml; restored from backup (user has options_dir + theme there).

- 2026-11-02: Discussed which deep-check bugs warrant a release (#5 host.yaml SC2/Saving Princess crash, #4 KSP1 unreadable YAML; #1-3 rare, #6 minor). Release testing (release.sh dry run, host dist-check, Windows checklist) added to plan for later.

- 2026-11-02: Wrap-up (fourth). User committed review-3 cleanup (e9a99665) and deep-check fixes (ac641123); v0.6.8-lite.1 tag exists. Next: release lite.2, release testing (plan).
