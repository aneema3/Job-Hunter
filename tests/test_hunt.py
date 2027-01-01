"""Checks the job hunt with pretend job boards and a pretend AI. Add LIVE=1 to also check real links. Run: python3 tests/test_hunt.py"""
import contextlib, importlib.util, io, json, os, sys, tempfile, time, unittest, urllib.error
sys.dont_write_bytecode = True; ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.environ['JOBHUNTER_HOME'] = tempfile.mkdtemp(); sys.path.insert(0, ROOT)
from base import places, server
places.make(); s = importlib.util.spec_from_file_location('hunt_part', ROOT + '/parts/hunt/part.py'); P = importlib.util.module_from_spec(s); s.loader.exec_module(P); S, M = P.S, P.M
PROFILE = dict(contact=dict(name='Sam Lee', email='sam@example.com', phone='555 010 0199'), education=[dict(school='T', degree='BS', field='CS', end='May 2028')], work=[dict(title='Aide', org='Lab', points=['Counted samples'])], projects=[], skills=[], extras=[])
SEARCH = dict(roles=['Software Engineer'], types=['Internship'], cities=['New York, NY'], start='2027-06-01'); ANSWERS = dict(authorized='Yes', sponsorship='No', race=['Asian'])
sent, score = [], [80]
def ai(prompt, material, shape):
    sent.append(prompt + material)
    if isinstance(score[0], Exception): raise score[0]
    return dict(jobs=[dict(n=n, score=score[0], why='You built things.', gap='') for n in range(1, material.count('\nPOSTING ') + 1)])
server.OFFERS['ai.ask'] = ai; real = {k: getattr(S, k) for k in ('fetch', 'read', 'companies')}; boards = {}
def J(i, title='Software Engineer Intern', where='New York, NY', days=1, text='Build things.', board='acme', **k): return S.job('greenhouse', board, i, k.pop('company', 'Acme'), title, f'https://job-boards.greenhouse.io/{board}/jobs/{i}', [where], posted=time.time() - days * 86400, text=text, **k)
def lister(b, n, w):
    x = boards.get(b, [])
    if isinstance(x, Exception): raise x
    return [dict(j) for j in x]
def opener(j):
    x = next((x for x in boards[j['board']] if x['id'] == j['id']), None)
    if not x: raise S.Problem('missing', 'gone')
    return dict(x)
def hunt(**settings):
    for n in os.listdir(places.DATA + '/hunt') if os.path.exists(places.DATA + '/hunt') else []:
        with contextlib.suppress(FileNotFoundError): os.remove(f'{places.DATA}/hunt/{n}') # the hunt of the test before may just be saving
    p = server.Part('hunt'); p.write('profile', PROFILE); p.write('search', SEARCH); p.write('answers', ANSWERS); S.companies = lambda: [('greenhouse', b, 'Acme') for b in boards]; S.BOARDS['greenhouse'] = (lister, opener); sent.clear(); score[0] = 80
    h = P.Hunt(p); h.set.update(settings); return h
