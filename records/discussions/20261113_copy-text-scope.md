# Copy text in clients: scope deferred

<!-- Written from the 2026-11-13 discussion and the later lite.13 log-selection work. -->

**Date:** 2026-11-13  
**Status:** partly built; broader scope deferred

The user asked for a way to copy text in most or all game clients. The research is in
[Copying text in aplite](../research/20261113_copy-text.md): Textual only supports selection on some widgets, the
client log tabs use `RichLog` (no selection), and clipboard delivery goes through OSC 52.

## What was built

- Log tabs in clients are now `SelectableLog` (a `RichLog` subclass): mouse selection and Ctrl+C copy were added in
  lite.13. This covers the Archipelago, All and per-logger tabs.

## What was not built

- Selection/copy for `DataTable` (hints, Client Colors), `OptionList` (launcher, editors), `Tree` (Manual, file
  pickers), `Tabs`, `Select` and buttons.
- A key-driven "copy the focused pane" command for every app.
- Native clipboard fallbacks (`wl-copy`, `xclip`/`xsel`, `clip.exe`, `pbcopy`); only OSC 52 is used.

## Open decisions

1. Mouse selection everywhere, key-copy only, or both?
2. Native clipboard fallback or OSC 52 only?
3. Scope: clients only, or every aplite screen through a `nav.AppliteApp` helper?
4. Key choice: Ctrl+C for copy? Another key?
5. Hints table copy format: friendly sentence or raw columns.

Parked in [todo.md](../todo.md); the research note remains the reference.
