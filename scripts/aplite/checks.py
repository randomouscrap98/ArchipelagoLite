"""
Deep in-process checks of aplite's editors, against every installed game (custom apworlds included). Slower than
smoke.py and run less often: after upstream merges, Textual bumps, or Options Creator / host.yaml editor changes.

  options   every value the Options Creator can write, for every option: saved with its save code, loaded back with
            its load code (must round-trip), then accepted by upstream's Generate.roll_settings; defaults must roll
            to upstream's own default
  editors   the Options Creator renders every game's rows and builds every option's editor for each of those values
            (one per editor branch); the host.yaml editor builds every setting's editor
  settings  host.yaml editor on temp copies: saving every section unedited is byte-identical to upstream's own save;
            one edit per setting kind survives save + reload with the right type; nothing prompts
  glyphs    glyphscan.py in simple mode (a child process: the mode is per process): no on-screen character outside
            ASCII, thin box lines and the CP437 blocks on the main screens (previews in ignore/glyph-preview)

Usage: <aplite venv python> scripts/aplite/checks.py [options|editors|settings ...] [--game TEXT] [--jobs N]
Runs in the aplite venv (APLITE_VENV, default ignore/.venv-aplite-container); state files are backed up and
restored (harness.protected_state), custom apworlds are loaded but never moved. Details: ignore/smoke/last-checks/.
"""
from __future__ import annotations

import argparse
import asyncio
import multiprocessing
import os
import random
import shutil
import sys

if not sys.flags.optimize and not os.environ.get("APLITE_DEBUG"):  # optimized, as users run aplite (the launchers set
    os.execv(sys.executable, [sys.executable, "-O", *sys.argv])  # PYTHONOPTIMIZE); APLITE_DEBUG=1: developer mode
import tempfile
import time
import traceback
import typing

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from harness import REPO, WORK, Results, protected_state  # noqa: E402

os.environ["SKIP_REQUIREMENTS_UPDATE"] = "1"
os.environ["APLITE_NO_BACKGROUND"] = "1"  # load() would start a manager when the user has spares on
sys.path.insert(0, REPO)
os.chdir(REPO)

GROUPS = ("options", "editors", "settings", "glyphs")
EXPECTED: dict[str, str] = {
    # row name ("options/<game>", "editors/<game>", "settings/<check>", "glyphs/simple") -> why it fails
    "options/Donkey Kong 64": "enemies_selected default is a set: left out it rolls in hash order, saved it's sorted "
                              "(same entries; found 2026-11-08)",
}
MAX_LISTED = 20
"""Failures listed per row in the details file (the row itself shows the first)."""

Row = tuple[str, bool, str, str]
"""(row name, ok, detail, details for the file)."""


# values the Options Creator can produce


class Value(typing.NamedTuple):
    label: str
    value: typing.Any
    rolls: bool = True
    """Upstream must accept it. False for free text: a world may validate text however it likes (only the save/load
    round trip is aplite's business)."""


def option_values(option, every_choice: bool) -> list[Value]:
    """Values the Options Creator can write for an option: one per editor branch, or with `every_choice` every name
    of a choice option."""
    from aplite.options_creator import CHOICE_KINDS, can_randomize, default_value, kind, random_text, valid_keys
    option_kind = kind(option)
    default = default_value(option)
    values = [Value("default", default)]
    if can_randomize(option):
        values.append(Value("random", "random"))
    if option_kind in CHOICE_KINDS:
        names = list(option.name_lookup.values())
        for name in names if every_choice else names[-1:]:
            values.append(Value(f"choice {name}", name))
        if option_kind == "textchoice":
            values.append(Value("custom text", "aplite check", rolls=False))
        if can_randomize(option) and names:
            values.append(Value("weighted", {names[0]: 50, "random": 50}))  # as loaded from a hand-written YAML
    elif option_kind in ("range", "named"):
        values += [Value("range start", option.range_start), Value("range end", option.range_end)]
        if can_randomize(option):
            values.append(Value("random-low", random_text("low")))
            if option.range_start >= 0:  # the editor refuses negative bounds (upstream splits on "-")
                values.append(Value("random-range-high", random_text("high", option.range_start, option.range_end)))
        if option_kind == "named":
            name = next(iter(option.special_range_names))
            values.append(Value(f"special {name}", name))
    elif option_kind == "set":
        values.append(Value("every key", valid_keys(option)))
    elif option_kind == "text":
        values.append(Value("text", "aplite check", rolls=False))
    # list / counter / dict / other: YAML editors; whatever the user writes is theirs
    return [v for i, v in enumerate(values) if i == 0 or v.value != default]


