# History

Complete index of work, research and discussions for Archipelago Lite. Newest first.
The durable reference material is in [research](research/); completed deliverables are in [reports](reports/);
deferred or rejected ideas are in [discussions](discussions/). Pending work is in [todo.md](todo.md).

The retired `ignore/claude` notes were migrated on 2026-12-11. The full raw work log is preserved as
[Pre-records history](research/20261102_pre-records-history.md); this page is the index into the curated documents.

## Start here

- [aplite architecture](research/20261102_aplite-architecture.md) — module map, upstream hooks, gotchas, test rules
- [Upstream core hooks](research/20261102_upstream-core-hooks.md) — every upstream edit and runtime patch
- [Keyboard rules](research/20261103_keyboard-rules.md) — APG-based keys for the whole app
- [Console glyphs](research/20261103_console-glyphs.md) — what is safe in consoles and ttys
- [Self-host proxy](research/20261104_selfhost-proxy.md) — nginx/sub-path setup
- [APWorld Manager](research/20261106_apworld-manager.md) — the optional manager apworld and aplite's UI
- [Keep in background](research/20261107_keep-in-background.md) — preloaded spare processes
- [Multi-slot protocol](research/20261107_multi-slot-protocol.md) — one socket per slot, Hydra survey
- [Copying text](research/20261113_copy-text.md) — selection/clipboard constraints and options
- [Windows distribution](research/20261102_windows-distribution.md) — packaging options and the chosen layout
- [Testing scripts](../scripts/aplite/README.md) — smoke, behavior, checks and helpers

## Work log

