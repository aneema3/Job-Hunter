"""The Update button: only a newer, complete and genuine release is ever put in place. Run: python3 tests/test_update.py"""
import hashlib, http.server, io, json, os, shutil, stat, subprocess, sys, tempfile, threading, time, unittest, zipfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); T = tempfile.mkdtemp(prefix='job hunter update '); os.environ['JOBHUNTER_HOME'] = T + '/home'; sys.path.insert(0, ROOT); sys.dont_write_bytecode = True
WEB = {}; ASKED = []
class Site(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        ASKED.append((self.path, dict(self.headers))); code, body = WEB.get(self.path, (404, b'{}')); self.send_response(code)
        if code == 302: self.send_header('Location', body.decode()); body = b''
        self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)
    def log_message(self, *a): pass
site = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Site); threading.Thread(target=site.serve_forever, daemon=True).start(); BASE = f'http://127.0.0.1:{site.server_address[1]}'; os.environ['JOBHUNTER_RELEASES'] = BASE
from base import places, update as U
GOOD = {'setup.py': 'print(1)', 'base/VERSION': '99.0.0\n', 'parts/x/part.py': '', 'START HERE.html': 'x'}
def pack(files=GOOD, top='Job-Hunter/', extra=()):
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w') as z:
        for n, t in files.items(): z.writestr(top + n, t)
        for i, t in extra: z.writestr(i, t)
    return b.getvalue()
def release(tag='v99.0.0', body=None, **more):
    body = pack() if body is None else body; WEB['/f/Job-Hunter.zip'] = (200, body); a = dict(name='Job-Hunter.zip', browser_download_url=BASE + '/f/Job-Hunter.zip', size=len(body), digest='sha256:' + hashlib.sha256(body).hexdigest(), **{}); a.update(more.pop('asset', {}))
    WEB['/latest'] = (200, json.dumps({'tag_name': tag, 'draft': False, 'prerelease': False, 'assets': [a], **more}).encode())
