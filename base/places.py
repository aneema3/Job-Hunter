"""Where things live: everything in one folder, Job Hunter, in the person's home folder. An update replaces the program in it, never data."""
import json, os, sys, threading, time
if os.environ.get('JOBHUNTER_HOME'): HOME = os.environ['JOBHUNTER_HOME']
else: HOME = os.path.join(os.path.expanduser('~'), 'Job Hunter')
DATA, LOGS = (os.path.join(HOME, x) for x in ('data', 'logs'))
SHARED, RUN = os.path.join(DATA, 'shared'), os.path.join(DATA, 'run')
LABEL = os.environ.get('JOBHUNTER_LABEL', 'local.jobhunter')
PORT = 4747
_lock = threading.RLock()

def make():
    for d in (HOME, DATA, LOGS, SHARED, RUN): os.makedirs(d, mode=0o700, exist_ok=True)
def patient(f):
    """Windows refuses a file for the instant that something else, such as a virus scanner, has it open."""
    for n in range(40):
        try: return f()
        except PermissionError:
            if os.name != 'nt' or n == 39: raise
            time.sleep(.05)
def swap(a, b): patient(lambda: os.replace(a, b))
def read(path, default=None):
    try:
        with patient(lambda: open(path, encoding='utf-8')) as f: return json.load(f)
    except FileNotFoundError: return default
def write(path, value):
    """Saves in one move, so a crash or power cut can't leave half a file."""
    with _lock:
        with open(os.open(path + '.tmp', os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'w', encoding='utf-8') as f: json.dump(value, f, indent=1, ensure_ascii=False)
        swap(path + '.tmp', path)
def settings(**change):
    p = os.path.join(DATA, 'settings.json')
    with _lock:
        s = read(p, {})
        if change: s.update(change); write(p, s)
        return s
def leaving():
    """True from the moment the person confirmed Uninstall. The extension then removes itself."""
    try: return time.time() - os.path.getmtime(os.path.join(RUN, 'leaving')) < 120
    except OSError: return False
def version():
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'VERSION')) as f: return f.read().strip()
