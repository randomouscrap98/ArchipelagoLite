# UT KeyError 'ut_status' (fixed by deleting host.yaml)

<!-- Migrated from ignore/claude/research/ut-keyerror-host-yaml.md on 2026-12-11. Links rewritten; content kept; see the file for later notes. -->

User report, 2026-11-10: after updating to the latest Lite (lite.12, running from a source checkout,
`~/ArchipelagoLite/.venv-aplite`), Universal Tracker stopped working on connect. Deleting host.yaml fixed it. Their
old host.yaml is gone, so not reproduced. Kept for comparison if another report comes in.

Screenshot: ![traceback](20261110_ut-sorting-priorities-keyerror.webp)

## Traceback (transcribed, innermost last)
- websockets `InvalidMessage: did not receive a valid HTTP response` (EOFError: connection closed while reading
  HTTP status line) in `CommonClient.server_loop` line 896. Noise from a reconnect, not the cause.
- During handling: `CommonClient.py:908 server_loop` -> `:1156 process_server_cmd` -> `ctx.on_package`
- `custom_worlds/tracker.apworld/tracker/TrackerClient.py:1914 on_package` (`raise e`) <- `:1834`
  `self.tracker_core.initalize_tracker_core(connected_cls, args["slot_data"])`
- `TrackerCore.py:625 initalize_tracker_core`: `add_log_line(... "Internal world was not able to be generated, check
  your yamls and relaunch" ..., UT_STATUS)`
- `TrackerCore.py:129 add_log_line`: `group_priority = self.sorting_priorities[log_line.group.value]`
- `KeyError: ('ut_status', 'This is likely a UT error, make sure you have the correct tracker.apworld version and no
  duplicates', 'Then try to reproduce with the debug launcher and post in the Discord channel')`

## Analysis
- tracker.apworld here: version 7 (archipelago.json). `sorting_priorities` starts as `{}` (TrackerCore.py:82) and is
  only filled from host.yaml's tracker settings (~line 267, incl. `"ut_status"`) inside `run_generator`. So
  `run_generator` failed before reading settings, and the "can't generate" message itself hit the KeyError, hiding
  the real error. That KeyError is a UT bug, independent of aplite.
- Not shipped by us: host.yaml is untracked; source checkouts don't set `APLITE_DATA_DIR`, so the lite.11 -> lite.12
  changes (datadir move, `Utils.user_path`, giant code review f25b8b4e) don't touch where host.yaml lives or what
  writes it. Nothing in that range writes host.yaml.
- Guess (unverified): a stale/incompatible host.yaml value (UT section or player_files_path), maybe alongside an
  apworld update. Unknown: which version they came from.

## If it happens again
Ask for: the old host.yaml (before deleting!), the version they updated from, whether apworlds (esp. tracker.apworld)
were updated too, and the full log from the debug launcher. Then reproduce: their host.yaml + apworlds, connect UT.
