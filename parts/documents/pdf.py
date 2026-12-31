"""6.2 Makes the PDF with the person's own Chrome or Edge, invisibly, in a throwaway profile. Never touches the browser they have open."""
import copy, importlib.util, os, re, shutil, subprocess, sys, tempfile, time
from base import places
_s = importlib.util.spec_from_file_location(__name__ + '_layout', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'layout.py')); L = importlib.util.module_from_spec(_s); sys.modules[_s.name] = L; _s.loader.exec_module(L)
MARK, WAIT = 'jobhunter-pdf-', 30
class Trouble(Exception):
    """kind: browser (none installed) or print (it didn't make a file)."""
    def __init__(self, message, kind): super().__init__(message); self.kind = kind

def browser():
    if sys.platform == 'darwin': P = [r + f'/Applications/{n}.app/Contents/MacOS/{n}' for n in ('Google Chrome', 'Microsoft Edge', 'Brave Browser', 'Chromium') for r in ('', os.path.expanduser('~'))]
    elif os.name == 'nt': P = [os.path.join(os.environ[v], n) for n in (r'Google\Chrome\Application\chrome.exe', r'Microsoft\Edge\Application\msedge.exe', r'BraveSoftware\Brave-Browser\Application\brave.exe') for v in ('PROGRAMFILES', 'PROGRAMFILES(X86)', 'LOCALAPPDATA') if os.environ.get(v)]
    else: P = [shutil.which(n) or '' for n in ('google-chrome', 'chromium', 'chromium-browser', 'microsoft-edge')]
    return next((p for p in P if p and os.path.isfile(p)), None)
def command(app, folder, page, out): return [app, '--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check', '--use-mock-keychain', '--disable-extensions', '--disable-sync', '--disable-background-networking', '--disable-component-update', '--user-data-dir=' + os.path.join(folder, 'profile'), '--no-pdf-header-footer', '--print-to-pdf=' + out, 'file://' + ('/' if os.name == 'nt' else '') + page.replace('\\', '/')]
def pages(b): return len(re.findall(rb'/Type\s*/Page(?![A-Za-z])', b))
def finished(p):
    try:
        with open(p, 'rb') as f: b = f.read()
    except OSError: return None
    return b if b.startswith(b'%PDF') and b.rstrip().endswith(b'%%EOF') and pages(b) else None
def sweep():
    """Folders of ours that a crash or a busy file left behind earlier."""
    T = tempfile.gettempdir()
    for n in os.listdir(T):
        p = os.path.join(T, n)
        try: n.startswith(MARK) and time.time() - os.path.getmtime(p) > 3600 and shutil.rmtree(p, ignore_errors=True)
        except OSError: pass
def save(page, out):
    """-> how many pages it has. An older file stays until the new one is complete."""
    app = browser()
    if not app: raise Trouble('Making a PDF needs Google Chrome or Microsoft Edge. The Word file works without it.', 'browser')
    sweep(); d = tempfile.mkdtemp(prefix=MARK); p = None
    try:
        src, new = os.path.join(d, 'page.html'), os.path.join(d, 'new.pdf'); b = None
        with open(src, 'w', encoding='utf-8') as f: f.write(page)
        p = subprocess.Popen(command(app, d, src, new), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)); end = time.time() + WAIT
        while time.time() < end and not b:
            over = p.poll() is not None; b = finished(new)
            if over and not b: break
            if not b: time.sleep(.1)
        if not b: raise Trouble('The PDF could not be made this time. Try again.', 'print')
        with open(out + '.tmp', 'wb') as f: f.write(b)
        places.swap(out + '.tmp', out); return pages(b)
    finally:
        if p and p.poll() is None:
            if os.name == 'nt': subprocess.run(['taskkill', '/PID', str(p.pid), '/T', '/F'], capture_output=True, creationflags=0x08000000) # with its helpers, which Windows would leave running
            else: p.terminate()
            try: p.wait(5)
            except subprocess.TimeoutExpired: p.kill(); p.wait(5)
        for _ in range(100 if os.name == 'nt' else 20): # its helpers can take a moment to let go of their files
            shutil.rmtree(d, ignore_errors=True)
            if not os.path.exists(d): break
            time.sleep(.1)

def shorten(r):
    """Takes out the least relevant thing. Lines are in order of relevance, so the last ones go. -> what it said, or None when only the core is left."""
    on = set(r['order']); W, J = r['work'] if 'work' in on else [], r['projects'] if 'projects' in on else []; own = [x for x in r.get('sections') or [] if x['key'] in on]; E = [e for e in W + J + own if len(e['points']) > 1]; old = [e for e in W[1:] if e['points']]
    if E: return max(reversed(E), key=lambda e: len(e['points']))['points'].pop()
    if len(J) > 1: return J.pop()['name']
    if 'extras' in on and r['extras']: return r['extras'].pop()
    if own: x = own[-1]; r['sections'].remove(x); r['order'] = [k for k in r['order'] if k != x['key']]; return x['points'][0] if x['points'] else x['title']
    if old: return old[-1]['points'].pop()
    if len(W) > 1: x = W.pop(); return L.joined(x.get('title'), x.get('org'))
    if 'skills' in on and len(r['skills']) > 1: g = r['skills'].pop(); return f"{g['group']}: {', '.join(g['items'])}"
    return None
def fit(c, r, count):
    """Tighter spacing first, then smaller text, then the least relevant lines. count(blocks, level) -> pages. -> resume, level, left out, pages"""
    most = r.get('pages') or 1
    for level in range(len(L.LEVELS)):
        n = count(L.resume(c, r), level)
        if n <= most: return copy.deepcopy(r), level, [], n
    cuts = [(copy.deepcopy(r), [], n)]
    while True:
        x = copy.deepcopy(cuts[-1][0]); gone = shorten(x)
        if gone is None: break
        cuts.append((x, cuts[-1][1] + [gone], None))
    lo, hi, last = 0, len(cuts) - 1, {0: n} # the fewest lines that have to go
    while lo < hi - 1:
        m = (lo + hi) // 2; last[m] = count(L.resume(c, cuts[m][0]), level)
        if last[m] <= most: hi = m
        else: lo = m
    if hi not in last: last[hi] = count(L.resume(c, cuts[hi][0]), level)
    return cuts[hi][0], level, cuts[hi][1], last[hi]
def make(c, r, out):
    """Fits the resume and saves it. -> resume as it is in the file, level, left out, pages"""
    title = L.filename(c, 'Resume', '').rstrip('.'); d = tempfile.mkdtemp(prefix=MARK); f = os.path.join(d, 'try.pdf')
    try:
        last = ['']
        def count(b, level): last[0] = L.html(b, level, title); return save(last[0], f)
        r, level, gone, n = fit(c, r, count); page = L.html(L.resume(c, r), level, title)
        if last[0] != page: save(page, f) # the last try wasn't the one chosen
        with open(f, 'rb') as x, open(out + '.tmp', 'wb') as y: y.write(x.read())
        places.swap(out + '.tmp', out); return r, level, gone, n
    finally: shutil.rmtree(d, ignore_errors=True)
