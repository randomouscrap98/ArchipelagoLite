# Multi-slot tracker: "Generating the tracker..." message

Date: 2026-12-12. Follow-up to [Universal Tracker in the multi-slot client](20261212_multislot-tracker.md).

## Question and decision

UT generates a slot's world inside its Connected handler, on the event loop that also runs the UI and every slot's socket,
so the client freezes meanwhile (worlds like Pokemon Emerald, which recompile a ROM, could be slow). Moving it to a
thread was judged risky (UT rewrites `sys.argv`, generation touches process-wide world/settings state, and the loop thread
recalculates other slots' trackers against the same world classes; a guess from reading the code, not measured). User
decision: no thread for now, just tell the user what is happening.

## Change (`aplite/multislot.py`)

- On Connected, a UT slot clears its page, shows "Generating the tracker..." (`GENERATING`), refreshes the Tracker tab right
  away, and starts UT's handler `GENERATING_DELAY` (0.15 s) later so the screen can draw first. The delay is on every
  connect of a UT slot.
- Packets that arrive for UT during that wait are queued and replayed in order after UT's Connected (UT's handlers assume
  Connected ran first). `stop_tracker` (disconnect/shutdown) cancels the pending start and drops the queue.
- The message is removed afterwards; UT's own lines (or error text) replace it.
- Still blocking: the freeze itself is unchanged, only explained.

## Tests

`multislot_check.py` tracker scenario: the page and the Tracker tab show only the message when generation starts, it is gone
afterwards, no queue left. The script now points UT's `player_files_path` at the fixture folder for every scenario (before,
the main scenario's UT generation read the user's `Players` folder). All of `multislot_check.py` passed; `smoke.py` 30 ok.
