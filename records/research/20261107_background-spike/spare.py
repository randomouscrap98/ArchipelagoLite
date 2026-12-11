import ctypes, os, sys, time, msvcrt, faulthandler
faulthandler.enable(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), f'fault-{os.getpid()}.txt'), 'w'))
from multiprocessing.connection import Client
from common import ADDR, log
t_start = time.perf_counter()
import textual.app  # stand-in for loading worlds
time.sleep(3)
log(f"loaded in {time.perf_counter()-t_start:.2f}s, registering")
conn = Client(ADDR, family="AF_PIPE")
conn.send(("ready", os.getpid()))
_, client_pid, cwd, argv, env, t0 = conn.recv()
conn.send(os.getpid())
k = ctypes.WinDLL("kernel32", use_last_error=True)
for fd in (0, 1, 2):  # before detaching: their handles belong to the hidden console
    try: os.close(fd)
    except OSError: pass
k.FreeConsole()
ok = k.AttachConsole(client_pid); log("attach", ok, ctypes.get_last_error())
if not ok:
    sys.exit(99)
sys.stdin = sys.__stdin__ = open("CONIN$", "r")  # lowest free fds: 0, 1, then dup -> 2
sys.stdout = sys.__stdout__ = open("CONOUT$", "w", buffering=1)
err = os.dup(sys.stdout.fileno())
sys.stderr = sys.__stderr__ = open(err, "w", buffering=1)
log("fds", sys.stdin.fileno(), sys.stdout.fileno(), err)
k.SetStdHandle.argtypes = [ctypes.c_uint32, ctypes.c_void_p]
for std, f in ((-10, sys.stdin), (-11, sys.stdout), (-12, sys.stderr)):
    k.SetStdHandle(std & 0xFFFFFFFF, msvcrt.get_osfhandle(f.fileno()))
os.chdir(cwd); os.environ.clear(); os.environ.update(env); sys.argv = argv
handoff = time.time() - t0
log(f"attached to {client_pid}, handoff {handoff:.3f}s")
from textual.app import App
from textual.widgets import Header, Footer, Input, Log, Static
class Spike(App):
    BINDINGS = [("escape", "done", "Quit (exit 7)")]
    def compose(self):
        yield Header()
        yield Static(f"spare pid {os.getpid()} attached to client {client_pid}; handoff {handoff*1000:.0f}ms\n"
                     f"argv {argv}  cwd {cwd}  WT_SESSION={'WT_SESSION' in os.environ}", id="info")
        yield Input(placeholder="type here")
        yield Log()
        yield Footer()
    def on_mount(self):
        self.query_one(Log).write_line(f"size {self.size}")
    def on_resize(self, e):
        self.query_one(Log).write_line(f"resize {e.size}")
    def on_key(self, e):
        self.query_one(Log).write_line(f"key {e.key!r}")
    def on_input_changed(self, e):
        self.query_one("#info", Static).update(f"input: {e.value}")
    def action_done(self):
        self.exit(7)
code = Spike().run()
print(f"spare: app exited ({code}), output after the app works")
log("exiting", code)
sys.exit(code or 0)
