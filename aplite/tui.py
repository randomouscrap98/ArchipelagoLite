"""Textual replacement for CommonClient.console_loop. ctx.ui stays None so kivy-only client code is skipped."""
from __future__ import annotations

import asyncio
import functools
import logging
import sys
import traceback
import typing

from rich.segment import Segment
from rich.style import Style
from rich.text import Text
from textual import on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.css.query import NoMatches
from textual.screen import ModalScreen
from textual.selection import Selection as TextSelection
from textual.strip import Strip
from textual.suggester import Suggester
from textual.widgets.input import Selection
from textual.widgets.option_list import Option
from textual.widgets.tabbed_content import ContentTab
from textual.widgets import Button, DataTable, Footer, Input, OptionList, RichLog, Static, TabbedContent, TabPane

from aplite import colors, glyphs, prompts, tracker
from aplite.combo import FilterInput
from aplite.nav import AppliteApp, on_app_thread, terminal_handlers

if typing.TYPE_CHECKING:
    from CommonClient import CommonContext

STATE_REFRESH = 0.5
"""Seconds between status bar / hints checks (upstream tells the kivy UI through ctx.ui, which aplite leaves None)."""
RELEASE_TIMEOUT = 5.0
"""Seconds to keep answering a quitting client's input requests before leaving it to upstream's shutdown."""
FALLBACK_DELAY = 1.0
"""Seconds a new context gets to start its own input loop before the fallback starts the app."""


@functools.cache
def hint_status_display() -> tuple[dict[int, str], dict[int, str], dict[int, int]]:
    """(names, color roles, sort order; higher first) per hint status. Names and order copied from kvui.py
    (status_names, status_sort_weights), since importing kvui loads kivy: keep in sync when upstream changes them.
    Built on first use because importing NetUtils takes ~150ms, which the launcher shouldn't pay."""
    from NetUtils import HintStatus
    names = {HintStatus.HINT_FOUND: "Found", HintStatus.HINT_UNSPECIFIED: "Unspecified",
             HintStatus.HINT_NO_PRIORITY: "No Priority", HintStatus.HINT_AVOID: "Avoid",
             HintStatus.HINT_PRIORITY: "Priority"}
    order = {HintStatus.HINT_FOUND: 0, HintStatus.HINT_UNSPECIFIED: 1, HintStatus.HINT_NO_PRIORITY: 2,
             HintStatus.HINT_AVOID: 3, HintStatus.HINT_PRIORITY: 4}
    return names, colors.hint_roles(), order


def read_hints(ctx) -> list[dict]:
    """This slot's hints, as the server keeps them in data storage (the client asks for this key on connect)."""
    return ctx.stored_data.get(f"_read_hints_{ctx.team}_{ctx.slot}", []) if ctx.slot else []


ARCHIPELAGO_LOGGERS = {"Client", "StreamLog"}
"""Top-level logger names shown in the Archipelago tab (StreamLog carries server messages)."""
NO_TAB_LOGGERS = ARCHIPELAGO_LOGGERS | {"root", "FileLog", "websockets", "asyncio", "textual", "performance",
                                        "Benchmark", "Worlds"}
"""Top-level logger names that never get their own tab; anything else that logs gets one (e.g. FactorioServer)."""


class LogBuffer(logging.Handler):
    """Root log handler owned by this module: keeps history so records logged before the client TUI mounts can be
    replayed, and forwards new ones to the TUI (sink) while it runs."""

    def __init__(self) -> None:
        super().__init__(logging.INFO)  # like upstream kvui's LogtoUI: clients may set root to DEBUG (MSR does)
        self.records: list[tuple[str, str]] = []
        self.sink: typing.Callable[[str, str], None] | None = None

    def emit(self, record: logging.LogRecord) -> None:
        if getattr(record, "NoStream", False) or getattr(record, "skip_gui", False):
            return
        if self.sink and record.exc_info and record.levelno >= logging.ERROR:
            try:  # a client crashed in a world's code: say if there's a client fix for it
                from aplite import fixes_update
                fixes_update.on_error(record)
            except Exception:
                pass
        try:
            msg = self.format(record)
        except Exception:
            self.handleError(record)
            return
        name = record.name.split(".")[0]
        self.records.append((name, msg))
        if self.sink:
            self.sink(name, msg)

    def attach(self, replace_terminal: bool = False) -> None:
        """Start collecting. Safe to call again (Utils.init_logging wipes root handlers). With `replace_terminal`,
        records stop going to the terminal too (the TUI shows them instead)."""
        root = logging.getLogger()
        if replace_terminal:
            for handler in terminal_handlers(root):
                root.removeHandler(handler)
        if self not in root.handlers:
            root.addHandler(self)

    def detach(self) -> None:
        """Stop forwarding; later records (e.g. shutdown messages) go to the terminal again."""
        self.sink = None
        root = logging.getLogger()
        root.removeHandler(self)
        if not terminal_handlers(root):
            root.addHandler(logging.StreamHandler(sys.stdout))