def editable_games(name_filter: str) -> list[str]:
    """Games the Options Creator edits (website-only and hidden games excluded), like OptionsApp.worlds_loaded."""
    from worlds.AutoWorld import AutoWorldRegister
    return sorted(game for game, world in AutoWorldRegister.world_types.items()
                  if not world.hidden and world.web.options_page and not isinstance(world.web.options_page, str)
                  and name_filter.casefold() in game.casefold())


def game_option_map(game: str) -> dict:
    from aplite.options_creator import game_options
    from worlds.AutoWorld import AutoWorldRegister
    return {key: option for group in game_options(AutoWorldRegister.world_types[game]).values()
            for key, option in group.items()}


def row(name: str, failures: list[str], ok_detail: str) -> Row:
    if not failures:
        return name, True, ok_detail, ""
    more = f" (+{len(failures) - 1} more)" if len(failures) > 1 else ""
    shown = failures[:MAX_LISTED] + ([f"... {len(failures) - MAX_LISTED} more"] if len(failures) > MAX_LISTED else [])
    return name, False, failures[0].splitlines()[0][:150] + more, "\n\n".join(shown)


def error_text(e: BaseException) -> str:
    """The exception and its causes, compactly (OptionError wraps the real one)."""
    parts = []
    while e is not None:
        parts.append(f"{type(e).__name__}: {e}")
        e = e.__cause__ or e.__context__
    return " <- ".join(parts)


# checks


def check_options(game: str) -> Row:
    import Generate
    import Utils
    from aplite.options_creator import is_random, loaded_values, player_yaml
    options = game_option_map(game)
    base = loaded_values(options, None)
    failures = []
    count = 0

    def roll(document: dict, key: str):
        random.seed(game)  # reproducible "random" rolls, the same for both sides of a comparison
        return getattr(Generate.roll_settings(document), key)

    for key, option in options.items():
        for label, value, rolls in option_values(option, every_choice=True):
            count += 1
            where = f"{key} = {value!r} ({label})"
            try:
                text = Utils.dump(player_yaml({}, "Tester", game, {**base, key: value}), sort_keys=False)
                document = next(doc for doc in Utils.parse_yamls(text) if doc)
                reloaded = loaded_values(options, document[game])[key]
                if reloaded != value:
                    failures.append(f"{where}: loads back as {reloaded!r}")
                    continue
                if not rolls:
                    continue
                rolled = roll(document, key)
                if label == "default" and not is_random(value):  # same as leaving the option out of the YAML
                    left_out = {**document, game: {k: v for k, v in document[game].items() if k != key}}
                    upstream = roll(left_out, key)
                    if rolled.value != upstream.value:
                        failures.append(f"{where}: rolls to {rolled.value!r}; left out, it rolls to "
                                        f"{upstream.value!r}")
            except Exception as e:
                failures.append(f"{where}: {error_text(e)}")
    return row(f"options/{game}", failures, f"{count} values")


def check_editors(game: str) -> Row:
    from aplite.master_detail import EditorApp
    from aplite.options_creator import OptionsScreen
    options = game_option_map(game)
    failures: list[str] = []
    count = 0

    async def sweep() -> None:
        nonlocal count
        ed = OptionsScreen()
        app = EditorApp(ed, "Options Creator")
        async with app.run_test(size=(160, 50)) as pilot:
            await pilot.pause()
            ed.select_game(game)  # renders every row
            await pilot.pause()
            for key, option in options.items():
                for label, value, _ in option_values(option, every_choice=False):
                    count += 1
                    try:
                        ed.values[key] = value
                        ed.refresh_row(key)
                        ed.current = key
                        await ed._build_editor_now()
                    except Exception:
                        failures.append(f"{key} = {value!r} ({label}):\n{traceback.format_exc(limit=-4)}")
            await pilot.pause()

    try:
        asyncio.run(sweep())
    except Exception:
        failures.append(f"app crashed:\n{traceback.format_exc(limit=-6)}")
    return row(f"editors/{game}", failures, f"{count} editors")


