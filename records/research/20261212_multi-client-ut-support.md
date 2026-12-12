# Universal Tracker support in the multi-slot client

Date: 2026-12-12

Question: users want Universal Tracker (UT) in the Text Client (Multi-Slot). Is this primarily UI plumbing, or a larger change?

Scope: the previously discussed behavior—a Tracker tab follows the selected slot and is disabled in “All slots”—not an aggregated all-slot logic view and not UT's graphical map.

This is static inspection of the current code and the installed UT version 7. No two-core generation, timing, or memory test was run.

## Earlier decision

The request was already parked in [todo.md](../todo.md) under “Later: UT tracker per slot” after the multi-slot UX discussion on 2026-11-21. The recorded first step was a spike with two `TrackerCore` instances in one process. The relevant uncertainties were generation touching process-wide settings/registries, generation cost per slot, memory, and YAML names not matching room slot names.

## What the multi-slot client has now

`aplite/multislot.py` creates one `SlotContext` and socket per slot. Each context is currently based on `CommonContext`, with:

- `TextOnly` tagging and full remote items;
- `want_slot_data = False`;
- custom non-interactive slot authentication and the shared room-password dialog;
- a room-seed check before Connect;
- per-slot command processors and contextvars-based log routing;
- selected-slot command dispatch, and merged or selected-slot hints.

`MultiClientApp` has Archipelago, Chat, All, and Hints tabs. It has no Tracker tab and does not call a tracker's update or refresh methods.

The single-slot client already solves the display side in `aplite/tracker.py`: `TrackerPane`, its `Page` and label stand-ins, UT color markup conversion, filtering, and scroll/highlight preservation. `aplite/tui.py` polls the pane, adds UT's In Logic hint column, and gets UT command argument completion through `tracker.arg_kinds(ctx)`.

There is also a direct integration precedent: `aplite/manual.py` dynamically bases its context on UT's `TrackerGameContext` when UT is installed, and on `CommonContext` otherwise.

## What UT provides

The installed `tracker.apworld` contains `TrackerClient.py` and `TrackerCore.py`.

`TrackerGameContext` is a `CommonContext` subclass. Each instance constructs its own `TrackerCore`, installs page callbacks, uses `TrackerCommandProcessor`, initializes UT on Connected, starts a watcher that recalculates logic on client events, and resets tracker state on disconnect. Reusing this context would therefore provide much more than a location list: tracker updates, persistence, UT commands, hint handling, and the existing autocomplete hook.

The multi-slot subclass would still need to override UT's authentication (UT otherwise asks for a username through the console), preserve the room-seed check and owner notification, request slot data, and combine its Connected handling with UT's. Its current `want_slot_data = False` is incompatible with UT's Connected handler, which reads `args["slot_data"]`.

`TrackerPane` currently binds one context in its constructor by installing the page and summary-label stand-ins. It needs a selected-slot binding/switching layer, or per-slot pages created before Connected. A pane attached only after Connected would also need to force a tracker update, because UT's initial page callbacks would otherwise have had nowhere to write.

## The substantial part: world generation

UT has two generation paths in `TrackerCore.initalize_tracker_core`:

1. **YAML-less worlds** (`ut_can_gen_without_yaml`): UT writes a temporary minimal YAML and generates from Connected's slot data. This needs no original player YAML folder and naturally happens per connected slot.
2. **Other worlds**: UT expects `launch_multiworld`, built ahead of connection by `TrackerCore.run_generator` from the configured player YAML folder. It finds the connected slot by exact slot name and verifies its game. Without a matching YAML, tracking fails with UT's existing “Unable to find YAML” path.

Running the full launch generation independently for every slot would be wasteful. The sensible integration is one lazy launch generation shared by all slot cores, with per-core slot selection. YAML-less slots should not pay for that launch generation at all. A first version can reuse UT's existing `player_files_path` setting and error behavior; a new “Add from YAML/folder” workflow is optional UX, not a prerequisite.

Sharing `launch_multiworld` is plausible because each update creates a separate `CollectionState`, and each core selects its own player id. This still needs a runtime test: world code and slot-data regeneration hooks are third-party code, so independence should not be assumed solely from the core's structure.

## Process-wide and lifecycle risks for the spike

- `TrackerCore.cached_multiworlds` and `cached_slot_data` are class attributes. YAML-less generations can therefore be shared between cores when slot data compares equal. Verify that two slots cannot leak state, especially same-game slots with equal slot data.
- `TrackerCore.run_generator` modifies `sys.argv`, invokes Archipelago generation, and reads global world settings/registry state. Generations should be treated as sequential and process-wide until tested; moving them to threads is not a safe default.
- `TrackerGameContext` has several mutable class attributes. Many are map-only or unused with full remote items, and `tracker_page` becomes an instance attribute when the pane attaches, but the two-instance test should check the fields used by the text UI and commands.
- UT starts a watcher task per context. Closing a slot, reconnecting, and shutting down the whole app need to leave no watcher updating a removed page.
- UT generation is synchronous on the connection path. A slow world can pause the shared event loop and every slot. Pause duration and memory growth need measurement on representative worlds; no numbers are asserted here.
- Existing no-GUI UT limitations remain unless fixed separately. The map is out of scope.

## Expected change map if the spike succeeds

- **`aplite/multislot.py`**: dynamically use `TrackerGameContext` / `TrackerCommandProcessor` when available; enable slot data for UT; preserve multi-slot authentication, seed validation, logging, and connection notifications; coordinate one shared launch multiworld; clean up per-slot tracker state/tasks.
- **`aplite/tracker.py`**: make the existing page/label stand-ins and pane usable as the selected slot changes, with an unbound/All-slots placeholder.
- **`aplite/multislot.py` UI**: add Tracker before Hints, disable or show a placeholder in All slots, poll the selected pane, make Ctrl+F follow its filter, and optionally add the selected slot's In Logic hints column. UT command completion should follow automatically from the context.
- **Tests**: extend the existing three-slot ChecksFinder fixture for shared YAML generation and exact-name matching; add a YAML-less world; verify independent item/logic updates, slot switching, All slots, close/reconnect/shutdown, missing YAML, unsupported worlds, and UT command routing.

## Assessment

This is **moderate integration work, not mostly UI plumbing, but also not a UT reimplementation**. The visible UI is a comparatively small reuse of existing pieces. Most of the effort and uncertainty is in safely hosting multiple UT contexts/cores in one process, sharing YAML-based generation, and testing lifecycle and third-party-world behavior.

The two-core/shared-multiworld spike remains the right gate. If it is clean, the implementation is well bounded. If independent cores contaminate one another or generation proves excessively disruptive, process isolation or upstream UT changes would make it substantially larger; reimplementing UT's logic would not avoid the underlying generation problem.
