"""The dashboard: what was applied to, how far each application got, and the weekly goal. Run: python3 tests/test_dashboard.py"""
import warnings; warnings.simplefilter('ignore')
import importlib.util, json, os, shutil, subprocess, sys, tempfile, threading, time, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from base import places, server
T = tempfile.mkdtemp(prefix='jh dash '); places.HOME, places.DATA, places.LOGS, places.SHARED, places.RUN = T, T + '/data', T + '/logs', T + '/data/shared', T + '/data/run'; places.make()
def tearDownModule(): shutil.rmtree(T, ignore_errors=True)
def load(n):
    f = f'{ROOT}/parts/{n}/part.py'; s = importlib.util.spec_from_file_location('t_' + n, f, submodule_search_locations=[os.path.dirname(f)]); m = importlib.util.module_from_spec(s); sys.modules[s.name] = m; s.loader.exec_module(m); return m
A, D = load('autofill'), load('dashboard'); JOB = dict(id='greenhouse:acme:1', kind='greenhouse', board='acme', company='Acme', title='Web Intern', url='https://job-boards.greenhouse.io/acme/jobs/1'); TWO = {**JOB, 'id': 'workday:zen:2', 'kind': 'workday', 'company': 'Zen', 'title': 'Data Intern', 'url': 'https://zen.wd5.myworkdayjobs.com/x/2'}
def do(path, body=None): return server.ROUTES[('POST' if body is not None else 'GET', '/api/dashboard/' + path)](body or {})
def shared(n, d=None): return places.read(f'{places.SHARED}/{n}.json', d)
class Dashboard(unittest.TestCase):
    def setUp(self):
        for d in (places.DATA,): shutil.rmtree(d); places.make()
        server.ROUTES.clear(); server.OFFERS.clear(); server.STEPS.clear(); places.write(places.SHARED + '/jobs.json', [JOB, TWO]); A.start(server.Part('autofill')); D.start(server.Part('dashboard'))
    def rows(self): return {x['id']: x for x in do('state')['applied']}
    def test_nothing_yet(self): s = do('state'); self.assertEqual((s['applied'], s['same'], s['goal'], s['name']), ([], {}, 5, ''))
    def test_marking_a_job_and_taking_it_back(self):
        do('applied', dict(id=TWO['id'], on=True)); r = self.rows()[TWO['id']]; self.assertEqual((r['company'], r['title'], r['stage'], r['how']), ('Zen', 'Data Intern', 'applied', 'hand')); self.assertAlmostEqual(r['when'], time.time(), delta=5)
        self.assertEqual(do('state')['same'], {TWO['id']: TWO['id']}); self.assertIn(TWO['id'], shared('applied')); do('applied', dict(id=TWO['id'], on=False)); self.assertEqual(self.rows(), {})
    def test_marking_twice_keeps_the_first_time(self):
        do('applied', dict(id=JOB['id'], on=True)); w = self.rows()[JOB['id']]['when']; time.sleep(.02); do('applied', dict(id=JOB['id'], on=True)); self.assertEqual(self.rows()[JOB['id']]['when'], w)
    def test_what_the_extension_marked_shows_up(self):
        server.DOORS['/api/autofill/applied'][1](dict(url=JOB['url'], set=True, how='site')); self.assertEqual(self.rows()[JOB['id']]['how'], 'site')
    def test_the_same_job_in_two_places_counts_once(self):
        places.write(places.SHARED + '/jobs.json', [JOB, {**JOB, 'id': 'lever:acme:9', 'company': 'Acme, Inc.'}]); do('applied', dict(id=JOB['id'], on=True)); s = do('state'); self.assertEqual(len(s['applied']), 1); self.assertEqual(set(s['same']), {JOB['id'], 'lever:acme:9'})
    def test_a_job_that_left_the_list_stays_in_progress(self):
        do('applied', dict(id=JOB['id'], on=True)); places.write(places.SHARED + '/jobs.json', []); self.assertIn(JOB['id'], self.rows()); do('stage', dict(id=JOB['id'], stage='interview')); self.assertEqual(self.rows()[JOB['id']]['stage'], 'interview'); do('remove', dict(id=JOB['id'])); self.assertEqual(self.rows(), {})
    def test_stages_remember_the_way(self):
        do('applied', dict(id=JOB['id'], on=True))
        for s in ('interview', 'closed'): do('stage', dict(id=JOB['id'], stage=s))
        r = self.rows()[JOB['id']]; self.assertEqual((r['stage'], [x[0] for x in r['log']]), ('closed', ['interview', 'closed'])); self.assertEqual(r['best'], 'interview')
        do('stage', dict(id=JOB['id'], stage='applied')); r = self.rows()[JOB['id']]; self.assertEqual((r['stage'], r['best'], r['log']), ('applied', 'applied', [])) # a wrong click is undone completely
    def test_one_step_back_after_a_wrong_click(self):
        do('applied', dict(id=JOB['id'], on=True))
        for s in ('interview', 'offer', 'interview'): do('stage', dict(id=JOB['id'], stage=s))
        self.assertEqual(self.rows()[JOB['id']]['best'], 'interview')
    def test_only_real_stages_and_real_applications(self):
        do('applied', dict(id=JOB['id'], on=True))
        for b in (dict(id=JOB['id'], stage='hired'), dict(id='nope', stage='offer'), dict(id=['x'], stage='offer'), dict(id=JOB['id'], stage=['offer']), {}): self.assertRaises(ValueError, do, 'stage', b)
        for b in (dict(id='nope', on=True), dict(on=True), dict(id={}, on=True)): self.assertRaises(ValueError, do, 'applied', b)
    def test_one_from_somewhere_else(self):
        do('add', dict(company=' Initech ', title='Analyst Intern', url='https://initech.example/jobs', when=time.time() - 3 * 86400)); r = list(self.rows().values())[0]; self.assertEqual((r['company'], r['how'], r['own']), ('Initech', 'hand', True)); self.assertAlmostEqual(r['when'], time.time() - 3 * 86400, delta=5)
        for b in (dict(company='', title='x'), dict(company='x', title=' '), dict(company='x' * 301, title='y'), dict(company='x', title='y', url='javascript:alert(1)'), dict(company='x', title='y', when=time.time() + 9e5), dict(company=3, title='y'), dict(company='x', title='y', when='soon')): self.assertRaises(ValueError, do, 'add', b)
        self.assertEqual(len(self.rows()), 1); do('add', dict(company='Initech', title='Analyst Intern')); self.assertEqual(len(self.rows()), 1) # not twice
    def test_goal(self):
        do('goal', dict(goal=12)); self.assertEqual(do('state')['goal'], 12)
        for g in (0, 101, 'x', None, True, 2.5): self.assertRaises(ValueError, do, 'goal', dict(goal=g))
        self.assertEqual(do('state')['goal'], 12)
    def test_name_is_only_the_first(self):
        places.write(places.SHARED + '/profile.json', dict(contact=dict(name='Maya Okonkwo', email='m@example.com'))); s = json.dumps(do('state')); self.assertIn('"Maya"', s); self.assertNotIn('Okonkwo', s); self.assertNotIn('example.com', s)
    def test_damaged_files_are_kept_and_nothing_breaks(self):
        do('applied', dict(id=JOB['id'], on=True))
        for bad in ('{', '[]', '"x"', '{"a": 5}', '{"%s": {"log": 3}}' % JOB['id'], '{"%s": {"log": [["offer"], 4, ["hired", 1], [["offer"], 1]]}}' % JOB['id']):
            open(places.SHARED + '/progress.json', 'w').write(bad); self.assertEqual(self.rows()[JOB['id']]['stage'], 'applied', bad)
        open(places.SHARED + '/progress.json', 'w').write('{'); do('stage', dict(id=JOB['id'], stage='offer')); self.assertEqual(self.rows()[JOB['id']]['stage'], 'offer'); self.assertTrue(os.path.exists(places.SHARED + '/progress.damaged.json'))
        open(places.SHARED + '/applied.json', 'w').write('{"a": 1, "b": {"when": "x"}, "c": {"when": 5}}'); self.assertEqual([x['id'] for x in do('state')['applied']], ['c'])
        open(places.SHARED + '/applied.json', 'w').write('nope'); self.assertEqual(do('state')['applied'], []); open(places.DATA + '/dashboard/settings.json', 'w').write('nope'); D.start(server.Part('dashboard')); self.assertEqual(do('state')['goal'], 5)
    def test_many_clicks_at_once_lose_nothing(self):
        for n in range(20): do('add', dict(company=f'C{n}', title='T'))
        t = [threading.Thread(target=do, args=('stage', dict(id=i, stage='interview'))) for i in self.rows()]; [x.start() for x in t]; [x.join() for x in t]; self.assertEqual({r['stage'] for r in self.rows().values()}, {'interview'})
    def test_without_the_extension_part(self): server.OFFERS.clear(); s = do('state'); self.assertEqual((s['applied'], s['same']), ([], {}))