titles = lambda h: sorted(j['title'] for j in h.jobs.values())
class Scanning(unittest.TestCase):
    def setUp(self): boards.clear()
    def test_keeps_what_fits(self):
        boards['acme'] = [J(1), J(2, 'Senior Software Engineer'), J(3, where='Paris, France'), J(4, 'Sales Intern'), J(5, 'Software Engineer Intern, Fall 2026'), J(6, 'Software Engineer Intern II', text='Requires 6+ years of experience')]; h = hunt(); h.run(); self.assertEqual(titles(h), ['Software Engineer Intern']); j = h.part.read('jobs')[0]; self.assertEqual((j['score'], j['autofill'], j['why']), (80, True, 'You built things.')); self.assertIn('Build', j['text'])
    def test_first_check_looks_further_back(self): boards['acme'] = [J(1, days=70)]; h = hunt(); h.run(); self.assertEqual(len(h.jobs), 1); boards['acme'].append(J(2, 'Software Engineer Intern, Web', days=70)); h.run(); self.assertEqual(len(h.jobs), 1); boards['acme'].append(J(3, 'Software Engineer Intern, Apps', days=2)); h.run(); self.assertEqual(len(h.jobs), 2)
    def test_closed_jobs_leave_but_a_broken_board_removes_nothing(self):
        boards.update(acme=[J(1)], beta=[J(2, board='beta', company='Beta')]); h = hunt(); h.run(); self.assertEqual(len(h.jobs), 2); boards['acme'] = []; boards['beta'] = S.Problem('down', 'x'); h.run(); self.assertEqual([j['company'] for j in h.jobs.values()], ['Beta'])
    def test_same_job_twice_is_kept_once(self): boards.update(acme=[J(1), J(2)], acme2=[J(3, board='acme2')]); h = hunt(); h.run(); self.assertEqual(len(h.jobs), 1)
    def test_sponsorship(self):
        boards['acme'] = [J(1, text='We are unable to sponsor visas.')]; h = hunt(); h.run(); self.assertEqual(len(h.jobs), 1); h = hunt(); h.part.write('answers', dict(ANSWERS, sponsorship='Yes')); h.run(); self.assertEqual(len(h.jobs), 0)
    def test_private_things_stay_here(self): boards['acme'] = [J(1)]; h = hunt(); h.part.write('answers', dict(ANSWERS, sponsorship='Yes')); h.run(); self.assertTrue(sent); self.assertFalse(any(x in t for t in sent for x in ('Asian', 'Sam Lee', 'sam@example.com', '555 010'))); self.assertFalse(any('sponsor' in t.lower() for t in sent))
    def test_ai_limit_keeps_the_jobs(self): boards['acme'] = [J(1)]; h = hunt(); score[0] = server.Unavailable('At its limit.', 'limit'); h.run(); self.assertEqual(h.view()['note'], 'At its limit.'); self.assertIsNone(h.view()['jobs'][0]['score']); score[0] = 70; h.run(); self.assertEqual(h.view()['jobs'][0]['score'], 70); self.assertEqual(h.view()['note'], '')
    def test_scores_only_once_and_only_so_many(self): boards['acme'] = [J(i, f'Software Engineer Intern, Team {chr(65 + i % 26)}{chr(65 + i // 26)}') for i in range(60)]; h = hunt(); h.run(); self.assertEqual(sum(t.count('\nPOSTING ') for t in sent), P.ASK); h.run(); self.assertEqual(sum(t.count('\nPOSTING ') for t in sent), 60)
    def test_offline_is_explained(self): boards['acme'] = S.Problem('gone', 'x'); h = hunt(); h.run(); self.assertIn('internet', h.view()['problem']); self.assertFalse(h.log.get('first'))
    def test_hidden_and_skipped(self): boards['acme'] = [J(1)]; h = hunt(); h.run(); h.hide(dict(id='greenhouse:acme:1', on=True)); h.run(); self.assertTrue(h.view()['jobs'][0]['hidden']); h = hunt(skip=['ACME']); h.run(); self.assertEqual(len(h.jobs), 0)
    def test_autofill_first_when_equal(self): boards['acme'] = [J(1)]; h = hunt(); h.run(); h.keep(S.job('workday', 'x.wd1/y', 9, 'B', 'T', 'https://x', ['NY'], text=''), score=80); self.assertEqual([j['autofill'] for j in h.ranked()], [True, False])
    def test_remote_switch_shows_what_happens(self): h = hunt(); self.assertFalse(h.view()['settings']['remote']); h.part.write('search', dict(SEARCH, cities=['Remote'])); self.assertTrue(h.view()['settings']['remote']); h.change(dict(remote=False)); self.assertFalse(h.view()['settings']['remote'])
    def test_resumes_are_shown_when_there_are_any(self):
        boards['acme'] = [J(1)]; h = hunt(); h.run(); self.assertEqual((h.view()['tailor'], h.view()['jobs'][0]['resume']), (False, None)); one = dict(status='ready', before=60, after=70); server.OFFERS['tailor.list'] = lambda: {'greenhouse:acme:1': one}
        try: self.assertEqual((h.view()['tailor'], h.view()['jobs'][0]['resume']), (True, one)); server.OFFERS['tailor.list'] = lambda: 1 / 0; self.assertFalse(h.view()['tailor'])
        finally: del server.OFFERS['tailor.list']
    def test_what_the_person_told_later_counts(self):
        boards['acme'] = [J(1)]; h = hunt(); server.OFFERS['tailor.told'] = lambda: ['Has experience with Docker', 'x' * 20000]
        try: h.run(); self.assertIn('Has experience with Docker', sent[0]); self.assertIn('\nPOSTING 1', sent[0]); self.assertLess(len(sent[0]), 16000)
        finally: del server.OFFERS['tailor.told']
        for broken in (lambda: 1 / 0, lambda: None, lambda: [5]):
            boards['acme'] = [J(1)]; h = hunt(); server.OFFERS['tailor.told'] = broken
            try: h.run(); self.assertEqual(h.view()['jobs'][0]['score'], 80)
            finally: del server.OFFERS['tailor.told']
    def test_needs_a_profile(self): h = hunt(); os.remove(places.SHARED + '/profile.json'); self.assertRaises(ValueError, h.begin, {}); self.assertFalse(h.set['on'])
