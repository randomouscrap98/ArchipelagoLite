# Generate Seed: add all YAMLs in a folder (Ctrl+A)

Date: 2026-12-11

## Request

A user asked for a way to add every YAML from a folder in the Generate Seed screen. Before this, Ctrl+O added
everything from one folder only: the player files folder that `host.yaml` points at (usually `Players/`).

## What changed

- `aplite/generate_gui.py`
  - New binding **Ctrl+A, "Add all in folder"**. In the footer it comes just before Ctrl+O. The order of
    `GenerateScreen.BINDINGS` decides the footer order.
  - `action_add_folder()` adds every `.yaml`/`.yml` file (case-insensitive) in the file browser's current folder.
    It skips dotfiles and doesn't go into subfolders. An empty folder logs `No YAMLs in <folder>`. It also saves the
    folder as the screen's start folder, as adding a single file already did.
  - The loop that adds new files, skips listed ones and logs the summary moved out of `action_add_players()` into a
    shared `add_all(folder, files)`. Both Ctrl+O and Ctrl+A use it and log the same line:
    `Added N from <folder> (M already listed).`
  - The two keys pick files differently on purpose. Ctrl+O reads what Generate.py itself would read (any
    extension except `.ini`, no meta/weights files). Ctrl+A only reads YAML extensions, because a folder you
    browse to can hold anything.
- `docs/aplite/README.md`: the Generate Seed step now mentions Ctrl+A.
- `scripts/aplite/behavior.py`: new `generate_folder` check. It covers the footer order (Ctrl+A before Ctrl+O),
  filtering (`.yaml`, upper-case `.YML`; not `.txt`, dotfiles or subfolders), skipping files already listed and the
  summary line, and the empty-folder message.

## Known limitation

Ctrl+A doesn't fire while the path text box has focus. There, Textual's `Input` uses Ctrl+A to move the cursor to
the start of the line, and the focused widget handles the key before the screen does. Ctrl+A works anywhere else
in the screen (file tree, YAML list). I kept the key instead of making it a priority binding, so the text box
still behaves like a normal text field.

## Verification

- `behavior.py generate`: all OK, including the 4 new `folder:` checks.
- `smoke.py`: 30 ok, 4 expected failures, 0 unexpected.
- Full `behavior.py`: ALL OK (108s).
- The container venv had to be rebuilt first (`scripts/aplite/setup-env.sh`): its python symlinks were missing
  after a container reset.