log_buffer = LogBuffer()


class SelectableLog(RichLog):
    """RichLog with mouse text selection (Ctrl+C copies through the terminal), which Textual only gives Log.
    Copies the wrapped lines as shown: a long message comes out with line breaks where it wrapped."""

    def get_selection(self, selection: TextSelection) -> tuple[str, str] | None:
        return selection.extract("\n".join(strip.text.rstrip() for strip in self.lines)), "\n"

    def selection_updated(self, selection: TextSelection | None) -> None:
        self._line_cache.clear()
        self.refresh()

    def _render_line(self, y: int, scroll_x: int, width: int) -> Strip:
        selection = self.text_selection
        if selection is None or y >= len(self.lines) or (span := selection.get_span(y)) is None:
            return super()._render_line(y, scroll_x, width).apply_offsets(scroll_x, y)
        line = self.lines[y]
        start, end = span
        length = line.cell_length  # lines aren't padded: a selection can run past a short line's end
        end = length if end == -1 else min(end, length)
        start = min(start, end)
        before, selected, after = line.crop(0, start), line.crop(start, end), line.crop(end, length)
        # background only: the component style's foreground resolves to its background (letters vanish)
        highlight = Style(bgcolor=self.screen.get_component_rich_style("screen--selection").bgcolor)
        selected = Strip(Segment.apply_style(selected, post_style=highlight), selected.cell_length)
        line = Strip.join([before, selected, after])
        return line.crop_extend(scroll_x, scroll_x + width, self.rich_style).apply_offsets(scroll_x, y)


# server commands whose argument is an item or location name of the slot's game; client-specific ones (Universal
# Tracker's) come from tracker.arg_kinds
ARG_KINDS = {"!hint": "item", "!hint_location": "location"}


class CommandSuggester(Suggester):
    """Inline completion for /local and !server commands, and item/location names after the arg_kinds commands."""

    def __init__(self, ctx: CommonContext) -> None:
        super().__init__(use_cache=False, case_sensitive=False)
        self.ctx = ctx
        from MultiServer import ClientMessageProcessor
        self.local = sorted(f"/{name}" for name in ctx.command_processor.commands)
        self.server = sorted(f"!{name}" for name in ClientMessageProcessor.commands)
        self._names: dict[tuple[str, str], list[str]] = {}
        self.arg_kinds = {**ARG_KINDS, **tracker.arg_kinds(ctx)}

    def names(self, kind: str) -> list[str]:
        game = self.ctx.game
        if not game:
            return []
        if (kind, game) not in self._names:
            lookup = self.ctx.item_names if kind == "item" else self.ctx.location_names
            names = sorted(lookup[game].values(), key=lambda n: (len(n), n))
            if not names:
                return []  # data package not loaded yet; don't cache
            self._names[kind, game] = names
        return self._names[kind, game]

    async def get_suggestion(self, value: str) -> str | None:  # value is casefolded
        command, space, arg = value.partition(" ")
        if not space:
            candidates = self.local if value.startswith("/") else self.server if value.startswith("!") else []
            return next((c for c in candidates if c.casefold().startswith(value)), None)
        kind = self.arg_kinds.get(command)
        if not kind or not arg:
            return None
        name = next((n for n in self.names(kind) if n.casefold().startswith(arg)), None)
        return f"{command} {name}" if name else None


