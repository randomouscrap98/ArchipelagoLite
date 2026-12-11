"""Prints the Client Colors picker grid in truecolor (run from the repo root with the aplite venv python)."""
import sys; sys.path.insert(0, ".")
from aplite.client_colors import grid_colors
rows = grid_colors()
print(len(rows), len(rows[0]), len({c for r in rows for c in r}), rows[-1][0], rows[-1][-1])
for r in rows:
    print("".join(f"\033[48;2;{int(c[1:3],16)};{int(c[3:5],16)};{int(c[5:7],16)}m    " for c in r) + "\033[0m  " + " ".join(r[:3]))