class Ready(unittest.TestCase):
    """Setup shows until it was finished once. After that the dashboard stays, even if a step needs attention again."""
    def setUp(self): shutil.rmtree(places.DATA); places.make(); server.STEPS.clear(); server.PARTS.clear(); self.done = dict(a=False, b=False)
    def test_ready(self):
        for n in 'ab': server.PARTS[n] = 'ok'; server.STEPS[n] = (1, n, lambda n=n: dict(done=self.done[n]))
        self.assertFalse(server.status()['ready']); self.done['a'] = True; self.assertFalse(server.status()['ready']); self.done['b'] = True; self.assertTrue(server.status()['ready']); self.done['a'] = False; self.assertTrue(server.status()['ready'])
    def test_a_broken_part_is_not_a_finished_step(self):
        server.PARTS.update(a='ok', b='ValueError: x'); server.STEPS['a'] = (1, 'a', lambda: dict(done=True)); self.assertFalse(server.status()['ready'])
    def test_no_steps_is_not_ready(self): self.assertFalse(server.status()['ready'])
class Pages(unittest.TestCase):
    """The pages in a real browser."""
    def test_browser(self):
        if not os.environ.get('TEST_BROWSER') and not os.path.isdir(os.path.expanduser('~/Library/Caches/ms-playwright')): self.skipTest('needs a test browser') # GitHub's own computers; there the pages are tested in their own job
        r = subprocess.run(['node', ROOT + '/tests/pages.mjs'], capture_output=True, text=True, encoding='utf-8', timeout=240); self.assertEqual(r.returncode, 0, r.stdout[-5000:] + r.stderr[-1500:])
if __name__ == '__main__': unittest.main()