class Checks(unittest.TestCase):
    def setUp(self):
        WEB.clear(); ASKED.clear(); shutil.rmtree(places.HOME, ignore_errors=True); places.make(); os.makedirs(places.HOME + '/base'); os.makedirs(places.HOME + '/parts')
        for n in ('setup.py', 'base/VERSION'): open(f'{places.HOME}/{n}', 'w').write('0.0.1')
        self.u = U.Update(); self.ran = []; self.u.launch = lambda d: self.ran.append(d)
    def go(self): self.u.check(); self.u.install(wait=True); return self.u.state()
    def stays(self, why):
        s = self.go(); self.assertEqual(self.ran, []); self.assertIn(why, s['problem']); self.assertFalse(s['going']); self.assertFalse(os.path.exists(U.box())); return s
    def test_newer(self):
        release(); s = self.u.check(); self.assertEqual((s['new'], s['problem']), ('99.0.0', '')); s = self.go(); self.assertEqual(len(self.ran), 1); self.assertTrue(os.path.exists(self.ran[0] + '/setup.py')); self.assertEqual(open(self.ran[0] + '/base/VERSION').read().strip(), '99.0.0')
    def test_nothing_personal_is_sent(self):
        release(); self.u.check(); p, h = ASKED[0]; self.assertEqual(p, '/latest'); self.assertEqual({k.lower() for k in h} - {'host', 'accept', 'accept-encoding', 'connection', 'user-agent'}, set()); self.assertEqual(h['User-Agent'], 'Job-Hunter')
    def test_same_older_or_strange_versions_are_no_update(self):
        for t in ('v' + places.version(), 'v0.0.1', 'v0.9', 'latest', 'v99.0.0-beta', '', None, 5, 'v99.0.0/../..'): release(t); self.assertIsNone(self.u.check()['new'], t)
        for k in ('draft', 'prerelease'): release(**{k: True}); self.assertIsNone(self.u.check()['new'], k)
    def test_nothing_published_yet_is_not_a_problem(self): s = self.u.check(); self.assertEqual((s['new'], s['problem']), (None, ''))
    def test_ten_is_more_than_nine(self): self.assertTrue(U.number('0.10.0') > U.number('0.9.9')); self.assertIsNone(U.number('1.2')); self.assertIsNone(U.number('1.2.3.4'))
    def test_garbage_from_the_site(self):
        for b in (b'', b'<html>', b'[]', b'{}', b'null', b'{"tag_name":"v99.0.0"}', b'{"tag_name":"v99.0.0","assets":[null,{}]}'): WEB['/latest'] = (200, b); self.assertIsNone(self.u.check()['new'], b)
        WEB['/latest'] = (500, b''); s = self.u.check(); self.assertIsNone(s['new']); self.assertTrue(s['problem'])
    def test_a_known_update_survives_a_failed_check(self): release(); self.u.check(); WEB['/latest'] = (500, b''); self.assertEqual(self.u.check()['new'], '99.0.0'); self.assertEqual(U.Update().state()['new'], '99.0.0')
    def test_only_from_our_own_release_page(self):
        for u in ('https://evil.example/Job-Hunter.zip', BASE + '.evil.example/x', 'file:///etc/passwd', None): release(asset=dict(browser_download_url=u)); self.assertIsNone(self.u.check()['new'], u)
    def test_redirect_off_https(self): self.assertFalse(U.safe('http://objects.example/x', local=False)); self.assertFalse(U.safe('ftp://x', local=False)); self.assertTrue(U.safe('https://objects.example/x', local=False))
    def test_wrong_or_missing_fingerprint(self):
        release(asset=dict(digest='sha256:' + '0' * 64)); self.stays('damaged')
        for d in (None, '', 'md5:1'): release(asset=dict(digest=d)); self.assertIsNone(self.u.check()['new'])
    def test_wrong_size(self): release(asset=dict(size=5)); self.stays('damaged'); release(asset=dict(size=10 ** 12)); self.assertIsNone(self.u.check()['new'])
    def test_not_a_zip(self): release(body=b'hello'); self.stays('damaged')
    def test_paths_that_leave_the_folder(self):
        for n in ('../evil.py', '/tmp/evil.py', 'Job-Hunter/../../evil.py', 'C:/evil.py', 'Job-Hunter\\..\\..\\evil.py', 'Job-Hunter/a:b'): release(body=pack(extra=[(n, 'x')])); self.stays('damaged')
        i = zipfile.ZipInfo('Job-Hunter/link'); i.external_attr = (stat.S_IFLNK | 0o777) << 16; release(body=pack(extra=[(i, '/etc')])); self.stays('damaged')
        self.assertFalse(os.path.exists(T + '/evil.py') or os.path.exists('/tmp/evil.py'))
    def test_too_big_when_unpacked(self):
        old, U.MOST = U.MOST, 1000
        try: release(body=pack({**GOOD, 'big': 'x' * 5000})); self.stays('damaged')
        finally: U.MOST = old
    def test_not_job_hunter_or_another_version_inside(self):
        release(body=pack({'a.txt': 'x'})); self.stays('damaged'); release(body=pack({**GOOD, 'base/VERSION': '98.0.0'})); self.stays('damaged')
    def test_source_folder_is_left_alone(self): os.mkdir(places.HOME + '/.git'); release(); s = self.u.check(); self.assertTrue(s['code']); self.u.install(wait=True); self.assertEqual(self.ran, [])
    def test_twice_at_once_runs_once(self):
        release(); self.u.check(); done = threading.Event(); self.u.launch = lambda d: (self.ran.append(d), done.wait(5)); a = threading.Thread(target=self.u.install, kwargs=dict(wait=True)); a.start(); time.sleep(.5); self.assertTrue(self.u.state()['going']); self.u.install(wait=True); done.set(); a.join(); self.assertEqual(len(self.ran), 1)
    def test_says_when_the_last_update_did_not_work(self): release(); self.go(); u = U.Update(); s = u.state(); self.assertIn('99.0.0', s['problem']); self.assertIn(places.version(), s['problem']); self.assertEqual(s['new'], '99.0.0')
    def test_damaged_memory(self):
        for t in ('', '[]', '{"new":5}', '{"new":{"version":"9.9.9"}}'): open(U.memory(), 'w').write(t); self.assertIsNone(U.Update().state()['new'])
    def test_once_a_day(self): self.assertTrue(self.u.due()); self.u.check(); self.assertFalse(self.u.due()); self.u.know['when'] -= 90000; self.assertTrue(self.u.due())
    def test_no_internet(self):
        old, U.LATEST = U.LATEST, 'http://127.0.0.1:9/latest'
        try: s = self.u.check(); self.assertIsNone(s['new']); self.assertIn('internet', s['problem']); self.assertFalse(self.u.due(), 'not asked again at once')
        finally: U.LATEST = old
