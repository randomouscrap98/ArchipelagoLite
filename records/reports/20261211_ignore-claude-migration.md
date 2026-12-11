# Migrate the Claude notes to the records format

**Date:** 2026-12-11  
**Status:** complete  
**Source:** `ignore/claude` (nested git repository, HEAD `931a896`, clean working tree)  
**Target:** `records/` in the main repository, plus runnable test scripts in `scripts/aplite/`

## Summary

The retired notes wiki under `ignore/claude/` was split by purpose and moved into the project's records layout.
Nothing was deleted or modified in `ignore/claude/`. The source tree remains at `931a896` and was clean before and
after the migration.

The split follows the records rules:

- **Research** — architecture, upstream hooks, keyboard/glyph rules, protocol and packaging investigations.
- **Reports** — release lines, code reviews, the initial frontend delivery, and this migration.
- **Discussions** — the deferred fork launcher and the deferred copy-text scope.
- **Todo** — open work only, rebuilt from the old `plan.md`.
- **History** — a chronological index into every record document.
- **Private** — machine-specific VM access, the agent's local setup notes, and a full migration backup.

The complete raw work log (367 dated entries, 2026-11-02 through 2026-11-29) is preserved as
[Pre-records history](../research/20261102_pre-records-history.md). The release reports also include the work-log
entries for their dates, so the implementation and test details are next to the release notes.

## Source inventory

| Source | Content |
| --- | --- |
| `index.md` | wiki home page |
| `plan.md` | pending work, ideas, release reminders |
| `history.md` | chronological work log, decisions and implementation details |
| `design/*.md` | architecture, upstream hooks, self-host proxy, fork launcher, client-fix updates |
| `research/*.md` | TUI viability, keyboard, glyphs, Windows, APWorld Manager, world GUI tabs, background spares, multi-slot, multi-player YAML, UT KeyError, copy text |
| `reviews/*.md` | code reviews #4 and #5 |
| `changelog/*.md` | release notes for lite.2 through lite.15 |
| `scripts/*` | smoke/behavior/checks and helper scripts (4.6k lines) |
| `research/bg-spike/` | Windows background-spare spike code |
| `.gitignore`, `mkdocs.yml` | wiki build configuration; not migrated |

`ignore/claude/site/`, `__pycache__/`, venvs and generated output were not migrated.

## Target layout

```text
records/
  .gitignore                 # private/
  history.md
  todo.md
  reports/                   # 15 documents
  research/                  # 18 documents plus assets
  discussions/               # 2 documents
  private/                   # gitignored: VM access, machine notes, migration backup
scripts/
  aplite/                    # moved test and helper scripts
```

## Document mapping

