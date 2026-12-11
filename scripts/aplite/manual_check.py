"""
aplite Manual Client check: generates a two-Manual seed (needs manual_theimpossiblegame_jd and manual_bandhero_gwaf in
custom_worlds), hosts it locally, connects the Manual Client, picks the game, sends a check from the Manual tab and
the goal. Usage: python3 scripts/aplite/manual_check.py   (state files backed up and restored; ~1 min)
Screens are saved in ignore/smoke/manual/.
"""
import os
import socket
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import smoke  # noqa: E402  (bootstraps the pyte venv)
from harness import REPO, WORK, protected_state  # noqa: E402
from ptydrive import Term  # noqa: E402

GAMES = {"Tester": "Manual_TheImpossibleGame_JD", "Other": "Manual_BandHero_GWAF"}
PORT = "38283"
OUT = os.path.join(WORK, "manual")


def ensure_seed() -> str:
    game_dir = os.path.join(OUT, "game")
    zips = [f for f in os.listdir(game_dir) if f.endswith(".zip")] if os.path.isdir(game_dir) else []
    if not zips:
        players = os.path.join(OUT, "players")
        os.makedirs(players, exist_ok=True)
        os.makedirs(game_dir, exist_ok=True)
        for name, game in GAMES.items():
            with open(os.path.join(players, f"{name}.yaml"), "w") as f:
                f.write(f"name: {name}\ngame: {game}\n{game}: {{}}\n")
        subprocess.run([smoke.APLITE_PY, "Generate.py", "--player_files_path", players, "--outputpath", game_dir],
                       cwd=REPO, env=smoke.run_env(), stdin=subprocess.DEVNULL, capture_output=True, check=True)
        zips = [f for f in os.listdir(game_dir) if f.endswith(".zip")]
    seed = os.path.join(game_dir, zips[0])
    apsave = seed[:-4] + ".apsave"
    if os.path.exists(apsave):
        os.remove(apsave)
    return seed


def start_server(seed: str) -> subprocess.Popen:
    return subprocess.Popen([smoke.APLITE_PY, "MultiServer.py", "--port", PORT, seed], cwd=REPO, env=smoke.run_env(),
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def wait_for_port(seconds: float) -> bool:
    end = time.time() + seconds
    while time.time() < end:  # loading every world takes a while
        with socket.socket() as probe:
            if probe.connect_ex(("127.0.0.1", int(PORT))) == 0:
                return True
        time.sleep(1)
    return False


def save(term: Term, name: str) -> None:
    with open(os.path.join(OUT, f"{name}.txt"), "w") as f:
        f.write(term.text())


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    seed = ensure_seed()
    results = []
    with protected_state(move_custom=False):
        server = start_server(seed)
        term = None
        try:
            wait_for_port(90)
            term = Term(["./aplite.sh", "Manual Client", "--connect", f"localhost:{PORT}", "--name", "Tester"],
                        env=smoke.ENV)
            ok = term.wait_for("Which Manual game", 60)
            save(term, "1-prompt")
            results.append(("game prompt", ok))
            if ok:
                number = next(line.split(":")[0].strip() for line in term.text().splitlines()
                              if GAMES["Tester"] in line and ":" in line)
                term.type(number)
                term.key("enter")
                ok = term.wait_for(GAMES["Tester"], 30) and term.wait_for("● Connected", 30)
                save(term, "2-connected")
                results.append(("connected as the picked game", ok))
                term.key("ctrl+n")
                term.key("ctrl+n")  # Archipelago, All, Manual
                ok = term.wait_for("Remaining Locations", 20)
                term.pump(2)
                save(term, "3-manual-tab")
                results.append(("Manual tab", ok))
                term.key("ctrl+f")
                term.type("Original Level Completed")
                term.pump(1)
                term.key("enter")  # to the locations tree
                term.key("down")  # root -> first category
                term.key("down")  # -> first location
                term.pump(1)
                term.key("enter")
                term.pump(3)
                save(term, "4-sent")
                results.append(("check sent from the tree", "Remaining Locations (10)" in term.text()))
                term.key("ctrl+f")
                term.key("ctrl+a")
                term.key("ctrl+k")
                term.type("victory")
                term.key("enter")
                term.key("down")
                term.key("down")
                term.key("enter")
                term.pump(3)
                save(term, "5-goal")
                results.append(("goal blocked while out of logic (UT)", "goal is out of logic" in term.text()))
                term.key("escape")  # back to the command input
                term.type("/send Level 1 - Fire Aura Completed")
                term.key("enter")
                term.pump(3)
                save(term, "6-slash-send")
                results.append(("/send", "Remaining Locations (9)" in term.text()))
                term.type(f"/connect localhost:{PORT}")  # a connect the user starts asks for the game again
                term.key("enter")
                term.pump(8)
                term.key("ctrl+b")
                term.pump(1)
                save(term, "7-all-log")
                # the first prompt has scrolled away; this one lists the game just used first
                results.append(("/connect asks for the game again", "Which Manual game" in term.text()
                                and f"1: {GAMES['Tester']}" in term.text()))
                term.type("1")  # the game just used
                term.key("enter")
                if term.wait_for("Enter slot name", 5):
                    term.type("Tester")
                    term.key("enter")
                term.wait_for("● Connected", 30)
                # the server goes away and comes back: the auto-reconnect asks for nothing
                server.kill()
                server.wait()
                term.wait_for("automatically reconnecting", 30)
                server = start_server(seed)
                ok = wait_for_port(90) and term.wait_for("● Connected", 60)
                term.pump(3)
                text = term.text()
                after = text[text.rfind("automatically reconnecting"):]
                save(term, "8-reconnected")
                results.append(("auto-reconnect asks nothing", ok and "automatically reconnecting" in text
                                and "Which Manual game" not in after and "Enter slot name" not in after))
            term.key("ctrl+q")
            results.append(("quit", term.wait_exit(20) == 0))
        finally:
            if term:
                save(term, "last")
                term.kill()
            server.kill()
            server.wait()
    for name, ok in results:
        print(f"{'ok  ' if ok else 'FAIL'}  {name}")


if __name__ == "__main__":
    main()
