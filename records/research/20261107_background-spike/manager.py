import subprocess, sys, os, threading
from multiprocessing.connection import Listener
from common import ADDR, HERE, log
spare = None  # connection of the ready spare
spare_proc = None
lock = threading.Condition()
def start_spare():
    global spare_proc
    spare_proc = subprocess.Popen([sys.executable, os.path.join(HERE, "spare.py")],
                                  creationflags=subprocess.CREATE_NO_WINDOW)
    log("started spare", spare_proc.pid)
def main():
    global spare
    listener = Listener(ADDR, family="AF_PIPE")
    log("listening")
    start_spare()
    while True:
        conn = listener.accept()
        msg = conn.recv()
        log("got", msg)
        if msg[0] == "ready":
            spare = conn
        elif msg[0] == "want":
            if spare is None:
                # wait for the loading spare to register (accept on another connection)
                while spare is None:
                    c2 = listener.accept(); m2 = c2.recv(); log("got (waiting)", m2)
                    if m2[0] == "ready": spare = c2
            s, spare = spare, None
            s.send(msg)  # client pid, cwd, argv, env, t0
            pid = s.recv()  # spare acks with its pid
            conn.send(pid)
            start_spare()
        elif msg[0] == "quit":
            log("quitting")
            if spare_proc: spare_proc.kill()
            conn.send("bye")
            os._exit(0)
main()
