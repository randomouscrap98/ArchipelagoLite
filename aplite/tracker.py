"""Tracker tab for Universal Tracker (community tracker.apworld) and clients embedding it: anything with
ctx.tracker_core. UT fills its kivy page through ctx.tracker_page (addLine / resetData / data / refresh_from_data) and
its summary labels through ctx.tracker_*_label.text; both are duck-typed, so aplite hands it plain objects and keeps
ctx.ui None (the map code stays off)."""
from __future__ import annotations

import re
import typing

from rich.style import Style
from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.widgets import OptionList, Static

from aplite import colors
from aplite.combo import FilterInput

if typing.TYPE_CHECKING:
    from CommonClient import CommonContext

# per TrackerLogLineGroup / UTTextColor name; UT's kivy colors (Tracker.kv) assume a dark background
STYLES = {"error": colors.style("tracker_out_of_logic"), "default": Style(), "ut_status": Style(italic=True),
          "hinted": colors.style("tracker_hinted"), "hinted_in_logic": colors.style("tracker_hinted_in_logic"),
          "hinted_glitched": colors.style("tracker_hinted_glitched"), "excluded": Style(dim=True),
          "excluded_glitched": colors.style("tracker_glitched") + Style(dim=True),
          "glitched": colors.style("tracker_glitched"), "unconnected": colors.style("tracker_in_logic"),
          "in_logic": colors.style("tracker_in_logic"), "out_of_logic": colors.style("tracker_out_of_logic")}
"""UT's color groups -> client color roles (colors.py)."""
NO_GUI_COLOR = "DD00FF"  # what UT's module-level get_ut_color returns without kivy: treat as unstyled
MARKUP = re.compile(r"\[color=([^\]]*)\](.*?)\[/color\]")
LABELS = ("total_locs", "logic_locs", "glitched_locs", "hinted_locs", "go_mode")


def to_text(line: str) -> Text:
    """UT's kivy markup ([color=...]...[/color]) as Rich text."""
    text, end = Text(), 0
    for match in MARKUP.finditer(line):
        text.append(line[end:match.start()])
        color = match.group(1)
        style = STYLES.get(color, "" if color.upper() == NO_GUI_COLOR else f"#{color}")
        text.append(match.group(2), style=style)
        end = match.end()
    return text.append(line[end:])


class Page:
    """Stands in for UT's kivy TrackerView. UT calls it from the client's event loop; the tab polls `version`."""
    def __init__(self) -> None:
        self.lines: list[str] = []
        self.version = 0

    def addLine(self, line: str, sort: bool = False) -> None:  # noqa: N802 (UT's names)
        self.lines.append(line)
        self.version += 1

    def resetData(self) -> None:  # noqa: N802
        self.lines = []
        self.version += 1

    def refresh_from_data(self) -> None:
        self.version += 1

    @property
    def data(self) -> list[dict]:
        return [{"text": line} for line in self.lines]

    @data.setter
    def data(self, rows: list[dict]) -> None:
        self.lines = [row["text"] for row in rows]
        self.version += 1


class Label:
    def __init__(self) -> None:
        self.text = ""


class Feed:
    """What UT writes for one context: its page and summary labels (installed with `attach`, before the context
    connects)."""

    def __init__(self) -> None:
        self.page = Page()
        self.labels = {name: Label() for name in LABELS}

    @classmethod
    def attach(cls, ctx: CommonContext) -> Feed:
        feed = cls()
        ctx.tracker_page = feed.page
        for name, label in feed.labels.items():
            setattr(ctx, f"tracker_{name}_label", label)
        ctx.tracker_core.set_get_ut_color(lambda group: group)  # group names in the markup, styled by STYLES
        return feed


def supported(ctx: CommonContext) -> bool:
    return hasattr(ctx, "tracker_core")


def available() -> bool:
    """Is Universal Tracker installed (its client module imports)?"""
    try:
        import worlds.tracker.TrackerClient  # noqa: F401
    except ImportError:
        return False
    return True


SHARED_ATTRS = ("launch_multiworld", "output_format", "hide_excluded", "use_split", "enable_glitched_logic",
                "sorting_priorities", "sorting_method", "enforce_deferred_connections", "player_folder_override",
                "gen_error")
"""What UT's `run_generator` sets on a TrackerCore besides the per-slot world: the launch generation (every YAML in the
player folder, once) and the host settings it read. A core that never ran it lacks the settings (its first update dies
with an AttributeError), so cores after the first copy them from the one that did."""


def share_generation(source, core) -> None:
    """Give `core` (a TrackerCore) the launch generation and settings `source` made."""
    for name in SHARED_ATTRS:
        setattr(core, name, getattr(source, name))