def check_settings(_: str = "") -> list[Row]:
    import settings
    from aplite import prompts, settings_editor
    prompted: list[str] = []
    prompts._ask = lambda title, *args: prompted.append(title)  # any prompt is a failure (raw reads must not prompt)
    real = os.path.join(REPO, "host.yaml")
    real_before = open(real, "rb").read() if os.path.exists(real) else None
    rows = []
    with tempfile.TemporaryDirectory(prefix="aplite-checks-") as tmp:
        source = os.path.join(tmp, "source.yaml")
        if real_before is None:
            settings.Settings(None).save(source)
        else:
            shutil.copy(real, source)
        upstream, ours = os.path.join(tmp, "upstream.yaml"), os.path.join(tmp, "ours.yaml")
        shutil.copy(source, ours)
        settings.Settings(source).save(upstream)
        settings.get_settings._cache = settings.Settings(ours)  # what the editor loads and saves

        rows.append(asyncio.run(_settings_app_checks(settings_editor, ours, upstream, tmp)))
    rows.append(row("settings/no prompts", [f"prompted: {title}" for title in prompted], "nothing prompted"))
    real_after = open(real, "rb").read() if os.path.exists(real) else None
    rows.append(row("settings/real host.yaml", [] if real_after == real_before else ["real host.yaml changed"],
                    "untouched"))
    return rows


async def _settings_app_checks(settings_editor, ours: str, upstream: str, tmp: str) -> Row:
    """One app session: every setting's editor, unedited save == upstream save, one edit per kind round-trips."""
    import settings
    failures: list[str] = []
    editors = edited = 0
    from aplite.master_detail import EditorApp
    ed = settings_editor.SettingsScreen()
    app = EditorApp(ed, "Settings")
    async with app.run_test(size=(160, 50)) as pilot:
        await pilot.pause()
        sections = {key: s for key, s in ed.sections.items() if s.editable}
        for key, section in sections.items():
            ed.select_section(key, focus=False)
            await pilot.pause()
            for name in section.settings:
                editors += 1
                try:
                    ed.current = name
                    await ed._build_editor_now()
                except Exception:
                    failures.append(f"editor {key}.{name}:\n{traceback.format_exc(limit=-4)}")

        ed.changed = {key: set(section.settings) for key, section in sections.items()}
        ed.action_save()
        if open(ours, "rb").read() != open(upstream, "rb").read():
            failures.append("saving every section unedited differs from upstream's own save (diff "
                            f"{os.path.basename(upstream)} {os.path.basename(ours)}; kept in "
                            f"{_keep(tmp, upstream, ours)})")

        picked = _one_setting_per_kind(sections, tmp)
        for (key, name), value in picked.items():
            ed.select_section(key, focus=False)
            ed.set_value(name, value)
        ed.action_save()
        edited = len(picked)
    reloaded = settings.Settings(ours)
    for (key, name), value in picked.items():
        section = settings_editor.Section(key, getattr(reloaded, key))
        setting = section.settings[name]
        raw = section.group.__dict__.get(name)
        if setting.value != value:
            failures.append(f"{key}.{name} ({setting.kind}): saved {value!r}, reloads as {setting.value!r}")
        elif setting.cls and not isinstance(raw, setting.cls):
            failures.append(f"{key}.{name} ({setting.kind}): reloads as {type(raw).__name__}, "
                            f"not {setting.cls.__name__}")
    return row("settings/editor", failures,
               f"{editors} editors, unedited save == upstream, {edited} kinds round-trip")


