# Core (upstream) file edits

<!-- Migrated from ignore/claude/design/core-hooks.md on 2026-12-11. Links rewritten; content kept; see the file for later notes. -->

Keep this list current; these are the only places upstream merges can conflict.

- .gitignore: `/aplite.yaml` after `/host.yaml`.
- worlds/__init__.py: `_drop_replaced_folders()` + FOLDER_ONLY_WORLDS (copy of setup.py's non_apworlds) before "Processing
  found worlds": a core world folder is skipped when a user .apworld of the same game has an equal or higher
  world_version (and is core-compatible), or, for a folder without archipelago.json, a user .apworld of the same file
  name; matches official builds where those core worlds ship as .apworlds. Keep FOLDER_ONLY_WORLDS in sync with
  setup.py on merges.
- worlds/__init__.py: `_read_lenient()`/`_raw_manifest()` replace `apworld.read()` in load_apworlds (and the manifest
  re-read after load): a manifest without compatible_version (Aquaria's release) still gives game/world_version,
  so it can win the version sort and replace a core world (2026-11-20).
- worlds/__init__.py: after `user_folder = ...`, APLITE_DATA_DIR (Linux tar.gz) forces `custom_worlds` (the user/local
  comparison would pick `worlds/`, the AppImage-style home folder name).
- Utils.py `user_path`: APLITE_DATA_DIR (tar.gz / Windows zip) wins before the writable-local_path check, so every
  Python process (even ones that never import aplite, e.g. a world's own child process) uses the data folder. Was a
  runtime patch in datadir.install until 2026-11-08 (the LttP/OoT Adjusters, run as plain scripts, used app/).
- worlds/LauncherComponents.py: `run_in_process` flag + early return in `launch_subprocess` (set by aplite).

New top-level files (no conflict risk): aplite/, aplite.sh (venv .venv-aplite already covered by upstream .gitignore `.venv*`). aplite.yaml (prefs, runtime) is NOT ignored upstream.

Runtime patches (no file edit; break silently if upstream renames):
- aplite/datadir.py (APLITE_DATA_DIR, every aplite process): first-run move out of app/ plus its own copy of
  user_path's Players/sprites/lua populate (marker `.aplite-manifest.json`).
- ModuleUpdate.requirements_files: core requirements.txt swapped for kivy-filtered copy (aplite/__main__.py)
- Utils.gui_enabled = False before CommonClient import
- CommonClient.console_loop = aplite.tui.console_loop before clients import it
- sys.argv rewritten to component args before running component (civ6/kh1 parse sys.argv themselves)
- CommonContext.__init__ wrapped (aplite/tui.py install_fallback): schedules app start after 1s if client never started an input loop (civ6); running TUIs are marked with a `_aplite_tui` attribute on the context
- Client script components (SNIClient, OoTClient, ...) run in-process via runpy; cli scripts (Generate, Host) run in a fresh child process via `python -m aplite.script` (bytecode cache + terminal prompts, no worlds preloaded: Generate.py:84 refuses if worlds already loaded)
- aplite/web_options.py puts stand-in modules in sys.modules for WebHostLib (package with __path__=real folder, app, no-op cache), WebHostLib.generate (get_meta, start_generation -> 501 message) and WebHostLib.misc (get_world_theme), then imports the real WebHostLib.options. Breaks if upstream options.py imports more from its package (smoke "web options" check covers it).
- aplite/selfhost/server.py (self-host server process; runs the real WebHostLib): stub `WebHostLib.stats` in sys.modules
  (bokeh), app.config overridden from selfhost/config.yaml, `app.before_request` whitelist (ALLOWED endpoint names; a
  startup warning lists names that no longer exist) moved first in `before_request_funcs[None]`,
  `autolauncher.run_server_process` replaced by `room_process` (functools.partial, pickled into the spawned hoster),
  which wraps `customserver.WebHostContext.__init__` (sets host = game_bind) and replaces
  `customserver.set_up_logging` (a copy: room log in cwd/logs, where misc.py reads it; upstream writes user_path/logs).
  `autolauncher.MultiworldInstance.start_room` wrapped: only rooms in active.json start (cached by mtime). before_request
  also serves `/` (one active game: redirect, else a list), `/owner/<id>` (any game's owner id -> session + room page)
  and, for inactive games, a "not hosted" page instead of host_room (render_template_string on pageWrapper.html).
  aplite/selfhost/__init__.py writes the room DB directly with sqlite3 (Command rows, Room.last_activity/timeout;
  pony stores UUIDs as 16-byte blobs, datetimes as str()). Smoke "self-host" covers start/page/command/stop.
  .gitignore: `/selfhost/` added next to `/aplite.yaml`.
- Utils.open_filename / Utils.open_directory replaced by aplite/prompts.py (terminal prompt, readline/libedit Tab completion; suspends the client TUI via App.suspend while asking). Installed before worlds load because LauncherComponents does `from Utils import open_filename`.

Private APIs aplite relies on (no file edit; can break on upgrades):
- upstream `settings` (aplite/settings_editor.py): `settings._update_cache()`, `settings._world_settings_name_cache`,
  `settings._to_builtin()`, `settings.get_settings._cache = None` (reload after $EDITOR). Raw values via Group `__dict__`.
- Textual (pinned `textual==8.2.8` in aplite/requirements.txt for this reason): `DirectoryTree._directory_content`, `DirectoryTree._populate_node`
  (".." entry, file_picker.py), `App._thread_id` (nav.on_app_thread), `Input._on_paste` (drag and drop),
  OptionList row-height caching worked around with `overflow-y: scroll` (launcher). Run smoke before bumping.
  aplite/glyphs.py (on import of nav) rewrites `_border.BORDER_CHARS/BORDER_LOCATIONS` (unsafe styles), replaces
  `_styles_cache.get_box` and wraps `StylesCache.render_widget` (notes widget.has_focus), sets
  `ScrollBarRender.VERTICAL/HORIZONTAL_BARS`, `Bar.BAR/HALF_BAR_*`, `DirectoryTree.ICON_*`, `keys.KEY_DISPLAY_ALIASES`,
  `ToggleButton._button` (checkbox [X]); set_mode clears every widget's `_styles_cache`. Modes fancy/simple: see its docstring.
  aplite/colors.py inserts RoleFilter at the front of the private `App._filters` (nav on_mount) and refresh() clears
  every widget's `_styles_cache`; relies on Textual applying line filters at draw time (theme switch redraws).
- Client parser: tui.console_loop swaps `ctx.jsontotextparser` for colors.make_parser's RoleParser (JSONtoTextParser
  subclass tagging each role with a marker truecolor #01A9<index>) and restores upstream's on exit. Keep its role
  logic in sync with NetUtils `_handle_*` (item flag order, hint statuses) on merges.
- CPython: `zipimport._compile_source` + `_get_module_code` (uses `_get_module_path`, `_zip_searchorder`, toc entry
  layout) (bytecode_cache.py; venv is pinned to 3.13 by aplite.sh/build_dist.sh).
- Runtime workarounds: __main__.load() restores the root log level after worlds load (pyximport/_speedups build resets it to WARNING); tui._release_input_requests answers pending console_input on TUI exit (upstream shutdown deadlocks otherwise).
- Per-world client fixes (machinery aplite/client_fixes.py, the fixes in aplite/fixes/fixes.py, updatable between
  releases: [Client fixes updates](20261115_client-fixes-updates.md); installed in __main__.load after worlds load): FIXES table keyed by
  game name. ctx.ui = NullUI (falsy absorber) for Warioworld + Luigi's Mansion via a CommonContext.__init__ wrapper
  (skipped if the world defines tracker_world, so UT's map stays off); Warioworld's client module imported with a kvui
  stand-in in sys.modules (meta_path finder wrapping that module's loader, removed afterwards, only without kivy); DKC's
  registered SNI handler gets a no-op handle_barrel_label on the instance. Check: scripts/aplite/client_fixes_check.py.