class CommandInput(Input):
    BINDINGS = [Binding("tab", "accept_suggestion", "Complete", show=False)]

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.history: list[str] = []
        self.history_index = 0

    def action_accept_suggestion(self) -> None:
        """Tab takes the suggestion shown; with none, Tab moves focus as everywhere else (no keyboard trap)."""
        if len(self._suggestion) <= len(self.value) or self.cursor_position < len(self.value):
            from textual.actions import SkipAction
            raise SkipAction()
        self.action_cursor_right()  # at the end of the line this accepts the suggestion

    def remember(self, text: str) -> None:
        self.history.append(text)
        self.history_index = len(self.history)

    def on_key(self, event) -> None:
        if not self.history or event.key not in ("up", "down"):
            return
        if event.key == "up":
            self.history_index = max(0, self.history_index - 1)
        else:
            self.history_index = min(len(self.history), self.history_index + 1)
        self.value = self.history[self.history_index] if self.history_index < len(self.history) else ""
        self.cursor_position = len(self.value)
        event.stop()


class HintStatusModal(ModalScreen[int | None]):
    """Pick a hint's priority; the statuses kvui's dropdown offers (the server refuses Found)."""
    CSS = """
    HintStatusModal { align: center middle; }
    HintStatusModal Vertical { width: 30; height: auto; border: thick $primary; background: $surface; }
    HintStatusModal Static { padding: 0 1; }
    HintStatusModal OptionList { height: auto; border: none; }
    """
    BINDINGS = [Binding("escape", "dismiss", "Close")]

    def __init__(self, current: int) -> None:
        super().__init__()
        self.current = current

    def compose(self) -> ComposeResult:
        from NetUtils import HintStatus
        names, roles, _ = hint_status_display()
        self.statuses = [HintStatus.HINT_NO_PRIORITY, HintStatus.HINT_PRIORITY, HintStatus.HINT_AVOID]
        with Vertical():
            yield Static("[b]Hint priority[/b]")
            yield OptionList(*[Option(Text(names[s], style=colors.style(roles[s]))) for s in self.statuses])

    def on_mount(self) -> None:
        options = self.query_one(OptionList)
        options.highlighted = self.statuses.index(self.current) if self.current in self.statuses else 0
        options.focus()

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        event.stop()
        self.dismiss(self.statuses[event.option_index])


class PasswordCancelled(Exception):
    """Raised out of server_auth when the password dialog is answered with Disconnect: the server loop ends without
    reconnecting (install_password_prompt)."""


class PasswordModal(ModalScreen[str | None]):
    """The room's password, asked when the server says it needs one (instead of upstream's console prompt): Connect
    sends it, Disconnect (or Esc) drops the connection. Small, and the screen behind stays readable."""
    CSS = """
    PasswordModal { align: center middle; background: transparent; }
    PasswordModal > Vertical { width: 52; max-width: 90%; height: auto; padding: 0 1; border: thick $primary;
                               background: $surface; }
    PasswordModal Static { padding: 0 0 1 0; }
    PasswordModal DialogButtons { margin-top: 0; }
    """
    BINDINGS = [Binding("escape", "disconnect", "Disconnect")]

    def __init__(self, message: str) -> None:
        super().__init__()
        self.message = message

    def compose(self) -> ComposeResult:
        from aplite.nav import DialogButtons
        with Vertical():
            yield Static(self.message)
            yield Input(password=True, placeholder="Password", id="password-input")
            with DialogButtons():
                yield Button("Disconnect", id="password-disconnect")
                yield Button("Connect", id="password-connect", variant="primary")

    def on_mount(self) -> None:
        self.query_one("#password-input").focus()

    @on(Input.Submitted, "#password-input")
    @on(Button.Pressed, "#password-connect")
    def submit(self, event: Input.Submitted | Button.Pressed) -> None:
        event.stop()
        password = self.query_one("#password-input", Input).value
        if password:
            self.dismiss(password)
        else:
            self.query_one("#password-input").focus()

    @on(Button.Pressed, "#password-disconnect")
    def action_disconnect(self) -> None:
        self.dismiss(None)