class Pace(unittest.TestCase):
    """The remote job sites say how often they may be asked."""
    def setUp(self): boards.clear(); boards['acme'] = [J(1)]; self.old = dict(S.REMOTE); self.asked = []; [S.REMOTE.__setitem__(k, ((lambda w, k=k: self.asked.append((k, w)) or []), per)) for k, (_, per) in self.old.items()]
    def tearDown(self): S.REMOTE.clear(); S.REMOTE.update(self.old)
    def test_remotive_at_most_four_times_a_day(self):
        h = hunt(remote=True, pick='choose', every=1); t, real_time = [time.time()], time.time; P.time.time = lambda: t[0]
        try:
            for _ in range(24): h.run(); h.run(); t[0] += 3600
        finally: P.time.time = real_time
        n = {k: sum(x == k for x, _ in self.asked) for k in S.REMOTE}; self.assertLessEqual(n['remotive'], 4); self.assertGreaterEqual(n['remotive'], 3); self.assertLessEqual(n['remoteok'], 24); self.assertLessEqual(len({w for k, w in self.asked if k == 'jobicy'}) * 8, 40); self.assertEqual({w for k, w in self.asked if k == 'remotive'}, {''})
    def test_the_pace_survives_a_restart(self): h = hunt(remote=True, pick='choose'); h.run(); n = len(self.asked); self.assertTrue(n); g = P.Hunt(h.part); g.run(); self.assertEqual(len(self.asked), n)
    def test_every_site_has_a_pace_and_a_name(self): self.assertEqual(set(S.REMOTE), set(S.PACE)); self.assertEqual(set(S.REMOTE), set(S.CREDIT)); self.assertNotIn('wwr', S.REMOTE)
    def test_expired_jobs_and_a_source_that_was_removed_leave(self):
        h = hunt(); h.run(); h.keep(S.job('himalayas', '', 'a', 'B', 'Software Engineer Intern', 'https://x', ['Remote'], True, time.time(), until=time.time() - 5)); h.keep(S.job('wwr', '', 'b', 'C', 'Software Engineer Intern', 'https://y', ['Remote'], True, time.time())); h.save('jobs'); g = P.Hunt(h.part); self.assertEqual({j['kind'] for j in g.jobs.values()}, {'greenhouse', 'himalayas'}); g.run(); self.assertEqual({j['kind'] for j in g.jobs.values()}, {'greenhouse'})
