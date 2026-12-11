# Custom-world client GUI additions (2026-11-05)

<!-- Migrated from ignore/claude/research/world-gui-tabs.md on 2026-12-11. Links rewritten; content kept; see the file for later notes. -->

Sweep of the user's 35 custom_worlds/*.apworld for kvui/kivy use, to see which could get an aplite tab.
aplite keeps ctx.ui None (tui.py), so `if ctx.ui:` code is skipped and unguarded `ctx.ui.x` raises AttributeError.

## Title / log-tab names only (nothing to show)
albw, jakii, ttyd, ffcc, gta_sa (window icon), custom_robo. tracker.apworld = UT (already supported, aplite/tracker.py).

## Show data (tab / status candidates)
| World | Kivy shows | Data source | ctx.ui guard |
|---|---|---|---|
| sms | "SMS Items" tab: shines x/req, blue coins x/req, tickets | ctx.items_received + ctx.req_shine / req_blue_coins / ticket_mode (all on ctx) | guarded (SMSClient.py ~389) |
| luigismansion | "Luigi's Mansion" tab: vacuum, flower, King Boo / Balcony Boo req, boos x/50 (+bar), wallet x/req (+bar) | items_received, ctx.boo_*_count, ctx.wallet (wallet worth = memory read via ctx.wallet) | update guarded (LMClient ~935), but connect path LMClient.py:311-317 is NOT |
| WarioworldAP | spriteling counter x/req (header row) | ctx.spritelings, ctx.slotdata["spriteling requirement"] | one guarded (167), three NOT (456, 500, 540) |
| melee | "Trophies: x/req" label in connect bar | memory read (dme TROPHY_COUNT) + ctx.total_trophies_required | guarded (609) |
| dkc | "Barrels: x" label in connect bar; EnergyLink bananas | RAM read inside handle_barrel_label; energy link pool | barrel label NOT guarded (Client.py:233 -> 439); energylink guarded |
| cave_story | "Cave Story Launcher" tab: interactive (pick character, download randomizer, launch) | settings + launcher functions | n/a (only built in make_gui) |

## Fixed in aplite (2026-11-05, aplite/client_fixes.py; see core-hooks.md)
Banjo-Tooie (2026-11-15: ctx.tab_items, via null_attrs), Warioworld (also: top-level `import kvui`, so its client couldn't even load), Luigi's Mansion, DKC (Burnout 3: a source patch, aplite/source_patches.py). Verified with fake
contexts (scripts/aplite/client_fixes_check.py), not with the games. SMS ticket flag not fixable without copying logic.

## Upstream bug report drafts (not posted; user decides)
- Warioworld (WwClient.py): `import kvui` at module level breaks the client without kivy; `ctx.ui.spritelingcountupdate`
  is called without `if ctx.ui:` in _give_item, give_items and the item prefill, so under --nogui the Dolphin loop's
  except disconnects on every received item.
- Donkey Kong Country (Client.py handle_barrel_label): imports kvui and uses ctx.ui.connect_layout unguarded; it runs
  in game_watcher before items are received, so under --nogui no items are ever received.
- Luigi's Mansion (LMClient.py on_package "Connected"): self.ui.important_labels / update_*_label without a ui check
  (AttributeError on connect under --nogui).
- Burnout 3 (B3Client.py async_main): without the GUI it awaits ctx.server_task, which returns at once with no server
  address, so `--nogui` exits right after "Please connect". Should await ctx.exit_event like CommonClient. Also
  run_client uses a raw multiprocessing.Process instead of LauncherComponents.launch.
- Super Mario Sunshine (SMSClient.py ~389-402): the ticket-mode Delfino boat/Yoshi flag write is inside `if ctx.ui:`,
  so without the GUI it never happens.

## Found (unverified at runtime: needs the games)
- Likely AttributeError under aplite once in game: Warioworld (on items/locations), DKC (every game-watcher pass),
  Luigi's Mansion (on connect). Same would happen upstream with --nogui.
- SMS: ticket mode's Delfino boat/Yoshi flag write (SMSClient.py ~400) sits inside `if ctx.ui:`, so without a GUI
  ticket mode never sets that flag (gameplay bug under aplite and upstream --nogui).