class PasswordAsker:
    """One password dialog at a time for an app; callers that ask while it's open get the same answer (the multi-slot
    client's slots all ask at once). `close` answers a dialog left open when the app exits with None."""

    def __init__(self, app: AppliteApp) -> None:
        self.app = app
        self.pending: asyncio.Future[str | None] | None = None

    async def ask(self, message: str) -> str | None:
        if self.pending is None or self.pending.done():
            future: asyncio.Future[str | None] = asyncio.get_running_loop().create_future()
            self.pending = future

            def answered(password: str | None) -> None:
                if not future.done():
                    future.set_result(password)
            # pushed from the app's own task (the caller is a client's server loop)
            self.app.call_later(self.app.push_screen, PasswordModal(message), answered)
        return await asyncio.shield(self.pending)

    def close(self) -> None:
        if self.pending and not self.pending.done():
            self.pending.set_result(None)


def password_message(ctx: CommonContext, wrong: bool) -> str:
    where = (ctx.server_address or "").replace("ws://", "").replace("wss://", "")
    return (f"[b]Wrong password[/b] for {where}. Try again:" if wrong
            else f"[b]{where or 'This room'}[/b] needs a password:")


def install_password_prompt() -> None:
    """Every client asks for a room password through upstream's CommonContext.server_auth (directly or by super()):
    while a client TUI runs, ask with PasswordModal instead of a console prompt. The TUI sets
    ctx.aplite_ask_password(ctx, wrong) -> password or None. None: disconnect, no auto-reconnect."""
    from CommonClient import CommonContext, logger
    original_auth = CommonContext.server_auth
    original_loss = CommonContext.handle_connection_loss

    async def server_auth(self, password_requested: bool = False):
        ask = getattr(self, "aplite_ask_password", None)
        if not (password_requested and not self.password and ask):
            return await original_auth(self, password_requested)
        # asked again on the same connection: upstream re-asks after InvalidPassword
        wrong = self.server is not None and getattr(self, "_aplite_password_server", None) is self.server
        self._aplite_password_server = self.server
        password = await ask(self, wrong)
        if not password:
            self.disconnected_intentionally = True
            self.cancel_autoreconnect()
            raise PasswordCancelled()
        self.password = password
        return password

    def handle_connection_loss(self, msg: str) -> None:
        if isinstance(sys.exc_info()[1], PasswordCancelled):
            logger.info("Disconnected: no password given.")
            return
        original_loss(self, msg)

    CommonContext.server_auth = server_auth
    CommonContext.handle_connection_loss = handle_connection_loss


class HintsPane(Vertical):
    """Hints tab: kvui's "New Hint" box (item names matching anywhere once 3+ characters are typed; Enter sends
    !hint) above the hints table, which ClientApp fills."""
    DEFAULT_CSS = """
    HintsPane { height: 1fr; }
    HintsPane #hint-input { height: 1; }
    HintsPane #hint-matches { height: auto; max-height: 8; border: none; }
    HintsPane DataTable { height: 1fr; }
    """
    MIN_CHARS = 3
    # Esc in an empty input (FilterInput skips it) goes back to the command input
    BINDINGS = [Binding("escape", "app.focus_command", show=False)]

    def compose(self) -> ComposeResult:
        yield FilterInput(placeholder="New hint: item name (Up/Down pick a match, Enter sends !hint)",
                          id="hint-input", classes="tab-search", target="#hint-matches", compact=True)
        yield OptionList(id="hint-matches")
        yield DataTable(id="hints", cursor_type="row", zebra_stripes=True)

    def on_mount(self) -> None:
        self.query_one("#hint-matches").display = False

    @on(Input.Changed, "#hint-input")
    def refresh_matches(self, event: Input.Changed) -> None:
        event.stop()
        query = event.value.strip().casefold()
        matches = self.query_one("#hint-matches", OptionList)
        matches.clear_options()
        matches.display = len(query) >= self.MIN_CHARS
        if not matches.display:
            return
        names = self.app.query_one(CommandInput).suggester.names("item")  # shortest first
        found = [name for name in names if query in name.casefold()]
        found.sort(key=lambda name: not name.casefold().startswith(query))
        options = []
        for name in found:
            text = Text(name)
            start = name.casefold().index(query)
            text.stylize("bold", start, start + len(query))
            options.append(Option(text, id=name))
        matches.add_options(options or [Option(Text("No matching items.", style="dim"), disabled=True)])
        matches.highlighted = None  # Enter sends what was typed until Up/Down picks a match

    @on(Input.Submitted, "#hint-input")
    def submitted(self, event: Input.Submitted) -> None:
        event.stop()
        matches = self.query_one("#hint-matches", OptionList)
        index = matches.highlighted if matches.display else None
        option = matches.get_option_at_index(index) if index is not None else None
        self.send(option.id if option and not option.disabled else event.value.strip())

    @on(OptionList.OptionSelected, "#hint-matches")
    def clicked(self, event: OptionList.OptionSelected) -> None:
        event.stop()
        self.send(event.option.id)

    def send(self, name: str) -> None:
        if not name:
            return
        self.query_one("#hint-input", Input).value = ""
        self.app.run_command(f"!hint {name}")


