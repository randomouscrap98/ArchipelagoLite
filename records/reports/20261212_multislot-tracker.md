# Universal Tracker in the multi-slot client

Date: 2026-12-12. Follows the [spike](20261212_ut-multi-core-spike.md) and the
[research note](../research/20261212_multi-client-ut-support.md). Decisions (user, 2026-12-12): when a slot's tracker can't
run, show UT's own page lines; hide the Tracker tab when UT isn't installed.

## What changed

- **`aplite/multislot.py`**
  - `SlotContext` is built on `TrackerGameContext` when UT is installed (`tracker.available()`), else on `CommonContext`
    as before. Tags are UT's plus `TextOnly` (so the server now announces such slots as "tracking", not "viewing"),
    `want_slot_data` is on for UT, `items_handling` is reset to 0b111 after UT's `__init__`, and `feed` is the slot's
    page + labels.
  - `on_package`: our Connected handling first, then `MultiClientApp.prepare_tracker(ctx)`, then UT's own handler. An
    exception from UT is logged ("Universal Tracker failed for <slot>") and does not drop the connection.
  - `prepare_tracker`: the first slot to connect runs UT's launch generation (`run_generator(None, None)`, synchronous, uses
    UT's `player_files_path` setting); later slots copy its result and settings (`tracker.share_generation`). Worlds
    that regenerate from slot data don't use it. `tracker_source` resets when the last slot closes, so new YAMLs are
    picked up by the next session.
  - `SlotContext.stop_tracker` cancels UT's `GameWatcher` task on disconnect (UT starts a new one on every Connected)
    and on shutdown.
  - A **Tracker tab** before Hints (only with UT) follows the selected slot (`bind_tracker`); "All" shows "Pick a slot on
    the left to see its tracker." Ctrl+F focuses the active tab's search (Tracker's filter), else goes to Hints.
  - The Hints table gets an **In Logic** column (UT only), filled for the selected slot, blank in "All".
  - UT's commands and their tab completion come with the context (`TrackerCommandProcessor`, `tracker.arg_kinds`).
- **`aplite/tracker.py`**: `Feed` (page + labels, `Feed.attach(ctx)`), `available()`, `share_generation()` /
  `SHARED_ATTRS`, and `TrackerPane` can start unbound (`TrackerPane()`, `bind(feed, empty)`); switching feeds starts at
  the top, the same feed keeps the user's place. The single-slot client is unchanged (`TrackerPane(ctx)`).
- **`scripts/aplite/multislot_check.py`**: new `tracker` scenario (port 38396 for a Tunic + Witness room; fixture in
  `ignore/multislot/ylcheck`). 26 checks: tab/column present, pages per slot, one shared launch generation, slot ids,
  placeholder in All, per-slot lists and summary, Ctrl+F, UT command completion, watcher cancelled on close,
  generation forgotten when empty, no-YAML message with the slot still connected, YAML-less Tunic/Witness, UT missing
  (no tab, no column, slot connects). `ut_spike.py` stays as the spike's script.

## Verification

`multislot_check.py` all passed (main, password, refusals, tracker); `smoke.py` 30 ok / 4 expected failures; `behavior.py`
ALL OK. Screenshot: `ignore/screenshots/multislot-tracker.png` (not committed).

## Known limits and follow-ups

- Not tried with the user's real UT setup (a real room, their Players folder) or archipelago.gg; Windows untested.
- The launch generation reads UT's `player_files_path` (default `Players`): with an invalid YAML there it fails once and
  every YAML'd slot shows UT's "Internal world was not able to be generated" (same as UT's own client). No per-session
  YAML folder yet (the todo's "Add from YAML/folder" idea).
- Generation is synchronous on the event loop; measured stalls were ≤ 0.3 s on Satisfactory/OSRS/Tunic/Witness/Mario Land 2.
  A much slower world stalls every slot meanwhile.
- UT's class-level multiworld caches keep every distinct slot_data's world until exit.
- Same-game YAML-less slots with equal slot data (cache hit across cores) untested.
- Hints In Logic for a hint between two own slots uses the selected slot's logic only.
