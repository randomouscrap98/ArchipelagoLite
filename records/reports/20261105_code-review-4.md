# Code review #4 (2026-11-05, b.7 @ 0c3b4eab): maintainability

<!-- Migrated from ignore/claude/reviews/review-4.md on 2026-12-11. Links rewritten; content kept; see the file for later notes. -->

Review of all of aplite/ + aplite.sh/build_dist.sh/release.sh/apprun.sh. Status: ALL items done and committed (user
commit b0be34f4), except item 11's `load_config` side effect (kept on purpose: generating the secret on first read
keeps the settings screen and server agreeing; documented). Tested: behavior.py (new), checks, keys_check, smoke
(+ self-host pages), dist build diffed against a baseline build in a scratch clone.

## High: duplicated logic that will drift
1. Path/int/str editors twice: settings_editor.SettingsScreen and selfhost/app.SettingsScreen (same class name) both
   implement path_submitted, action_browse, update_exists, int_submitted, str_submitted, action_reset, the heading
   labels and the doc-pane update. -> move into master_detail.
2. Editor plumbing: options_creator and settings_editor each have fill_X / filter_X / pick_highlighted / X_selected
   for the side list; all three editors re-compose the same #rows/#detail/#editor/#doc tree. -> base hooks
   (fill_side(), open_side(key)) + a compose helper for the detail pane.
3. FilePicker vs GenerateScreen: ".." DirectorySelected, node highlighted -> PathInput, typed path open dir/file,
   toggle_all, remembered start folder from a pref. FilteredTree.action_parent calls self.screen.update_folder()
   (hidden duck-typed contract with both screens). -> one tree+path widget posting messages.
4. Hint status -> role table in tui.hint_status_display and colors.make_parser. -> colors owns it.
5. Redraw-everything loop (private _styles_cache) in glyphs.set_mode and colors.refresh. -> one helper.
6. Generated-game picking: SUFFIXES (".zip", ".archipelago") in webhost + selfhost/app, pref "host_dir" twice,
   selfhost/app imports webhost.output_folder.
7. Shell: world-requirements per-package fallback loop in aplite.sh and build_dist.sh; upstream __version__ parsing
   in build_dist.sh, release.sh (sed) and version.py (regex); aplite.cmd lives as a heredoc in build_dist.sh while
   apprun.sh is its own file.
8. Atomic write (tmp + os.replace) x4 (bytecode_cache, launcher cache, selfhost active, server status); save_game,
   save_config, prefs.put are not atomic.

## Medium
9. Small helpers repeated: first selectable index x3 (combo.highlight_first, master_detail.show_rows, launcher);
   step-cycle through values x2 (options choices, settings enums); list(option.name_lookup.values()) x6 in
   options_creator; raw Group value read x3 in settings_editor; dark/light from theme x4 (colors, theme_explorer);
   "Not a number." x4.
10. selfhost DEFAULTS comments repeat DESCRIPTIONS; DESCRIPTIONS also silently is the editable-keys list (secret_key
    left out by absence). -> one table.
11. selfhost.load_config() writes config.yaml when secret_key is missing (getter with a side effect, polled every
    second by the TUI). app.start() vs selfhost.start_server() naming. "room: " stdout protocol is a literal on both
    sides while LOAD_ERROR is a constant. Public-address fallback duplicated (base_url, room_text).
12. archipelago.gg redirect duplicated (web_options, selfhost/server); 3 HTML templates share the same wrapper.
13. selfhost/app hard-codes ●/○, bypassing glyphs.symbol (simple mode).
14. prompts relay JSON order [title, folder, suggest, suffixes] vs ask(title, folder, suffixes, suggest).
15. aplite.yaml keys are scattered literals (10 *_dir picker keys, glyphs, colors, theme); prefs.DEFAULTS lists 2.

## Low / nits
- `dirty`: attribute (options, selfhost settings), property (settings_editor), bare annotation in the base.
- Constants defined below their use: tui.RELEASE_TIMEOUT, selfhost/app APPLY_NOTE.
- selfhost.wait_for_server: `time.monotonic() > end - timeout + 15` means "15 s since start".
- tracker.action_leave queries "CommandInput" by name (tracker coupled to tui).
- colors.color normalizes twice; colors.default repeats the getattr color() does.
- options_creator.selection_toggled re-implements mark().
- GenerateModal creates its temp dir in __init__ (leaks if never mounted).
- file_picker.FilePicker.__init__ docstring has a broken line wrap.
- web_options.open_browser falls back to webbrowser; webhost/selfhost don't.
- `not world.hidden and world.web.options_page` in options_creator and web_options.
- components: `lambda component, path: (component, (str(path),))` twice.