class ClientApp(AppliteApp):
    TITLE = "Archipelago"
    CSS = """
    #connect-bar { height: 1; background: $panel; }
    #address { width: 1fr; max-width: 50; }
    #connect { min-width: 14; }
    #status { width: 1fr; padding: 0 1; }
    TabbedContent { height: 1fr; }
    TabPane { padding: 0; }
    RichLog, DataTable { height: 1fr; }
    """
    # alt+digit is unreliable (textual reads ESC 3 as the pound key), ctrl+pageup/pagedown are terminal tab keys (GNOME
    # Terminal, Konsole...): Ctrl+N / Ctrl+B switch tabs on every aplite screen with tabs
    BINDINGS = [("ctrl+n", "switch_tab(1)", "Next tab"), ("ctrl+b", "switch_tab(-1)", "Prev tab"),
                ("ctrl+t", "focus_address", "Address"), Binding("ctrl+f", "focus_search", "Search"),
                Binding("escape", "focus_command", show=False)]  # widgets' own Esc (clear a filter...) go first

    def __init__(self, ctx: CommonContext) -> None:
        super().__init__()
        self.ctx = ctx
        self.command_processor = ctx.command_processor(ctx)
        self.logger_tabs: dict[str, RichLog] = {}
        self._hints_snapshot: tuple | None = None
        self._hint_rows: list[tuple[dict, int, bool]] = []
        """(hint, status, editable) per hints table row; row keys index this."""
        self._world_errors: set[tuple] = set()
        """World UI errors already logged (_handle_exception): (type, file, line)."""

    def _handle_exception(self, error: Exception) -> None:
        """Textual exits on any error in a widget. One in a world's own UI code (a client's aplite_tabs, Universal
        Tracker's pane) is logged instead, once per place (those tabs refresh on timers), and the client keeps
        running; that tab may stop updating. Errors elsewhere still exit."""
        try:
            from aplite import client_fixes
            game = client_fixes.game_for_traceback(error.__traceback__)
        except Exception:
            game = None
        if game is None:
            return super()._handle_exception(error)
        frame = traceback.extract_tb(error.__traceback__)[-1]
        key = (type(error), frame.filename, frame.lineno)
        if key not in self._world_errors:
            self._world_errors.add(key)
            logging.getLogger("Client").error(f"Error in {game}'s client UI; the client keeps running, but its tab "
                                              f"may stop updating:", exc_info=error)

    def compose(self) -> ComposeResult:
        with Horizontal(id="connect-bar"):
            yield Input(self.ctx.suggested_address or "archipelago.gg:", id="address", compact=True,
                        placeholder="address:port")
            yield Button("Connect", id="connect", compact=True)
            yield Static(id="status")
        with TabbedContent(id="tabs"):
            with TabPane("Archipelago", id="tab-archipelago"):
                yield SelectableLog(id="log-archipelago", wrap=True)
            with TabPane("All", id="tab-all"):
                yield SelectableLog(id="log-all", wrap=True)
            for title, widget in getattr(self.ctx, "aplite_tabs", list)():  # a client's own tabs (aplite.manual)
                with TabPane(title, id=f"tab-{title.lower()}"):
                    yield widget
            if tracker.supported(self.ctx):
                with TabPane("Tracker", id="tab-tracker"):
                    yield tracker.TrackerPane(self.ctx)
            with TabPane("Hints", id="tab-hints"):
                yield HintsPane()
        yield CommandInput(placeholder="Command or chat. /help and !help list commands; Tab completes.",
                           suggester=CommandSuggester(self.ctx))
        yield Footer()

    def on_mount(self) -> None:
        self.title = type(self.ctx).__name__
        self.query_one("#hints", DataTable).add_columns("Receiving", "Item", "Finding", "Location", "Entrance",
                                                        "Status")
        if tracker.supported(self.ctx):
            self.query_one("#hints", DataTable).add_column("In Logic")
        for name, msg in log_buffer.records:
            self.route_log(name, msg)
        log_buffer.sink = self.write_log
        self.passwords = PasswordAsker(self)
        self.ctx.aplite_ask_password = lambda ctx, wrong: self.passwords.ask(password_message(ctx, wrong))
        self.set_interval(STATE_REFRESH, self.poll_state)
        self.refresh_state()
        self.query_one(CommandInput).focus()

    def on_unmount(self) -> None:
        self.passwords.close()  # a dialog still open: its client disconnects instead of waiting forever
        self.ctx.aplite_ask_password = None

    # logging

    def write_log(self, name: str, msg: str) -> None:
        on_app_thread(self, self.route_log, name, msg)  # log records can come from other threads

    def route_log(self, name: str, msg: str) -> None:
        text = Text.from_ansi(msg)
        self.query_one("#log-all", RichLog).write(text)
        if name in ARCHIPELAGO_LOGGERS:
            self.query_one("#log-archipelago", RichLog).write(text)
        elif name not in NO_TAB_LOGGERS:
            self.logger_tab(name).write(text)

    def logger_tab(self, name: str) -> RichLog:
        if name not in self.logger_tabs:
            log = SelectableLog(wrap=True)
            self.logger_tabs[name] = log
            pane_id = f"tab-logger-{len(self.logger_tabs)}"  # logger names aren't valid ids
            self.query_one(TabbedContent).add_pane(TabPane(name, log, id=pane_id), before="tab-hints")
        return self.logger_tabs[name]

    def echo(self, text: str) -> None:
        line = Text(text, style=colors.style("echo"))
        self.query_one("#log-all", RichLog).write(line)
        self.query_one("#log-archipelago", RichLog).write(line)

    def check_action(self, action: str, parameters: tuple) -> bool | None:
        if action == "focus_search" and not self.query(".tab-search"):
            return False
        return super().check_action(action, parameters)

    def action_focus_command(self) -> None:
        self.query_one(CommandInput).focus()

    def action_focus_search(self) -> None:
        """The search (`.tab-search`) of the current tab when it has one (Tracker, Manual), else the first tab's."""
        tabs = self.query_one(TabbedContent)
        search = tabs.query_one(f"#{tabs.active}").query(".tab-search")
        if search:
            search.first().focus()
        elif search := self.query(".tab-search"):
            tabs.active = search.first().query_ancestor(TabPane).id
            search.first().focus()

    def action_switch_tab(self, step: int) -> None:
        tabs = self.query_one(TabbedContent)
        ids = [ContentTab.sans_prefix(tab.id) for tab in tabs.query(ContentTab)]  # tab bar order, not DOM order
        tabs.active = ids[(ids.index(tabs.active) + step) % len(ids)]

    # status bar and hints

    def poll_state(self) -> None:
        """The STATE_REFRESH timer can still fire while the app closes, after its widgets are removed (they always
        exist otherwise, so a missing one means closing)."""
        try:
            self.refresh_state()
        except NoMatches:
            pass

    def refresh_state(self) -> None:
        ctx = self.ctx
        status = Text()
        connected = bool(ctx.server and ctx.server.socket and not ctx.server.socket.closed)
        if connected:
            status.append(f"{glyphs.symbol('on')} ", style=colors.style("connected")).append("Connected")
        else:
            status.append(f"{glyphs.symbol('off')} ", style=colors.style("not_connected")).append("Not connected")
        self.refresh_connect_bar(connected)
        if ctx.slot:
            status.append(f"  │  {ctx.player_names.get(ctx.slot, ctx.auth)}")
        if ctx.game:
            status.append(f"  │  {ctx.game}")
        if ctx.slot and ctx.hint_points is not None:
            status.append(f"  │  Hint points: {ctx.hint_points}")
        self.query_one("#status", Static).update(status)
        self.refresh_hints()
        for pane in self.query(tracker.TrackerPane):
            pane.refresh_lines()

    def refresh_hints(self) -> None:
        ctx = self.ctx
        hints = read_hints(ctx)
        logic = tracker.hint_logic(ctx)
        snapshot = ([dict(hint) for hint in hints], logic and set(logic.available))
        if snapshot == self._hints_snapshot:
            return
        self._hints_snapshot = snapshot
        from NetUtils import HintStatus
        names, roles, order = hint_status_display()

        def render(node: dict) -> Text:
            return Text.from_ansi(ctx.jsontotextparser.handle_node(node))

        def status_of(hint: dict) -> int:
            if "status" in hint:
                return hint["status"]
            return HintStatus.HINT_FOUND if hint["found"] else HintStatus.HINT_UNSPECIFIED  # old servers

        table = self.query_one("#hints", DataTable)
        cursor, scroll = table.cursor_row, table.scroll_y
        table.clear()
        self._hint_rows = []
        for hint in sorted(hints, key=lambda h: order.get(status_of(h), 0), reverse=True):
            status = status_of(hint)
            status_text = Text(names.get(status, "Unknown"),
                               style=colors.style(roles[status]) if status in roles else "red")
            editable = status != HintStatus.HINT_FOUND and ctx.slot_concerns_self(hint["receiving_player"])
            if editable:
                status_text.stylize("underline")
            cells = [
                render({"type": "player_id", "text": hint["receiving_player"]}),
                render({"type": "item_id", "text": hint["item"], "flags": hint["item_flags"],
                        "player": hint["receiving_player"]}),
                render({"type": "player_id", "text": hint["finding_player"]}),
                render({"type": "location_id", "text": hint["location"], "player": hint["finding_player"]}),
                Text(hint["entrance"], style=colors.style("entrance")) if hint["entrance"] else Text("Vanilla"),
                status_text,
            ]
            if logic:
                cells.append(logic.cell(hint["location"], status == HintStatus.HINT_FOUND,
                                        ctx.slot_concerns_self(hint["finding_player"])))
            table.add_row(*cells, key=str(len(self._hint_rows)))
            self._hint_rows.append((hint, status, editable))
        if table.row_count:
            table.move_cursor(row=min(cursor, table.row_count - 1), animate=False)
            table.scroll_y = scroll

    @on(DataTable.RowSelected, "#hints")
    def hint_selected(self, event: DataTable.RowSelected) -> None:
        """Enter on a hint for one of this slot's unfound items picks its priority (kvui's status dropdown)."""
        hint, status, editable = self._hint_rows[int(event.row_key.value)]
        if not editable:
            self.notify("Only hints for your own unfound items can be changed.", severity="warning")
            return

        def chosen(new_status: int | None) -> None:
            if new_status is not None and new_status != status:
                self.ctx.update_hint(hint["location"], hint["finding_player"], new_status)

        self.push_screen(HintStatusModal(status), chosen)

    # connect bar (kvui's server bar: Enter or the button connects, the button disconnects)

    def refresh_connect_bar(self, connected: bool) -> None:
        address = self.query_one("#address", Input)
        self.query_one("#connect", Button).label = "Disconnect" if connected else "Connect"
        if connected and self.ctx.server_address:
            address.value = self.ctx.server_address.replace("ws://", "").replace("wss://", "")
        address.disabled = connected

    def action_focus_address(self) -> None:
        address = self.query_one("#address", Input)
        if address.disabled:
            return
        address.focus()
        s = address.value  # select the port if there is one, else the host (as kvui does)
        host_start = s.find("@") + 1
        ipv6_end = s.find("]", host_start) + 1
        port_start = s.find(":", ipv6_end if ipv6_end > 0 else host_start) + 1
        address.selection = Selection(port_start if port_start > 0 else host_start, len(s))

    @on(Input.Submitted, "#address")
    @on(Button.Pressed, "#connect")
    def connect_pressed(self, event: Input.Submitted | Button.Pressed) -> None:
        from CommonClient import async_start
        ctx = self.ctx
        ctx.username = None
        ctx.password = None
        if ctx.server:
            async_start(ctx.disconnect(), name="disconnecting")
        elif address := self.query_one("#address", Input).value.strip().removeprefix("/connect "):
            async_start(ctx.connect(address), name="connecting")
        self.query_one(CommandInput).focus()

    # input

    @on(Input.Submitted, "CommandInput")
    def command_submitted(self, event: Input.Submitted) -> None:
        text = event.value.strip()
        event.input.value = ""
        if not text:
            return
        self.query_one(CommandInput).remember(text)

        ctx = self.ctx
        if ctx.input_requests > 0:
            ctx.input_requests -= 1
            ctx.input_queue.put_nowait(text)
            return
        self.run_command(text)

    def run_command(self, text: str) -> None:
        if text.startswith(("/", "!")):
            self.echo(text)
        try:
            self.command_processor(text)
        except Exception as e:
            logging.getLogger("Client").exception(e)


