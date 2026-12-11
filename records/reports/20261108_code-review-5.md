# Code review #5 (2026-11-08, lite.11+ @ 733ba148): maintainability

<!-- Migrated from ignore/claude/reviews/review-5.md on 2026-12-11. Links rewritten; content kept; see the file for later notes. -->

Scope: everything changed since [review #4](20261105_code-review-4.md) (0c3b4eab), ~4.5k lines in 48 files. Swept by three read-only
agents (runtime/build, editors/UI, clients/self-host); items marked *checked* were verified by hand, *unverified* not.
Review 4's items have not regressed. Status 2026-11-08: done (user commit f25b8b4e) except where noted below.

## Bugs found on the way
1. *checked* prefs.py `_load`/`put`: `_load` starts from `dict(DEFAULTS)` and `put` writes the whole merged dict, so
   every save freezes defaults (theme, webhost_url, background_spares) into aplite.yaml; later default changes never
   reach existing installs. Fix: keep only file keys, `get` falls back to DEFAULTS, `put` writes file keys. S.
2. *checked* Relayed prompt picker built twice, already drifted: generate_gui.py `GenerateModal.ask` vs
   pick_file.py `on_mount` (start folder `~` vs user_path; a folder suggestion opens its parent in Generate). One
   helper in file_picker.py. S.
3. *checked* selfhost/app.py: `action_open_room`/`action_wake` check `self.status` (process exists) while their buttons
   use `running` (serving), so Ctrl+T/Ctrl+W act during "Starting…". Store `self.running`, gate both. S.
4. *measured* aplite/__init__.py imports datadir (and Utils) in every process when APLITE_DATA_DIR is set: thin client,
   "stdlib only" manager, pickers. `import aplite.background` 14ms -> ~60ms (container). Hurts the spares' fast path.
   Since Utils.user_path handles the env itself now, call datadir.install() from `__main__` after try_handoff. S-M.
5. *unverified* Generate's duplicate-name warning doesn't skip templated names (`{player}`), options_creator's does
   (generate_gui.py ~353 vs options_creator.py ~979). Shared `duplicate_names()`. S.
6. *unverified* launcher.py uses `display_name` as OptionList id: two components with the same name (user apworld)
   would raise DuplicateID and `selected()` picks the first. Ids by index. S.
7. *unverified* desktop.py `os.startfile` can raise OSError (no association), uncaught.
8. *unverified* file_picker.py binds ctrl+l "Use this folder", shadowing the app's ctrl+l (launcher) in pickers.

## Duplication that will drift
9. Confirm-twice x4 with different behavior: master_detail.confirm_twice (timer), apworld_manager VersionPicker
   (monotonic tuple) and delete (own timer), selfhost GamesScreen delete (*checked*: `timeout=6` literal, never
   expires). One helper. M.
10. Background work three ways: raw Thread + call_from_thread (webhost, selfhost/app), `@work(thread=True)` + busy
    (apworld_manager), call_from_thread(setattr...). Standardize on `@work(thread=True, exclusive=True)`. M.
11. Hints lookup `_read_hints_{team}_{slot}` in tui.py and manual.py; tui handles old servers without `status`,
    manual doesn't. One `read_hints(ctx)`. S.
12. generate_gui meta-file decision three times (update_meta, action_generate, GenerateModal.on_mount). One
    `meta_plan()`. S-M.
13. options_creator `#number`/`#text` handlers copy master_detail's `#int`/`#str` plus a range check. Use the base +
    an `int_error` hook. S.
14. Background bits spread: log path literal in `__main__.background_log` and background_ui; `prefs.get(PREF) or 0`
    x3; staleness = `__main__.fingerprint` + `background.install_files` + `background.code_stamp`. Move into
    background.py (lazy imports in full-process-only functions), one comment on the two staleness keys. S-M.
15. components.py rename tables x3 (RENAMED, OLD_DESCRIPTIONS, MANAGER_DESCRIPTION) + a repeated literal. One table. M.
16. Small: browser-failed notice x4 (`desktop.open_or_notify`); luminance > 140 in colors and theme_explorer;
    apworld_manager remote/newest lookups x3-4; VersionPicker flags computed in label and explain; selfhost
    `games/<room>.json` path x4 + "active.json" literal in server.py; ZIG pin in build_dist.sh and build_speedups.sh;
    pack_worlds `"compatible_version": 7` copied from worlds/Files.py without a pointer; manual.py lookup x3 and
    visible-categories x3 (goal copy differs); options_creator without-name dict x5, default save path x2;
    GamePicker/PlayersMenu same modal.

## Hidden contracts / data flow
17. nav.quit_requested() is named like a check but sets `nav.next_step = "quit"`; callers rely on it. Pure check +
    explicit set. S.
18. background.serve_spare passes the opener's argv through `sys.argv`, read back in `__main__.main`. Return it. S.
19. tui.py Ctrl+F special-cases the tracker by `#tracker-filter` + `tracker.supported`; manual uses `.tab-search`.
    Give the tracker filter the class; rename focus_tracker. Tracker refreshed from tui's poll, Manual has its own
    interval with a copied constant. S.
20. Manual tree node data is a positional tuple read as data[0..3]. NamedTuple. S.
21. theme_explorer: Swatches calls `self.screen.grid_picked`, HexInput queries the screen (duck-typed screen contract
    review 4 removed elsewhere); module named theme_explorer but the UI says Client Colors. Message + rename. S.
22. master_detail.action_edit hard-codes options_creator's `random`/`random-opts` ids; base owns browse but each
    subclass binds ctrl+o. S.
23. selfhost Info record: unwritten schema (string keys, `players` list of lists). TypedDict. S.

## Doc drift and leftovers
24. aplite architecture: source_patches "Current:" lists 2 of 4 patches (point to PATCHES instead); master_detail says
    Ctrl+B browse (it's Ctrl+O).
25. build_dist.sh: "untracked, but..." comment sits above `_version.txt`, belongs to the meta.yaml lines.
26. Dead/redundant: OptionsScreen.loaded unused; name_changed relabels twice; bytecode_cache deletes two old cache
    folders every start (drop after a release or two); background.child_env() wrapper; lazy `from aplite import`
    inside the package.
27. *unverified* selfhost/server.py set_up_logging copies upstream customserver's; list in core-hooks or patch.
28. *unverified* selfhost/app.py GamesList overrides private `_on_click`.

## Outcome (2026-11-08)
Done: 1-7, 9-26, 28 (comment only). Not bugs: 8 (folder pickers use ctrl+l on purpose; in file pickers it falls through
to the launcher, tested); 11's old-server disagreement (manual reads `found`, always sent). Rejected: 26's
name_changed (the relabel is needed: the dirty setter only relabels on the first edit). Kept: 27 (copy noted in
core-hooks); 16's rolled-games reading (two shapes, small); Tracker refreshed from tui's poll (19); bytecode_cache's
old-folder cleanup (todo.md). New tests: behavior.py launcher_duplicates + prefs_defaults; checks.py expects DK64
(enemies_selected default is a set, rolls in hash order). Tested: smoke, behavior, checks, keys_check,
manual_check, bgtest. Not tested: dist build (build_pins.sh, meta.yaml move), Windows.

## Good, leave alone
components.Override + runner(); source_patches/client_fixes tables; the exit-code block; master_detail's
editor_event/_editor_lock hooks; colors.ROLES; tracker stand-ins; selfhost SETTINGS table; web_options stand-ins.

Rejected from the sweep: `__main__._loaded` "unused" (it is used); four launchers' shared lines (decided 2026-11-08).
