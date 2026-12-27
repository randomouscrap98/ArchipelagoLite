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

## Verification

- `behavior.py options`: ALL OK. Ran `options_creator`, new `options_saves` (5 checks) and `options_players`
  (all existing checks); total 36s.
