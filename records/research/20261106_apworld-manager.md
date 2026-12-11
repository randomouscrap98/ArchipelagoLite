# APWorld Manager apworld

<!-- Migrated from ignore/claude/research/apworld-manager.md on 2026-12-11. Links rewritten; content kept; see the file for later notes. -->

`custom_worlds/apworld_manager.apworld` (silasary, world_version 0.0.26): a package manager that browses
repository indexes and installs/updates apworlds. Investigated 2026-11-06; fixed the same day by `aplite/apworld_manager.py` (see below).

## What it registers
- `Component("Install/Update Apworlds", func=launch_client, Type.TOOL)` and a hidden `worldman` alias.
- `launch_client` calls `LauncherComponents.launch(kv_app.launch, name="APManager", args=args)`.
- Settings group `apworld_manager` (repositories dict, github_token, show_after_dark/manuals/prereleases) via a
  hidden `RepoWorld`.

## Why it does nothing in aplite
`kv_app.launch(*args)`:
1. Loads repos from settings and fetches indexes (network, `requests`), builds the table (`refresh_apworld_table()`).
2. `--update-all` / `--install NAME...` → installs and returns (no UI). **These paths should work in aplite.**
3. Otherwise: `if gui_enabled: launch_kivy(...)` — aplite sets `Utils.gui_enabled = False`
   (`aplite/__main__.py:49`), so this is skipped (good: no kivy).
4. Fallback: `from .curses import launch` → its `curses.py` imports `utils.curses_utils.curses_select`, which
   doesn't exist in our 0.6.8 base (newer upstream feature). ImportError is caught and it just prints
   "Curses gui is not supported on this version of Archipelago..." and exits. Curses inside Textual wouldn't work anyway.

Not run end-to-end (it hits the network); conclusion is from reading the code.

## Fix options
- **Recommended:** an aplite override (`aplite/components.py` override table, keyed by the component func) that shows
  a Textual list/picker using the world's own API: `world_manager.repositories.load_repos_from_settings()`,
  `.refresh()`, `refresh_apworld_table()` (dicts with title/description/install_text/sort/latest_version), and
  `install_world(world)`; then `repositories.cleanup_downloads()`. Mirrors its `curses.py` (~20 lines). Run the fetch
  off the UI thread. Look up the funcs by module name (`worlds.apworld_manager...`) so it's optional.
- Cheap stopgap: let the user pass `--update-all` / `--install NAME` as component args (if the launcher's args
  prompt supports it).
- Custom-repo rows ("Custom repo available") need the settings write the kivy app does (`RepoWorld.settings.repositories[url] = True`).

## What aplite does (2026-11-06)
`aplite/apworld_manager.py`, registered in the `components.py` override table under the apworld's `launch_client`
(only when `worlds.apworld_manager` imports). No args: Textual list (FilterInput + OptionList, details line,
Ctrl+R refresh); fetch and install in worker threads. Args (`--update-all`, `--install`): passed to its `kv_app.launch`.
- `install_world` → upstream `install_apworld` reports via `Utils.messagebox`: swapped for a collector during the
  install, errors shown in the status line.
