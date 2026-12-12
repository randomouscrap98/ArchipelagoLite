# Hints tab: Universal Tracker's "In Logic" column

Date: 2026-12-11

## Request

A user asked: "in the original UT client, you're able to see if your item is in logic. Is it possible to add that
to the APLite version?"

## What UT does

Universal Tracker's Kivy client (`TrackerHintLabel` in `TrackerClient.py` of `custom_worlds/tracker.apworld`,
UT version 7) adds an **In Logic** column to the Hints tab. For each hint it shows:

- **Found** (green) if the hint's status is Found;
- **In Logic** (orange) if the hint's location id is in `ctx.tracker_core.locations_available`;
- **Not Found** (red) otherwise.

`locations_available` only covers your own slot, and UT doesn't check whose world the location is in. So the column
only means something for hints whose location is in your world. A hint in another player's world shows Not Found,
or a wrong In Logic in the rare case its location id matches one you can reach. At first the user chose to copy UT
exactly. Once they saw the result they asked for a gray `???` for those hints instead, so we differ from UT there
(found hints still say Found).

UT recalculates `locations_available` itself when items arrive, on RoomUpdate and when hints change
(`SetReply`/`Retrieved`), so aplite only has to re-render.

## What changed

- `aplite/tracker.py`: new `HintLogic` (one cell's text and colour) and `hint_logic(ctx)`
  (None without UT; reads `locations_available` through getattr, so an embedder's core without it shows Not Found
  instead of crashing).
- `aplite/tui.py`:
  - When `tracker.supported(ctx)` (UT itself or an apworld that embeds it), the hints table gets a seventh
    column, **In Logic**.
  - `refresh_hints()` now compares the hints and the in-logic set, so a logic change with no hint change still
    re-renders the table.
  - A hint is ours when `ctx.slot_concerns_self(hint["finding_player"])` (the check UT uses to build its own hint
    list). A hint that isn't ours and isn't found shows a dim `???`.
  - Colours use existing roles, so the Client Colors screen needed nothing new: `hint_found` (Found),
    `tracker_hinted_in_logic` (In Logic; cyan here, orange in UT), `tracker_out_of_logic` (Not Found).
- The multi-slot client's hints table is unchanged (it doesn't load UT).
- `docs/aplite/README.md`: one sentence about the column.
- `scripts/aplite/behavior.py`, `client_hints`: the fake tracker core now has `locations_available`. New checks for
  the column header, an In Logic cell with its role colour, a Found cell, a dim `???` for a hint in another world,
  and re-rendering to Not Found when the set empties without any hint changing. The first fake hint is now in our
  own world (finding player 1), so the priority popup's expected update is `(1, 1, AVOID)`.

## Verification

- `behavior.py hints`: ALL OK (5 new checks).
- `smoke.py`: 30 ok, 4 expected failures, 0 unexpected. The `connected` case runs the Text Client's Hints tab
  without UT, so the six-column table was exercised.
- Full `behavior.py`: ALL OK (108s).
- Screenshots at 80 and 140 columns (`ignore/screenshots/hints-logic-*.png`, not committed) checked by eye. At 140
  every column fits. At 80 the table already scrolled sideways before this change, and the new column is past
  Status. On the highlighted row the cell loses its colour, the same as the Status cell.
