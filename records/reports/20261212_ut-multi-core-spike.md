# UT multi-core spike

Date: 2026-12-12. Question from [Universal Tracker support in the multi-slot client](../research/20261212_multi-client-ut-support.md):
can two UT `TrackerGameContext`s live in one process, sharing one launch generation?

Script: `scripts/aplite/ut_spike.py` (not a test; needs `ignore/multislot/game` from `multislot_check.py`; port 38393). It
connects a `TrackerGameContext` subclass for Alice and one for Bob to the 3-slot ChecksFinder fixture (YAMLs in
`ignore/multislot/players`), runs `run_generator` on Alice's core only, hands Bob's core the same `launch_multiworld`,
then has a third plain client check a location for Alice.

## Results (UT 7, ChecksFinder)

- **Sharing works.** Both cores found their own slot in the one launch multiworld (`player_id` 1 and 2, same
  `MultiWorld` object). Each got its own page, summary labels and `locations_available` (Alice 8 in logic, Bob 6).
- **Independent.** Alice's check changed only Alice's lines/available count (8 -> 7). Bob's page changed only when Bob
  received items from Alice's check (his own `ReceivedItems`), as it should.
- **Cost:** `run_generator` for 3 ChecksFinder slots took ~0.01 s (printed 0.01 s); the second core added ~1 MB RSS
  (433 -> 434 MB). ChecksFinder is tiny, so this says nothing about big worlds.
- **Trap 1: settings live on the core, not the context.** `run_generator` is the only place that sets
  `output_format, hide_excluded, use_split, enable_glitched_logic, sorting_priorities, sorting_method,
  enforce_deferred_connections, player_folder_override`. A core that only gets `launch_multiworld` crashes in its first
  `updateTracker` (`'TrackerCore' object has no attribute 'hide_excluded'`) and UT disconnects it. The spike copies those
  attributes (plus `launch_multiworld`) from the generating core to the others; the real code should do the same (one
  helper), or call `_set_host_settings()` per core.
- **Trap 2: Tracker tag.** UT's context carries the `Tracker` tag, which lets `game=""` connect but makes the server
  refuse `LocationChecks`. Fine for a text client (it never sends checks); only matters for tests (needed a third client).
- **Trap 3: leaked `GameWatcher` tasks.** After `shutdown()` each context's `GameWatcher` task (UT's `watcher_task`) is
  still alive. The multi-slot client must cancel `ctx.watcher_task` when closing a slot and at exit.
- **Trap 4: aplite's fallback TUI.** `CommonContext.__init__` is patched to start the console app if no input task is
  running; a standalone script must set `ctx.input_task` (the spike does) or it takes over the terminal.

## Results: YAML-less worlds (same day)

`ut_spike.py yamlless`: fixture `ignore/multislot/yl` = Tunic T1, Tunic T2, The Witness W1 (all `ut_can_gen_without_yaml`;
YAMLs named `TUNIC` / `The Witness`), three cores, launch generation run once on T1's core and its settings copied to the
others as before.

- **Launch generation is trivial** here (0.01 s): yamlless slots are generated as placeholder "Archipelago" players, so a
  room made only of yamlless worlds never pays for it.
- **Per-slot regeneration on Connected:** T2 0.07 s (+10 MB RSS), W1 0.40 s (+17 MB). T1's own time wasn't measured (its
  core already pointed at the launch multiworld). Each slot got its own multiworld (3 cache entries; `player_id` is 1 in
  every one, so the real slot number is `core.slot`, not `player_id`). The two Tunic slots had different slot data (seed)
  and so did not share a cached multiworld.
- **Independent:** T1 checked a location (107 -> 106 in logic); T2 and W1 pages and availability unchanged.
- **Class-level caches** (`cached_multiworlds`, `cached_slot_data`) keep every distinct slot_data's multiworld for the
  life of the process (not freed on close); a reconnect with equal slot data hits the cache.
- Same `GameWatcher` leak as before (3 tasks after shutdown).

Still untested: big/slow worlds, mixed rooms (YAML'd + yamlless slots at once) and the UI side.

## Not tested

- Same-game yamlless slots with *equal* slot data (cache hit across cores; likely fine, each core only reads it).
- Slow worlds (event loop pauses during synchronous generation), YAML names that don't match slot names, the pane
  switching between cores, close/reconnect.

## Verdict

The risky assumption holds for both paths: several cores can share one launch generation with no cross-talk. Both generation paths work
in one process. Next: the multislot integration per the change map in
the research note, with the three traps above handled.