@unittest.skipUnless(sys.platform == 'darwin' or os.name == 'nt', 'needs Mac or Windows')
class Real(unittest.TestCase):
    """A real installed copy updates itself, over the network, and keeps its data."""
    def test_whole_way(self):
        import http.client, re
        H, L = T + '/real home', f'local.jobhunter.update{os.getpid()}'; env = dict(os.environ, JOBHUNTER_HOME=H, JOBHUNTER_LABEL=L, JOBHUNTER_QUIET='1', JOBHUNTER_RELEASES=BASE)
        skip = lambda d, N: {'.git', '__pycache__', 'tests'} | ({'data', 'logs'} if d == ROOT else set()); src = T + '/src'; shutil.copytree(ROOT, src, ignore=skip); now = open(ROOT + '/base/VERSION').read().strip()
        def req(m, p, b=None, **h): port = json.load(open(H + '/data/settings.json'))['port']; c = http.client.HTTPConnection('127.0.0.1', port, timeout=5); c.request(m, p, b and json.dumps(b), {'Host': f'localhost:{port}', **h}); r = c.getresponse(); return r.read().decode()
        key = lambda: {'X-Job-Hunter': re.search(r'name="token" content="([^"]+)"', req('GET', '/')).group(1)}
        def until(f, s=60):
            for _ in range(s * 5):
                try:
                    if f(): return True
                except (OSError, http.client.HTTPException, ValueError, AttributeError): pass
                time.sleep(.2)
            return False
        def offer(v, change=lambda d: None):
            d = T + '/next'; shutil.rmtree(d, ignore_errors=True); shutil.copytree(ROOT, d + '/Job-Hunter', ignore=skip); open(d + '/Job-Hunter/base/VERSION', 'w').write(v); change(d + '/Job-Hunter'); b = io.BytesIO()
            with zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED) as z:
                for a, _, F in os.walk(d):
                    for f in F: z.write(os.path.join(a, f), os.path.relpath(os.path.join(a, f), d))
            release('v' + v, b.getvalue())
        try:
            r = subprocess.run([sys.executable, src + '/setup.py'], env=env, capture_output=True, text=True, timeout=90); self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            json.dump({'name': 'Sam'}, open(H + '/data/shared/mine.json', 'w')); offer('99.1.0', lambda d: open(d + '/parts/new.txt', 'w').write('x'))
            self.assertEqual(json.loads(req('POST', '/api/update/check', {}, **key()))['new'], '99.1.0'); req('POST', '/api/update/install', {}, **key())
            self.assertTrue(until(lambda: '99.1.0' in req('GET', '/ping')), 'the new version runs'); self.assertTrue(os.path.exists(H + '/parts/new.txt')); self.assertEqual(json.load(open(H + '/data/shared/mine.json')), {'name': 'Sam'}); self.assertTrue(until(lambda: not {'.new', '.old', '.update'} & set(os.listdir(H)))); s = json.loads(req('GET', '/api/update', **key())); self.assertEqual((s['new'], s['problem']), (None, ''))
            offer('99.2.0', lambda d: open(d + '/run.py', 'w').write('raise SystemExit("broken on purpose")')); req('POST', '/api/update/check', {}, **key()); req('POST', '/api/update/install', {}, **key()) # one that can't start: the old one comes back
            self.assertTrue(until(lambda: '99.2.0' == open(H + '/base/VERSION').read(), 30), 'it was tried'); self.assertTrue(until(lambda: '99.1.0' in req('GET', '/ping'), 120), 'the version that worked is back'); s = json.loads(req('GET', '/api/update', **key())); self.assertIn('99.2.0', s['problem']); self.assertEqual(json.load(open(H + '/data/shared/mine.json')), {'name': 'Sam'})
        finally: subprocess.run([sys.executable, '-c', 'from base import service; service.remove()'], cwd=ROOT, env=env, capture_output=True)
class Patience(unittest.TestCase):
    def test_a_file_that_is_busy_for_a_moment(self):
        n, real = [0], os.name
        def f():
            n[0] += 1
            if n[0] < 4: raise PermissionError
            return 'ok'
        with self.assertRaises(PermissionError) if real != 'nt' else self.subTest(): self.assertEqual(places.patient(f), 'ok')
        class Win: name = 'nt'
        old, places.os = places.os, Win
        try: n[0] = 0; self.assertEqual(places.patient(f), 'ok'); self.assertRaises(PermissionError, places.patient, lambda: (_ for _ in ()).throw(PermissionError()))
        finally: places.os = old
if __name__ == '__main__':
    try: unittest.main(warnings='ignore')
    finally: os.chdir(ROOT); shutil.rmtree(T, ignore_errors=True)
