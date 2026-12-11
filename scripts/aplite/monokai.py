"""Prints Textual's dark (Monokai) and light (Alabaster) ANSI palettes with what the client uses each color for."""
NAMES = ["black", "red", "green", "yellow", "blue", "magenta", "cyan", "white"]
USES = {"red": "trap (salmon)", "green": "location, hint found", "yellow": "other player",
        "blue": "useful (slateblue), entrance", "magenta": "progression (plum), your name",
        "cyan": "filler", "white": "hint unspecified"}
MONOKAI = ((12, 12, 12), [(26, 26, 26), (244, 0, 95), (152, 224, 36), (253, 151, 31), (157, 101, 255), (244, 0, 95),
           (88, 209, 235), (196, 197, 181), (98, 94, 76), (244, 0, 95), (152, 224, 36), (224, 213, 97),
           (157, 101, 255), (244, 0, 95), (88, 209, 235), (246, 246, 239)])
ALABASTER = ((247, 247, 247), [(0, 0, 0), (170, 55, 49), (68, 140, 39), (203, 144, 0), (50, 92, 192), (122, 62, 157),
             (0, 131, 178), (247, 247, 247), (119, 119, 119), (240, 80, 80), (96, 203, 0), (255, 188, 93),
             (0, 122, 204), (230, 76, 230), (0, 170, 203), (247, 247, 247)])


def fg(c): return "\033[38;2;%d;%d;%dm" % c
def bg(c): return "\033[48;2;%d;%d;%dm" % c


for title, (back, colors) in (("Monokai (dark themes)", MONOKAI), ("Alabaster (light themes)", ALABASTER)):
    print(f"\n{title}")
    for i, c in enumerate(colors):
        name = ("bright " if i >= 8 else "") + NAMES[i % 8]
        use = USES.get(NAMES[i % 8], "") if i < 8 else ""
        print(f"{bg(back)}{fg(c)}  {i:2} {name:15} #{'%02X%02X%02X' % c}  Sample Item Name  {bg(c)}      \033[0m  {use}")
