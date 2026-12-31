"""Installs a throwaway copy beside any real one, and checks it the way a person would use it. Run: python3 tests/test_base.py"""
import warnings; warnings.simplefilter('ignore')
import http.client, json, os, re, socket, shutil, signal, subprocess, sys, tempfile, time, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); T = tempfile.mkdtemp(prefix="job hunter's test "); LABEL = f'local.jobhunter.test{os.getpid()}'
ENV = dict(os.environ, JOBHUNTER_HOME=T + '/home', JOBHUNTER_LABEL=LABEL, JOBHUNTER_QUIET='1'); PLIST = os.path.expanduser(f'~/Library/LaunchAgents/{LABEL}.plist'); SRC = T + '/source'
def source(): # an install takes the download in, so each one needs a new download
    shutil.rmtree(SRC, ignore_errors=True); shutil.copytree(T + '/pristine', SRC)
def install(new=True):
    if new: source()
    return subprocess.run(['sh', SRC + '/install.sh'], env=ENV, capture_output=True, text=True, timeout=60)
def data(n): return json.load(open(f'{T}/home/data/{n}.json'))
def req(method, path, body=None, **h):
    port = data('settings')['port']; c = http.client.HTTPConnection('127.0.0.1', port, timeout=10); c.request(method, path, body and json.dumps(body), {'Host': f'localhost:{port}', **{k.replace('_', '-'): v for k, v in h.items()}}); r = c.getresponse(); return r.status, r.read().decode()
def token(): return re.search(r'name="token" content="([^"]+)"', req('GET', '/')[1]).group(1)
def wait(f, s=25):
    for _ in range(s * 5):
        try:
            if f(): return True
        except OSError: pass
        time.sleep(.2)
    return False
