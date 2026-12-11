# History

<!-- Migrated from ignore/claude/history.md on 2026-12-11. Links rewritten; content kept as a historical record except where noted. -->

## 2026-11-02
- Researched viability of a terminal (TUI) frontend for clients, then launcher. Notes: [TUI viability](20261102_tui-viability.md). Awaiting decisions on plan.
- Analyzed melee.apworld client: plan changes (TUI in-process, keep ctx.ui None). See research note.
- Chose Textual. Installed uv + py3.13 venv via scripts/aplite/setup-env.sh (kivy excluded: musl, no cc). Surveyed custom-window clients; hook point moved to console_loop (see research).
- Decided: hybrid (aplite/ package + minimal core hooks), in-process launcher->client handoff, quit on client exit. Plan recorded.
- Packaging approach decided: uv-from-source primary, python-appimage secondary, ModuleUpdate wrapper; added to plan.
- Built first slice: aplite/ (__main__.py entry, tui.py Textual console_loop replacement) + launch_subprocess hook. See [Upstream core hooks](20261102_upstream-core-hooks.md).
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
- Wrap-up: [todo](../todo.md) trimmed to pending work only; design decisions, module map, gotchas and test rules moved to [aplite architecture](20261102_aplite-architecture.md); memory pointer updated. Main repo clean (user commits their own work).

## 2026-11-02 (later)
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
- 2026-11-02: Discussed Windows distribution (single exe like upstream? upstream is actually cx_Freeze folder + Inno installer). Ideas saved in [Windows distribution](20261102_windows-distribution.md) (7-Zip SFX, Inno via wine, zig-built C launcher exe replacing aplite.cmd); nothing built, plan has "maybe different Windows distribution".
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

