"""
Drive a TUI in a pseudo-terminal and dump screens. Needs `pyte` (any python).
Usage: ptydrive.py SCRIPT -- command args...
SCRIPT is lines of: `wait SECONDS` | `type TEXT` | `key NAME` (see KEYS) | `screen`
Also importable: Term is used by smoke.py.
"""
import fcntl
import os
import pty
import select
import struct
import sys
import termios
import threading
import time

import pyte

COLS, ROWS = 120, 35
KEYS = {"enter": "\r", "up": "\x1b[A", "down": "\x1b[B", "right": "\x1b[C", "left": "\x1b[D", "tab": "\t", "escape": "\x1b", "backspace": "\x7f", "shift+tab": "\x1b[Z"}
KEYS.update({f"ctrl+{c}": chr(ord(c) - 96) for c in "abcdefghijklmnopqrstuvwxyz"})
KEYS["ctrl+space"] = "\x00"  # what terminals send for Ctrl+Space
KEYS["end"] = "\x1b[F"
KEYS.update({f"alt+{i}": f"\x1b{i}" for i in range(10)})


_FORK_LOCK = threading.Lock()
"""pty.fork's master fd is inheritable: other Terms' children (forked in parallel) would keep it open, so closing it
wouldn't hang up the terminal. Marked non-inheritable before anyone else forks."""


class Term:
    def __init__(self, cmd: list[str], env: dict[str, str] | None = None) -> None:
        with _FORK_LOCK:
            self.pid, self.fd = pty.fork()
            if self.pid == 0:
                os.environ.update(env or {})
                os.environ.update(TERM="xterm-256color", COLUMNS=str(COLS), LINES=str(ROWS))
                os.execvp(cmd[0], cmd)
            os.set_inheritable(self.fd, False)
        fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack("HHHH", ROWS, COLS, 0, 0))
        self.screen = pyte.Screen(COLS, ROWS)
        self.stream = pyte.ByteStream(self.screen)
        self.exit_status: int | None = None

    def pump(self, seconds: float) -> None:
        end = time.time() + seconds
        while time.time() < end:
            r, _, _ = select.select([self.fd], [], [], 0.05)
            if r:
                try:
                    data = os.read(self.fd, 65536)
                except OSError:
                    return
                self.stream.feed(data)

    def text(self) -> str:
        return "\n".join(line.rstrip() for line in self.screen.display).rstrip()

    def wait_for(self, needle: str, timeout: float) -> bool:
        end = time.time() + timeout
        while time.time() < end:
            self.pump(0.2)
            if needle in self.text():
                return True
            if self.poll() is not None:
                return needle in self.text()
        return False

    def type(self, text: str) -> None:
        for ch in text:
            os.write(self.fd, ch.encode())
            self.pump(0.02)

    def key(self, name: str) -> None:
        os.write(self.fd, KEYS[name].encode())
        self.pump(0.2)

    def poll(self) -> int | None:
        """Exit code if the child has exited, else None."""
        if self.exit_status is None:
            try:
                pid, status = os.waitpid(self.pid, os.WNOHANG)
            except ChildProcessError:
                return -1
            if pid:
                self.exit_status = os.waitstatus_to_exitcode(status)
        return self.exit_status

    def wait_exit(self, timeout: float) -> int | None:
        end = time.time() + timeout
        while time.time() < end and self.poll() is None:
            self.pump(0.2)
        return self.poll()

    def kill(self) -> None:
        if self.poll() is None:
            try:
                os.kill(self.pid, 9)
                os.waitpid(self.pid, 0)
            except (ProcessLookupError, ChildProcessError):
                pass


def main() -> None:
    sep = sys.argv.index("--")
    script = open(sys.argv[1]).read().splitlines()
    term = Term(sys.argv[sep + 1:])
    for line in script:
        op, _, arg = line.partition(" ")
        if op == "wait":
            term.pump(float(arg))
        elif op == "type":
            term.type(arg)
        elif op == "key":
            term.key(arg)
        elif op == "screen":
            term.pump(0.3)
            print("=" * COLS)
            print(term.text())
    term.pump(2)
    status = term.poll()
    print(f"[child {'still running' if status is None else f'exited {status}'}]")
    term.kill()


if __name__ == "__main__":
    main()