class Links(unittest.TestCase):
    def setUp(self): boards.clear()
    def tearDown(self): S.fetch, S.read, S.companies = real['fetch'], real['read'], real['companies']
    def page(self, t): S.fetch = lambda u, *a, **k: (t, u)
    def say(self, h, link): r = h.check(dict(link=link)); return r.get('problem', r)
    def test_fake_links_are_never_saved(self):
        h = hunt(); boards['nope'] = S.Problem('missing', 'x')
        for l, w in {'hello': 'isn’t a web link', 'file:///etc/passwd': 'isn’t a web link', 'http://127.0.0.1/careers': 'public website', 'http://127.0.0.1:4747/x.html': 'That', 'https://boards.greenhouse.io/nope': 'no company', 'https://www.linkedin.com/jobs/view/1': 'LinkedIn doesn’t allow'}.items():
            r = self.say(h, l); self.assertIsInstance(r, str, l); self.assertRegex(r, w.split('’')[0]); 
        self.assertRaises(ValueError, h.add, dict(id='greenhouse:nope')); self.assertEqual(h.set['added'], [])
    def test_private_addresses(self):
        for u in ('http://127.0.0.1/', 'http://10.0.0.1/', 'http://[::1]/', 'http://169.254.169.254/latest', 'http://localhost/', 'ftp://example.com/'): self.assertRaises(S.Problem, S.public, u)
    def test_page_without_jobs(self): h = hunt(); self.page('<html>Hello</html>'); S.home = lambda x: None; self.assertIn('no job list', self.say(h, 'https://example.com/about'))
    def test_board_inside_a_page(self): h = hunt(); boards['acme'] = [J(1), J(2)]; self.page('<a href="https://boards.greenhouse.io/acme/jobs/1">a</a><a href="https://boards.greenhouse.io/acme/jobs/2">b</a>'); r = h.check(dict(link='https://acme.example/careers')); self.assertEqual((r['board']['name'], r['board']['count']), ('Acme', 2)); h.add(dict(id='greenhouse:acme')); h.add(dict(id='greenhouse:acme')); self.assertEqual(len(h.set['added']), 1)
    def test_empty_board_can_be_added(self): h = hunt(); boards['quiet'] = []; r = h.check(dict(link='https://boards.greenhouse.io/quiet')); self.assertEqual(r['board']['count'], 0)
    def test_one_job(self): h = hunt(); boards['acme'] = [J(7, 'Chef', 'Paris')]; r = h.check(dict(link='https://job-boards.greenhouse.io/acme/jobs/7?utm=x')); self.assertEqual(r['job']['title'], 'Chef'); h.add(dict(id=r['job']['id'])); time.sleep(.3); h.run(); self.assertEqual(titles(h), ['Chef'], 'a job they added stays, whatever the filters say'); self.assertIn('closed', self.say(h, 'https://job-boards.greenhouse.io/acme/jobs/8'))
    def test_unknown_site_is_flagged(self):
        h = hunt(); d = dict(title='Cook', hiringOrganization=dict(name='Diner'), description='Cook food', datePosted='2026-12-01'); d['@type'] = 'JobPosting'; self.page('<script type="application/ld+json">' + json.dumps(d) + '</script>'); r = h.check(dict(link='https://diner.example/jobs/cook')); self.assertEqual((r['job']['company'], r['unknown']), ('Diner', 'diner.example'))
        d['validThrough'] = '2020-01-01'; self.page('<script type="application/ld+json">' + json.dumps(d) + '</script>'); self.assertIn('closing date', self.say(h, 'https://diner.example/jobs/cook'))
    def test_added_company_that_breaks_later_says_so(self): h = hunt(); boards['acme'] = [J(1)]; h.check(dict(link='https://boards.greenhouse.io/acme')); h.add(dict(id='greenhouse:acme')); boards['acme'] = S.Problem('missing', 'That page doesn’t exist.'); boards['b'] = [J(2, board='b')]; h.run(); self.assertEqual(h.view()['added'][0]['bad'], 1); self.assertIn('exist', h.view()['added'][0]['why'])
    def test_pasted_description(self): h = hunt(); self.assertRaises(ValueError, h.paste, dict(title='A', company='B', text='short')); self.assertRaises(ValueError, h.paste, dict(title='A', company='B', text='x' * 300, link='javascript:alert(1)')); h.paste(dict(title='A', company='B', text='x' * 300)); self.assertFalse(list(h.jobs.values())[0]['autofill'])
    def test_link_shapes(self):
        for u, w in {'https://jobs.lever.co/acme/': ('lever', 'acme', ''), 'https://acme.wd5.myworkdayjobs.com/en-US/Ext/job/NYC/Cook_R1/apply': ('workday', 'acme.wd5/Ext', '/job/NYC/Cook_R1'), 'https://job-boards.greenhouse.io/embed/job_app?for=acme&token=12': ('greenhouse', 'acme', '12'), 'https://jobs.ashbyhq.com/acme': ('ashby', 'acme', ''), 'https://apply.workable.com/acme/j/81B46579FE/': ('workable', 'acme', '81B46579FE'), 'https://ats.rippling.com/en-GB/acme/jobs': ('rippling', 'acme', '')}.items(): self.assertEqual(S.spot(u)[0], w)
