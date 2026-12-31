"""The Update button. Looks once a day for a newer release on GitHub, and puts it in place only when the person asks.
Only a complete, newer release from our own page is used. setup.py of that release does the rest, and goes back if it doesn't start."""
import hashlib, json, os, re, shutil, stat, subprocess, sys, threading, time, urllib.error, urllib.request, zipfile
from . import places, service
REPO, NAME = 'aneema3/Job-Hunter', 'Job-Hunter.zip'; TEST = os.environ.get('JOBHUNTER_RELEASES') # only the tests set this
LATEST = TEST + '/latest' if TEST else f'https://api.github.com/repos/{REPO}/releases/latest'; FROM = TEST + '/f/' if TEST else f'https://github.com/{REPO}/releases/download/'
ZIP, MOST, FILES = 40_000_000, 200_000_000, 5000
DAMAGED = 'The download was damaged, so nothing was changed. Try again later.'
def box(): return os.path.join(places.HOME, '.update')
def memory(): return os.path.join(places.RUN, 'update.json')
def number(v): return tuple(int(x) for x in v.split('.')) if isinstance(v, str) and re.fullmatch(r'\d{1,5}\.\d{1,5}\.\d{1,5}', v) else None
def safe(url, local=bool(TEST)): return url.startswith('https://') or local and url.startswith(TEST + '/')
class Wrong(Exception): pass
def fetch(url, most):
    r = urllib.request.Request(url, headers={'User-Agent': 'Job-Hunter', 'Accept': 'application/vnd.github+json' if url == LATEST else '*/*'})
    with urllib.request.urlopen(r, timeout=30) as f:
        if not safe(f.geturl()): raise Wrong(DAMAGED)
        b = f.read(most + 1)
        if len(b) > most: raise Wrong(DAMAGED)
        return b
def read(b):
    """The newer version a release page offers, or None."""
    try: r = json.loads(b)
    except ValueError: return None
    t = r.get('tag_name') if isinstance(r, dict) else None; v = t[1:] if isinstance(t, str) and t.startswith('v') else None
    if not number(v) or r.get('draft') or r.get('prerelease') or not isinstance(r.get('assets'), list): return None
    return next((x for x in (fine(dict(version=v, url=a.get('browser_download_url'), size=a.get('size'), digest=a.get('digest'))) for a in r['assets'] if isinstance(a, dict) and a.get('name') == NAME) if x), None)
def fine(n): return n if isinstance(n, dict) and number(n.get('version')) and isinstance(n.get('url'), str) and n['url'].startswith(FROM) and isinstance(n.get('size'), int) and 0 < n['size'] <= ZIP and isinstance(n.get('digest'), str) and re.fullmatch(r'sha256:[0-9a-f]{64}', n['digest']) else None
def unpack(b, into):
    """Every name is checked before anything is written."""
    p = os.path.join(into, NAME)
    with open(p, 'wb') as f: f.write(b)
    with zipfile.ZipFile(p) as z:
        L = z.infolist()
        if len(L) > FILES or sum(i.file_size for i in L) > MOST: raise Wrong(DAMAGED)
        for i in L:
            n = i.orig_filename # as it was written, before Python tidies it
            if re.search(r'[\\:\0]', n) or n.startswith('/') or '..' in n.split('/') or stat.S_ISLNK(i.external_attr >> 16): raise Wrong(DAMAGED)
        z.extractall(into)
    os.remove(p); d = [os.path.join(into, n) for n in os.listdir(into)]
    if len(d) != 1 or not all(os.path.exists(os.path.join(d[0], *n)) for n in (('setup.py',), ('base', 'VERSION'), ('parts',))): raise Wrong(DAMAGED)
    return d[0]
