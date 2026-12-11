"""
Load all worlds (including custom_worlds/*.apworld) and report load time per world, failures, and launcher components.
Run with the aplite venv: SKIP_REQUIREMENTS_UPDATE=1 <venv>/bin/python scripts/aplite/worldcheck.py
Per-world times are import times from -X importtime (excludes shared data package building).
NOTE: this executes the apworlds' code.
"""
import json
import os
import subprocess
import sys
import time

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def inner() -> None:
    """Runs in a subprocess under -X importtime; prints one JSON line."""
    sys.path.insert(0, REPO)
    os.chdir(REPO)
    start = time.perf_counter()
    import worlds
    import worlds.LauncherComponents as LauncherComponents
    elapsed = time.perf_counter() - start
    games = {}
    for game, world in worlds.AutoWorldRegister.world_types.items():
        games[world.__module__.split(".")[1] if world.__module__.startswith("worlds.") else world.__module__] = game
    components = {}
    for component in LauncherComponents.components:
        module = getattr(component.func, "__module__", "") or ""
        package = module.split(".")[1] if module.startswith("worlds.") else module
        components.setdefault(package, []).append(component.display_name)
    print(json.dumps({"elapsed": elapsed, "games": games, "failed": worlds.failed_world_loads,
                      "components": components}))


def main() -> None:
    custom = sorted(f[:-len(".apworld")] for f in os.listdir(os.path.join(REPO, "custom_worlds"))
                    if f.endswith(".apworld"))
    proc = subprocess.run([sys.executable, "-X", "importtime", __file__, "--inner"], capture_output=True, text=True)
    data = json.loads(proc.stdout.strip().splitlines()[-1])

    # cumulative import time per world package: max cumulative among worlds.<pkg>[.*] lines
    import_ms: dict[str, float] = {}
    for line in proc.stderr.splitlines():
        if not line.startswith("import time:") or "|" not in line:
            continue
        _, cumulative, name = (part.strip() for part in line.split("|"))
        if name.startswith("worlds.") and cumulative.isdigit():
            package = name.split(".")[1]
            import_ms[package] = max(import_ms.get(package, 0), int(cumulative) / 1000)

    print(f"worlds loaded in {data['elapsed']:.2f}s total ({len(data['games'])} games, "
          f"{len(data['failed'])} failed)\n")
    print(f"custom apworlds ({len(custom)}):")
    for name in custom:
        if name in data["failed"]:
            reason = data["failed"][name].strip().splitlines()[-1]
            print(f"  FAIL  {name:24} {reason}")
            continue
        game = data["games"].get(name, "?")
        comps = ", ".join(data["components"].get(name, [])) or "-"
        print(f"  ok    {name:24} {import_ms.get(name, 0):7.1f} ms  {game}  [components: {comps}]")
    other_failed = {k: v for k, v in data["failed"].items() if k not in custom}
    if other_failed:
        print("\nbuilt-in failures:")
        for name, reason in other_failed.items():
            print(f"  FAIL  {name:24} {reason.strip().splitlines()[-1]}")
    custom_ms = sum(import_ms.get(name, 0) for name in custom)
    builtin_ms = sum(ms for name, ms in import_ms.items() if name not in custom)
    print(f"\nimport time: custom {custom_ms:.0f} ms, built-in {builtin_ms:.0f} ms")
    slowest = sorted(((ms, name) for name, ms in import_ms.items()), reverse=True)[:10]
    print("slowest: " + ", ".join(f"{name} {ms:.0f}ms" for ms, name in slowest))


if __name__ == "__main__":
    inner() if "--inner" in sys.argv else main()