@unittest.skipUnless(sys.platform == 'darwin', 'Mac only')
class Base(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        P = T + '/pristine'; shutil.copytree(ROOT, P, ignore=lambda d, N: {'.git', '__pycache__'} | ({'data', 'logs', 'dist'} if d == ROOT else set())); os.mkdir(P + '/parts/good'); os.mkdir(P + '/parts/broken')
        open(P + '/parts/good/part.py', 'w').write("def start(p):\n p.route('POST','echo',lambda b: b)\n p.write('thing',{'a':1})\n p.command('hi','Hi','Says hi','echo hi','echo hi')\n p.step(99,'Good',lambda: dict(done=True))\n")
        open(P + '/parts/broken/part.py', 'w').write("def start(p): raise ValueError('broken on purpose')\n")
        c.first = install()
    @classmethod
    def tearDownClass(c): subprocess.run(['launchctl', 'bootout', f'gui/{os.getuid()}/{LABEL}'], capture_output=True); os.path.exists(PLIST) and os.remove(PLIST); shutil.rmtree(T, ignore_errors=True)
    def test_1_install(self): self.assertEqual(self.first.returncode, 0, self.first.stderr + self.first.stdout); self.assertIn('Ready at', self.first.stdout); self.assertIn('id="steps"', req('GET', '/')[1]); self.assertTrue(os.path.exists(PLIST))
    def test_2_parts_are_separate(self):
        s = json.loads(req('GET', '/api/status', X_Job_Hunter=token())[1]); self.assertEqual(s['parts']['good'], 'ok'); self.assertIn('broken on purpose', s['parts']['broken'])
        self.assertEqual(req('POST', '/api/good/echo', {'x': 1}, X_Job_Hunter=token())[1], '{"x": 1}'); self.assertEqual(data('shared/thing'), {'a': 1})
    def test_3_only_this_page_gets_in(self):
        k = token(); port = data('settings')['port']
        self.assertEqual(req('POST', '/api/run', {'name': 'good-hi'})[0], 403); self.assertEqual(req('GET', '/api/status')[0], 403)
        self.assertEqual(req('GET', '/', Host=f'evil.example:{port}')[0], 403); self.assertEqual(req('POST', '/api/run', {'name': 'good-hi'}, X_Job_Hunter=k, Origin='https://evil.example')[0], 403)
        self.assertEqual(req('GET', '/web/../../setup.py')[0], 404); self.assertEqual(req('GET', '/web/../server.py')[0], 404); self.assertEqual(req('POST', '/api/run', {'name': 'rm -rf x'}, X_Job_Hunter=k)[0], 500)
        out = subprocess.run(['lsof', '-nP', '-a', '-p', str(data('run/server')['pid']), '-iTCP', '-sTCP:LISTEN'], capture_output=True, text=True).stdout; self.assertIn('127.0.0.1:', out); self.assertNotIn('*:', out)
        self.assertEqual(os.stat(T + '/home/data').st_mode & 0o77, 0); self.assertEqual(os.stat(T + '/home/data/settings.json').st_mode & 0o77, 0)
    def test_3b_start_here_can_only_ask_if_we_are_here(self):
        port = data('settings')['port']; c = http.client.HTTPConnection('127.0.0.1', port); c.request('GET', '/ping', headers={'Host': f'localhost:{port}', 'Origin': 'null'}); r = c.getresponse(); self.assertEqual((r.status, r.headers['Access-Control-Allow-Origin']), (200, 'null'))
        self.assertEqual(req('GET', '/', Origin='null')[0], 403); self.assertEqual(req('GET', '/api/status', Origin='null', X_Job_Hunter=token())[0], 403); self.assertEqual(req('GET', '/ping', Origin='https://evil.example')[0], 403); self.assertEqual(req('GET', '/ping', Origin='null', Host='evil.example')[0], 403)
        self.assertIn(f'name="version" content="{open(ROOT + "/base/VERSION").read().strip()}"', open(ROOT + '/START HERE.html').read(), 'START HERE and VERSION must match')
    def test_3c_steps(self): s = json.loads(req('GET', '/api/status', X_Job_Hunter=token())[1])['steps']; self.assertEqual([(x['title'], x['done']) for x in s], [('Connect your AI', False), ('Your profile', False), ('Job hunt', False), ('Add the extension', False), ('Good', True)])
    def test_4_docs(self):
        for p, w in (('/setup', 'Set up Job Hunter'), ('/privacy', 'What is stored')): self.assertIn(w, req('GET', p)[1]); self.assertNotIn('**', req('GET', p)[1])
    def test_4b_both_addresses_of_this_computer(self):
        import urllib.request; port = data('settings')['port']
        for h in ('127.0.0.1', '[::1]'): self.assertEqual(json.load(urllib.request.urlopen(urllib.request.Request(f'http://{h}:{port}/ping', headers={'Host': f'localhost:{port}'}), timeout=5))['app'], 'job-hunter')
        c = http.client.HTTPConnection('::1', port, timeout=5); c.request('GET', '/', headers={'Host': 'evil.example'}); self.assertEqual(c.getresponse().status, 403)
    def test_5_comes_back_after_a_crash(self):
        a = data('run/server')['pid']; os.kill(a, signal.SIGKILL); self.assertTrue(wait(lambda: data('run/server')['pid'] != a and req('GET', '/ping')[0] == 200))
    def test_5b_moves_when_its_address_is_taken(self):
        port = data('settings')['port']; d = f'gui/{os.getuid()}'; subprocess.run(['launchctl', 'bootout', f'{d}/{LABEL}']); wait(lambda: subprocess.run(['launchctl', 'print', f'{d}/{LABEL}'], capture_output=True).returncode)
        with socket.socket() as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try: s.bind(('127.0.0.1', port)); s.listen()
            except OSError: pass
            subprocess.run(['launchctl', 'bootstrap', d, PLIST], check=True); self.assertTrue(wait(lambda: data('settings')['port'] != port and req('GET', '/ping')[0] == 200))
        two = subprocess.run([sys.executable, T + '/home/run.py'], env=ENV, capture_output=True, text=True, timeout=10); self.assertIn('already running', two.stderr)
    def test_6_switch(self):
        a = data('run/server')['pid']; k = token(); req('POST', '/api/autostart', {'on': False}, X_Job_Hunter=k); self.assertFalse(os.path.exists(PLIST)); self.assertEqual(req('GET', '/ping')[0], 200)
        self.assertEqual(install().returncode, 0); self.assertFalse(os.path.exists(PLIST), 'an update must not switch it back on'); req('POST', '/api/autostart', {'on': True}, X_Job_Hunter=token()); self.assertTrue(os.path.exists(PLIST)); self.assertNotEqual(a, data('run/server')['pid'])
    def test_7_update_keeps_data(self):
        json.dump({'name': 'Sam'}, open(T + '/home/data/shared/profile.json', 'w')); open(T + '/pristine/base/VERSION', 'w').write('9.9.9'); port = data('settings')['port']; r = install()
        self.assertIn('Updating', r.stdout); self.assertEqual(data('shared/profile'), {'name': 'Sam'}); self.assertIn('9.9.9', req('GET', '/ping')[1]); self.assertEqual(port, data('settings')['port'])
    def test_8_starts_at_login(self):
        d = f'gui/{os.getuid()}'; subprocess.run(['launchctl', 'bootout', f'{d}/{LABEL}']); self.assertTrue(wait(lambda: subprocess.run(['launchctl', 'print', f'{d}/{LABEL}'], capture_output=True).returncode)); subprocess.run(['launchctl', 'bootstrap', d, PLIST], check=True); self.assertTrue(wait(lambda: req('GET', '/ping')[0] == 200))
    def test_1b_one_folder(self):
        self.assertFalse(os.path.exists(SRC), 'no second copy is left'); H = T + '/home'; self.assertEqual([n for n in ('START HERE.html', 'install.sh', 'parts/autofill/extension/manifest.json', 'data', 'logs') if not os.path.exists(f'{H}/{n}')], []); self.assertEqual([n for n in os.listdir(H) if n in ('.new', '.old', 'tests')], [])
        self.assertIn(H + '/run.py', open(PLIST).read().replace('&#39;', "'").replace('&apos;', "'"))
    def test_7b_a_removed_file_goes_and_running_it_there_works(self):
        open(T + '/home/parts/old.txt', 'w').write('x'); self.assertEqual(install().returncode, 0); self.assertFalse(os.path.exists(T + '/home/parts/old.txt'))
        r = subprocess.run(['sh', T + '/home/install.sh'], env=ENV, capture_output=True, text=True, timeout=60); self.assertEqual(r.returncode, 0, r.stderr); self.assertTrue(os.path.exists(T + '/home/base/VERSION')); self.assertEqual(data('shared/profile'), {'name': 'Sam'})
    def test_7c_what_isnt_ours_stays(self):
        source(); open(SRC + '/my essay.txt', 'w').write('mine'); self.assertEqual(install(False).returncode, 0); self.assertEqual(open(SRC + '/my essay.txt').read(), 'mine')
        os.mkdir(T + '/home/.git'); r = install(); self.assertNotEqual(r.returncode, 0); self.assertIn('source code', r.stderr); self.assertEqual(req('GET', '/ping')[0], 200); os.rmdir(T + '/home/.git')
        other = T + '/other'; os.makedirs(other); open(other + '/photo.jpg', 'w').write('mine'); r = subprocess.run(['sh', SRC + '/install.sh'], env={**ENV, 'JOBHUNTER_HOME': other, 'JOBHUNTER_LABEL': LABEL + 'x'}, capture_output=True, text=True, timeout=60); self.assertIn('already another folder', r.stderr); self.assertEqual(os.listdir(other), ['photo.jpg'])
    def test_9_uninstall(self):
        H = T + '/home'; run = lambda a: subprocess.run([sys.executable, H + '/setup.py', 'uninstall'], input=a, env=ENV, capture_output=True, text=True, timeout=60)
        for a in ('', '\n', 'DELETE\n', 'no\nUNINSTALL\n'): self.assertIn('Nothing was removed', run(a).stdout); self.assertEqual(req('GET', '/ping')[0], 200); self.assertTrue(os.path.exists(PLIST)); self.assertFalse(json.loads(req('GET', '/api/ran?name=uninstall', X_Job_Hunter=token())[1])['leaving']) # anything but UNINSTALL cancels
        os.makedirs(T + '/Resumes/Acme'); open(T + '/Resumes/Acme/Sam Resume.pdf', 'w').write('mine'); keep = lambda p: json.dump({**data('settings'), 'saved': p}, open(H + '/data/settings.json.x', 'w')) or os.replace(H + '/data/settings.json.x', H + '/data/settings.json'); keep(T + '/Resumes')
        git = lambda *a: subprocess.run(['git', '-C', H, '-c', 'user.name=Sam', '-c', 'user.email=sam@example.com', '-c', 'commit.gpgsign=false', *a], check=True, capture_output=True)
        stays = lambda a, *why: (lambda out: ([self.assertIn(w, out) for w in why], self.assertIn('Nothing was removed', out), self.assertEqual(req('GET', '/ping')[0], 200), self.assertTrue(os.path.exists(H + '/setup.py')), self.assertTrue(os.path.exists(H + '/data'))))(run(a).stdout)
        gone = lambda out: (self.assertIn('Job Hunter was removed.', out), self.assertFalse(os.path.exists(H)), self.assertFalse(os.path.exists(PLIST)), self.assertRaises(OSError, lambda: req('GET', '/ping')))
        os.mkdir(H + '/.git'); stays('UNINSTALL\n', 'could not be checked'); os.rmdir(H + '/.git') # work that may exist nowhere else needs a second yes
        shutil.copy(ROOT + '/.gitignore', H); git('init', '-q', '-b', 'main'); git('add', '-A'); git('commit', '-qm', 'one'); stays('UNINSTALL\n', 'commits that are not pushed'); stays('UNINSTALL\nUNINSTALL\n', 'not pushed'); stays('UNINSTALL\nyes\n', 'not pushed')
        subprocess.run(['git', 'init', '-q', '--bare', T + '/remote.git'], check=True); git('remote', 'add', 'origin', T + '/remote.git'); git('push', '-q', 'origin', 'main'); open(H + '/new.txt', 'w').write('x'); stays('UNINSTALL\n', 'not committed'); git('add', '-A'); git('stash'); stays('UNINSTALL\n', 'stashed changes')
        gone(run('UNINSTALL\nDELETE CODE\n').stdout) # and with that yes, it all goes
        self.assertEqual(install().returncode, 0); shutil.copy(ROOT + '/.gitignore', H); git('init', '-q', '-b', 'main'); git('add', '-A'); git('commit', '-qm', 'two'); git('remote', 'add', 'origin', T + '/remote.git'); git('push', '-qf', 'origin', 'main'); out = run('UNINSTALL\n').stdout; self.assertNotIn('DELETE CODE', out); gone(out) # everything is on the remote: one yes deletes the code too
        self.assertEqual(install().returncode, 0); keep(T + '/Resumes'); out = run('UNINSTALL\n').stdout; self.assertFalse(os.path.exists(H)); self.assertFalse(os.path.exists(PLIST)); self.assertEqual(open(T + '/Resumes/Acme/Sam Resume.pdf').read(), 'mine'); self.assertIn(T + '/Resumes', out); self.assertIn('chrome://extensions', out)
        self.assertEqual(install().returncode, 0); os.makedirs(H + '/mine/deep'); open(H + '/mine/deep/r.pdf', 'w').write('mine'); keep(H + '/mine/deep'); run('UNINSTALL\n'); self.assertEqual(os.listdir(H), ['mine']); self.assertEqual(open(H + '/mine/deep/r.pdf').read(), 'mine') # even resumes in the wrong place are never lost
if __name__ == '__main__': unittest.main(warnings='ignore')