| Old | New |
| --- | --- |
| `plan.md` | [todo.md](../todo.md) |
| `history.md` | [history.md](../history.md) plus [Pre-records history](../research/20261102_pre-records-history.md) |
| `design/architecture.md` | [aplite architecture](../research/20261102_aplite-architecture.md) |
| `design/core-hooks.md` | [Upstream core hooks](../research/20261102_upstream-core-hooks.md) |
| `design/selfhost-proxy.md` | [Self-host proxy](../research/20261104_selfhost-proxy.md) |
| `design/client-fixes-updates.md` | [Client fixes updates](../research/20261115_client-fixes-updates.md) |
| `design/fork-launcher.md` | [Fork launcher](../discussions/20261107_fork-launcher.md) |
| `research/tui-viability.md` | [TUI viability](../research/20261102_tui-viability.md) |
| `research/keyboard.md` | [Keyboard rules](../research/20261103_keyboard-rules.md) |
| `research/glyphs.md` | [Console glyphs](../research/20261103_console-glyphs.md) |
| `research/windows-dist.md` | [Windows distribution](../research/20261102_windows-distribution.md) |
| `research/apworld-manager.md` | [APWorld Manager](../research/20261106_apworld-manager.md) |
| `research/world-gui-tabs.md` | [World GUI tabs](../research/20261105_world-gui-tabs.md) |
| `research/background-process.md` | [Keep in background](../research/20261107_keep-in-background.md) |
| `research/bg-spike/` | [Background spike scripts](../research/20261107_background-spike/README.md) |
| `research/multi-slot.md` | [Multi-slot protocol](../research/20261107_multi-slot-protocol.md) |
| `research/multi-yaml-example.md/.yaml` | [Multi-player YAML example](../research/20261107_multi-player-yaml-example.md) |
| `research/windows-vm.md` | [Windows startup measurements](../research/20261107_windows-startup-measurements.md) in public; full VM access doc in `private/` |
| `research/windows-vm-handoff.md` | `private/20261119_windows-vm-handoff.md` |
| `research/ut-keyerror-host-yaml.md` | [UT KeyError after update](../research/20261110_ut-keyerror-host-yaml.md) |
| `research/copy-text.md` | [Copying text](../research/20261113_copy-text.md) plus [Copy text scope](../discussions/20261113_copy-text-scope.md) |
| `reviews/review-4.md` | [Code review #4](../reports/20261105_code-review-4.md) |
| `reviews/review-5.md` | [Code review #5](../reports/20261108_code-review-5.md) |
| `changelog/v0.6.8-lite.2..4` | [lite.2 to lite.4](../reports/20261103_v0.6.8-lite.2-4.md) |
| `changelog/v0.6.8-lite.5..6` | [lite.5 and lite.6](../reports/20261104_v0.6.8-lite.5-6.md) |
| `changelog/v0.6.8-lite.7` | [lite.7](../reports/20261105_v0.6.8-lite.7.md) |
| `changelog/v0.6.8-lite.8` | [lite.8](../reports/20261106_v0.6.8-lite.8.md) |
| `changelog/v0.6.8-lite.9..10` | [lite.9 and lite.10](../reports/20261107_v0.6.8-lite.9-10.md) |
| `changelog/v0.6.8-lite.11` | [lite.11](../reports/20261108_v0.6.8-lite.11.md) |
| `changelog/v0.6.8-lite.12` | [lite.12](../reports/20261110_v0.6.8-lite.12.md) |
| `changelog/v0.6.8-lite.13` | [lite.13](../reports/20261114_v0.6.8-lite.13.md) |
| `changelog/v0.6.8-lite.14` | [lite.14](../reports/20261115_v0.6.8-lite.14.md) |
| `changelog/v0.6.8-lite.15` | [lite.15](../reports/20261121_v0.6.8-lite.15.md) |
| `scripts/*` | `scripts/aplite/*` (see below) |
| `scripts/index.md` | `scripts/aplite/README.md` |
| `index.md`, section indexes, `mkdocs.yml` | dropped; `history.md` now indexes the records |

The initial lite.1 work had no changelog, so it became
[Initial terminal frontend](../reports/20261102_aplite-initial-frontend.md). The two post-lite.15 entries became
[Post-lite.15 maintenance](../reports/20261129_post-lite15-maintenance.md).

## Editorial changes

- Every migrated document has an HTML-comment provenance line naming the old path.
- Relative links were resolved against the old source location and rewritten for the new file location. Link text was
  updated in research/reference documents; historical work-log entries keep their original wording where it records
  what was named at the time.
- The release reports combine the player-facing changelog with the dated work-log entries for that release. Original
  changelog section headings were demoted one level under the report.
- `windows-dist.md` was updated from "not started" to implemented and now records the chosen `aplite.exe` layout.
- `copy-text.md` now records that client log tabs gained selection/copy in lite.13; the broader copy features remain
  open.
- Code review #4's status now says the work was committed (`b0be34f4`) rather than uncommitted.
- Machine-specific details were removed from committed documents:
  - the Windows VM address, account and key path;
  - Windows user-profile paths from work logs;
  - the nested repository's host-specific home path.
- The public Windows page keeps only measurements and findings; the full access/setup document stays in `private/`.
- No report `.patch` files were created: these reports are newly written historical records, and the known stale
  statements were corrected before archiving. Future changes should add deletion patches as usual.

## Scripts

The runnable code was moved from `ignore/claude/scripts/` to `scripts/aplite/`:

- `setup-env.sh` and `tui-test.sh`: repo-root calculation changed from `../../..` to `../..`.
- `harness.py`, `bgtest.py`, `timing.py`, `worldcheck.py`: same repo-root change.
- `smoke.py`: the pyte venv bootstrap now points at `ignore/.venv-smoke` from the new location.
- `glyphscan.py`, `apworld_manager_check.py`, `keys_check.py`: hard-coded host paths and old script paths replaced
  with paths derived from `__file__`.
- `pyright-aplite.json`: include/extra/venv paths adjusted for the new directory.
- `behavior.py` and `glyphscan.py`: the multi-player YAML fixture now comes from
  `records/research/20261107_multi-player-yaml-example.yaml`.
- Usage/docstring paths and the scripts index (`scripts/aplite/README.md`) were updated.

The scripts contain no VM or personal paths. `ignore/claude/scripts/` is untouched, and a copy is also kept in
`records/private/migration/original-scripts/`.

## Private

`records/private/` is gitignored and contains:

- `20261107_windows-test-vm.md` — full VM connection/setup document.
- `20261119_windows-vm-handoff.md` — the handoff copy.
- `windows-vm/` — the key and original handoff copy.
- `20261211_machine-notes.md` — repository path, container venv, test safety, VM/key locations.
- `migration/` — a `git bundle` of the nested notes repo, a complete `source-tree/` copy of the retired wiki
  (77 files, excluding `.git`/`site`/`__pycache__`), original `history.md`/`plan.md`/`index.md`, original scripts,
  original winvm folder, and source checksums.

Committed documents do not link into `private/`.

## Completeness audit

A final pass checked the source tree before the user retires it:

- All 77 source files (excluding `.git/`, `site/` and `__pycache__/`) have a destination or a recorded exclusion.
- A complete `ignore/claude` copy (77 files, excluding `.git`, `site` and `__pycache__`) is in
  `records/private/migration/source-tree/`; the nested git history is in the adjacent bundle.
- Every changelog body line is present in its release report (headings demoted); no release text was dropped.
- The moved scripts differ from the originals only in repo-root/path calculations, usage strings and the YAML fixture
  path (plus the new README entries for `fixes_update_check.py` and `bgtest.py`).
- Every public document link resolves; the only remaining `ignore/claude` mentions outside provenance and this report
  are the historical note in `history.md` and the archive text.
- The only intentional exclusions are `site/` (generated HTML), `__pycache__/` (compiled caches), `mkdocs.yml`
  (wiki build configuration; a copy is still in the private source-tree), and the root/section indexes whose role is
  now served by `history.md`.

## Verification

- All relative links in `records/` resolve (0 missing).
- A scan for host home paths, Windows user-profile paths, VM addresses, key filenames, the old VM folder and the
  private remote found no hits outside `records/private/`.
- `scripts/aplite/*.py` compile; all shell scripts pass `sh -n`.
- Full `scripts/aplite/smoke.py`: 30 ok, 4 expected failures, 0 unexpected (18s).
- `python3 scripts/aplite/smoke.py "text client"` also passes on its own (1 ok, 0 unexpected).
- `scripts/aplite/run_paths.py` reports all 12 run paths ok.
- `scripts/aplite/keys_check.py` reports `ALL OK`.
- `scripts/aplite/behavior.py` reports `ALL OK` (105s).
- `scripts/aplite/checks.py settings` reports 3/3 ok; `checks.py glyphs` reports 1/1 ok (with a benign atexit
  traceback from the parallel harness).
- `scripts/aplite/multislot_check.py` reports all passed.
- `scripts/aplite/monokai.py` runs.
- `manual_check.py` was not run (it needs the two Manual apworlds); the rest of the moved scripts were only
  syntax-checked or exercised through the suites above.
- `git -C ignore/claude status --short` is clean; the source tree was not modified.
- The main repository has only the new `records/` and `scripts/` trees as untracked changes.

## Follow-ups

- The user retires `ignore/claude`; the records and `scripts/aplite/` do not depend on it.
- `checks.py` was not run for every group (`options`/`editors`), and `manual_check.py` was not run. The suites that
  were run after the move are listed under Verification.
- Open work and reminders are tracked in [todo.md](../todo.md).