def _one_setting_per_kind(sections: dict, tmp: str) -> dict[tuple[str, str], typing.Any]:
    """{(section, name): new value} for the first setting of each editable kind."""
    picked: dict[tuple[str, str], typing.Any] = {}
    seen = set()
    for key, section in sections.items():
        for name, setting in section.settings.items():
            if setting.kind in seen or setting.kind == "yaml":
                continue
            if setting.kind == "int":
                value = (setting.value or 0) + 1
            elif setting.kind == "bool":
                value = not setting.value
            elif setting.kind == "enum":
                others = [m.value for m in setting.cls if m.value != setting.value]
                if not others:
                    continue
                value = others[0]
            elif setting.kind == "file":
                value = os.path.join(tmp, "source.yaml")
            elif setting.kind == "folder":
                value = tmp
            else:
                value = "aplite check"
            seen.add(setting.kind)
            picked[key, name] = value
    return picked


def _keep(tmp: str, *files: str) -> str:
    keep = os.path.join(WORK, "last-checks", "settings")
    os.makedirs(keep, exist_ok=True)
    for f in files:
        shutil.copy(f, keep)
    return keep


# running


def check_glyphs() -> Row:
    import re
    import subprocess
    env = {**os.environ, "APLITE_GLYPHS": "simple", "PYTHONPATH": REPO, "GLYPHSCAN_PROTECTED": "1"}
    result = subprocess.run([sys.executable, os.path.join(HERE, "glyphscan.py")], env=env, cwd=REPO,
                            capture_output=True, text=True, timeout=600)
    found = re.search(r"^done, (\d+) unsafe$", result.stdout, re.M)
    lines = [line for line in result.stdout.splitlines() if line.startswith("'")]  # 'c' 0x... [screens]
    ok = result.returncode == 0 and found is not None and found.group(1) == "0"
    detail = (f"{found.group(1)} unsafe: {', '.join(lines)[:120]}" if found else f"scan failed (exit {result.returncode})")
    return "glyphs/simple", ok, "" if ok else detail, result.stdout + result.stderr[-4000:]


def run_task(task: tuple[str, str]) -> list[Row]:
    group, game = task
    try:
        if group == "glyphs":
            return [check_glyphs()]
        if group == "options":
            return [check_options(game)]
        if group == "editors":
            return [check_editors(game)]
        return check_settings()
    except BaseException:
        return [(f"{group}/{game or 'all'}", False, "check crashed", traceback.format_exc())]


def load_worlds() -> None:
    """Load aplite + every world once in the parent; forked workers inherit it (no per-worker load)."""
    import logging
    import warnings
    logging.disable(logging.CRITICAL)  # world load warnings (custom apworld manifests etc.) aren't findings here
    warnings.simplefilter("ignore")
    import settings
    settings.skip_autosave = True  # never write the real host.yaml at exit
    import aplite.__main__ as aplite_main
    aplite_main.load()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("groups", nargs="*", metavar="GROUP", help=f"any of {', '.join(GROUPS)} (default: all)")
    parser.add_argument("--game", default="", help="only games containing this text (options, editors)")
    parser.add_argument("--jobs", type=int, default=min(16, os.cpu_count() or 4))
    args = parser.parse_args()
    groups = args.groups or list(GROUPS)
    if unknown := set(groups) - set(GROUPS):
        parser.error(f"unknown group(s): {', '.join(sorted(unknown))}")

    with protected_state(move_custom=False):
        start = time.time()
        load_worlds()
        games = editable_games(args.game)
        tasks = [("glyphs", "")] if "glyphs" in groups else []  # first: the slowest single task
        tasks += [("settings", "")] if "settings" in groups else []
        tasks += [(group, game) for group in ("editors", "options") if group in groups for game in games]
        print(f"worlds loaded in {time.time() - start:.1f}s; {len(tasks)} tasks over {len(games)} games, "
              f"{args.jobs} jobs", flush=True)
        results = Results(EXPECTED, os.path.join(WORK, "last-checks"), show_ok=False)
        with multiprocessing.get_context("fork").Pool(args.jobs) as pool:
            for rows in pool.imap_unordered(run_task, tasks):
                for name, ok, detail, details in rows:
                    results.add(name, ok, detail, details)
        for group in groups:
            mine = [r for r in results.rows if r[1].startswith(f"{group}/")]
            print(f"{group}: {sum(s == 'ok' for s, _, _ in mine)} of {len(mine)} ok")
        print(results.summary(time.time() - start))
    sys.exit(1 if results.failed() else 0)


if __name__ == "__main__":
    main()