RUNNING = "_aplite_tui"
"""Marker attribute on a CommonContext whose TUI is running."""


async def console_loop(ctx: CommonContext) -> None:
    if getattr(ctx, RUNNING, False):  # fallback already started it, then the client called run_cli late
        return
    setattr(ctx, RUNNING, True)
    log_buffer.attach(replace_terminal=True)
    upstream_parser = ctx.jsontotextparser
    ctx.jsontotextparser = colors.make_parser(ctx)  # role markers; only RoleFilter in a running app reads them
    app = ClientApp(ctx)

    async def watch_exit() -> None:
        await ctx.exit_event.wait()
        app.exit()

    watcher = asyncio.create_task(watch_exit())
    try:
        with prompts.around(app):  # file prompts (missing ROMs etc.) suspend the TUI while asking
            await app.run_async()
    finally:
        watcher.cancel()
        ctx.jsontotextparser = upstream_parser
        log_buffer.detach()
        await _release_input_requests(ctx)
        ctx.exit_event.set()
        setattr(ctx, RUNNING, False)


async def _release_input_requests(ctx: CommonContext) -> None:
    """Upstream's shutdown awaits the server task before answering pending input requests, so quitting while the
    client asks for a slot name or password hung forever. Close the connection first (so an answer isn't sent as a
    login), then answer with None until the server task ends: it may ask again (password, then slot name)."""
    if not ctx.input_requests:
        return
    if ctx.server and not ctx.server.socket.closed:
        await ctx.server.socket.close()
    deadline = asyncio.get_running_loop().time() + RELEASE_TIMEOUT
    while ctx.server_task and not ctx.server_task.done() and asyncio.get_running_loop().time() < deadline:
        while ctx.input_requests > 0:
            ctx.input_queue.put_nowait(None)
            ctx.input_requests -= 1
        await asyncio.sleep(0.05)


def install_fallback() -> None:
    """Start the app for clients that never call run_cli/console_loop (e.g. civ6), so they still get input and quit."""
    from CommonClient import CommonContext
    original_init = CommonContext.__init__

    def __init__(self, *args, **kwargs) -> None:
        original_init(self, *args, **kwargs)
        try:
            asyncio.get_running_loop().create_task(_fallback(self), name="aplite fallback")
        except RuntimeError:
            pass  # context created outside an event loop; nothing to attach to

    CommonContext.__init__ = __init__


async def _fallback(ctx: CommonContext) -> None:
    await asyncio.sleep(FALLBACK_DELAY)
    if not ctx.input_task and not getattr(ctx, RUNNING, False) and not ctx.exit_event.is_set():
        ctx.input_task = asyncio.create_task(console_loop(ctx), name="Input")
