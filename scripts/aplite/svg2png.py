"""Render Textual SVG screenshots (app.save_screenshot) to PNG for viewing; the container has no fonts, so it borrows
matplotlib's DejaVu Sans Mono. Usage: uv run --python 3.13 --with resvg-py --with matplotlib python
scripts/aplite/svg2png.py FILE.svg..."""
import os
import sys

import matplotlib
import resvg_py

FONTS = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf")
for path in sys.argv[1:]:
    png = resvg_py.svg_to_bytes(svg_path=path, font_dirs=[FONTS], font_family="DejaVu Sans Mono",
                                monospace_family="DejaVu Sans Mono", sans_serif_family="DejaVu Sans Mono",
                                skip_system_fonts=True)
    with open(path[:-4] + ".png", "wb") as f:
        f.write(bytes(png))
    print(path[:-4] + ".png")
