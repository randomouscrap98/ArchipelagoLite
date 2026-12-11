import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, r"C:\ArchipelagoLite\new\ArchipelagoLite\app")
ADDR = r"\\.\pipe\aplite-spike"
LOG = os.path.join(HERE, "spike.log")
def log(*a):
    with open(LOG, "a") as f:
        print(f"{time.strftime('%H:%M:%S')} [{os.getpid()} {os.path.basename(sys.argv[0])}]", *a, file=f)
