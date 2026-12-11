# Multi-slot client

<!-- Migrated from ignore/claude/research/multi-slot.md on 2026-12-11. Links rewritten; content kept; see the file for later notes. -->

Research 2026-11-07 for the multi-slot Text Client idea in [the plan](../todo.md).

## Protocol: what one connection can do
- One socket can watch every slot. Data storage `Get`/`SetNotify` has no slot check (MultiServer.py:2271-2312), so it can read
  `_read_hints_0_{slot}`, `_read_client_status_0_{slot}` and `_read_slot_data_{slot}` for any slot, with live `SetReply` pushes
  (MultiServer.py:962-972). The ItemSend PrintJSON goes to the whole team (MultiServer.py:1247-1250). `Connected` carries
  `players`/`slot_info` for everyone. `!status` gives per-slot check counts.
- Own slot only: missing/checked locations, ReceivedItems, hint points, LocationScouts, `!missing`/`!checked`.
- Acting as a slot needs a socket bound to it: chat (`Say`), `!hint`, `!release`/`!collect`/`!remaining`, `LocationChecks`,
  `UpdateHint`, `CreateHints`. A `Client` has one slot (MultiServer.py:226). Sending `Connect` again on the same socket rebinds it
  to another slot (MultiServer.py:1989-1998), but the server announces it as a new join. Tags only restrict access and never
  grant more.
- Server cost per socket is small and there is no connection cap. Duplicate broadcasts are the real cost, avoided with
  `NoText` on all but one socket (MultiServer.py:466-472, 2003).
- Conclusion: use one socket per slot. A single socket is only enough for a read-only "watch everyone" view.

## Hydra (SWCreeperKing/HydraTextClient_Rewrite)
- Godot/C#, one socket per slot. The first slot is the "leader" that receives text; the rest use `NoText`. Capped at 7
  slots except on localhost. One combined log split by message type, with no per-slot tabs. You always chat as the leader.
- Most of its bugs come from the leader model: changing the leader breaks chat (#98, #95), and messages or hints get
  duplicated (#30, #31, #96).
- The parts people rely on: saved profiles, a sortable and filterable hint table showing hint cost, item filters,
  hints and history cached per multiworld, a player status list, a popup for items received while offline.
- Requests: progression notification or sound (#34), highlighting by item type (#63), hiding filler (#53), hiding
  players (#52), right-click copy (#102), a configurable copy-hint template.
- Weaknesses: no auto-reconnect, feature sprawl (map editor, themes, Discord RPC).
- Takeaways for us: keep every socket identical (the only difference is `NoText` on the others), remove duplicates
  centrally, put a slot tag on each line, send as the focused slot, add reconnect with backoff, bell on progression.