class Update:
    def __init__(self):
        self.lock, self.going = threading.Lock(), False
        try: k = places.read(memory(), {})
        except ValueError: k = {}
        k = k if isinstance(k, dict) else {}; self.know = dict(when=k['when'] if isinstance(k.get('when'), (int, float)) else 0, new=fine(k.get('new')), tried=k.get('tried') if number(k.get('tried')) else None); self.problem = ''
        if self.know['tried'] and number(self.know['tried']) > number(places.version()): self.problem = f"The update to {self.know['tried']} didn’t work. You still have {places.version()}, and nothing was lost."
    def save(self): places.write(memory(), self.know)
    def code(self): return os.path.exists(os.path.join(places.HOME, '.git'))
    def due(self): return not 0 <= time.time() - self.know['when'] < 86400
    def state(self, _=None):
        n = self.know['new']; return dict(new=n['version'] if n and number(n['version']) > number(places.version()) else None, version=places.version(), when=self.know['when'], going=self.going, problem=self.problem, code=self.code())
    def check(self, _=None, quiet=False):
        self.know['when'] = time.time(); before, self.problem = self.problem, ''
        try: self.know['new'] = read(fetch(LATEST, 2_000_000))
        except urllib.error.HTTPError as e:
            if e.code == 404: self.know['new'] = None # nothing published
            else: self.problem = 'GitHub didn’t answer. Try again later.'
        except (OSError, Wrong): self.problem = 'GitHub couldn’t be reached. Check your internet connection.'
        if quiet: self.problem = before # nobody asked, so there is nothing to explain
        self.save(); return self.state()
    def install(self, _=None, wait=False):
        n = self.state()['new']
        with self.lock:
            if self.going or not n or self.code(): return self.state()
            self.going, self.problem = True, ''
        t = threading.Thread(target=self.work, args=(self.know['new'],), daemon=True); t.start(); wait and t.join(); return self.state()
    def work(self, n):
        try:
            shutil.rmtree(box(), ignore_errors=True); os.makedirs(box(), mode=0o700); b = fetch(n['url'], ZIP)
            if len(b) != n['size'] or 'sha256:' + hashlib.sha256(b).hexdigest() != n['digest']: raise Wrong(DAMAGED)
            d = unpack(b, box())
            with open(os.path.join(d, 'base', 'VERSION'), encoding='utf-8') as f:
                if f.read().strip() != n['version']: raise Wrong(DAMAGED)
            self.know['tried'] = n['version']; self.save(); self.launch(d); self.problem = 'The update didn’t finish. Try again, or download the new ZIP and run its START HERE command.' # still here, so it stopped before replacing anything
        except Wrong as e: self.problem = str(e)
        except zipfile.BadZipFile: self.problem = DAMAGED
        except OSError as e: print('update:', type(e).__name__, e, flush=True); self.problem = 'The update couldn’t be downloaded. Check your internet connection and try again.'
        except Exception as e: print('update:', type(e).__name__, flush=True); self.problem = DAMAGED
        finally:
            if self.problem and not self.problem.startswith('The update didn’t'): shutil.rmtree(box(), ignore_errors=True)
            self.going = False
    def launch(self, d):
        """The new release installs itself, as its own program, because it stops this one."""
        env = dict(os.environ, JOBHUNTER_QUIET='1', JOBHUNTER_HOME=places.HOME)
        if not os.environ.get('JOBHUNTER_HOME'): del env['JOBHUNTER_HOME']
        py = service._python() if service.WIN else sys.executable; more = dict(creationflags=0x8 | 0x200) if service.WIN else dict(start_new_session=True)
        with open(os.path.join(places.LOGS, 'update.log'), 'w') as log: subprocess.Popen([py, os.path.join(d, 'setup.py')], cwd=places.LOGS, env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=log, close_fds=True, **more).wait()
    def daily(self):
        time.sleep(20)
        while True:
            if self.due() and not self.going and not self.code(): self.check(quiet=True)
            time.sleep(1800)
def start(routes):
    u = Update(); routes.update({('GET', '/api/update'): u.state, ('POST', '/api/update/check'): u.check, ('POST', '/api/update/install'): u.install}); threading.Thread(target=u.daily, daemon=True).start()