class Rules(unittest.TestCase):
    def test_roles(self):
        for t, r, w in [('SWE Intern', 'Software Engineer', 2), ('Sales Engineer', 'Software Engineer', 0), ('Software Engineering Manager', 'Software Engineer', 0), ('RN – Med/Surg', 'Registered Nurse', 2), ('Accounting Manager', 'Accountant', 0), ('Accounting Intern', 'Accountant', 2), ('Financial Data Engineer', 'Financial Analyst', 0), ('Account Executive, Financial Services', 'Financial Analyst', 0), ('Marketing Intern', 'Marketing Coordinator', 1), ('Product Marketing Manager', 'Marketing Coordinator', 0)]: self.assertEqual(M.role(t, [r]), w, t)
    def test_places(self):
        for p, c, w in [('Oakland, CA', 'San Francisco, CA', True), ('Oakland, MD', 'Oakland, CA', False), ('San Francisco', 'United States', True), ('Cambridge, UK', 'Boston, MA', False), ('Rochester, NY', 'New York', False), ('Austin, Texas', 'TX', True), ('Seattle; NYC', 'New York', True), ('Dublin', 'Columbus, OH', None), ('Hillcrest Hospital', 'Cleveland, OH', None), ('United States', 'Oakland, CA', True), ('Toronto', 'Remote', False)]: self.assertEqual(M.place([p], False, [c]), w, f'{p} for {c}')
        self.assertTrue(M.place(['Remote - US'], True, ['Remote'])); self.assertFalse(M.place(['Remote - Canada'], True, ['Remote'])); self.assertFalse(M.place(['Remote'], True, ['Oakland, CA']))
    def test_where_the_form_is(self):
        U = '0b6f4a52-7a2c-4c0e-9d5e-1f2a3b4c5d6e'; L, A, G = f'https://jobs.lever.co/acme/{U}', f'https://jobs.ashbyhq.com/acme%20labs/{U}', 'https://job-boards.greenhouse.io/acme/jobs/1?gh_src=x'
        for k, u, w in [('lever', L, L + '/apply'), ('lever', L + '/?lever-source=x', L + '/apply'), ('lever', L.replace('jobs.', 'jobs.eu.'), L.replace('jobs.', 'jobs.eu.') + '/apply'), ('ashby', A + '?utm=1', A + '/application'), ('greenhouse', G, G), ('workday', 'https://x.wd1.myworkdayjobs.com/a', None), ('pasted', L, None), ('lever', 'https://evil.example/jobs.lever.co/a/b', None), ('lever', 'javascript:alert(1)', None), ('lever', L + '/apply', None), ('ashby', None, None), ('workable', 'https://apply.workable.com/j/84D48BF060', None), ('recruitee', 'https://acme.recruitee.com/o/web-intern-2', 'https://acme.recruitee.com/o/web-intern-2/c/new'), ('recruitee', 'https://careers.acme.com/o/web-intern-2', None), ('recruitee', 'https://acme.recruitee.com.evil.example/o/x', None), ('smartrecruiters', 'https://jobs.smartrecruiters.com/Acme/123456', None), ('rippling', f'https://ats.rippling.com/acme/jobs/{U}', None), ('greenhouse', None, None), (None, L, None)]: self.assertEqual(S.apply(dict(kind=k, url=u)), w, (k, u))
        self.assertEqual(S.apply(dict(kind='workable', id='workable:acme:84d48bf060', url='https://apply.workable.com/j/84D48BF060')), 'https://apply.workable.com/acme/j/84D48BF060/apply/')
        for i in ('workable:acme', 'workable:a/b:1', 'workable:acme:../x', None, 5): self.assertIsNone(S.apply(dict(kind='workable', id=i, url='https://apply.workable.com/j/1')), i)
    def test_autofill_or_manual(self): # also for jobs found before a site was added
        J = [dict(id='workable:acme:84d48bf060', kind='workable', url='https://apply.workable.com/j/84D48BF060'), dict(id='recruitee:a:1', kind='recruitee', url='https://a.recruitee.com/o/x'), dict(id='recruitee:b:1', kind='recruitee', url='https://careers.b.com/o/x'), dict(id='rippling:c:1', kind='rippling', url='https://ats.rippling.com/c/jobs/1'), dict(id='smartrecruiters:d:1234567', kind='smartrecruiters', url='https://jobs.smartrecruiters.com/d/1234567')]
        h = hunt(); h.jobs = {j['id']: {**dict(title='x', company='y', places=[], remote=False, posted=1, found=1, type='', text='', autofill=False, via='', score=1, why='', gap='', hidden=False), **j} for j in J}; h.save('jobs'); h = P.Hunt(h.part); self.assertEqual([h.jobs[j['id']]['autofill'] for j in J], [True, True, False, False, False])
    def test_text(self):
        for t, w in [('We do not sponsor visas', False), ('Visa sponsorship is available', True), ('Must be a U.S. citizen', False), ('Not only do we sponsor events', True), ('authorized to work without the need for sponsorship', False)]: self.assertEqual(M.visa(t), w, t)
        self.assertEqual((M.years('3+ years of experience'), M.years('0-2 years of experience'), M.years('401k after 2 years')), (3, 0, 0)); self.assertAlmostEqual(S.when('Posted 3 Days Ago'), time.time() - 3 * 86400, delta=5); self.assertIsNone(S.when('soon')); self.assertEqual(S.when('2026-12-30T09:07:11.664Z'), S.when(1798621631))
    def test_company_list(self): L = real['companies'](); self.assertGreater(len(L), 300); self.assertEqual(len({(a, b.lower()) for a, b, _ in L}), len(L)); self.assertTrue(all(a in S.BOARDS and n.strip() for a, b, n in L))
@unittest.skipUnless(os.environ.get('LIVE'), 'set LIVE=1 to check real links')
class Live(unittest.TestCase):
    def test_links(self):
        S.fetch, S.read, S.companies = real['fetch'], real['read'], real['companies']
        for u, k in {'https://no-such-company-zz91.com/jobs': 'gone', 'https://jobs.ashbyhq.com/thiscompanydoesnotexist99': 'missing', 'https://en.wikipedia.org/wiki/Job': 'unreadable'}.items():
            with self.assertRaises(S.Problem) as e: S.look(u)
            self.assertEqual(e.exception.kind, k)
        self.assertGreater(S.look('https://stripe.com/jobs')['board']['count'], 0)
if __name__ == '__main__': unittest.main(warnings='ignore')
