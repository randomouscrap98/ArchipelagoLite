# Multi-player YAML example

<!-- Migrated from ignore/claude/research/multi-yaml-example.md on 2026-12-11. Links rewritten; content kept; see the file for later notes. -->

A real multi-player YAML from a user (2026-11-07), for testing Options Creator's multi-player support:
[multi-yaml-example.yaml](20261107_multi-player-yaml-example.yaml). 8 players, one per game, all with the same description.

## What it exercises
- 8 documents separated by `---`, with blank lines between keys in one document (stealthmansion).
- Comments and `#####` banners inside a document (stealthmansion is a template-style YAML: weighted options such as
  `progression_balancing: {random: 0, disabled: 50, ...}` and `accessibility: {full: 50, minimal: 0}`); saving loses
  them (accepted, see [todo](../todo.md)).
- A `requires:` block (AP version and world version).
- Numbers as strings (`'5'`, `'1000'`), `local_items` as a plain string (`Performance Points`), not a list.

## Games (installed here 2026-11-07: osu!, Yacht Dice)
| Player | Game | APWorld Manager id |
|---|---|---|
| stealthosu | osu! | installed |
| stealthmansion | Piranesi Restoration Project | not in the default index |
| stealthmail | Air Delivery | `air_delivery` |
| stealthloops | Idle Loops | `idleloops` |
| stealthclassic | Celeste Classic | `celeste_classic` |
| stealthriger | A Space Archipelago | not in the default index |
| stealthwiki | Wikipelago | `wikipelago` / `Wikipelago` (two ids) |
| stealthdice | Yacht Dice | installed (bundled) |