- 2026-12-27 — [Options Creator: previous game's section carried into the next saved YAML](reports/20261227_options-save-previous-game-sections.md) — saving another game in the same session no longer keeps earlier games' option sections; clears stale edited tracking.
- 2026-12-13 — [v0.6.8-lite.16](reports/20261213_v0.6.8-lite.16.md) — released (tag at 608bbe77): release notes, pre-release review and tests, dist excludes records/scripts; multi-slot UT, In Logic column, Generate Ctrl+A, self-host history.
- 2026-12-12 — [Tracker generating message](reports/20261212_tracker-generating-message.md) — "Generating the tracker..." shown before UT's blocking generation; thread idea parked.
- 2026-12-12 — [Multi-slot tracker](reports/20261212_multislot-tracker.md) — Tracker tab follows the selected slot, In Logic hints column, shared UT launch generation; multislot_check `tracker` scenario.
- 2026-12-12 — [UT multi-core spike](reports/20261212_ut-multi-core-spike.md) — UT cores share one launch generation (YAML'd) or regenerate per slot (YAML-less) without cross-talk; settings, watcher-task and tag traps found.
- 2026-12-12 — [UT support in the multi-slot client](research/20261212_multi-client-ut-support.md) — integration shape, YAML-less versus YAML-based generation, shared-state risks and the two-core spike.
- 2026-12-11 — [Hints tab: UT In Logic column](reports/20261211_hints-in-logic-column.md) — with Universal Tracker, the Hints tab shows Found / In Logic / Not Found per hint, as in UT's Kivy client, but a gray ??? for hints in other worlds.
- 2026-12-11 — [Agent setup paths](reports/20261211_claude-md-paths.md) — `.claude/CLAUDE.md` pointed at the retired `ignore/claude`; now `records/` and `scripts/aplite/`, venv rebuild check and behavior.py invocation fixed.
- 2026-12-11 — [Generate: add all in folder](reports/20261211_generate-add-folder.md) — Ctrl+A adds every YAML in the browsed folder (before Ctrl+O in the footer); shared add/skip/log path with Ctrl+O.
- 2026-12-11 — [Migrate the Claude notes to records](reports/20261211_ignore-claude-migration.md) — split the retired wiki into reports, research and discussions; rewrote links; moved the test scripts to `scripts/aplite/`; left `ignore/claude` untouched.
- 2026-11-29 — [Post-lite.15 maintenance](reports/20261129_post-lite15-maintenance.md) — self-host console command history; the container moved from Alpine/musl to Arch/glibc; smoke expectations updated.
- 2026-11-21 — [v0.6.8-lite.15](reports/20261121_v0.6.8-lite.15.md) — multi-slot Text Client, room password dialog, APWorld Manager core-world fixes, UT command autocomplete, self-host fixes.
- 2026-11-21 — [Multi-slot screenshots](research/20261121_multislot-screenshots/) — password dialogs and slot-pane widths at 100/160/240 columns.
- 2026-11-15 — [v0.6.8-lite.14](reports/20261115_v0.6.8-lite.14.md) — optimized mode, client-fix updates, Banjo-Tooie, exFAT tar.gz, smaller dists, buttons.
- 2026-11-15 — [Client fixes updates](research/20261115_client-fixes-updates.md) — `fixes.py` with an append-only LOG, downloads from main, crash notice.
- 2026-11-14 — [v0.6.8-lite.13](reports/20261114_v0.6.8-lite.13.md) — hint priority, new-hint autocomplete, log selection, spinners, APWorld Manager feedback.
- 2026-11-13 — [Copying text in aplite](research/20261113_copy-text.md) — why mouse selection was limited and what options exist.
- 2026-11-13 — [Copy text scope](discussions/20261113_copy-text-scope.md) — log selection was built; broader copy is deferred.
- 2026-11-10 — [v0.6.8-lite.12](reports/20261110_v0.6.8-lite.12.md) — Documentation reader, file-picker columns/sorting, Generate log table, flat Windows zip.
- 2026-11-10 — [UT KeyError after update](research/20261110_ut-keyerror-host-yaml.md) — user report fixed by deleting host.yaml; traceback and analysis.
- 2026-11-08 — [v0.6.8-lite.11](reports/20261108_v0.6.8-lite.11.md) — Manual Client, background spares, Windows exe, review #5 cleanup.
- 2026-11-08 — [Code review #5](reports/20261108_code-review-5.md) — maintainability review of changes since #4, with the applied fixes.
- 2026-11-07 — [v0.6.8-lite.9 and lite.10](reports/20261107_v0.6.8-lite.9-10.md) — data-folder layout, faster startup, Windows support, APWorld Manager versions, multi-player YAMLs.
- 2026-11-07 — [Keep in background](research/20261107_keep-in-background.md) — background spares: design, handoff details, measurements.
- 2026-11-07 — [Background spike scripts](research/20261107_background-spike/README.md) — Windows spike code for keep-in-background.
- 2026-11-07 — [Multi-slot protocol](research/20261107_multi-slot-protocol.md) — one socket versus many, Hydra client survey.
- 2026-11-07 — [Multi-player YAML example](research/20261107_multi-player-yaml-example.md) — a user's 8-player YAML used for testing.
- 2026-11-07 — [Windows startup measurements](research/20261107_windows-startup-measurements.md) — cold/warm timings on the test VM.
- 2026-11-07 — [Fork launcher](discussions/20261107_fork-launcher.md) — deferred fork-per-component design; background spares were chosen instead.
- 2026-11-06 — [v0.6.8-lite.8](reports/20261106_v0.6.8-lite.8.md) — APWorld Manager UI, high-contrast theme, ANSI theme fixes, list-position fixes.
- 2026-11-06 — [APWorld Manager](research/20261106_apworld-manager.md) — why the apworld did nothing, the Textual UI, version picker and core-world fixes.
- 2026-11-05 — [v0.6.8-lite.7](reports/20261105_v0.6.8-lite.7.md) — Universal Tracker support, Client Colors, file-picker changes, client fixes.
- 2026-11-05 — [Code review #4](reports/20261105_code-review-4.md) — maintainability review of all of aplite/ and the build scripts.
- 2026-11-05 — [World GUI tabs](research/20261105_world-gui-tabs.md) — custom apworlds' kivy use, client fixes and upstream report drafts.
- 2026-11-04 — [v0.6.8-lite.5 and lite.6](reports/20261104_v0.6.8-lite.5-6.md) — Self-host, SNI bundling, client logging and shutdown fixes.
- 2026-11-04 — [Self-host proxy](research/20261104_selfhost-proxy.md) — running Self-host behind nginx on a sub-path.
- 2026-11-03 — [v0.6.8-lite.2 to lite.4](reports/20261103_v0.6.8-lite.2-4.md) — keyboard rules, glyph modes, Generate Seed, Host on Archipelago.
- 2026-11-03 — [Keyboard rules](research/20261103_keyboard-rules.md) — APG-based key rules for the whole app.
- 2026-11-03 — [Console glyphs](research/20261103_console-glyphs.md) — console/tty font coverage for borders and UI glyphs.
- 2026-11-03 — [Glyph previews](research/20261103_glyph-previews/) — SVG previews and the Endesga 64 / BLK NX64 palettes.
- 2026-11-02 — [Initial terminal frontend](reports/20261102_aplite-initial-frontend.md) — first TUI, launcher, packaging and client support.
- 2026-11-02 — [aplite architecture](research/20261102_aplite-architecture.md) — module map, design decisions, gotchas and test rules.
- 2026-11-02 — [Upstream core hooks](research/20261102_upstream-core-hooks.md) — every upstream file edit and runtime patch.
- 2026-11-02 — [TUI viability](research/20261102_tui-viability.md) — initial study of a terminal frontend for Archipelago.
- 2026-11-02 — [Windows distribution](research/20261102_windows-distribution.md) — single-file ideas, data locations and the chosen exe layout.
- 2026-11-02 — [Pre-records history](research/20261102_pre-records-history.md) — the complete raw work log from the retired wiki, 2026-11-02 to 2026-11-29.
