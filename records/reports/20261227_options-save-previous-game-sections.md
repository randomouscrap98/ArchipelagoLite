# Options Creator: previous game's section carried into the next saved YAML

Date: 2026-12-27

## Report

A user generating several YAMLs for a solo run in one Options Creator session observed that each saved file
contained all previous files' YAML content. Leaving the Options Creator (back to the launcher) and returning
cleared it.

### Cause

`Player.document()` kept the last loaded/saved document as the base (`Player.doc`) and passed it to
`player_yaml()`. After saving a YAML for one single-game slot, switching the game in the game list and saving
again started from that document, including its old `<game>:` option section. Every subsequent save kept all
earlier game sections, so the files accumulated one full option block per previous game. The stale
`Player.edited` set survived saves too, re-adding edited sections of games no longer current.

### Change

- `aplite/options_creator.py`
  - `Player.document()` now distinguishes single-game YAMLs from weighted/multi-game ones:
    - On a single-game document, changing the game drops the document's previous game section from the
      loaded base before the new game's section is written.
    - On a single-game document, only the current game's section is written; edits to other games visited in
      the session are not appended as extra sections. Weighted (dict `game:`) documents still write every
      edited game's section as before, and untouched documents are still returned as loaded.
  - `OptionsScreen.save_file()` clears each player's `edited` set after saving, so a later save does not
    treat already-saved edits as pending or re-add an old game section.
- `scripts/aplite/behavior.py`: new `options_saves` check. It saves YAMLs for two games in one session,
  verifies each file has only its own game's section and value, then switches back to the first game and
  verifies the second game is dropped again while the first game's edit is kept.

## Known limitation and follow-up

- Switching games has no dirty guard (unlike Load, Remove, Esc/close and Ctrl+Q/Ctrl+L, which all `confirm_twice`).
  Edit game A, switch to B and save without saving A first: A's edits are not written anywhere. They survive in
  memory in `values_by_game` (switching back to A before closing recovers them and lets A be saved); closing
  after saving B loses them. This is the tradeoff for the reported fix: the old code wrote A's section into B's
  file. Possible follow-up (offered 2026-12-27, not decided): a save-time notice in `save_file()` before
  `edited.clear()` when `player.edited` holds games other than the current one. It must be in `save_file()`, not
  `write()`: `player_export()` calls `write(path, [player])` and intentionally leaves the player marked dirty.
- Multi-player tabs: `Save` still writes every tab into one file (`---` separated), by design. Tabs never shared
  sections; the reported accumulation came from changing the game in one tab. To make separate single-player
  YAMLs from tabs, use Ctrl+Y "Export this player to its own file".

## Review

- Reviewed 2026-12-27: no functional issues; weighted/multi-game paths unchanged and covered by
  `options_players`; the new `options_saves` test is a real regression guard.
- Old report wording that implied every edited game's section is always written was corrected for single-game
  documents via `20261107_v0.6.8-lite.9-10.patch`.

## Verification

- `behavior.py options`: ALL OK. Ran `options_creator`, new `options_saves` (5 checks) and `options_players`
  (all existing checks); total 36s.
