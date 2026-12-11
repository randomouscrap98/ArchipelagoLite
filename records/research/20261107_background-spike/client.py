import ctypes, os, subprocess, sys, time
from multiprocessing.connection import Client
from common import ADDR, HERE, log
t0 = time.time()
k = ctypes.WinDLL("kernel32", use_last_error=True)
if sys.argv[1:] == ["--quit"]:
    try:
        c = Client(ADDR, family="AF_PIPE"); c.send(("quit",)); print(c.recv())
    except OSError: print("not running")
    sys.exit()
try:
    conn = Client(ADDR, family="AF_PIPE")
except OSError:
    print("no manager: starting one (this open waits for the load)")
    DETACHED, NEWGROUP, BREAKAWAY = 0x8, 0x200, 0x01000000
    try:
        subprocess.Popen([sys.executable, os.path.join(HERE, "manager.py")], creationflags=DETACHED | NEWGROUP | BREAKAWAY, close_fds=True)
    except OSError as e:
        print("breakaway refused:", e)
        subprocess.Popen([sys.executable, os.path.join(HERE, "manager.py")], creationflags=DETACHED | NEWGROUP, close_fds=True)
    for _ in range(100):
        time.sleep(0.1)
        try: conn = Client(ADDR, family="AF_PIPE"); break
        except OSError: pass
k.SetConsoleCtrlHandler(None, True)  # the spare owns Ctrl+C now
conn.send(("want", os.getpid(), os.getcwd(), sys.argv, dict(os.environ), t0))
spare_pid = conn.recv()
log("handed to spare", spare_pid)
h = k.OpenProcess(0x00100000 | 0x1000, False, spare_pid)  # SYNCHRONIZE | QUERY_LIMITED
k.WaitForSingleObject(h, 0xFFFFFFFF)
code = ctypes.c_ulong()
k.GetExitCodeProcess(h, ctypes.byref(code))
log("spare exited", code.value)
sys.exit(code.value)