class HintLogic:
    """UT's "In Logic" hints column (TrackerHintLabel in its kivy client): Found, In Logic if the hint's location is
    in UT's reachable list, else Not Found. UT only knows our own world's logic but doesn't check whose world the
    location is in (so it shows Not Found there, or a wrong In Logic on an id clash); we show a gray ??? instead."""

    def __init__(self, available: typing.Collection[int]) -> None:
        self.available = available

    def cell(self, location: int, found: bool, ours: bool) -> Text:
        """`ours`: the location is in this slot's world (the hint's finding player concerns us)."""
        if found:
            return Text("Found", style=colors.style("hint_found"))
        if not ours:
            return Text("???", style=Style(dim=True))
        if location in self.available:
            return Text("In Logic", style=colors.style("tracker_hinted_in_logic"))
        return Text("Not Found", style=colors.style("tracker_out_of_logic"))


def hint_logic(ctx: CommonContext) -> HintLogic | None:
    """The hints column's logic, or None without UT."""
    if not supported(ctx):
        return None
    return HintLogic(getattr(ctx.tracker_core, "locations_available", None) or ())


# UT's tab completion: commands whose argument is an item or location name (used by tui.CommandSuggester).
# /get_logical_path also takes region names; not completed (would need UT's generated world).
ARG_KINDS = {"/manually_collect": "item", "/get_logical_path": "location", "/explain": "location",
             "/ignore": "location", "/unignore": "location"}


def arg_kinds(ctx: CommonContext) -> dict[str, str]:
    return ARG_KINDS if supported(ctx) else {}


def find_nearest(lines: list, line, index: int) -> int:
    """Index of the `line` in `lines` closest to `index`, or `index` if it's gone."""
    matches = [i for i, other in enumerate(lines) if other == line]
    return min(matches, key=lambda i: abs(i - index)) if matches else index


class TrackerPane(Vertical):
    DEFAULT_CSS = """
    TrackerPane { height: 1fr; }
    TrackerPane #tracker-summary { height: auto; padding: 0 1; background: $panel; }
    TrackerPane #tracker-filter { height: 1; }
    TrackerPane #tracker-list { height: 1fr; }
    """
    # Esc in an empty filter (FilterInput skips it) goes back to the command input
    BINDINGS = [Binding("escape", "app.focus_command", show=False)]

    def __init__(self, ctx: CommonContext | None = None, empty: str = "Waiting for the tracker...") -> None:
        """A client's tracker (`ctx`), or an unbound pane that shows `empty` until `bind` gives it a feed."""
        super().__init__()
        self.feed = Feed.attach(ctx) if ctx else None
        self.empty = empty
        self.shown: tuple | None = None

    def bind(self, feed: Feed | None, empty: str | None = None) -> None:
        """Show another context's tracker (None: nothing), with `empty` as the message while it has no lines."""
        self.feed = feed
        if empty is not None:
            self.empty = empty
        if self.is_mounted:
            self.refresh_lines()

    def compose(self) -> ComposeResult:
        yield Static(id="tracker-summary")
        yield FilterInput(placeholder="Filter locations (Up/Down scroll the list)", id="tracker-filter",
                          classes="tab-search", target="#tracker-list", compact=True)
        yield OptionList(id="tracker-list")

    def on_mount(self) -> None:
        self.refresh_lines()

    def on_input_changed(self, event: FilterInput.Changed) -> None:
        event.stop()
        self.refresh_lines()

    def refresh_lines(self) -> None:
        """Re-render when UT changed something or the filter did (called from the app's state poll)."""
        query = self.query_one("#tracker-filter", FilterInput).value.casefold()
        feed = self.feed
        summary = tuple(label.text for label in feed.labels.values()) if feed else ()
        key = (id(feed), feed.page.version if feed else 0, query, summary, self.empty)
        if key == self.shown:
            return
        same_feed = self.shown is not None and self.shown[0] == key[0]
        self.shown = key
        status = self.query_one("#tracker-summary", Static)
        status.display = any(summary)
        status.update(Text("  │  ").join(to_text(text) for text in summary if text))
        lines = [to_text(line) for line in list(feed.page.lines)] if feed else []
        options = self.query_one("#tracker-list", OptionList)
        # another slot's tracker starts at the top; the same one keeps the user's place
        old = [options.get_option_at_index(i).prompt for i in range(options.option_count)] if same_feed else []
        highlighted, scroll_y = (options.highlighted, options.scroll_y) if same_feed else (None, 0)
        top = min(int(scroll_y), len(old) - 1)  # assumes one line per entry (tracker lines are short)
        options.clear_options()
        options.add_options([line for line in lines if query in line.plain.casefold()]
                            or [Text("No matches." if query and lines else self.empty, style="dim")])
        # Keep the user's place when entries appear/disappear above it: the highlight and the top visible line follow
        # their entry's text (nearest match, names can repeat in headers), else stay at the same index
        new = [options.get_option_at_index(i).prompt for i in range(options.option_count)]
        if highlighted is not None and highlighted < len(old):
            highlighted = find_nearest(new, old[highlighted], highlighted)
            if highlighted < options.option_count:
                options.highlighted = highlighted
        if top >= 0:
            scroll_y += find_nearest(new, old[top], top) - top
        # clearing reset the scroll, and restoring the highlight scrolls to it
        options.call_after_refresh(options.scroll_to, y=scroll_y, animate=False)