- Custom-repo rows: enable the repo in settings like the kivy app, then `get_settings().save()` explicitly (aplite
  returns to the launcher by exec, so atexit autosave doesn't run).
- Upstream bug worked around (`ManagerApp.world_table`): `populate_available_worlds` picks uninstalled worlds' latest
  by `version_tuple` (major.minor.micro only, `world_manager.py:658`), so ties go to the index's last entry, often the
  oldest (Balatro installed 0.1.9a0, then offered post3). Re-picked with `parse_version`; 171 of 806 uninstalled worlds
  changed (2026-11-06), all to post releases. Still buggy via `--install` (goes to their kv_app). Not reported upstream;
  their fix: sort by `parse_version(x.world_version)`.
- Details line shows installed version; file size right-aligned, $success/$warning/$error for <1 MB/<10 MB/>=10 MB. Ctrl+T deletes the installed .apworld (press twice within
  CONFIRM_SECONDS, like confirm_twice); bundled worlds refused. Ctrl because the search box always has focus (Input
  owns Delete, ctrl+d/x/w/u/k). The world stays loaded until restart.
- Just opening it makes upstream's atexit autosave add an `apworld_manager:` section to host.yaml (normal upstream behavior).
- Tested headless: real fetch (841 worlds, filter, details) and mocked install success/failure. Not tested: a real
  install, custom-repo rows, the launcher flow by hand. smoke.py doesn't cover it (moves custom_worlds aside).

## Repo link and version picker (2026-11-07)
- Index facts (default index, 2026-11-07): 12,975 entries for 1,100 worlds in one JSON (all versions in one fetch,
  already filtered to our AP version); ~90% of worlds list 2+ versions (up to 131). No repo field; 12,950 downloads are
  GitHub `owner/repo/releases/download/...` URLs. The apworld's `release_url` is built from `source_url`, which is the
  index's address for index worlds (raw.githubusercontent.com), so it's None there.
- `repo_url()`: manifest `repo_url`/`github`, else the repo of a GitHub release download, else the download's folder.
  Own line under the heading (hidden when none), `[link=...]` plus Ctrl+O (`desktop.open_path`).
- Ctrl+Y (was Ctrl+N until Ctrl+N/B became the tab keys everywhere; Ctrl+E is the search box's "end"): `VersionPicker` modal, every listed version newest first with date
  (`created_at`), size, `prerelease` (index flag or PEP 440 a/b/rc/dev: the index rarely flags them) and `installed`.
  Prereleases always shown (user). Older than installed needs a second Enter within CONFIRM_SECONDS (downgrade
  warning); same/newer and uninstalled worlds install at once. Installs via `install_world` with a copy of the row
  whose `latest_version` is the pick.
- Re-uploaded releases: Balatro's v0.1.9e asset now is post3's file (index lists post2 twice, the later entry with
  post3's hash; packages_by_id_version keeps the last). The picker marks a version whose hash a newer one shares as
  "replaced with <newer>".
- Tested headless (real fetch, install + browser mocked): link, Ctrl+O, picker, downgrade confirm, Esc, uninstalled
  world. Not tested: a real install of an older version.

## Versions from other repos (2026-11-08)
- Index check: 96 of 1,037 worlds list versions from more than one GitHub repo (37 same owner, renamed repo).
  Hexcells Infinite: <= 1.2 heaxeus/archipelago, 1.3.x chainsawkitten/hexcellsinfiniteap.
- Repo per version from its release download URL (`release_repo`); compared to the newest listed version
  (`repo_change`): "other maintainer" (owner differs) or "old repo" (same owner).
- Picker: yellow `[!]` on such rows; a 3-line `TextScroll` box under the list (same as Options Creator/Self-host,
  Tab-focusable only when it overflows) explains the highlighted version: release page link (Ctrl+O), repo note,
  replaced/prerelease/downgrade meaning. No release notes (would need the GitHub API per version).
- Main screen: `[!]` after the installed version plus a warning line when the installed version's repo differs.
- Tested headless with the live index's Hexcells entries (rows, box, note); behavior/smoke ok.
- Fix (same day): a long list (max-height 30) pushed the box below the modal (clipped). The list max-height is now
  set from the screen height (`fit_list`, on mount + resize); checked at 20/30/40 rows.

## Core world updates, betas, wrong version numbers (2026-11-20)
User report: updating a core world (Aquaria etc.) still showed "Update"; betas not marked; Crossword's versions
"all wrong compared to the repo".
- Index facts: versions come from the apworld's manifest; `tag_version` too (`0.0.0r2`), not the git tag. A
  re-upload gets an index-made `.postN`. The git tag is only in the download URL. GitHub's prerelease flag *is* in
  the index, as `metadata.flags: ["prerelease"]` (2,576 of 13,379 entries; an early count of a `prerelease` key
  wrongly said 0). Another 565 entries are betas only by their number (1.7b5). Tag != version on 1,700 entries
  (371 worlds), 1,224 tags aren't versions; 73 of 1,138 worlds' highest version isn't their newest upload.
- Aquaria cause: index 1.5.2.post2..post7 all point at one asset whose manifest says 1.5.2 with no
  `compatible_version`, so APWorldContainer.read failed: game/world_version None, never replaced the core world
  (source or dist) and the row said "Update" forever. Fix in worlds/__init__.py (see
  [core hooks](20261102_upstream-core-hooks.md)): lenient manifest read, ties go to the user .apworld, manifest-less core
  folders replaced by a same-named user .apworld. Tested with a scratch user folder (Utils.user_path patched):
  Aquaria tie, kdl3 (no manifest), Celeste Open World 1.1.3 all load from the user file.
- Crossword cause: the author never bumped the manifest (v0.1.1-v0.1.6 = 0.0.0..0.0.0.post5, v0.1.6 reuses post2),
  so v0.1.0 ("0.1.0") looks newest. Upstream's kivy UI shows the same and would downgrade.
- Manager (`pick_latest`, `older_release`): the manifest version still decides (it's what AP loads by); release tag
  shown next to it when different (details, picker); `[!]` + note when the offered update was uploaded before the
  installed file (also catches Symphony of the Night 0.8.16.post3 -> 0.8142, Witness 9.0.1 -> 10b0 from 2023).
  Betas (flag or number) marked on rows: "Update (beta)", "Install (beta)", "<ver> (beta)"; "beta" in the picker.
  Without show_prereleases: betas skipped for uninstalled worlds too (still offered when only betas exist) unless
  the installed one is a beta. Installed entry found by hash (versions repeat), else by version.
  After an install the row says "Installed <ver>, restart to load" (Enter on it explains; Ctrl+Y still works).
- Picker order (user, same day): by release date (`created_at`), ties by version; "older than installed" (downgrade
  confirm) uses the same order when the installed entry is known. Changes the order for 227 of 1,014 multi-version
  worlds; 469 have same-timestamp entries (Crossword v0.1.0 and v0.1.1 share one, so "0.1.0" sorts above v0.1.1).
  Main list "Update" stays by version (what AP loads by).
- GitHub API lookups rejected (user: flaky; 60 req/h unauthenticated, ~1,000 repos). Tag-name beta guessing
  dropped once the index flag turned up.
- Tested: [aplite scripts](../../scripts/aplite/README.md) `apworld_manager_check.py` (live index, installs stubbed), smoke, checks, behavior.