## 2026-11-03
- User feedback (keyboard/focus, aria-activedescendant-style filter lists, value editing keys, checklist marking): saved to [todo](../todo.md) as HIGH PRIORITY; checklist marking = shift+Up/Down (user), whole controls topic to be discussed first.
- Options Creator layout: side list (filter on top) runs full height and gets first focus; player name + game label moved above rows/detail, same spot with the side list open or collapsed. Smoke's options creator check no longer tabs to the filter.
- Fixed editor lists cut off at short window heights (user screenshot, Pokemon Platinum Route 207 Barricade): #editor max-height 60% clipped the list's own max-height 20 so it never scrolled (headless: clipped at h=25/35, max_scroll_y=0). master_detail.fit_editor sets each editor list's max-height to the room left (EDITOR_SHARE of #detail minus the other editor widgets) after builds, resizes and Random toggles. Now scrolls at h=20-35. Checks 221 ok, smoke 24 ok / 6 xfail. Note: smoke and checks can't run concurrently (shared aside folder).
- Options Creator: name/game bar + rows/detail (#main) hidden until a game is picked (user: looked weird); ctrl+g does nothing without a game; Save checks game before name; smoke waits for "Filter games". Smoke 24 ok / 6 xfail, checks 221 ok.
- Adopted APG keyboard patterns app-wide ([Keyboard rules](20261103_keyboard-rules.md): combobox, listbox, multi-select, grid-like rows, tab stops). Per-screen key map proposed, awaiting decisions.
- Keyboard rules implemented app-wide ([Keyboard rules](20261103_keyboard-rules.md)): combobox filters (combo.FilterInput) in launcher / Options Creator / host.yaml editor / set editor; option rows Left/Right (Shift: 10) step values, Enter/Space into the value widget, Esc back, single values return to the row on Enter; Random moved below value widgets; set editor Enter marks, Shift+Up/Down carries the mark, Ctrl+A all/none; file tree Left/Right. Headless key test (scripts/aplite/keys_check.py) all pass; smoke 24 ok / 6 xfail (options creator check now uses Enter), checks 221 ok.
- Fixed is_random: only "random" / "random-..." count (Animal Crossing starting_tool "random_tool" was treated as Random: Random ticked, list disabled, Left/Right blocked). Matches upstream (Choice: exact "random"; Range: random-* variants). Verified headless; checks 221 ok.
- Editor lists are CSS visibility:hidden until fit_editor sizes them (stepping with Left/Right showed the unfitted, cut-off list for a frame before it snapped to a scroll). Not checked frame-by-frame in a real terminal.
- Random box stutter while keying through options: lists were laid out at max-height 20 then fitted, moving widgets below. master_detail.mount_editor applies the height fitted last time for the same editor_shape (type/id/display of the widgets) before mounting; cache cleared on resize; random-opts display set before mount. First build of a shape still fits once (list hidden for that frame). Headless: rebuilds mount at the fitted height, Random y stable. keys_check ALL OK, smoke 24/6, checks 221.
- Left/Right no longer rebuilds an editor that is already built for the row: update_editor (Options Creator: choice highlight + clear custom, number input; settings: bool/enum/int) updates it in place; rebuild only if not built yet / timer pending / unsupported. Fixes list scrollbar flicker while cycling (rebuilt list started at the top). Headless: 14 steps through Route 207, same widget, highlight + scroll follow. keys_check ALL OK, smoke 24/6, checks 221.
- Cleanups: a successful Left/Right step clears the editor error line (stale messages stayed since steps no longer rebuild); keys_check label renamed. keys_check ALL OK, smoke 24/6, checks 221.
- Animations off app-wide (AppliteApp.on_mount: animation_level = "none"): client tab underline lagged behind the tab switch (user). aplite has no animations of its own (only Textual built-ins: tab underline, smooth scrolls). Headless: underline jumps immediately (full: still animating after switch). Smoke 24/6.
- Changelog for v0.6.8-lite.2 written: [reports/20261103_v0.6.8-lite.2-4.md](../reports/20261103_v0.6.8-lite.2-4.md) (changes since lite.1).
- 2026-11-03: Wrap-up. Keyboard rules in [Keyboard rules](20261103_keyboard-rules.md); [reports/20261103_v0.6.8-lite.2-4.md](../reports/20261103_v0.6.8-lite.2-4.md); user releasing lite.2 (b.2 -> main, release.sh).

## 2026-11-03 (branch b.3)
- Windows Terminal screenshot (user's tester): missing-glyph boxes = eighth blocks (tall/vkey borders, scrollbar ends), font likely Consolas. Decided: one style everywhere using only code page 437 glyphs (no rounded corners, no shipped font: needs per-user font install + WT profile fragment). aplite/glyphs.py patches Textual (borders -> APLITE_BORDER preview, default solid; half-block scrollbar ends; tab underline; DirectoryTree emoji icons -> ►/▼; footer bksp/enter); ★ -> ♥, ✓/✗ -> √/x. Headless scan of launcher/options/settings/client/picker: 0 glyphs outside cp437 (+CP437 symbol row, …). Smoke 24/6. Previews: records/research/20261103_glyph-previews/*.svg. Size of Windows build measured: python 172M (site-packages 115M: Cython 14, pip 12.6, setuptools 9; tkinter + Cython kept: used), app 111M (worlds 100M).
- Editor heading (name + type/default lines, + required/optional for host.yaml paths) padded 0 1, last line 1 row below (user screenshot: text hugged the pane edge); every direct #editor Label padded 0 1 (hints, error). Textual: padding-bottom alone dropped the side padding -> full padding shorthand. Checks 221, smoke 24/6.
- Borders: solid merged touching boxes (border cells take the box background; blurred line ~invisible). Added APLITE_BORDER previews line/half/halfcut and default "hybrid" (user's idea): focused = solid lines on box bg, unfocused = half blocks (▄▐▌▀) in the box colour on the parent bg so boxes shrink half a cell. Glyph scan 0, smoke 24/6.
- Researched console glyph coverage ([Console glyphs](20261103_console-glyphs.md)): quadrant corners unsafe in conhost + all ttys; Debian/Ubuntu tty fonts lack even ▀▄▌▐.
- Console glyph table ([Console glyphs](20261103_console-glyphs.md) data): thin lines everywhere; ♥►●○√… patchy on ttys. User: thin outlines always. New APLITE_BORDER=outline (now default): thin lines on the parent bg, border colour focused, box colour unfocused; hybrid kept for comparison (backup plan: fancy/simple toggle in ctrl+p + APLITE_GLYPHS + auto-detect). Scan 0, smoke 24/6.
- Glyph modes final (user): fancy = hybrid + quadrant corners + half-block scrollbar ends; simple = outline (thin lines on parent bg, border colour focused / box colour unfocused) + plain scrollbars. APLITE_GLYPHS env > "glyphs" pref (ctrl+p "Glyphs: switch to ...", redraws live) > auto (simple on win32 without WT_SESSION, TERM=linux). APLITE_BORDER previews removed. Verified headless: both renders, live switch, env/auto selection; simple-mode scan 0; smoke 24/6.
- Checkboxes [X]/[ ] in both modes (ToggleButton._button replaced; preview, user deciding). Simple mode symbols: ♥->*, ●/○->+/-, √->ok, folders >/v (glyphs.symbol). Strict simple scan (ASCII + thin lines + …↑↓): 0. Checks 221, smoke 24/6, keys ALL OK.
- 2026-11-03: Wrap-up (branch b.3, uncommitted in main repo at wrap-up: aplite/glyphs.py, launcher.py, settings_editor.py, tui.py (checkbox + simple symbols); earlier glyph work already committed by user). glyphscan.py + psfcov.py moved into scripts/.

## 2026-11-03 (b.3, continued)
- Editor heading: dropped the blank row under the heading (.heading-end padding 0 1). Error label row kept always shown (user: less movement).
- Fixed Random bias Select (Options Creator): its dropdown (SelectOverlay, an OptionList) was hidden by the editor's unfitted-list CSS -> rule scoped to direct #editor children. Focus ring: glyphs treats SelectCurrent as focused when its Select is.
- glyphs: unfocused `outer` borders (toast severity stripe, Markdown quotes) drawn in their border colour, not the box background.
- User committed the checkbox preview ([X]/[ ] kept). Changelog: [reports/20261103_v0.6.8-lite.2-4.md](../reports/20261103_v0.6.8-lite.2-4.md); user releasing lite.3 (lite.2 released).
- 2026-11-03: Wrap-up. User releasing lite.3 (b.3 -> main, release.sh). Next session starts a new version.
- 2026-11-03 (post lite.3): Fixed editor side list (Options Creator games, host.yaml sections) scrolling late: OptionList's default max-height 100% ignored #side-filter above it, hiding its last 3 rows -> `#side-list { height: 1fr }` in MASTER_DETAIL_CSS.
- Fixed user reports of a leftover `python -m aplite` at 100%+ CPU after first load (tar.gz + AppImage, Linux). Reproduced only when the process survives the terminal closing (SIGHUP ignored): Textual's input thread treats stdin EOF as "piped" and spins on select. Fixes: __main__ resets SIGHUP to SIG_DFL (undoes an inherited ignore); AppliteApp checks os.isatty(stdin) every second (False after hangup) and SIGHUPs itself. Why it was first-load-only stays unexplained (guess: launch method). New smoke check `hangup` (trap "" HUP; launcher + pick_file child; mutation-tested). ptydrive.Term: master fd made non-inheritable under a fork lock (parallel Terms' children kept each other's ptys open, so closing one never hung up).

## 2026-11-03 (b.4) Generate GUI
- New launcher tool "Generate GUI" (aplite/generate_gui.py; old Generate kept). File tree (YAMLs, pref generate_dir,
  default Players/) left, YAML list right (Enter in tree adds, Delete/Backspace removes), Generate button (ctrl+g), log
  box below. On add: parses YAML, checks every weighted game is installed (red row + log), duplicate file / slot names
  warned. Generate refuses while any row is red. List is in-memory only (user: no persistence).
- Generate runs in a modal: Generate.py child (aplite.script, YAMLs copied numbered into a temp folder), log streamed,
  stage-based ProgressBar from Main.py log lines, Cancel kills, Close/Esc only after it ends.
- File prompts relayed (user picked over failing): child env APLITE_PROMPT_RELAY -> prompts._ask writes RELAY_MARK+json
  on stdout, reads the answer line from stdin; the modal shows the normal FilePicker. aplite.script in relay mode makes
  input() non-blocking (Generate's atexit "Press enter to close." would wait on the pipe).
- Dropped: per-YAML location counts (needs generate_early+create_regions per world, random options, worker process).
- Gotcha: CSS on a Screen returned by App.get_default_screen isn't loaded -> CSS lives on GenerateApp.
- Tested: headless (ChecksFinder generated, Esc blocked while running, LttP ROM prompt relayed + cancel -> clean
  failure), pty render, smoke 25 ok / 6 xfail, pyflakes clean. Not in smoke/checks yet.
- Generate GUI styling (user): border titles replaced by always-visible Label headings (fancy-mode unfocused boxes hid
  the title and left a box colour); tree + log get the lists' box (tall $border-blurred, $border focused) so focus
  shows; PathInput under the tree (Enter: folder -> tree, file -> add; shows highlighted path / current folder);
  folder line at top dropped (cut off long paths). Headless + pty checked, smoke 25 ok / 6 xfail.
- Path inputs (PathInput: file pickers, host.yaml path editor, Generate GUI): Tab is normal focus movement again (aria);
  completion/cycling moved to Ctrl+Space (bound as ctrl+space and ctrl+@, the NUL terminals send). Placeholders +
  keyboard.md decision updated. Smoke picker cases: ctrl+space completes, tab moves focus (ptydrive got ctrl+space/end
  keys); mutation-tested (Tab binding restored -> both fail). Smoke 25 ok / 6 xfail. Client command input keeps Tab.
- Generate GUI: Ctrl+R "Recheck": a fresh `python -c` child (bytecode cache, loads worlds, prints installed game names
  as JSON, ~3.1s measured) since in-process worlds can't reload; re-reads every listed YAML against it (red marks clear
  for apworlds installed meanwhile). Missing-game message points at Ctrl+R. Generation itself always loaded fresh.
  Fixed while testing: check_yaml's local `games` shadowed the new parameter. Headless tested, smoke 25 ok / 6 xfail.
- FilteredTree (all file trees): expanding a folder scrolls its contents into view, or puts the folder at the top if
  they don't fit (reveal(); first expansion via private _populate_node override, re-expansion via NodeExpanded; root
  skipped). Headless tested (small folder at bottom: minimal scroll; 40-entry folder: folder at top; visible: no
  scroll). Smoke 25 ok / 6 xfail, keys_check ALL OK.
- Host on Archipelago (aplite/webhost.py): upload a generated .zip/.archipelago to pref webhost_url (default
  https://archipelago.gg; WebHost /uploads: form field "file", no auth/CSRF, 64MB) and open /seed/<id> (user's pick:
  they click Create New Room so the room belongs to their browser session and they get its console; the seed itself
  is owned by our throwaway session, so it's missing from their user-content list). Launcher entry (FilePicker in
  output/) + "Upload to Archipelago" button in the Generate modal after success. No webbrowser fallback (could open a
  terminal browser over the TUI): URL shown if no desktop opener. Tested only against a local fake /uploads (good,
  flashed error, no server, pty launcher flow); user will do the first real upload.
- Mistake: a crashed test run left a ChecksFinder zip in output/ (removed; the user's own 20:42 multiworld zip kept).
- Generate modal: after the upload dialog closes, focus goes to Close (was back on Upload; user).
- Investigated FFCC (custom_worlds/ffcc.apworld) 'patch did nothing' report: by design. The .ffcc is only placement data + archipelago.json; opening it runs the client, which reads server/slot only. The ISO is patched by the separate FFCC Randomizer program (AP Patch tab, Windows), per the apworld's guide_en.md. Same in upstream's launcher; nothing for aplite to fix.
- 2026-11-03: User confirmed Host on Archipelago upload works against archipelago.gg.
- Changelog lite.4 draft updated with b.4 features; plan: Windows checks for b.4, smoke coverage for Generate GUI/Host added, lite.3 tag reminder dropped.
- 2026-11-03: Wrap-up (branch b.4). User committed everything (latest 944c4e20 "default to close"). This session: Generate
  GUI, Host on Archipelago (confirmed working on archipelago.gg), Ctrl+Space path completion, tree reveal on expand,
  FFCC investigation. Next: smoke coverage for the new tools, Windows checks, lite.4 release when ready.
- 2026-11-04: Self-host design talk (nothing built yet). Option 1 chosen: TUI screen drives upstream WebHost.py (waitress,
  production, multi-user; serves room page, trackers, sphere tracker, downloads; launches rooms itself) + reuse the
  Host-on-Archipelago upload against localhost. Room ownership: same as now (user clicks Create New Room). Deps: ship
  pony (git fork on py3.13), waitress, flask-caching/compress/limiter/cors, setproctitle, mistune (~20 MB measured);
  skip bokeh (~245 MB with pandas/numpy/pillow) via a stand-in that skips WebHostLib/stats.py (/stats page dropped).
  Still open: public access (address, ports 49152-65535, TLS), lifetime (user wants to discuss).
- 2026-11-04: Self-host decisions (cont.): one room only; whitelist routes (room, trackers, sphere tracker, downloads,
  room log, static) in our stand-in WebHostLib, everything else 404; TUI loads the zip straight into the DB and
  creates the room (random owner UUID: owner UUID(int=0) rooms are deleted at startup), owner link via
  /session/<id>. GAME_PORTS one port, HOSTERS 1, GENERATORS 0. Bind/web port/public address/cert in config + UI.
  wss: nginx needs room bound to 127.0.0.1 (runtime patch; customserver binds "") or use SELFLAUNCHCERT. Server runs
  detached (pid file), TUI attaches; control via DB Command rows + logs/<room>.txt; headless serve entry. Full
  screen like Generate GUI. Keep upstream 2h room idle sleep. New zip archives the old one: selfhost/current +
  selfhost/archive/<one folder per room> (configurable); all room data lives in the sqlite DB, so archives can be
  browsed and respawned later.
- 2026-11-04: Self-host built (aplite/selfhost/: __init__ control, server.py, app.py TUI; launcher entry "Self-host";
  Generate modal "Host here"). Deps in aplite/requirements.txt: pony 0.7.20 from PyPI (works on 3.13, has wheels, so
  no git fork needed; ~12 MB cross-installed Linux, 7 MB Windows, all wheels), waitress, flask-caching/compress/cors,
  setproctitle, mistune; flask-limiter dropped (never imported), bokeh skipped (stats stub). Load goes to incoming/
  first so a bad file leaves the hosted room alone, then stop -> archive current/ -> move -> start. Worlds without web
  tutorials are kept (WebHost.py drops them). Non-room site pages: GET without UUID args redirect to archipelago.gg,
  others 404; "/" redirects to the room. Room shows "starting" until it has a port.
  Tested: load/archive/bad files, all room pages + downloads + api over HTTP, blocked routes, owner-link console POST,
  sqlite commands + log tail, websocket client Connect, bind/game_bind 127.0.0.1, stop leaves no processes, TUI
  survives exit with server running, headless + pty render. Smoke 26 ok / 6 xfail (new "self-host" case). Not
  tested: cert/key wss (no openssl in container), Windows, AppImage (read-only image).
- 2026-11-04: Editors refactored to a Screen (user wanted self-host settings in the Options Creator layout, in place):
  MasterDetailApp -> MasterDetailScreen + EditorApp(screen, title); OptionsApp/SettingsApp -> OptionsScreen/
  SettingsScreen; nav.AppliteApp.can_leave asks the topmost screen with can_leave (one guard for all). Self-host
  settings modal replaced by selfhost.app.SettingsScreen (rows, int stepping, text, cert/key/archive paths with
  Ctrl+B browse, Ctrl+S save, Ctrl+R reset, Esc on rows closes with unsaved guard; save sets the room timeout in the
  DB). Fixes found on the way: Screen.selections clashed with OptionsScreen.selections (renamed selection_items);
  master_detail.error() tolerates #error not mounted yet (Select.Changed on mount reaches the screen earlier than
  it reached the app); nav tty check tolerates closed stdin (multiprocessing workers in checks.py).
  Test scripts (checks.py, keys_check.py, glyphscan.py) drive EditorApp + screen. checks 223 ok, keys_check ALL OK,
  smoke 26 ok / 6 xfail, headless settings test (step, text, save, Esc guard, Ctrl+Q guard), pty render.
- 2026-11-04: Self-host settings footer shows "Esc Back" (clickable; user: no mouse way back). Headless click test ok.
- 2026-11-04: Self-host settings = titled box ("Server settings", config path as subtitle) over the dimmed Self-host screen (MasterDetailScreen + ModalScreen; background set explicitly or Screen's opaque default wins). Like the other modals, Ctrl+Q/Ctrl+L are inactive there (Esc/Back closes).
- 2026-11-04: Self-host "Load game" -> "New game" (Ctrl+N); "Archive" (Ctrl+A) box: archived rooms newest first,
  details (players, loaded, last activity local time, source, folder), Enter / "Host this" restores (stop, archive
  current, move back, start; same ids/links/owner link). Open room / Wake room hidden from the footer (buttons
  remain) so it fits. Gotcha: a Static updated during the modal's mount kept a 1-line height -> details shown again
  after the first refresh. Tested: headless flow (empty archive, two new games, restore -> same room id, console
  works), progress kept across archive+restore (location check survives; a new room starts empty), pty render,
  smoke 26 ok / 6 xfail.
- 2026-11-04: Bug (user): an archive without room.json. Cause: starting the server before hosting any game creates current/ (empty DB, logs); the next New game archived that as "<stamp>_room". Fix: archive_current removes a current/ with no room.json and no Room rows instead. The user's selfhost/archive/2026-11-04_145918_room is such an empty one (0 rooms, 0 seeds).
- 2026-11-04: Wake room button (and Ctrl+W) disabled while the server is stopped (user).
- 2026-11-04: Owner link is now our /owner/<owner id> (only the hosted room's owner id, else 404): sets the session and redirects to the room page. Upstream /session and /session/<id> are 404 (BLOCKED; redirecting them to archipelago.gg would have sent it the owner id). Open room opens the owner link. HTTP-tested (bad id 404, session routes 404, owner gets console form + log, others not); smoke self-host ok.
- 2026-11-04: Self-host room section shows only the owner link (room/tracker/sphere links dropped: reachable from the room page; more room for the console). Smoke self-host now fetches the owner link (redirect to the room page).
- 2026-11-04: Self-host multi-game (user design): every game stays in one DB (data/ap.db3) with games/<room>.json; up
  to room_count (setting, default 1) active = hosted, ports game_port..+room_count-1 (random-port fallback dropped);
  archive layout dropped without migration (user). Main screen: Tabs per active game (only when >1), per-game room
  text/owner link/console; Games box (Ctrl+G; replaces Archive): all games, Activate/Deactivate (Enter), Delete
  (inactive only, press twice). New game loads into the DB while the server runs, activates if a room is free,
  starts a stopped server. Server: only active rooms start (start_room gate), inactive room page -> "not hosted"
  notice with tracker/sphere/download links, "/" -> the one active room or a list. Settings: room_count can't go
  below the active count. Tested: backend (2 rooms on 2 ports, third refused, gate holds after visiting an inactive
  page, deactivate /exits the room, activate takes the freed port, delete removes rows/log/info), headless TUI
  (tabs appear at 2, Left switches, Games deactivate/delete/activate), pty render, smoke 26 ok / 6 xfail.
  Gotcha: Tabs.clear()/add_tab are async (adding right after clear -> DuplicateIds): rebuilt in a worker, selection
  put back after. Test slip: wiped a scratch selfhost dir under a running test server (orphan, killed by pid).
- 2026-11-04: Fix (user): Options Creator rows fitted to MIN_ROW_WIDTH (names cut, values crammed left, a changed row jumped right). The App used to get the Resize that refit rows; as a Screen it did not. Rows.on_resize now refits (covers first layout, #main appearing, side toggle). checks 223 ok, keys_check ALL OK, smoke ok, pty render.
- 2026-11-04: Fix (user report): core-world betas as user .apworlds never loaded (celeste_open_world 1.1.3 beta vs
  core 1.0.7). Cause: upstream loads world folders first and skips apworlds of loaded games; official builds pack
  most core worlds as .apworlds (setup.py non_apworlds stay folders), so there the highest world_version wins.
  Core edit in worlds/__init__.py: skip a core folder when a compatible user .apworld of the same game is newer
  (except setup.py's folder-only worlds), with a warning line. Verified: Celeste loads from the apworld (1.1.3);
  Generate with a YAML requiring Celeste 1.1.0 succeeds; smoke 26 ok / 6 xfail.
- 2026-11-04: AppImage/tar.gz double-click (user request): AppRun is now aplite/apprun.sh (build_dist copies it);
  without a tty it reopens itself in a terminal ($TERMINAL, xdg-terminal-exec, x-terminal-emulator, known list),
  message box if none, Enter-to-close after an error exit in a terminal it opened, APLITE_NO_TERMINAL=1 opt-out.
  Tested in a scratch AppDir with fake terminals/python (pick order, $TERMINAL options, $APPIMAGE as self, args
  passed, none found -> zenity + exit 1, tty -> direct exec, error -> waits, exit status kept). Not tested on a
  real desktop.
- 2026-11-04: AppImage crashed at start for the user (CLI and double-click): PermissionError on
  /tmp/aplite-requirements.txt, a fixed temp name. My container runs had created it (container uid, /tmp is shared
  with the host); a real multi-user machine hits the same. aplite/__main__.py: no requirements swap at all when
  SKIP_REQUIREMENTS_UPDATE is set (aplite.sh, AppRun), else a mkstemp file removed at exit. Removed my stale file.
  Double-click closed at once because of that crash, and the Enter-wait never showed: the relaunch marker was an env
  var, which terminals that start commands from a server (gnome-terminal, kgx, ptyxis) don't pass on. Now a first
  argument (--aplite-opened-terminal), stripped by AppRun. Retested with fakes; host retest pending.
- 2026-11-04: Launcher: upstream "Host" shown as "Host (old)" with a description saying it is the old, limited hosting (game server only; Self-host has the website pages). components.RENAMED keeps "Host" working for `python -m aplite Host`. Both names checked, smoke ok.
- 2026-11-04: Self-host on a URL sub-path (user: nginx at hostname/archipelago, game ports direct): server.py mount_at_url_path takes the prefix from public_url (not X-Forwarded-Prefix: clients could change cached pages' links), sets SCRIPT_NAME, accepts paths with or without the prefix, rewrites upstream baseHeader.html's hardcoded root links in HTML responses; our redirects/index use url_for. Simulated both proxy styles: owner link, index, room/tracker/sphere/player/not-hosted pages all prefixed, static served; smoke ok. Notes: [Self-host proxy](20261104_selfhost-proxy.md).
- 2026-11-04: Self-host settings box no longer resizes with the help text (user): the rows+detail area is fixed to the rows' height, the help pane scrolls. Measured: box 14 lines for every setting at 120 and 80 columns (help up to 9 lines at 80 scrolls in 6).
- 2026-11-04: Self-host: Open room / Wake room moved from the global row to a compact one-line bar under the tabs ("Open room ^B", "Wake room ^W", "loaded ..."); the game name left the room text (it is in the tab; with one game, no tabs, the heading reads "Room: <name>"). pty render (1 and 2 games), smoke self-host ok, wake disabled-when-stopped test ok.
- 2026-11-04: Games box: Enter (or the new Show button) on an active game closes the box and shows that game on the main screen (alternative to tabs, user); inactive ones say "Activate it first". Activate/Deactivate is button-only now; a click only highlights (GamesList binds Enter itself, OptionSelected from clicks ignored). Headless: Enter shows the second game (tab follows), click leaves the box and activation alone.
- 2026-11-04: Games box: Show button dropped (user); Enter or a click on an active game shows it (box closes). Back to three buttons (Activate/Deactivate, Delete, Back). Headless: Enter and click each show the chosen game.
- 2026-11-04: Games box final: Enter/click only select a game; buttons Show (plain; active games only), Activate/Deactivate (blue), Delete, Back (user). Headless: Enter+click stay in the box, change nothing; Show brings the game to the front.
- 2026-11-04: Release prep: [reports/20261104_v0.6.8-lite.5-6.md](../reports/20261104_v0.6.8-lite.5-6.md) written (lite.4 was tagged at 944c4e20, so its "(draft)"
  title dropped); plan reminders, architecture date and memory refreshed.
- 2026-11-04: Minecraft Dig (user apworld) crashed with OSError EIO in a file picker: its func (run_client_threaded) starts the client in a daemon thread and returns, so aplite moved on/exited while the picker child still owned the terminal. components._run_func now joins threads a func started if it returned within 1s. pty check: picker stays up (old code: aplite exits under it); smoke ok. Users' "text client connects but shows nothing" still unreproduced: asked for logs/terminal/OS/AppImage-or-source.
- 2026-11-04: Text Client "connects but nothing shows" (2 users; not on the user's host): NetUtils' `import _speedups` with no compiled module has pyximport build it, and setuptools' parse_command_line sets the root logger to WARNING, so every INFO line (Connecting, Enter slot name, chat, /help) vanished. Dists ship only the .pyx; the user's host has a compiler/cached build. Fix: __main__.load() restores the root level after `import CommonClient`. Smoke connected now checks /help output (verified it fails without the fix).
- 2026-11-04: Ctrl+Q/Ctrl+L hung while a client waited for slot name/password: upstream CommonContext.shutdown awaits server_task before answering input_requests (deadlock). tui.console_loop's finally now closes the socket, then answers requests with None until server_task ends (5s cap; covers password-then-slot chains). pty: Ctrl+Q exits 0 at slot and password prompts, Ctrl+L reaches the launcher; smoke ok.
- 2026-11-04: SNI bundled (user report: SNI client "won't start"; they'd picked their home folder as sni_path since dists had no SNI). build_dist.sh `sni` step downloads pinned SNI v0.0.100 (upstream's SNI_VERSION; cache build/sni-dl) into app/SNI: manylinux_2_28-amd64 (as upstream picks) / windows-amd64. Flattened (Linux tar has a top folder), exec bit kept. Dists grew ~6MB (tar.gz) / ~10MB (zip). Can't run SNI in the musl container; launch untested here.
- 2026-11-04: SNI fallback (user): components Override "SNIClient" -> _use_bundled_sni(): reads sni_path raw (normal access opens the picker when missing), resolves like launch_sni; if no SNI there but app/SNI has one, sets sni_path "SNI" for this run (host.yaml untouched: autosave doesn't run, aplite exits via relaunch) and logs it in the SNES tab. pty with a stand-in SNI/sni: wrong folder, missing path (no picker), default all start it; smoke ok.
- 2026-11-04: lite.6 tagged by the user (ea7c84a7); notes in [reports/20261104_v0.6.8-lite.5-6.md](../reports/20261104_v0.6.8-lite.5-6.md).

## 2026-11-04 (games modal keys)
- Noted Windows data locations + upgrade advice in [Windows distribution](20261102_windows-distribution.md) (all user data in the unzipped folder;
  only %LOCALAPPDATA%\Archipelago\Cache outside, shared with official AP, harmless).
- Self-host Games modal: footer bindings Enter=Show, Space=Activate/deactivate, Delete=Delete, Esc=Back. Click on a
  game only highlights it (GamesList overrides OptionList._on_click); Enter shows. (user committed).
- Universal Tracker (community tracker.apworld) support: aplite/tracker.py adds a Tracker tab (before Hints) for any
  ctx with tracker_core. UT's page (ctx.tracker_page: addLine/resetData/data/refresh_from_data) and summary labels
  (ctx.tracker_*_label.text) are duck-typed -> plain stand-ins, ctx.ui stays None (map code off). Colors: core's
  get_ut_color set to return group names, [color=...] markup -> Rich styles (summary labels use UT's module-level
  get_ut_color = DD00FF without kivy -> unstyled). Filter: FilterInput, Ctrl+F focuses it, Esc on empty -> command box.
  Tested e2e: local ChecksFinder seed + temp Players/Tester.yaml, UT listed 5 tiles, summary, filter ok. Smoke ok.
  Known UT bug in no-GUI: /toggle_auto_tab touches ctx.ui (crashes). (user committed).
- Launcher favorites bug: only the first favorite of a session persisted. Utils.persistent_store caches the passed
  list object, so later in-place changes compared equal and skipped the write. Fix: pass a copy (launcher.py).
  Reproduced/verified with a standalone persistent_store test. (user committed).

## 2026-11-05
- Users: the four item kinds share a color. Cause: upstream sends ANSI names, Textual maps them through Monokai
  (dark) where red == magenta (progression = trap = your name); Alabaster (light) is fine. Textual themes have no
  ANSI palette of their own. scripts/aplite/monokai.py prints both palettes.
- Decision (user): editable per-role colors (dark + light each), not palette slots; defaults unchanged (collision
  kept); hint statuses are roles; ANSI themes keep the terminal palette; no trap symbol; no theme-variable swatches.
- Built: aplite/colors.py (roles, RoleParser marker colors, RoleFilter draw-time line filter so theme switches
  recolor old lines), aplite/theme_explorer.py (ctrl+p "Theme explorer" + ColorPicker), tui hints table uses roles.
  Found: hints table's "salmon"/"plum" were invalid Rich colors (Avoid/Priority never colored); light "white"
  (unspecified) = Alabaster background, default now #000000. Headless test (dark/light/ansi recolor, edit, picker,
  reset) + pty check + smoke 26 ok. Uncommitted in the main repo.
- glyphs: command palette's 🔎 (textual command.SearchIcon) -> symbol "search" (► / >). Checked in a pty, both modes.
  Its CSS hard-codes color #000 -> replaced with $foreground (glyphs._install patches DEFAULT_CSS).
- Palette entry renamed "Client Colors" / "Items, players, locations, hint statuses" (user). Code names stay theme_explorer.
- Client Colors polish: swatch text dark/light from theme vars, table cursor keeps cell colors (cursor_*_priority=renderable) + blurred cursor background; ColorPicker reworked combobox-style: hex fields above a non-focusable Swatches grid, arrows in a field pick (HexInput bindings), typing jumps the grid, Default sets both. ptydrive: left/right keys.
- ColorPicker grid: 12 hues x (8 full-saturation lightness + 4 muted) + grays = 156 (fits 80x24).
- Picker grid now OKLCH: 12 hues from 29deg, 6 vivid rows (max in-gamut chroma) + 6 muted rows (chroma 0.05) at L .35-.85, sRGB gray row. scripts/aplite/pickergrid.py prints it.
- Picker grid replaced (user: OKLCH colors did not go well together) with Endesga 64 | BLK NX64 side by side, 8x8 each as published (16x8, 127 unique: #FFFFFF in both). Constants in theme_explorer.py; source files ignore/*.hex.
- NX64 FFFFFF -> E3EFFA (continues its blue ramp; no duplicate with Endesga). 128 unique.
- Wrap-up 2026-11-05: user committed the Client Colors work (ec86aaa6..87afc4ba). Smoke 26 ok. Note: the user's
  aplite.yaml has `colors: {}` (Reset all writes an empty dict; harmless).
- Role "used for" texts (user): progression "items considered by logic that unlock progress", trap "harms a player", location "a check".
- 2026-11-05: Code review #4 (maintainability, all of aplite/ + shell scripts, b.7 @ 0c3b4eab): findings in [reports/20261105_code-review-4.md](../reports/20261105_code-review-4.md) (8 high, 7 medium, nits). Nothing changed yet.
- 2026-11-05: Review-4 refactor (user: do all items, keep testing). New scripts/aplite/behavior.py (headless pilot, written and
  passing on the old code first; ~170 checks). Changes (uncommitted, b.7): master_detail owns editor scaffolding (side
  list, detail pane, heading, int/str/path editors, browse, reset, cycle); selfhost SettingsScreen -> ServerSettingsScreen
  on it, selfhost.SETTINGS table (default/description/path) replaces DEFAULTS+DESCRIPTIONS+PATH_KEYS; FileBrowser widget
  shared by FilePicker and Generate GUI (messages replace screen.update_folder(); drag and drop now also in Generate's
  tree); webhost.game_picker for Host + Self-host (both start in output/); colors.hint_roles/theme_mode,
  glyphs.redraw_all; glyph symbols on/off (self-host uses them: simple mode); aplite.write_atomic (also prefs,
  config.yaml, games/*.json now atomic); site_pages.py (page wrapper, official-site redirect); prompt relay order =
  ask()'s; Web Options no webbrowser fallback (matches Host's documented choice; notice instead); requirements.py --each
  (aplite.sh + build_dist), version.py --upstream (build_dist, release.sh now needs uv), aplite/aplite.cmd file;
  small helpers (choice_names, raw, first_enabled, has_options_page, NOT_A_NUMBER...). Smoke self-host check extended
  (index redirect, official-site redirect, not-hosted page). Results: pyflakes clean, behavior ALL OK, checks 225 ok,
  keys ALL OK, smoke 26/6; dist rebuilt in a scratch clone = baseline listing + 2 new files, aplite.cmd byte-identical.
  Found: /faq/en (no slash) 404s on self-host instead of redirecting (old behavior, left). Slip: used git stash once
  to compare (restored at once); baseline comparisons now via scratch clones.
- 2026-11-05: Plan: import old Host .apsave into self-host (later); ColorPicker non-truecolor notice (measured grid
  collapse 128 -> 86 colors at 256, 15 at 16). Wrap-up: review-4 refactor uncommitted in b.7 (new files site_pages.py,
  aplite.cmd need git add); manual test list for the user in [todo](../todo.md) Reminders.
- 2026-11-05 (later): user committed review-4 as b0be34f4. Scroll-pane focus: master_detail.TextScroll (VerticalScroll
  that only takes focus when it overflows) for settings/Options Creator #doc (top line turns $border on focus) and
  Self-host Games #games-detail (tall border like the list); Generate modal #gen-log tall border; Web Options log top
  line on focus. Client tab logs left as is (border would cost rows). behavior + smoke OK.
- 2026-11-05 (later): side-list collapse width is now per screen (MasterDetailScreen.NARROW): host.yaml editor 100,
  Options Creator stays 140. behavior + smoke OK.
- 2026-11-05 (later): Esc on the rows (Options Creator, host.yaml) moves to the side filter, showing the list if hidden;
  self-host Settings box still closes. New behavior.py check. Rule in [Keyboard rules](20261103_keyboard-rules.md). behavior + smoke OK.
- 2026-11-05 (later): Ctrl+B Browse now shown in the footer only while a path editor is up (MasterDetailScreen
  check_action + refresh_bindings after each editor build); host.yaml + self-host Settings. behavior checks added.
- 2026-11-05 (later): FilteredTree hides its root line (".." on top, cursor starts past it); Generate GUI tree border
  title shows the folder. Found: host.yaml Ctrl+B opens the saved settings_browse_dir instead of the path's folder
  (action_browse passes the path's folder as default_dir, pref wins); behavior check fails since the user's
  aplite.yaml got that pref. behavior otherwise OK, smoke OK.
- 2026-11-05 (later): fixed Ctrl+B start: path's folder (start=) beats the saved browse pref, then home. behavior test
  now saves a pref first. behavior + smoke OK.
- 2026-11-05 (later): file trees: FileBrowser puts a bold FolderLabel (folder only, cut from the left) above the tree
  in one .tree-box (Generate's border moved to the box, :focus-within); FilePicker header lost the path; Generate's
  border title dropped. behavior + smoke OK.
- 2026-11-05 (later): file trees: Enter (or a click on a folder's name) opens the folder as the tree's folder
  (auto_expand off); Space / Right expand in place. keyboard.md rule; behavior checks. behavior + smoke OK.
- 2026-11-05 (later): user ran the whole manual test list (review-4 + this session's changes: scroll-pane focus, Esc
  rows -> side, host.yaml collapse width, footer Browse, tree root/folder line/Enter opens, browse start): all good.
  Removed from [todo](../todo.md).
- 2026-11-05: lite.7 changelog written ([reports/20261105_v0.6.8-lite.7.md](../reports/20261105_v0.6.8-lite.7.md)); user releasing.
- 2026-11-05: swept custom_worlds for client GUI additions -> [World GUI tabs](20261105_world-gui-tabs.md). Tab candidates: SMS, Luigi's
  Mansion (+ counters: Warioworld, Melee, DKC; Cave Story launcher is interactive). Found unguarded ctx.ui uses
  (Warioworld, DKC, LM) and SMS ticket-mode flag write gated on ctx.ui. Nothing changed.
- 2026-11-05: aplite/client_fixes.py (user: reshape state per world, not patch functions; import patch ok): NullUI
  ctx.ui for Warioworld + Luigi's Mansion, scoped kvui stand-in while Warioworld's client imports (it couldn't load at
  all), DKC handler no-op handle_barrel_label. scripts/aplite/client_fixes_check.py ALL OK, behavior + smoke OK. Upstream
  report drafts in [World GUI tabs](20261105_world-gui-tabs.md) (not posted). Not tested with the actual games.
- 2026-11-05: user committed client fixes (4cca3986); lite.7 changelog updated with them (not tagged yet). Wrap-up.

## 2026-11-06
- Notes turned into an mkdocs wiki (new global rule): index.md per folder, ignore/mkdocs.yml (material, docs_dir claude),
  build: `uvx --with mkdocs-material mkdocs build --strict -f ignore/mkdocs.yml` (passes). uv installed via pip
  (`pip install --user --break-system-packages uv`). Moved architecture / core-hooks / selfhost-proxy to design/,
  review-4 to reviews/; keyboard.md and world-gui-tabs.md stay in research/ (aplite source comments point there).
  Note references converted to relative links; untracked scripts/__pycache__.
- Discussed: keep notes as plain markdown (not a database: git diffs, grep, mkdocs). If history.md grows unwieldy,
  split per month (history/2026-11.md). No nav: in mkdocs.yml (root index covers order). Wrap-up.
- Investigated apworld_manager.apworld not working: kivy path skipped (gui_enabled False), curses fallback needs
  utils.curses_utils (absent in 0.6.8) so it prints a message and exits. Documented in
  [APWorld Manager](20261106_apworld-manager.md); fix added to plan. No code changed.
- Built aplite/apworld_manager.py: Textual front end for the APWorld Manager apworld (override keyed by its
  launch_client; CLI args go to its kv_app.launch). Uses its own world_manager API; messagebox captured during installs.
  Headless real-fetch + mocked install tests OK, smoke OK. Details: [APWorld Manager](20261106_apworld-manager.md).
- apworld_manager: list got height 1fr (screen scrolled, bottom hidden; user report).
- apworld_manager: worked around its uninstalled-world latest-version pick (major.minor.micro ties; Balatro got 0.1.9a0). 171/806 worlds affected.
- apworld_manager: installed version + size in details; Ctrl+T delete (press twice to confirm, bundled refused).
- apworld_manager: size right-aligned in details, theme green/yellow/red (<1 MB / <10 MB / >=10 MB).
- Measured self-host memory in the container (default worlds only, 1 ChecksFinder room awake): one
  `aplite.selfhost.server serve` process, RSS 214 MB (PSS 202), + 14 MB resource tracker. Idle 90 s after
  clear_refs: only 7 MB Referenced, so ~95% is cold and swappable. Musl build; user's AWS box saw ~250 MB.
- Correction: rooms run in a separate hoster process that renames itself (`MultiHoster0`, cmdline has no "python"),
  missed by the first measurement. Real total: server 214 MB + MultiHoster0 84 MB + resource tracker 14 MB ≈ 310 MB.
  1, 2 and 3 awake rooms (room_count 3): still one hoster at 84 MB, no per-room copy. Test runs left orphan hosters
  holding the game ports when only the server was killed; cleaned up. Kill `MultiHoster*` too in future tests.
- tracker.py: UT tracker list keeps its scroll position across updates (user report: jumped to top; clear_options + highlight restore). Headless test: scroll 80 -> 80. Not tried with real UT.
- tracker.py: highlight and top visible line now follow their entry's text (find_nearest) when UT adds/removes lines above. Headless: +5 above -> scroll/highlight +5 on same entry; -8 -> -8. Assumes one line per entry.
- Wrap-up: lite.8 notes drafted (reports/20261106_v0.6.8-lite.8.md); code changes (apworld_manager.py, components.py, tracker.py) left uncommitted for the user.
- Bug (user report): ANSI themes + Client Colors froze. ThemeExplorer.fill passed get_css_variables() background/foreground
  (Textual CSS values; `ansi_default` under ANSI themes) into a Rich Style -> ColorParseError on open/theme switch; Rich's
  traceback (show_locals) then failed on the half-built Style. Fix: swatch text uses _contrast(value) (black/white per
  swatch), no theme lookup. Headless repro (ANSI open, switch dark/ansi-light, picker) OK; smoke + behavior OK.
- ANSI themes had no visible highlight in our filter-field lists (launcher, editors: the list is never focused, and
  Textual's ANSI themes set block-cursor-blurred-* to ansi_default). nav.register_ansi_themes re-registers ansi-dark /
  ansi-light with blurred cursor ansi_blue (other themes untouched). Tried reverse first: Textual 8.2.8's
  Widget.get_visual_style drops reverse. Gray (ansi_bright_black) rejected: it's the background in e.g. Solarized dark.
  Launcher headless: highlighted row "on color(4)"; smoke + behavior OK.
- ANSI themes: unfocused box outlines were bright white. Cause: glyphs._blurred_box draws them in the widget's background
  color, which under ANSI is ansi_default (as a foreground = default text). Now ansi_bright_black (gray) there; hex
  themes unchanged. Focus border cyan for ansi-dark (now ansi_magenta) considered; user wants to see purple + gray first.
- ansi-dark focus border: ansi_cyan (was ansi_magenta, too dim per user). In register_ansi_themes; ansi-light keeps blue.
- ansi-light unfocused outlines: ansi_white (light gray) instead of bright_black; glyphs notes the rendering app's
  theme.dark alongside _focused. Smoke + behavior OK.
- ansi-light unfocused list highlight: ansi_cyan (dark default text on blue was unreadable); ansi-dark keeps blue.
- Launcher keeps its scroll position when the list rebuilds (loading finished, favorites; user report: reset after
  loading). combo.keep_scroll(options): restore scroll_y after refresh, then scroll_to_highlight. Not on filter typing.
  Headless: scroll 12 -> 12 (was -> 7). Smoke + behavior OK. Sweep for other in-place list refills started.
- Keep position on in-place refills (from a sweep): apworld_manager.fill(keep_position) after load/install/delete (same
  world by id, else same row; scroll); generate_gui recheck (keep_scroll); settings_editor external editor (section,
  row, both scrolls; side OptionHighlighted prevented during reload); theme_explorer fill keeps scroll_y. Headless
  tests OK for each; smoke + behavior OK. Left: file picker Ctrl+T tree reload (in plan), Options Creator first load.
- checks.py editors: 17 flaky failures (NoMatches '#random-low' from a late Select.Changed after the editor was
  rebuilt). Pre-existing: A Short Hike fails 3/8 runs on both HEAD (git archive copy) and current code.
- checks.py editors race fixed: Select.Changed posted on mount was handled mid-build (screen loop runs while the build
  awaits mounts) before #random-low existed -> random_variant_changed crashed the app (the #doc-text failures were the
  aftermath). master_detail.editor_event also drops events while _editor_lock is held. Race script (8 sweeps of
  A Short Hike) failed on sweep 1-2 before, none after; checks 227/227 twice; behavior, smoke, keys_check OK.
  The real timer path didn't reproduce in 70 rebuilds, but it's the same mechanism.
- High-contrast theme (user request; user decisions: dark only, uses the dark client colors, yellow focus + cyan
  unfocused highlight, dim -> light gray). nav.HIGH_CONTRAST (pure hex colors so 16-color terminals map them exactly),
  nav.register_themes (was register_ansi_themes). Custom theme variables: aplite-outline (glyphs: unfocused block
  outlines; replaces the ANSI dark/light special case) and aplite-dim (colors.RoleFilter swaps dim for it on dark
  backgrounds, drops dim on light ones: gray on the cyan/yellow cursor was unreadable). Patched OptionList's
  unfocused-highlight rule to use $block-cursor-blurred-foreground (was $foreground: white on cyan); ansi-dark's
  unfocused highlight text is now bright white (was default).
- Hardcoded client colors moved into the role table (9 roles, 22 total): tracker in logic / out of logic / glitched /
  hinted / hinted in logic / hinted glitched, echoed commands, connected (also self-host "Running"), not connected.
  Headless render checks per theme; smoke + behavior OK.
- Launcher names: upstream "Generate" -> "Generate (old)" (like Host (old)), aplite's "Generate GUI" -> "Generate Seed"
  (not really a GUI). components.RENAMED holds both (old names still work on the command line);
  rename_old_host -> rename_old_components (OLD_DESCRIPTIONS by (script_name, name)). Notes/comments still say
  "Generate GUI" for the module (generate_gui.py). Favorites are stored by name: a favorited "Generate GUI" drops off.
- APQuest Client listed as "(needs full GUI)" and not launchable (its game is a kivy window; it always crashed):
  components.Override(supported=False), keyed by worlds.apquest.components.run_client. Direct launch prints the
  unsupported message. Dropped from smoke's EXPECTED_FAIL (smoke only launches runnable components).
- lite.8 changelog brought up to date with everything since lite.7 (user releasing; future work -> lite.9).
- Wrap-up: aplite architecture updated (themes, roles, keep_scroll, editor_event, renames, supported=False); lite.8
  changelog final; all aplite code changes left uncommitted for the user.
- Correction: the user had already committed all of it and tagged v0.6.8-lite.8 at 70a0846a. Next is lite.9.

## 2026-11-06 (meta.yaml)
- Generate Seed: meta files (user report: "Fix or remove first: meta.yaml", row label "?"). check_yaml detects a meta
  file by `meta_description` in its last document (the one Generate.py reads) and skips the game check; Entry.meta holds
  the description. GenerateModal copies it unnumbered as `meta.yaml` (Generate.py only recognizes
  `<player_files_path>/meta.yaml`; the numbered copies would have been read as a player YAML). At most one meta file,
  at least one player YAML. Tested check_yaml on the template meta.yaml; smoke + behavior OK (after a container reset:
  setup-env.sh). Not tested: a full generate with a meta file. Changelog: lite.9 started.
- host.yaml `generator.meta_file_path` sets the meta file's name/location (relative = under player_files_path); upstream
  Generate applies it automatically whenever that file exists. GUI now matches that and allows an explicit pick:
  `host_meta()` resolves host.yaml's meta against the real player folder; GenerateModal always passes
  `--meta_file_path` (picked meta copy -> `meta.yaml` in temp; else host_meta's absolute path; else a missing
  `meta.yaml` = none). action_generate logs "Using the host.yaml meta file ..." or "X replaces the host.yaml meta file".
  Tested host_meta with/without Players/meta.yaml (uv run --python 3.13, minimal deps); not run in the full GUI.
  Follow-up: full test after setup-env.sh. Generate end-to-end (--skip_output) for all three cases logged the right
  `Meta: <path>` (none / Players/meta.yaml / picked copy); smoke 26 ok, 0 unexpected.
- Agent env/test/safety rules moved from memory into the repo's `.claude/CLAUDE.md` (gitignored, auto-loaded) so
  setup-env.sh stops getting skipped; memory trimmed to a pointer. Project facts stay in the wiki (aplite architecture).
- Generate GUI meta line: `Label#meta` under the YAML list (yellow, one line, ellipsis), via GenerateScreen.update_meta()
  on mount/add/remove/recheck: "Meta: X (from host.yaml): desc" / "Meta: X[, replaces host.yaml's Y]: desc" / red
  "Only one meta file allowed" / hidden. New behavior.py check generate_meta (patches host_meta). behavior ALL OK,
  smoke 26 ok.
- Wrap-up: lite.9 changelog, aplite architecture (generate_gui meta handling), plan (meta loose end) updated; wiki builds.
  aplite/generate_gui.py changes left uncommitted for the user.
- 2026-11-06: Linux tar.gz as a drop-in for the official tar.gz (user request). Was: data in ArchipelagoLite/app (code
  folder: lost on update, nothing upstream users would find). Now: data in the top folder via APLITE_DATA_DIR
  (AppRun, tar only) -> aplite/datadir.py sets Utils.user_path; core edit in worlds/__init__.py keeps custom_worlds.
  Decisions: startup hook over patching Utils; auto-move old app/ data (shipped-file list from build_dist, skip
  clashes, modal + changelog); tar only (not source, AppImage, Windows); archipelago:// / desktop entry left alone.
  Open Patch starts in user_path. Tested: migrate on a fake tree, real process paths (user_path, worlds.user_folder,
  Players) with the repo as app/, modal via Textual pilot, smoke 26 ok (one cold-cache picker flake). Untested: a
  real built tar.gz on the host.
- 2026-11-06: same data folder for the Windows zip (user: only if official Windows keeps data in its root; it does:
  Utils.home_path has no Windows branch -> local_path, inno_setup.iss grants users modify on {app}). aplite.cmd sets
  APLITE_DATA_DIR; build_dist `shipped()` writes app/aplite/_files.txt for both trees. Verified in a full build_dist
  (lists in tar.gz + zip, CRLF cmd); smoke 26 ok. Untested on real Windows.
- 2026-11-07: Burnout 3 client exited at once. Two causes: (1) its run_client starts the client in a
  multiprocessing.Process (stdin /dev/null, no TUI) -> generic fix in components._run_func: a Process the func itself
  starts runs in-process (upstream's LauncherComponents.launch does the same without kivy). (2) B3Client.async_main
  without GUI awaits server_task, which ends with no address (upstream --nogui is broken too) -> client_fixes entry
  with new `after_import` hook: gui_enabled=True + PS2Context.run_gui starts aplite's TUI as ui_task. Tested in a pty
  (TUI, /showmedals, ctrl+q) + smoke 26 ok. Not tested against PCSX2 or a server.
- 2026-11-07: profiled world load (3.2s here; 2.8s world imports): osu get_song_data O(n^2) 0.6s (upstream bug),
  AutoWorld data_package_checksum 0.37s (core; left), zip read + bytecode cache 0.57s, pyximport _speedups 0.23s.
  Rejected: lazy per-component world loading (no safe way to know which components need every world) and a
  fork server (for now; launcher already shows a cached list while loading). Done: compiled `_speedups` via new
  aplite/build_speedups.sh (Cython + zig from PyPI via uvx, pinned; user chose zig over gcc, container judged
  overkill). build_dist ships linux .so (glibc >= 2.14) + Windows .pyd (imports UCRT like MSVC builds; untested on
  Windows); aplite.sh builds it on dependency sync. Verified: LocationStore tests pass on the zig build, full
  build_dist, smoke 26 ok; load 3.22 -> 3.08s.
- 2026-11-07: osu! fix without upstream (user: apworld devs rarely fix things): aplite/source_patches.py, exact
  block match + replace in bytecode_cache's zipimport hook (zipped apworlds only; self-disables when the world's code
  changes). osu get_song_data dedupe by id: same 7174 entries, 0.595s -> 0.024s; load 3.08 -> 2.52s; smoke 26 ok.
- 2026-11-07: Burnout 3 moved from client_fixes (after_import hook, removed) to a source patch: no-GUI branch awaits
  ctx.exit_event instead of server_task (the upstream fix); aplite's TUI fallback starts the console. Other
  client_fixes stay runtime (NullUI covers scattered ctx.ui calls, robust to updates). Pty test + smoke 26 ok.
- 2026-11-07: fork launcher designed, not built (user wants to think): [Fork launcher](../discussions/20261107_fork-launcher.md).
  Decided so far: ctrl+C quits the app (parent waits for the child first), no user setting (env escape hatch).
- 2026-11-07: user: other machines take 10-20s to load (where unknown). Bytecode cache now one file per apworld
  (aplite/cache zipcode/, marshal dict keyed by zip-directory CRC32+size, version = MAGIC + source_patches hash);
  hooks zipimport._get_module_code so hits skip decompression. Old per-module cache dir removed on start. 1234 -> 39
  cache files, warm load 2.52 -> 2.24s (Linux; Windows likely more, unmeasured); cold 3.44s. Tested hit/invalidation
  with a scratch zip, osu patch on a hit, smoke 26 ok, behavior all ok. Still open: startup timing log (proposed),
  built-in worlds' ~1500 __pycache__ files.
- 2026-11-07: dists ship core worlds as .apworlds (aplite/pack_worlds.py, user: "what upstream does", ship source).
  Scratch-copy test: same 82 worlds, none failed; opens 2201 -> 1207, listdirs 702 -> 317. Found the per-apworld
  cache read with marshal.load(f) (~2.5x slower than loads(f.read())): fixed; packed load then equals folders on Linux
  (1.00s), repo + custom worlds 2.24 -> 2.13s. Built dists: 70 apworlds, Windows app tree loads all 82 worlds. Smoke
  26 ok. Windows gain unmeasured.
- 2026-11-07: startup timing in the aplite log (aplite/load_timing.py, later renamed startup_log.py, user OK'd if no downside): reuses upstream's
  WorldSource.time_taken (no import hook), bytecode_cache hit/compile counters. Example here: "worlds loaded in 2.19s
  (118 worlds, 1.59s in world imports; apworld code cache: 1234 hits, 0 compiled); slowest: pokemon_platinum 0.19s,
  ...". Smoke 26 ok. Next for slow machines: ask reporters for this line.
- 2026-11-07: startup_log.py also logs "aplite <version> (<install type>), _speedups: <compiled|pyximport build|not
  available>" (OS/Python were already in upstream's first line). Ask the Windows tester for this line to confirm the
  .pyd. Smoke 26 ok.
- 2026-11-07: Windows 10 LTSC test VM on the user's host (qemu, VNC for the user), SSH from the container via
  <windows-vm> + paramiko; key installed, password login off. [Windows startup measurements](20261107_windows-startup-measurements.md).
- 2026-11-07: first Windows VM measurements vs the lite.8 release: first start 26.4s -> 13.2s, warm 3.5 -> 2.7s,
  after reboot 5.8 -> 4.2s; zig _speedups .pyd loads on Windows. Table in [Windows startup measurements](20261107_windows-startup-measurements.md).
- 2026-11-07: VM with the user's 39 custom apworlds: first start 11.1 -> 7.5s, warm 5.9 -> 3.8s, after reboot
  14.7 -> 7.3s (lite.8 -> new). Found missing msvcp140.dll in the Windows dist (dolphin_memory_engine worlds fail on
  fresh Windows; also lite.8) -> plan. VNC reachable from the container (vncdotool); handoff doc
  the local private Windows VM notes for other projects.
- 2026-11-07: Windows dist ships the VC++ runtime DLLs next to python.exe (msvc-runtime 14.51.36231 wheel, pinned
  sha256, + its license), as upstream's installer runs vc_redist. Verified on the VM: all 120 worlds load (Luigi's
  Mansion included). Linux dists unchanged.
- 2026-11-07: Windows profiling (see [Windows startup measurements](20261107_windows-startup-measurements.md)): ~5ms per first file open after
  reboot regardless of size; dist .pyc all recompiled on first start (zip timestamps); 265 apworld zip opens. VM work
  moved under C:\ArchipelagoLite (shared VM, user request).
- 2026-11-07: build_dist compiles .pyc with --invalidation-mode unchecked-hash (zip timestamps made Windows recompile
  all on first start); bytecode cache is one file (apworld-code.bin, all apworlds, prunes missing ones) instead of one
  per apworld. VM with custom worlds: first start 16.8 -> 8.6s, after reboot 7.3 -> 5.85s, warm ~3.65s. Linux warm
  2.24 -> 2.13s. Smoke 26 ok.
- 2026-11-07: tried a zipped stdlib (python313.zip) on the VM: ~0.25s off imports after reboot, totals in the noise;
  dropped (and site-packages zipping with it). Remaining after-reboot ~5.8s: ~1s Python start + imports, ~3.9s worlds.
- 2026-11-07: verified after the speed work: local smoke 26 ok, behavior all OK, checks 231 ok (user files untouched);
  Windows dist on the VM: Generate (ChecksFinder) made a seed zip, launcher via aplite.cmd over VNC (61 components incl.
  custom clients), Text Client, ctrl+L back (relaunch), Burnout 3 client opens and quits cleanly, log line "(Windows
  zip), _speedups: compiled". vncdotool `type` doesn't shift ':' (typed ';'): avoid shifted chars.
- 2026-11-07: lite.9 changelog checked against v0.6.8-lite.8..b.9 (incl. the main-branch commits: data dir,
  meta file): complete; Burnout line now mentions the generic in-process fix. Apworld manager repo link + version
  picker estimated and parked in plan (user releasing lite.9 without them).
- 2026-11-07: user tagged v0.6.8-lite.9 at ae35edd8. Next work goes to lite.10.
- 2026-11-07: why lite.9 dists shrank (measured on the 70 packed core worlds): as .apworlds they ship no .pyc
  (compileall skips zips; compiled into the bytecode cache on first start). Old layout (source + unchecked-hash .pyc)
  77 MB on disk / ~22 MB compressed vs 13.6 MB of .apworlds: ~8 MB less per dist, partly offset by the VC++ runtime
  (Windows) and SNI. lite.8 asset sizes not compared (no gh in the container).
- 2026-11-07: tried timing the official 0.6.8 launcher on the Windows VM (installed to C:\ArchipelagoLite\official).
  Kivy dies there (needs OpenGL 2.0, VM has GDI 1.1; no ANGLE bundled). Its window appeared at 8.5-8.7s (warm,
  built-in worlds) before the GL error, vs our 2.7s warm worlds loaded. Dropped further testing (user: Linux already
  showed Lite is much faster). Fix if needed: Mesa llvmpipe opengl32.dll next to the exe.
- 2026-11-07: Install/Update Apworlds: repo link line (Ctrl+O opens) and a version picker (Ctrl+N; downgrades confirm
  with a second Enter, prereleases labeled). Details: [APWorld Manager](20261106_apworld-manager.md).
- 2026-11-07: the manager's launcher entry is now "APWorld Manager" (own description; the old name still works as a
  CLI target via RENAMED; favorites saved under old names map through RENAMED). App title matches.
- 2026-11-07: version picker marks re-uploaded releases "replaced with <newer>" (Balatro post2 serves post3).
- 2026-11-07: ColorPicker note when the terminal shows 256/16 colors (app.console.color_system; measured under a pty:
  COLORTERM=truecolor -> truecolor, TERM=xterm-256color -> 256, xterm/linux -> standard; headless reports 256).
  Self-host New game: AlreadyLoaded modal (Cancel focused / Load another copy) when the zip's path or name (AP_<seed>)
  matches a loaded game. checks.py `glyphs` group runs glyphscan.py in simple mode (child process, GLYPHSCAN_PROTECTED
  skips its nested backup); scan now also covers Generate Seed, self-host (main, Games, AlreadyLoaded), Client Colors
  + picker, the apworld VersionPicker (fake versions); CP437 blocks count as safe (matches glyphs.SAFE_BORDERS).
  behavior ALL OK (new checks), checks 232 ok, smoke 26 ok.
- 2026-11-07: Options Creator quick fix: Save keeps a multi-player file's other players (behavior check). Multi-player
  design agreed (todo.md), not started. Keys: Ctrl+N/B are the tab keys everywhere (user: Ctrl+PgUp/PgDn taken by
  their terminal too): self-host rooms gained them; self-host New game Ctrl+N -> Ctrl+O, Open room Ctrl+B -> Ctrl+T,
  Browse (host.yaml editor, self-host settings) Ctrl+B -> Ctrl+O, APWorld Manager versions Ctrl+N -> Ctrl+Y.
  Rule R8 in research/20261103_keyboard-rules.md. lite.10 changelog draft started. behavior ALL OK, checks 232, smoke 26.
- 2026-11-07: saved a user's 8-player YAML as a test file ([Multi-player YAML example](20261107_multi-player-yaml-example.md)); 6 of its games not installed here.
- 2026-11-07: Options Creator multi-player YAMLs built (aplite/options_creator.py): Player dataclass per document
  (screen's game/values_by_game/loaded are views of the shown player); Tabs #players shown with 2+; Ctrl+Y PlayersMenu
  (new/add/export/remove); Ctrl+N/B switch; raw players (game not available: one RAW row, YAML editor over the
  document minus name; also single YAMLs); weighted games ask on first show; Player.document() writes as loaded unless
  edited (edited set) or the game changed, and every edited game's section. Generate Seed already flags missing games
  per player (checked with the example). behavior options_players (37 checks), glyphscan options-players; behavior
  ALL OK, checks 240 (118 games), smoke 26, keys_check OK.
- 2026-11-07: Options Creator tabs: arrowing through the focused tab bar keeps focus there (Ctrl+N/B still focus the
  editor); behavior checks added.
- 2026-11-07: user tried multi-player YAMLs by hand with the example: works well.
- 2026-11-07 wrap-up: session covered the official-launcher timing attempt (VM, Kivy needs GL 2.0), APWorld Manager
  (rename, repo link, version picker, replaced-with label), colors note, self-host already-loaded modal, glyphs check
  in checks.py, tab keys (Ctrl+N/B everywhere), Options Creator multi-player YAMLs + tab focus fix. User committed the
  code (main repo clean); lite.10 changelog draft in changelog/. Next suggested: file picker Ctrl+T, self-host console
  keys.
- 2026-11-07: multi-slot client research (protocol: one socket per slot to act, one socket can read all hints/status;
  Hydra survey) in research/20261107_multi-slot-protocol.md. Decided: build it into aplite (not an apworld), Hydra-core scope only,
  target the release after lite.10; todo.md has the scope.
- 2026-11-07: lite.10 released (v0.6.8-lite.10 at 9bacc505). Next work goes to lite.11.
- 2026-11-07: real-world load report (Windows, 137 user worlds): 17.4s, slowest sadx 2.69s, silksong 2.49s, dk64 0.97s.
  Profiled here: sadx = pascal_to_space (12 regexes, 232k calls at import); added a memoize source patch (1.37s ->
  0.16s measured). silksong (compile_room_graph, real logic work) and dk64 (big randomizer + protobuf imports) have no
  cheap fix; left alone.
- 2026-11-07: Windows VM check (morning "new" build, no sadx patch): adding sadx+silksong+dk64 to the 39 custom
  worlds raised warm load 2.8s -> 5.73s (+2.9s), about the same as Linux (~3s for the three). The user's report is a
  uniform ~2.3x slower than the VM (soulblazer 0.52 vs 0.20): their machine/AV, not Windows itself. Those 3 apworlds
  are left in the VM's custom_worlds.
- 2026-11-07: "keep in background" spike on the Windows VM (portable Windows Terminal 1.25 added at
  C:\ArchipelagoLite\wt): manager + warm spare + thin client, spare attaches to the opener's console. Works in conhost
  and WT (3ms handoff, input/resize/exit codes/window close). Fixed a WT-only fail-fast (dup2 onto stale fds).
  Notes: research/20261107_keep-in-background.md.
- 2026-11-07: built "Keep in background" (aplite/background.py, background_ui.py; __main__ try_handoff/--spare/load
  lock/RELAUNCH; prefs.reset): ctrl+p "Background spares" 0-3, manager + spares loading one at a time, handoff mid-load,
  stale replacement, after-reboot start. Linux: fds over the socket + signal forwarding (musl Python lacks
  os.pidfd_open: thin client waits on the manager's exit message). Tests: bgtest.py 11/11, smoke, behavior OK; VM
  conhost + WT end to end (reopen ~1.2s, 462 MB/spare). smoke sets APLITE_NO_BACKGROUND. Not committed.
- 2026-11-07: launcher status line shows background spares ("60 components · BGS: 1/3", polled 2s). Manager removes
  its socket on exit; behavior.py/checks.py set APLITE_NO_BACKGROUND (user's aplite.yaml now has background_spares: 3).
  macOS left out (user). User committed the feature as 87996de7.
- 2026-11-07: background manager steps down when its code changes (code_stamp of background.py + _version.txt,
  checked per open); popup warns to turn spares off before updating (Windows file locks). Discussed + rejected: temp
  copy of Python. bgtest 12/12, smoke OK.
- 2026-11-07: launcher status label renamed BGS -> "2/3 spares ready" / "spares not running".
- 2026-11-08: launcher entries sorted alphabetically in every group (upstream/registration order before: upstream's
  hand-written list, then worlds as loaded, then aplite's extras); status line styles per part (italic "Loading
  worlds…" no longer covers the spares part); Background spares popup text reworded by the user. User committed
  through 8e7ef496. VM cleanup: scheduled test tasks deleted, no python left.
- 2026-11-08: found AppImage breaks background spares (per-launch mount path); options 1 (hide in AppImage) and 2 (real support) recorded in todo.md, not done.
- 2026-11-08: osu! crash: not an AP disconnect but a network/DNS failure in game_watcher's osu! API poll; the dead
  task re-raised at client exit (`await progression_watcher`) and killed aplite. Source patch catches
  aiohttp/timeout/OS errors per poll and retries. General net: `run()` catches Exception when returning to the
  launcher (come_back only, user's choice), logs it, prints the full traceback (user: power users) plus "returning
  to the launcher is safe" above the Enter prompt, then relaunches as usual. Direct launches re-raise. Tested by
  simulating a crash through run(), checking the patch applies/compiles; smoke 26 ok. The real osu network
  failure was not reproduced. Also answered: logs aren't overwritten; each init_logging makes a new timestamped
  file, so a session's output is split (left as is).
- 2026-11-08: APWorld Manager: versions from another repo than the newest get a yellow [!] in the version picker,
  plus a 3-line scrolling info box (release page + Ctrl+O, repo note, what the replaced/prerelease/downgrade tags
  mean); main screen marks an installed version from another repo. User rejected an extra-line-per-row layout as
  ugly. Details: [APWorld Manager](20261106_apworld-manager.md). Smoke + behavior ok.
- 2026-11-08: Linux dist entry point: tar.gz top level now has a real `aplite` script (aplite/apprun.sh renamed
  aplite/dist-launcher.sh) instead of AppRun + an aplite link (users were confused by AppRun); the AppImage gets
  AppRun -> aplite only inside the image. Reopens in a terminal only with no tty AND no args, so tools can run
  `aplite Generate ...` with captured output (CLI compat request; user doesn't want upstream-named shims). Tested in
  a scratch dir with fake python/terminal (double-click, args, AppRun link, $APPIMAGE, mark, NO_TERMINAL, exit
  code). Full build_dist not run (writes the user's build/ and dist/). Old tar.gz folders extracted over keep a
  stale AppRun (still works).
- 2026-11-08: AppImage background spares (proper fix, user's choice over "turn off in AppImage"): address hashed
  from $APPIMAGE instead of the per-run mount path; manager and spares start through `$APPIMAGE --python ...`
  (new dist-launcher hook) so each has its own mount; manager cwd = home (not a mount); AppImage file added to the
  manager code stamp and spare fingerprint (an update retires them). Tested with a fake runtime (fresh mount dir per
  run, removed when the run ends, same pid through exec): 8 checks (warm opens, same manager, no idle restarts,
  step down on update) + bgtest 12 ok + smoke 26 ok. Real AppImage on the host still to test.
- 2026-11-08: user's real AppImage: "spares not running", no aplite_background.txt; manager started by hand via
  `AppImage --python -m aplite.background` works. Reproduced the full in-app flow with the fake runtime: works, so
  the failure is specific to the real runtime (can't run here: no FUSE, musl container vs glibc python). Manager
  stdout/stderr now append to the background log (were /dev/null) so the next real run shows why. Tested with a
  failing fake runtime (error lands in the log); bgtest 12 ok, smoke 26 ok.
- 2026-11-08: prefs lost-update fix: each process cached aplite.yaml and put() wrote its whole stale copy, so any
  pref save (theme, picker folder) from an older process reset others (likely why the user's background_spares went
  back to 0 after a rebuild; unproven). put() now re-reads the file and changes only its key. Two-process test ok,
  smoke 26 ok. Settings are not per-AppImage (all builds share ~/.local/share/Archipelago/aplite.yaml).
- 2026-11-08: Windows entry point aplite.exe (aplite/launcher_win.c, ~130 lines C, zig in build_dist with the icon):
  reopens in wt only when double-clicked (alone in a fresh console, console stdio, no WT_SESSION/APLITE_NO_WT),
  otherwise runs `python\python.exe -m aplite <args>` in place (command line passed through unquoted-as-given), exit
  code through, loop on 75, ignores Ctrl+C itself (handler, not the inherited ignore flag); in its own console an
  error exit waits for Enter. aplite.cmd renamed aplite_fallback.cmd (kept for AV/SmartScreen blocks; user's name).
  zig rc gotcha: FileSystemFailure unless run from the .rc's folder. VM over SSH: version/exit 1/quoted "Text
  Client"/other cwd ok; Start-Process (own console): clean exit closes, error waits. No desktop double-click (lock
  screen) or wt (not installed) test yet. User's request: one `aplite` entry point on both OSes, no upstream names.
- 2026-11-08: aplite.exe VNC double-click on the VM (user gave the desktop password): launcher in conhost with the
  icon, Text Client + Ctrl+L back (75 loop), Ctrl+Q closes without a prompt. Left Desktop\ArchipelagoLite with the
  new exe + aplite_fallback.cmd (aplite.cmd removed) for the user; its app/ is still lite.8-11.
- 2026-11-08: user built lite.10-13-g74f40ffd; zip unpacked on the VM as Desktop\ArchipelagoLite-new (+ the old
  folder's 39 custom worlds); `aplite.exe --version` ok there. Old Desktop\ArchipelagoLite untouched otherwise.
- 2026-11-08: user found a second manager per AppImage build (file name has the commit, address was hashed from
  it; pgrep also confirmed the runtime keeps our pid, FUSE helper is a child). Fix: all AppImages share one address
  (like their shared data folder); opens send their code_stamp (AppImage: just the file; else this file +
  _version.txt) and the manager steps down on a mismatch (replaces its own-files recheck; covers in-place updates
  and other installs). Known: alternating two AppImage builds rebuilds spares each time. Fake-runtime test with two
  file names 10 ok (step down + new manager after the load), bgtest 12 ok, smoke 26 ok.
- 2026-11-08: user confirmed on the host: opening a copied (differently named) AppImage retires the other's manager
  and spares. AppImage background work done.
- 2026-11-08: multi-slot client design settled (see plan). Manual worlds investigated (template client is
  kivy-only, "not set" crash is upstream's); own Manual client planned next. APWorld Manager: client-only apworlds
  (no World, e.g. bizhawk_ut) were missing from the installed list; aplite/apworld_manager.py worldless_apworlds()
  gives them stand-in world_types entries while the table builds (also lists worlds that failed to load). Headless
  check: bizhawk_ut installed 1.3.1 up to date; smoke 26 ok.
- 2026-11-08: Manual Client (aplite/manual.py) replaces the bundled template clients: game picker from RoomInfo,
  Manual tab (items/locations by category, Ctrl+F search, Enter sends, s scouts, goal row), UT logic blocking like
  the template's defaults, /send, /death, --name. tui.py: ctx.aplite_tabs() hook; Ctrl+F is "Search" (current
  tab's .tab-search, else tracker). Found: UT does a yamlless generation for Manuals and also tries the user's
  Players folder first (fails there on duplicate names, harmless). manual_check.py 7 ok, smoke 26 ok, behavior ALL OK.
- 2026-11-08: Manual Client: connects the user starts (connect bar, /connect) ask for the game again, like the slot
  name; auto-reconnect (server_loop directly, not ctx.connect) keeps it. manual_check.py 8 ok, smoke 26 ok.
- 2026-11-08: Manual: category color now from logic (was any styled entry; the bold goal row turned SMO's Metro
  Kingdom green). manual_check.py gained an auto-reconnect step (kill + restart server: reconnects with no game or
  slot prompt); 9 ok. User tested against a local SMO seed (container ports aren't reachable from the host, so the
  seed went to output/AP_49630369584808244501.zip for the user to host). Mistake on my side: I moved the user's
  own output/ seed thinking a failed generation had made it; restored with original times. Rule: only touch files
  I've confirmed my run created.
- 2026-11-08: lite.11 changelog draft written (reports/20261108_v0.6.8-lite.11.md).
- 2026-11-08: user released v0.6.8-lite.11 (tagged at 7ded083f); changelog marked tagged, plan reminders updated
  (least-tested parts listed), multi-slot client retargeted to lite.12.
- 2026-11-08 wrap-up: session covered multi-slot client design (fully decided in todo.md, not started), the
  APWorld Manager fix for client-only apworlds (user reported it upstream), the Manual Client (aplite/manual.py,
  manual_check.py 9 steps), local SMO seed for the user's own test, lite.11 changelog + release. Next suggested:
  build the multi-slot client (todo.md has every decision; start with contexts + dedup).
- 2026-11-08: structure review with the user. Keep-in-background stays (users see 15-20s world loads). Exit codes
  moved to aplite/__init__.py (RELAUNCH 75 from background.py, QUIT_STATUS 86 from nav.py), launchers point there;
  a Python supervisor replacing the launcher loops was rejected as not worth it. Smoke 26 ok, bgtest 12 ok.
- 2026-11-08: build_dist moves upstream's root meta.yaml into Players/Templates (was copied: an unused app/meta.yaml
  shipped). Found the LttP/OoT Adjusters (run as plain scripts) used app/ for host.yaml/_persistent_storage/sprites in
  the tar.gz/zip: `aplite.script --gui` runs them now, and Utils.user_path checks APLITE_DATA_DIR itself (core edit,
  replaces datadir's cached_path patch) so any Python process agrees. Probe script + smoke 26 ok; no dist rebuild.
- 2026-11-08: code review #5 (changes since #4) written to reports/20261108_code-review-5.md; bugs 1-4 checked/measured.
- 2026-11-08: review #5 applied (user committed as f25b8b4e "giant code review"). Bugs: prefs no longer save
  defaults; one prompt_picker (Generate relay had drifted); self-host Ctrl+T/W gated on serving; datadir.install only in
  __main__ (import aplite.background 60ms -> 14ms with APLITE_DATA_DIR); duplicate_names shared (templated names);
  launcher rows by position (duplicate display names crashed: DuplicateID, tested); os.startfile errors caught.
  Cleanup: nav.Confirm, run_worker everywhere, read_hints, meta_plan, base #int/#str + int_error, background
  spare_count/log_path/loaded_state + serve_spare returns argv, one RENAMES table, desktop.open_link, colors.is_light,
  apworld remotes/newest/manifest_repo + VersionPicker flags, selfhost Info TypedDict + game_file/active_file,
  build_pins.sh (ZIG), options without_name/default_save_path/MenuModal, manual Row NamedTuple + lookup/
  visible_categories, quit_if_requested rename, theme_explorer -> client_colors (Swatches.Picked/HexInput.Step
  messages), .secondary class, .tab-search for the tracker (Ctrl+F: current tab, else first). All suites pass.
- 2026-11-08: UT /get_logical_path source patch (tracker/TrackerClient.py, drops the "No UI" guard; tested in a
  Manual client with UT). User tagged v0.6.8-lite.12-rc1 (8d2535e2) for one git user; lite.12 changelog drafted.
- 2026-11-08 wrap-up: session covered exit-code cleanup, data-folder core hook (Utils.user_path), meta.yaml,
  review #5 (bugs + cleanup, all done), UT /get_logical_path patch, lite.12-rc1 + changelog draft. Next: rc feedback,
  dist build check (todo.md), multi-slot client still pending.
- 2026-11-08: rc1 bug report: Generate (old)/Host (old) from the launcher always crashed returning (UnboundLocalError
  `crashed` in __main__.run: the SystemExit branch never set it; cli scripts always sys.exit). Fix: default before
  try, nonzero exit status pauses. Added scripts/aplite/run_paths.py (12 run() end paths; fails on the old code) and a
  narrow pyright check (pyright-aplite.json: possibly-unbound/undefined only; flagged this bug, 0 hits now; full
  basic mode ~250 mostly-noise errors, not adopted), both in smoke.py.
- 2026-11-08: Generate Seed: Ctrl+O "Add Players folder" appends what Generate.py would read from host.yaml's
  player_files_path (any extension; not dotfiles/.ini/meta/weights/subfolders), skipping listed ones (resolved
  paths), one summary log line. Key only, no button (user's call). behavior.py generate_players covers it.
- 2026-11-09: end-user docs: docs/aplite/README.md (setup next to an existing install per platform, launcher,
  playing, making a game, apworlds, settings, source, help) + 1-line banner atop upstream README.md linking it.
  User may rewrite for tone. In-app reader planned (todo.md).
- 2026-11-09: docs: no Windows folder suggestion (user: people put it anywhere), added Skipping the launcher
  (direct names, patch files, --list, client --connect/--name), macOS/Linux source section (uv, git clone, git pull).
- 2026-11-09: in-app docs reader: aplite/docs_reader.py (launcher entry "Documentation", MarkdownViewer on
  docs/aplite/README.md via Utils.local_path; .md links open in-reader, web links via desktop.open_link, Ctrl+O links
  list since Markdown links are mouse-only, Backspace back, Ctrl+T contents hidden by default). Launcher-only (Ctrl+P
  waits on per-app help). docs/ already ships (build_dist copies git-tracked files). behavior.py docs_reader also
  checks the real docs' relative links resolve; glyphscan docs scenes clean in simple mode.
- 2026-11-09: Documentation opens in place over the launcher (components.Override.screen; launcher.launch pushes it;
  Esc closes, only when not the app's sole screen), so no relaunch/world reload. AppliteApp.check_action already hides
  the launcher's keys under it (a redundant LauncherApp.check_action briefly un-hid Ctrl+L; removed, test covers it).
  User committed as 4b7400af.
- 2026-11-09: Windows zip made flat (build_dist zips $WINDIR, no ArchipelagoLite/ top folder; users extracting
  into their Archipelago folder got a nested data folder). tar.gz keeps its top folder (docs use --strip-components=1).
  README: Extract All + change destination, new Updating section; lite.12 changelog entry. Verified on a fake tree only.
- 2026-11-09 wrap-up: session covered the Generate (old) relaunch crash fix + run_paths/pyright smoke checks,
  Generate Seed Ctrl+O, end-user docs (docs/aplite/README.md + README banner), in-app Documentation reader (over the
  launcher), flat Windows zip. lite.12 changelog updated. Next: real dist build check of the flat zip, docs FAQ
  later, rest of todo.md.
- 2026-11-09: File picker tree (all pickers + Generate GUI browser): size + modified date right-aligned after names,
  each only when it fits (date kept over size; folders date only); Up/Down wrap top<->bottom. User requests via
  Host on AP. Then Ctrl+D cycles sort Name -> Date (newest) -> Size (largest), footer shows "Sort (Date)" (no toast:
  it covers the list); folders + ".." always on top; resets each open. On FilePicker + Generate GUI screens.
  Labels padded to full width so the cursor highlights the whole row (name to date).
- 2026-11-09: Generate modal: Main.py's per-game summary lines (padded to the longest *installed* game name, ~140
  cols with timestamp; ignore/toolongoutput.webp) are buffered (GAME_ROW regex) and written as one Rich table
  (Game | Version | Items | Locations, no timestamps; names wrap, Game min 10, Version folds). RichLog min_width=0
  so all log lines wrap at the real width (default 78 forced h-scroll). Table doesn't re-flow on resize (accepted).
- 2026-11-09: Generate modal: Ctrl+C / "Copy log" button copies the whole log as plain text (OSC 52 via
  app.copy_to_clipboard; table rendered to text at width 120); status line says so for 2s. RichLog has no selection
  (only Log does, which can't wrap/style); Shift+drag terminal selection also works. OSC 52 unsupported in GNOME
  Terminal / old conhost (silent).
- 2026-11-09 wrap-up (session 2): file picker size/date columns, Ctrl+D sort, Up/Down wrap, full-row cursor (fix:
  padding needs render_label's `style` arg to get the cursor colour); Generate modal game table + Copy log; lite.12
  changelog updated. User committed the picker work (f43eeaea, ad384e84) and the Generate changes.
  Lesson: test widgets inside AppliteApp (glyphs, real styling), and check styled cells against a normal row.
- 2026-11-10: lite.12 release check. Container env rebuilt (reset). smoke 28 ok, behavior ALL OK, checks 253 ok after
  fixing the launcher status separator (`·` -> `,`, launcher.py:226; glyphs/simple flagged it; shipped in lite.11).
  Full build_dist (rc1-8-gb1890c03, dirty with that fix; no AppImage: no mksquashfs): zip flat, meta.yaml only in
  Players/Templates, aplite.exe built (ZIG pin sourced). VM (<windows-vm>\lite12rc): --version, first-run data
  move, LttP Adjuster via desktop schtasks opened, Save Settings wrote _persistent_storage.yaml to the top folder,
  nothing in app/; no host.yaml written (upstream only writes it when settings change). VM tips in research/20261107_windows-startup-measurements.md.
- 2026-11-10: released v0.6.8-lite.12 (user tagged 55b94a24 "remove unreadable character with spares", built with
  release.sh incl. AppImage). Changelog finalized; multi-slot target moved to lite.13.
- 2026-11-10: user report: UT KeyError 'ut_status' after updating to lite.12 (source checkout), fixed by deleting
  host.yaml. Not ours as far as the lite.11..12 diff shows (host.yaml untracked; datadir changes gated on
  APLITE_DATA_DIR); UT hides the real generation error. Not reproduced (host.yaml gone). Notes:
  [UT KeyError after update](20261110_ut-keyerror-host-yaml.md).
- 2026-11-13: researched copying text in clients (another session today, user request): RichLog has no selection;
  options + open decisions in [Copying text](20261113_copy-text.md). Not built.
- 2026-11-13: plan cleanup (user): APWorld Manager tested by hand, no issues; the 6 apworlds without valid manifests
  are upstream's problem, not tracked; simple-glyph thick borders on Debian/Ubuntu ttys dropped (nobody uses it).
- 2026-11-13: file picker fix: Ctrl+T / Ctrl+D kept open folders and cursor (Textual's reload does that) but our
  root _populate_node "start below .." move overrode the cursor; now only when the cursor is on ".." (skip_parent_line).
  reload_in_place restores scroll, then scroll_to_line keeps the cursor visible. Container env rebuilt (reset).
  smoke 28 ok, behavior ALL OK.
- 2026-11-13: removed bytecode_cache.install's cleanup of the old `bytecode`/`zipcode` cache folders (added lite.10;
  next release is lite.13). Smoke ok.
- 2026-11-13 wrap-up: file picker cursor/scroll fix and old-cache cleanup removal are uncommitted in the main repo
  (aplite/file_picker.py, aplite/bytecode_cache.py) for the user to commit.
- 2026-11-13: hint priority (user request, like kvui's status dropdown): Enter on a Hints row opens HintStatusModal
  (No Priority / Priority / Avoid, current highlighted) and calls ctx.update_hint; this lives in aplite/tui.py, so
  every client gets it. Rows that aren't your own unfound items get a warning instead (the server refuses those).
  behavior.py hints test extended. smoke ok, behavior ALL OK.
- 2026-11-13: Hints tab "New hint" box (kvui's AutocompleteHintInput): HintsPane in aplite/tui.py, a FilterInput
  (Ctrl+F target) over an OptionList of item names matching anywhere (3+ chars, prefix matches first, match bold).
  Nothing is highlighted until Up/Down, so Enter sends the typed text unless you pick a match; clicking a match sends it.
  ClientApp.run_command split out of command_submitted. Command box !hint completion left prefix-only.
  smoke ok, behavior ALL OK.
- 2026-11-13: client log text selection: SelectableLog (RichLog subclass in aplite/tui.py) for the Archipelago/All/
  logger tabs. Textual 8.2.8 only supports selection in Log, so it adds offsets, a selection highlight and
  get_selection; Ctrl+C copies with Textual's screen copy (OSC 52). Copies wrapped lines as shown (line breaks where
  long messages wrapped). behavior.py log_select test (drag, highlight, colors kept, copy, scrolled log).
  smoke ok, behavior ALL OK.
- 2026-11-13: fix: selecting in the log blotted out uncolored text; Textual's screen--selection rich style resolves to
  "#094472 on #094472" (fg = bg), so SelectableLog now applies only its background, on top of the text's own style.
  log_select test checks plain text stays readable. smoke ok.
- 2026-11-13: fix: selecting past the end of a short log line crashed (RichLog lines aren't padded; Strip.divide drops
  cuts beyond the line, so unpacking 3 pieces failed). SelectableLog clamps the span and uses crop. log_select test
  covers selections ending/starting past line ends. Found while looping the test: ~3/20 runs hit an unrelated
  teardown race (the refresh_state timer fires after widgets are removed: NoMatches '#address'/'#connect'), after all
  checks pass.
- 2026-11-13: fix: client teardown race; the STATE_REFRESH timer now calls ClientApp.poll_state, which ignores
  NoMatches (widgets always exist until the app closes). log_select looped 20x clean (was ~3/20 crashes). smoke ok,
  behavior ALL OK.
- 2026-11-13 wrap-up: hint priority popup, New hint box, log text selection (+ highlight and past-line-end fixes) and
  the teardown fix are uncommitted in the main repo (aplite/tui.py) for the user to commit. Not yet tried by hand
  against a real server: priority change round trip, New hint with real item names; Ctrl+C copy in a real terminal.
- 2026-11-13: user tested hints/log against a real server: priority changes come back into the Hints table, New hint
  lists real item names, Ctrl+C copies a log selection. Removed from plan.
- 2026-11-14: APWorld Manager: double-click on a world now installs/updates like Enter (`#worlds` Click with chain 2;
  single click only highlights). Other lists already act on click. Committed by user (27fde5d1). smoke ok, behavior ALL OK.
- 2026-11-14: APWorld Manager install feedback: while installing, the world's row shows a rainbow `|/-\` spinner and the
  phase in the action column ("Adding repo..." / "Installing..." / "Refreshing..."); status line adds "Refreshing the
  world list..." before the post-install refresh. Row reverts on failure. Pilot-tested with a fake slow install.
  smoke ok, behavior ALL OK.
- 2026-11-14: generic spinner (aplite/spinner.py): `- + * +` in shifting rainbow hues (CP437-safe), `Spinner` widget
  animates only while shown (Show/Hide toggle auto_refresh). Used in: APWorld Manager install row (replaces `|/-\`),
  launcher "Loading worlds…", Generate modal status while running, Host on Archipelago upload (replaces Textual's
  LoadingIndicator, whose ● dots aren't in simple glyph mode), self-host server line while busy/starting.
  Pilot-checked launcher, upload, APWorld Manager; Generate only the finished state; self-host not directly.
  smoke ok, behavior ALL OK.
- 2026-11-14: spinner easter egg: 5% of spinners (picked each time one shows) cycle a pride flag's colors instead of
  the rainbow: trans (3 colors), lesbian, Progress Pride (as "inclusive"), ace (spinner.ALT_PALETTES). White is
  #D0D0D0 and black #5C5C5C so no frame vanishes on light/dark themes. smoke ok.
- 2026-11-14: user tried the flag palettes (and frames `+ o * o`, `- + o * o +`): colors didn't show well on such small
  characters, so reverted to the plain rainbow `- + * +` spinner (user commit 57cbedc0 = d13d751f's code).
- 2026-11-14: lite.13 changelog written ([reports/20261114_v0.6.8-lite.13.md](../reports/20261114_v0.6.8-lite.13.md)); multi-slot client moved to
  lite.14; the spares release note was already in lite.11's notes (dropped from plan). User merges and releases.
- 2026-11-14: released v0.6.8-lite.13 (user tagged 57cbedc0, merged to main). Changelog finalized.
- 2026-11-14 wrap-up: lite.13 released; main repo clean; plan has the merged-branch cleanup reminder. Next: lite.14 (multi-slot client).
- 2026-11-15: exFAT fix for the Linux tar.gz: it had 9 symlinks (python/bin/python3 -> python3.13 etc., .DirIcon); exFAT
  can't store them so the launcher found no python. build_dist.sh now deletes the python tree's links, renames
  python3.13 to python3, and makes .DirIcon only for the AppImage (like AppRun). Rebuilt: 0 links in tar.gz. Not yet
  tested on real exFAT (container can't run glibc python or mount exFAT); user to test. Upstream works by accident
  (cx_Freeze build, no links).
- 2026-11-15: Banjo-Tooie client fix (user report: AttributeError ctx.tab_items on Connected). client_fixes.Fix gained
  null_attrs (GUI-made ctx attributes -> NullUI); apply() now also runs on the next loop tick, since BT sets ctx.game
  after super().__init__. client_fixes_check.py covers it; smoke 28 ok. Not tested with the game. Remaining BT gap:
  patch_and_run (ROM patch + emulator autostart) only runs from run_gui, so under aplite only `/patch` does it.
- 2026-11-15: Banjo-Tooie now starts patch_and_run(True) on client start, like its GUI does (BizHawk does its patching
  outside run_gui, so it already worked). Fix.on_start (once per ctx, on the deferred apply). Same function and
  host.yaml paths as the GUI; only the ROM picker is aplite's terminal prompt. client_fixes_check.py with a fake
  patch_and_run; not run against a real ROM/emulator.
- 2026-11-15: Client fixes updates between releases ([research/20261115_client-fixes-updates.md](20261115_client-fixes-updates.md)).
  All fixes moved to aplite/fixes/fixes.py with an append-only LOG (len = revision; user picked this over hashes /
  stamps). Fix.versions gates by apworld world_version (BT: 4.13.1). Downloads from main's raw URL only on menu Check
  or after a client crash (notice points to the "Client fixes" launcher entry; source checkouts: git pull).
  check.sh (LOG must grow when the file changes vs origin/main / last tag) runs in release.sh + build_dist.sh.
  README "Playing" section mentions it. Tests: fixes_update_check.py, client_fixes_check.py, smoke 28 ok,
  behavior ALL OK, menu driven headless with a fake download. Real URL 404s until fixes.py is on main.
- 2026-11-15: client fixes follow-up (user): `versions` now only limits the crash notice; fixes apply to every
  version. Source patches moved into fixes.py (PATCHES; source_patches.py is machinery, Patch.versions for the
  notice); client_fixes.load() runs from bytecode_cache.install so patches are there before worlds import. Notice
  also fires for a new source patch in the crashed game's package. LOG pre-populated with all 10 past fixes/patches
  (dates from this history). Tests: fixes_update_check + client_fixes_check ALL OK, patches verified applied at real
  startup, smoke 28 ok, checks 255 ok.
- 2026-11-15: Client fixes menu is now "Manage Client Fixes", a launcher screen (Override(screen=...) like
  Documentation): checking doesn't reload the launcher; after Install/Remove, closing it sets nav.next_step =
  "launcher" and launch_from_launcher calls the new __main__.back_to_launcher() (relaunch code split out of run()).
  Footer keys Ctrl+R check / Ctrl+U install / Ctrl+T remove / Esc close (buttons gone), muted status line, heading +
  user's description text. Lower part (fixes / patches / log list) unchanged, to be discussed. Pilot run in the real
  LauncherApp, smoke 28 ok, behavior ALL OK.
- 2026-11-15: Manage Client Fixes: buttons back (under the description, same actions as the keys; Back only on top of
  the launcher), log first as a Date/Game/Change table (rich Table), divider highlights on focus.
- 2026-11-15: button standard applied (user: "let's see how it looks"): nav.ButtonRow (compact screen rows) and
  nav.DialogButtons (full-height dialog rows). Self-host main row + Games screen compact (Games reordered: Activate,
  Show, Delete, Back), Generate button compact; Generate result dialog, self-host "already loaded" (no more
  primary/warning colours), launcher "files moved", Host-on-Archipelago Close and Client Colors' picker (was compact,
  now full-height) use DialogButtons. Room bar labels lost "^T"/"^W"; those keys now show in the footer.
  Smoke 28 ok, behavior ALL OK; layout checked by widget regions (screenshot-to-png tool install was denied).
- 2026-11-15: nav.ROW_BUTTONS_COMPACT: one switch for screen rows' button style (ButtonRow sets each button's compact
  on mount; Generate's button reads it too). Set to False (thick) for the user to compare; thick rows use padding 0 1.
- 2026-11-15: SADX report (AppImage user: YAML fails in aplite, "works in the regular launcher"). FillError Missing
  [Laser Blaster Upgrade Point] reproduced with plain Generate.py (no aplite, no source patch) on seeds 1-10 and the
  reported seed; core Main/BaseClasses/Fill/Options/Generate/generic Rules/AutoWorld identical to the official 0.6.8
  tag; installed sadx.apworld == v1.2.2 == v1.2.2b release (same sha). Only expert_dc_logic fails (normal/hard
  generate). Gamma ECInside->WaterTank needs Jet Booster under expert DC (sadx Logic.py ~1297). Not an aplite bug as
  far as measured; asked the user for the regular launcher's version/SADX/YAML.
- 2026-11-15: SADX root cause: official builds are optimized (cx_Freeze optimize=1, __debug__ False), so the failed
  accessibility check is a warning there ("Location Accessibility requirements not fulfilled", zip still made; user
  confirmed on official 0.6.7 + 0.6.8 tar.gz). aplite ran unoptimized = developer mode (raises FillError; also
  Utils.deprecate raises). Python 3.12 vs 3.13 ruled out (clean tree under a 3.12 venv fails the same). Fix: launchers
  set PYTHONOPTIMIZE=1 (APLITE_DEBUG=1 opts out), dist compileall -o 1, bytecode_cache keyed by optimize level, tests
  run optimized. aplite.sh "Generate (old)" on the YAML now warns and writes the zip. smoke 28 ok, behavior ALL OK,
  checks 255 ok, fixes tests OK under -O. No asserts in aplite/.
- 2026-11-15: Windows VM check of the optimized build (b.14 4ee3fc38 + pruning): aplite.exe "Generate (old)" on the
  SADX YAML warns and writes the zip (official behavior); APLITE_DEBUG=1 brings back the FillError (exit 1);
  `aplite.exe --list` loads fine. build_dist now prunes pip, Cython/pyximport and site-packages test dirs
  (Windows zip 12059 -> 9716 files). 7-Zip extracts it in 6.8s on the VM; Expand-Archive did ~15 files/s.
  Gotcha: Generate registers input("Press enter to close.") at exit on failure; feed stdin when testing over SSH.
- 2026-11-15: lite.14 changelog drafted (reports/20261115_v0.6.8-lite.14.md): optimized mode, client fixes updater, BT,
  exFAT tar.gz, pruned dists (Linux tar.gz 9306 -> 7553 files, 95 -> 86 MB), buttons. Multi-slot moved to lite.15.
- 2026-11-15: released v0.6.8-lite.14 (user tagged 756ab1d5, merged to main, tested AppImage + tar.gz on the host).
  Live fixes URL serves fixes.py (same as bundled, 10 LOG entries, no update offered). Changelog finalized.
- 2026-11-15 wrap-up: lite.14 released and merged; fixes URL live. Next: lite.15 (multi-slot client). Client fixes
  workflow: edit aplite/fixes/fixes.py (+ LOG line), check.sh, user commits/pushes to main.
- 2026-11-16: report: Metroid: Samus Returns client floods the client tab with debug packet logs (it sets root to
  DEBUG; kvui's handler is INFO). lite.15 (branch b.15): `LogBuffer` handler level INFO. Live client fix for lite.14:
  fixes.py "Metroid: Samus Returns" on_start sets log_buffer to INFO. Smoke venv: setup-env.sh clears it; bootstraps
  always install pyte and stop instead of re-exec looping.
- 2026-11-16: `aplite/fixes/check.sh --pick`: cherry-picks the branch's last commit (fixes.py only) onto local main
  and switches back (tested in a scratch clone: pick, repeat refused, mixed/dirty refused). `--pick N` picks the Nth-last commit (1 = last).
- 2026-11-16: user committed the MSR fix on b.15, picked it to main, pushed: the menu's "Check for updates" found
  it on a released build (first real fixes-only push works). Wrap-up.
- 2026-11-16: audited ignore/ for anything worth keeping outside this repo: nothing important (mkdocs.yml is
  trivially recreatable). User added a remote; user pushes it (container has no ssh). Wrap-up.
- 2026-11-18: A Space Archipelago (sap.apworld): its client exits when the game exits, which quit aplite. Users
  first wanted the client kept open (fixes.py source patch, dropped), then changed to: client still exits but goes
  back to the launcher. components.py Override(returns=True) keyed by worlds.sap.launch_client (ctrl+q still quits
  aplite). Ships with the next release, not via fixes update. Smoke ok. Uncommitted on b.15.
- 2026-11-18: same SAP behavior shipped now via fixes.py (user: next release date unknown): Fix on_start sets
  nav.next_step = "launcher" if unset (ctrl+q still wins with "quit"); works on lite.14. Tested apply + run() with
  come_back=False (launcher on exit, quit on ctrl+q), check.sh, smoke. User committed the components.py part.
- 2026-11-18: user report: lite.14 tar install missing Manage Client Fixes. Their launcher.json lacked it (exactly
  lite.13's extra_components); removing apworlds didn't help, full reinstall did. Cause: stale lite.13
  components .opt-1.pyc kept after extract-over; unchecked-hash pycs (build_dist.sh:97) skip source checks.
  No change for now; follow-up in todo.md if it recurs.
- 2026-11-19: notes audit for the new docs-hub/ignore rules: nothing to repoint at docs-hub (ArchipelagoLite is the
  source of the shared VM doc). Checked in the Windows VM handoff doc (copy of the local private Windows VM notes,
  password removed; key stays only in the local private VM folder). Added index.md to research/bg-spike and research/reports.

## 2026-11-20
- Plan: UT command autocomplete (locations etc.) folded into the client input autocomplete idea.
- 2026-11-20: APWorld Manager report (core world updates kept showing "Update", betas unmarked, Crossword versions
  wrong). Fixed: worlds/__init__.py lenient manifest read + ties/manifest-less folders go to the user .apworld;
  manager marks betas, skips betas for uninstalled worlds without show_prereleases, shows release tags, warns when an
  "update" is an older release, "Installed X, restart to load" after installs. GitHub API rejected. Details:
  [APWorld Manager](20261106_apworld-manager.md). Uncommitted on b.15. A test run once really installed
  crossword.apworld into custom_worlds (removed; installs are stubbed in the check script now).
- 2026-11-20: version picker sorted by release date (ties by version), downgrade confirm by the same order; columns
  unchanged (user). Main list still by version.
- 2026-11-20: reporter left before saying which world; likely cause was no restart (row recomputed from the still
  loaded world) or an Aquaria-style manifest. Wrap-up.
- 2026-11-20: self-host Games list report: one click showed the room. GamesList._on_click (since e3b8c455) never
  worked: Textual runs click handlers down the MRO, so OptionList's own handler still selected. Fixed with
  prevent_default(); double click (Click.chain == 2) or Enter shows. behavior.py selfhost_games_click.
- 2026-11-20: UT command autocomplete: location names after /get_logical_path, /explain, /ignore, /unignore, item
  names after /manually_collect (no regions, user). Table lives in aplite/tracker.py (ARG_KINDS + arg_kinds(ctx),
  only for ctx with tracker_core), merged by tui.CommandSuggester like the Tracker tab (user: keep UT stuff with UT
  for maintainability). behavior.py command_suggester.
- 2026-11-20: decided to keep the Samus Returns / SAP fixes past lite.15 (main's fixes.py is shared by all
  versions; dropping them would regress lite.14 users who update fixes).
- 2026-11-20 wrap-up: user committed both fixes on b.15 (ba7ce406). Release steps unchanged for lite.15; lite.15
  changelog not drafted yet; multi-slot client (plan "target lite.15") not built.
- 2026-11-20: lite.15 changelog drafted (reports/20261121_v0.6.8-lite.15.md, through ba7ce406): APWorld Manager, client
  log level + SAP built in, UT autocomplete, self-host Games click.
- 2026-11-21: user's AC (GC) client crashed after a server disconnect: the apworld's aplite Checks tab calls
  lookup_in_slot(id, ctx.slot) and reset_server_state sets slot None but keeps checked/missing_locations (user is
  fixing the apworld). aplite side: ClientApp._handle_exception logs errors from world code (game_for_traceback)
  once per (type, file, line) and keeps the client running; AppliteApp._fatal_error drops Textual's show_locals
  (rendering every game's name tables froze the app for minutes and flooded the console). Scratch pilot test + smoke.
- 2026-11-21: multi-slot client UX discussion (nothing built). Decided: slot selection = filter + send-as, input
  disabled in "All"; per-slot full logs (no NoText) with dedup only in "All"; session-wide top connection row
  (one room password, no per-slot passwords); add slot by name with suggestions from Connected.slot_info; same tabs as
  the single client; checkbox row for item classes. UT tracker per slot planned for later (spike two TrackerCores
  first). Details in todo.md.
- 2026-11-21: built multi-slot client v1 (aplite/multislot.py, launcher entry "Text Client (Multi-Slot)" in
  components.extra_components). Renamed from "Multi-Slot Text Client" because smoke's launcher check showed "text cl"
  then picked it over Text Client (alphabetical). Tests: scripts/aplite/multislot_check.py (33 checks, 3-slot ChecksFinder
  fixture in ignore/multislot, local MultiServer on 38391; Cara joins as a real player since TextOnly clients can't
  send LocationChecks), smoke `multislot` check (open + Ctrl+Q), pty run (unsaved guard, quit with live slot 1.2s).
  smoke 29 ok, behavior all ok. Container venv was rebuilt (setup-env.sh). Code uncommitted (user commits).
- 2026-11-21: room password dialog for every client (user request): tui.PasswordModal via a wrap of
  CommonContext.server_auth (install_password_prompt); Disconnect = no reconnect. Multi-slot client dropped its
  password box and shares one dialog across slots (answer saved in the session). multislot_check.py now 48 checks
  (second server with --password: shared dialog, wrong password, Disconnect, plus the normal ClientApp). Screenshots
  rendered with resvg-py + matplotlib's DejaVu Sans Mono (container has no fonts). smoke 29 ok, behavior all ok.
- 2026-11-21: Add slot dialog got buttons (user): Disconnect / Connect ("Connect as") when opened by connecting a
  session without slots, Cancel / Add otherwise (AddSlotModal connecting flag); no dimming, like the password dialog.
- 2026-11-21: Add slot dialog checks the name before adding (user): room known -> against Connected.slot_info names
  (other case of an added slot: "already in this session"); first slot -> connects unlisted (app.pending) and waits
  for Connected / an error / CHECK_TIMEOUT 15s (paused while the password dialog is up); failure closes it and drops
  its log lines (MultiLog.forget everything; shown counts recomputed as max seen). Loaded sessions aren't checked.
  multislot_check.py: 56 checks. Note: Enter in the dialog takes the highlighted list match, Esc clears text first.
- 2026-11-21: Add slot check was slow on refusals it didn't know (user: error logged at once, dialog waited out the
  timeout). Now any attempt that ends without Connected ends the check (SlotContext.closed_count via
  connection_closed, or autoreconnect, or ctx.error) and the dialog shows the slot's last logged error (Line.reason:
  upstream's refusal Exception text, else the log message). Timeout text "No answer from server." Couldn't reproduce
  the user's exact case (local wrong name answered in 0.2s); fake-server tests cover IncompatibleVersion (0.1s),
  closed port (0.1s), silent server (timeout). multislot_check.py: 62 checks.
- 2026-11-21: self-host stray port (user report: room_count 1, game_port 38281, room on 38282). Cause: room 2802c3f6
  was hosted on 38282 on 2026-11-04 while two rooms ran (room_count 2 then); upstream customserver load() rebinds
  Room.last_port on every start without checking GAME_PORTS. Fix: selfhost.clear_stray_ports (last_port outside
  game_ports -> 0; -1 left) on activate (that room) and at server start (all). behavior.py checks; smoke ok. The
  user's DB still has 38282 until their server restarts with the fix.
- 2026-11-21: multi-slot slot pane: width 30% (min 30, max 60) instead of a fixed 34 (user couldn't see checks);
  rows glyph, name (padded to the longest), checks (right-aligned column), game (cut first); user corrected the
  order from checks-first the same day. Close button min-width 0
  (was pushed out at 100 cols), filter row overflow hidden. Found: RichLog's default min_width=78 wraps narrower logs
  at 78 (sideways scroll); multi-slot logs use min_width=20 and rebuild when the log width changes (RichLog never
  re-wraps). The Text Client's logs still have min_width 78 (only matters under ~80 columns). Screenshots at 100/160/240
  in records/research/20261121_multislot-screenshots.
- 2026-11-21: "All slots" tags server-wide PrintJSON types (Chat, ServerChat, Join, Part, Goal, Release, Collect,
  Countdown, TagsChanged, ItemCheat, ItemSend) as [broadcast] in dark_orange (reserved) instead of the first slot's
  tag; from MultiServer's send paths (broadcast_text_all / broadcast_team). Input placeholder now
  "<name> (<game>): /help and !help list commands; tab to auto-complete" (user wording).
- 2026-11-21: keyboard audit of new UIs vs research/20261103_keyboard-rules.md (user). Fixed: Tab in the clients' CommandInput was a
  near-trap (bound to complete; with no suggestion it did nothing, only Shift+Tab left) -> SkipAction when there's no
  visible suggestion (all clients). Add slot list: exact name, then prefix matches first ("Bob" picked "Bobby").
  Passed: Tab order, Shift+Tab, dialogs (focus start, Tab cycles inside, Esc closes, focus returns), R8 keys.
- 2026-11-21: Esc jumps to the command input in every client (app binding; widget Esc like filter clear and dialogs
  go first); does nothing in multi-slot "All slots" (user). Rule added to research/20261103_keyboard-rules.md.
- 2026-11-21: user released lite.15 (tag v0.6.8-lite.15 at 42a0366b "merged b.15", from main). Changelog marked
  tagged; plan reminders moved to lite.16.
- 2026-11-21 wrap-up: scripts/aplite/svg2png.py (screenshot rendering), aplite architecture multislot entry refreshed, memory
  updated (lite.15 shipped; screenshot feedback). Open: user to try multi-slot on a real room; Text Client could take
  the multi-slot input placeholder wording and min_width fix (offered, not asked for); UT tracker per slot (plan).
- 2026-11-29: self-host server console input now uses the client's CommandInput (up/down command history; no
  suggester). Pilot-checked: up/up/down/down recalls /help, /players, then clears.
- 2026-11-29: container is now Arch (glibc, bash, cc, pacman), was Alpine/musl (user). dolphin-memory-engine builds,
  so The Wind Waker Client passes smoke: removed from EXPECTED_FAIL (30 ok, 0 unexpected). musl/apk notes in
  aplite architecture, setup-env.sh, tui-viability.md, background-process.md marked historical. Untested on Arch: the
  AppImage build (mksquashfs not installed) and running SNI/bundled python directly. Picker smoke case failed once
  (typed path not picked), passed 3 reruns: flaky.
