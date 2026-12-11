# Keyboard rules (adopted 2026-11-03, whole app)

<!-- Migrated from ignore/claude/research/keyboard.md on 2026-12-11. Links rewritten; content kept; see the file for later notes. -->

Source: WAI-ARIA Authoring Practices Guide (APG) keyboard patterns + WCAG 2.1.1 / 2.1.2 / 2.4.3 / 2.4.7 / 3.2.1.
Screen-reader semantics (roles, aria-*) don't exist in a terminal; only the keyboard behaviour carries over.
Origin: user feedback (Options Creator), see history 2026-11-03.

## House rules
- R1 Combobox (filter Input + list): focus stays in the Input. Up/Down/PgUp/PgDn move the list highlight; Enter picks
  the *highlighted* entry; typing refilters and highlights the first match; Esc clears a non-empty filter.
  Home/End stay with the Input (text cursor). The list is not a separate Tab stop (mouse still works).
- R2 Listbox: Up/Down, PgUp/PgDn, Home/End, Enter activates. (Textual OptionList already does this.)
- R3 Multi-select listbox: Space toggles; Shift+Up/Down moves and gives each item passed the state of the item where
  the stroke started ("paint"); Ctrl+A all/none.
- R4 Option rows = grid-like: rows list is one Tab stop. Left/Right cycles the value in place (bool, plain choice);
  Enter/Space moves focus to the editor's value widget; Esc in the editor returns to the row.
- R5 One Tab stop per composite widget; Tab order follows the screen; Shift+Tab is always one step back.
- R6 Focus always visible; focusing something never changes context by itself.
- R7 Dialogs: Esc closes, focus returns to where it was.
- Clients: Esc jumps to the command input from anywhere on the screen, after widgets' own Esc (clear a filter,
  close a dialog). Multi-slot "All slots": nothing (input off). Tab in the command input completes only when a
  suggestion shows, else moves focus. 2026-11-21.
- File trees: Ctrl+D cycles sort (Name/Date/Size, footer shows which); Up/Down wrap. 2026-11-09.
- R8 Tabs: Ctrl+N / Ctrl+B next / previous on every screen with tabs (client, self-host rooms, Options Creator
  players when built); never bound to anything else. Ctrl+PgUp/PgDn not used: terminal emulators (GNOME Terminal,
  Konsole, the user's) take it for their own tabs. Ctrl+O = open a file picker (Load, New game, Browse). Ctrl+Y =
  the extra-choices popup (APWorld Manager versions; Options Creator's Players menu when built). 2026-11-07.

## Decisions (user, 2026-11-03)
- Checklist with filter: Enter toggles the highlighted item (Space stays text).
- Left/Right on ranges: step 1, Shift+Left/Right step 10; plain choices cycle; named ranges step the number.
- Type-ahead on rows: skipped for now.
- Path inputs (PathInput: file pickers, host.yaml paths, Generate GUI): Tab is plain focus movement; Ctrl+Space
  completes / cycles matches (user, 2026-11-03, b.4).
- After Enter on a single value (choice list, named-range special, number/text/custom Input): set it and return focus
  to the row. Multi-change editors (checklist, YAML) return only with Esc.
- Esc on the rows goes up one more level: to the side list's filter, showing the list if hidden (like Ctrl+G but never
  hides). Screens without a side list (self-host Settings box) still close on Esc (user, 2026-11-05).

## Implemented (2026-11-03)
- aplite/combo.py FilterInput (Up/Down/PgUp/PgDn to the target list, Esc clears else falls through via SkipAction,
  target list can_focus=False) + highlight_first. Used by launcher search, both editors' side filters, set filter.
- master_detail.Rows (Left/Right/Shift = app.step, Space = app.edit; Enter = OptionSelected -> edit), app-level Esc
  back_to_rows (SkipAction outside #editor), back_to_rows() after single values, stepped() per app.
- Options Creator: Random + random-opts moved below the value widgets; SetFilter (Enter toggles, Shift+Up/Down copy
  the highlighted entry's state onto the next, Ctrl+A all/none of shown).
- File picker FilteredTree: Right expands / enters, Left collapses / parent node / parent folder.
  Enter (or clicking a folder's name) shows the folder as the tree's folder; Space expands/collapses in place
  (user, 2026-11-05).
- Headless test script kept at scripts/aplite/keys_check.py (ad-hoc, not part of smoke/checks).
