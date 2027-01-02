"""The autofill extension: Job Hunter's side, and the extension's own code when node and a test browser are on this computer.
Everyone here is made up. Run: python3 tests/test_autofill.py"""
import base64, contextlib, glob, hashlib, http.client, io, json, os, pathlib, re, shutil, subprocess, sys, tempfile, threading, time, unittest
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.environ['JOBHUNTER_HOME'] = tempfile.mkdtemp(prefix='jh autofill '); sys.path.insert(0, ROOT); sys.dont_write_bytecode = True
from base import places, server
EXT = os.path.join(ROOT, 'parts', 'autofill', 'extension'); HERE = os.path.dirname(os.path.abspath(__file__)); U = '0b6f4a52-7a2c-4c0e-9d5e-1f2a3b4c5d6e'
def manifest(): return json.load(open(os.path.join(EXT, 'manifest.json')))
def extension_id(): return ''.join(chr(97 + int(c, 16)) for c in hashlib.sha256(base64.b64decode(manifest()['key'])).hexdigest()[:32])
def job(i, **k): return dict(dict(id=i, kind=i.split(':')[0], board=i.split(':')[1], company='Northwind', title='Software Intern', url='https://example.com', text='SECRET POSTING', autofill=True, hidden=False, score=80), **k)
def person(): return dict(contact=dict(name='Maya Okonkwo', email='maya@example.com', phone='510-555-0134', street='1 Elm St', city='Oakland', state='CA', zip='94607', country='United States', linkedin='', github='', website=''), education=[dict(school='Bay College', degree='Bachelor of Science', field='CS', start='', end='May 2027', gpa='', place='')], work=[dict(title='Intern', org='Lumen', place='', start='May 2025', end='Aug 2025', main=True, points=['Built a page.'])], projects=[], skills=[], extras=[], resume=True, saved=1)
JOBS = ['greenhouse:acme:123', f'lever:acme:{U}', f'ashby:acme labs:{U}']; GH = 'https://job-boards.greenhouse.io/acme/jobs/123'

class Served(unittest.TestCase):
    """A real server on a free port, with only this part and a pretend documents part."""
    @classmethod
    def setUpClass(c):
        places.make(); c.p = server.Part('autofill'); server.ROUTES.clear(); server.DOORS.clear(); s = server.importlib.util.spec_from_file_location('autofill_test', os.path.join(ROOT, 'parts/autofill/part.py')); c.m = server.importlib.util.module_from_spec(s); s.loader.exec_module(c.m); c.m.start(c.p); server.PARTS['autofill'] = 'ok'
        c.s = server.Server(('127.0.0.1', 0), server.Handler); c.port = c.s.server_address[1]; threading.Thread(target=c.s.serve_forever, daemon=True).start()
    @classmethod
    def tearDownClass(c): c.s.shutdown(); c.s.server_close()
    def setUp(self):
        self.p.write('profile', person()); self.p.write('answers', dict(authorized='Yes', sponsorship='No', gender='Woman')); self.p.write('search', dict(roles=['x'], start='2027-06-01')); self.p.write('jobs', [job(i) for i in JOBS]); self.p.write('resumes', {JOBS[0]: dict(title='x', company='y', made=1, resume=dict(work=[dict(title='Intern', org='Lumen', place='', start='May 2025', end='Aug 2025', points=['Tailored.'])], education=[], projects=[], skills=[], extras=[]))})
        self.pdf = os.path.join(tempfile.mkdtemp(), 'Maya Okonkwo Resume.pdf'); open(self.pdf, 'wb').write(b'%PDF-1 x'); self.asked = []; self.lpdf = os.path.join(os.path.dirname(self.pdf), 'Maya Okonkwo Cover Letter.pdf'); open(self.lpdf, 'wb').write(b'%PDF-1 letter'); self.wrote = [2]
        def files(i, letter=False):
            assert letter in (False, 'kept'), 'never makes the AI write'
            self.asked.append(i); out = dict(resume=dict(pdf=self.pdf, docx=None))
            if letter: busy = i.startswith('ashby') and self.wrote[0] > 0; self.wrote[0] -= i.startswith('ashby'); out.update(letter=None if busy or i.startswith('lever') else dict(pdf=self.lpdf, docx=None, text='Dear team,\n\nI built a page.'), writing=busy)
            return out
        server.OFFERS['documents.files'] = files
        self.me = 'chrome-extension://' + extension_id()
    def raw(self, method, path, body=None, headers={}):
        c = http.client.HTTPConnection('127.0.0.1', self.port, timeout=10); h = {'Host': f'127.0.0.1:{self.port}', **headers}; c.request(method, path, body if isinstance(body, (bytes, type(None))) else json.dumps(body), {k: v for k, v in h.items() if v is not None}); r = c.getresponse(); t = r.read().decode(); c.close(); return r.status, t, r.headers
    def ask(self, name, body=None, origin=True, **h): s, t, _ = self.raw('POST', '/api/autofill/' + name, body or {}, {**({'Origin': self.me if origin is True else origin} if origin else {}), **h}); return s, json.loads(t)

class Connection(Served):
    def test_hello(self): s, a = self.ask('hello', dict(version='0.0.1')); self.assertEqual(s, 200); self.assertEqual((a['app'], a['version'], a['current'], a['ready']), ('job-hunter', places.version(), manifest()['version'], True))
    def test_hello_before_the_profile(self): os.remove(places.SHARED + '/profile.json'); self.assertIs(self.ask('hello')[1]['ready'], False)
    def test_find(self): self.assertEqual(self.ask('find', dict(url=GH))[1], dict(job=dict(id=JOBS[0], company='Northwind', title='Software Intern'), resume=True, current=manifest()['version'])); self.assertEqual(self.ask('find', dict(url=f'https://jobs.lever.co/acme/{U}/apply'))[1]['resume'], False)
    def test_find_another_page(self): self.assertEqual(self.ask('find', dict(url='https://job-boards.greenhouse.io/acme/jobs/999'))[1], dict(job=None, resume=False, current=manifest()['version']))
    def test_fill_gives_what_a_form_needs_and_no_more(self):
        s, a = self.ask('fill', dict(url=GH)); self.assertEqual(s, 200); self.assertEqual(set(a), {'job', 'contact', 'education', 'work', 'answers', 'start'}); self.assertEqual(a['contact']['name'], 'Maya Okonkwo'); self.assertEqual(a['answers']['gender'], 'Woman'); self.assertEqual(a['work'][0]['points'], ['Tailored.']); self.assertEqual(a['start'], '2027-06-01'); self.assertNotIn('SECRET POSTING', json.dumps(a))
    def test_fill_says_where_the_job_is(self): self.p.write('jobs', [dict(job(JOBS[0]), places=['Austin, TX', 5, 'x' * 500])]); self.assertEqual(self.ask('fill', dict(url=GH))[1]['job']['places'], ['Austin, TX']); self.p.write('jobs', [dict(job(JOBS[0]), places='x')]); self.assertEqual(self.ask('fill', dict(url=GH))[1]['job']['places'], [])
    def test_fill_without_a_tailored_resume(self): self.assertEqual(self.ask('fill', dict(url=f'https://jobs.lever.co/acme/{U}'))[1]['work'][0]['points'], ['Built a page.'])
    def test_no_job_no_answers(self):
        for u in ('https://job-boards.greenhouse.io/acme/jobs/999', 'https://evil.example/acme/jobs/123', '', None, 5, [GH], 'x' * 9000):
            for n in ('fill', 'file'): s, a = self.ask(n, dict(url=u)); self.assertEqual((s, a.get('kind')), (409, 'job'), (u, n)); self.assertNotIn('Maya', json.dumps(a))
        self.assertEqual(self.asked, [])
    def test_cover_letter(self):
        self.p.write('resumes', {i: dict(title='x', company='y', made=1, resume={}) for i in JOBS}); L = dict(url=GH, what='letter'); s, a = self.ask('file', L); self.assertEqual((s, a['name'], base64.b64decode(a['data']), a['text']), (200, 'Maya Okonkwo Cover Letter.pdf', b'%PDF-1 letter', 'Dear team,\n\nI built a page.'))
        self.assertEqual(self.ask('file', dict(url=f'https://jobs.lever.co/acme/{U}', what='letter'))[1], dict(none=True, writing=False)); self.assertEqual(self.ask('file', dict(url=f'https://jobs.ashbyhq.com/acme%20labs/{U}', what='letter'))[1], dict(none=True, writing=True))
        for w in ('x', 5, None, ['letter'], '../resume'): self.assertEqual(self.ask('file', dict(url=GH, what=w))[1]['kind'], 'bad', w)
        os.remove(self.lpdf); self.assertEqual(self.ask('file', L)[1]['kind'], 'letter')
    def test_no_profile_yet(self): os.remove(places.SHARED + '/profile.json'); s, a = self.ask('fill', dict(url=GH)); self.assertEqual((s, a['kind']), (409, 'profile'))
    def test_file(self): s, a = self.ask('file', dict(url=GH)); self.assertEqual((a['name'], base64.b64decode(a['data'])), ('Maya Okonkwo Resume.pdf', b'%PDF-1 x')); self.assertEqual(self.asked, [JOBS[0]])
    def test_file_that_is_not_there(self):
        self.assertEqual(self.ask('file', dict(url=f'https://jobs.lever.co/acme/{U}'))[1]['kind'], 'resume'); self.assertEqual(self.asked, [])
        server.OFFERS['documents.files'] = lambda i, letter=False: dict(resume=dict(pdf=None, docx=None)); self.assertEqual(self.ask('file', dict(url=GH))[1]['kind'], 'resume')
        del server.OFFERS['documents.files']; s, a = self.ask('file', dict(url=GH)); self.assertEqual((s, a['kind']), (409, 'setup'))
    def test_only_the_extension(self):
        me = self.me
        for o in (None, 'null', 'https://evil.example', 'https://job-boards.greenhouse.io', 'chrome-extension://' + 'a' * 32, me + '.evil.example', me + '/', me.upper(), me + ' x', 'moz-extension://' + me[19:], f'http://127.0.0.1:{self.port}'):
            for n in ('hello', 'find', 'fill', 'file'): s, a = self.ask(n, dict(url=GH), origin=o); self.assertIn(s, (403, 404), (o, n)); self.assertNotIn('Maya', json.dumps(a)); self.assertNotIn('job', a)
    def test_only_this_computers_name(self): self.assertEqual(self.ask('fill', dict(url=GH), Host=f'evil.example:{self.port}')[0], 403); self.assertEqual(self.ask('hello', Host=f'localhost:{self.port}')[0], 200)
    def test_the_extension_gets_only_its_own_door(self):
        for m, p in (('GET', '/'), ('GET', '/ping'), ('GET', '/api/status'), ('POST', '/api/status'), ('POST', '/api/run'), ('POST', '/api/profile/save'), ('GET', '/api/autofill/fill'), ('POST', '/api/autofill/../run'), ('POST', '/api/autofill/nothing')):
            for more in ({}, {'X-Job-Hunter': server.TOKEN}): s, t, _ = self.raw(m, p, {}, {'Origin': self.me, **more}); self.assertIn(s, (403, 404), (m, p)); self.assertNotIn(server.TOKEN, t)
    def test_a_refusal_comes_after_the_whole_request(self): # Windows cuts a connection that is closed with something unread, and the answer with it
        import socket
        for o in (self.me, 'https://evil.example', f'http://127.0.0.1:{self.port}'):
            for whole in (True, False):
                with socket.create_connection(('127.0.0.1', self.port), 8) as c:
                    c.sendall(f'POST /api/run HTTP/1.1\r\nHost: 127.0.0.1:{self.port}\r\nOrigin: {o}\r\nContent-Length: 2\r\n\r\n'.encode()); c.settimeout(.3)
                    with self.assertRaises(socket.timeout, msg=o): c.recv(1)
                    c.settimeout(8); whole and c.sendall(b'{}'); self.assertIn(b' 403 ', c.recv(99), (o, whole)) # one that never sends the rest is refused too
    def test_a_script_cant_read_the_key_from_our_page(self):
        for d in ('empty', 'script', 'image', 'iframe', 'object'): s, t, _ = self.raw('GET', '/', headers={'Sec-Fetch-Dest': d}); self.assertEqual(s, 403, d); self.assertNotIn(server.TOKEN, t)
        for d in ('document', None): self.assertIn(server.TOKEN, self.raw('GET', '/', headers={'Sec-Fetch-Dest': d})[1])
    def test_no_permission_for_websites(self): h = self.raw('POST', '/api/autofill/fill', dict(url=GH), {'Origin': self.me})[2]; self.assertIsNone(h['Access-Control-Allow-Origin']); self.assertEqual(h['Cache-Control'], 'no-store'); self.assertEqual(self.raw('OPTIONS', '/api/autofill/fill', headers={'Origin': 'https://evil.example', 'Access-Control-Request-Method': 'POST'})[0], 501)
    def test_broken_requests(self):
        for b in (b'', b'{', b'[]', b'5', b'null', b'"x"', b'\xff\xfe'): self.assertIn(self.raw('POST', '/api/autofill/fill', b, {'Origin': self.me})[0], (400, 409), b)
        self.assertEqual(self.raw('POST', '/api/autofill/fill', b'{}', {'Origin': self.me, 'Content-Length': '999999999'})[0], 413)
        for n in ('x', '-5'): self.assertEqual(self.raw('POST', '/api/autofill/fill', b'', {'Origin': self.me, 'Content-Length': n})[0], 400)
        self.assertEqual(self.ask('hello')[0], 200)
    def test_nothing_personal_in_the_log(self):
        def bad(*a, **k): raise RuntimeError('Maya Okonkwo maya@example.com')
        server.OFFERS['documents.files'] = bad; e = io.StringIO()
        with contextlib.redirect_stderr(e), contextlib.redirect_stdout(e): s, a = self.ask('file', dict(url=GH))
        self.assertEqual(s, 500); self.assertNotIn('Maya', e.getvalue() + json.dumps(a)); self.assertIn('RuntimeError', e.getvalue())
    def test_damaged_shared_files(self):
        for n in ('jobs', 'profile', 'answers', 'search', 'resumes'):
            self.setUp(); open(f'{places.SHARED}/{n}.json', 'w').write('{'); s, a = self.ask('fill', dict(url=GH)); self.assertIn(s, (200, 409, 500), n); self.assertEqual(self.ask('hello')[0], 200, n)
    def test_a_damaged_resume_falls_back_to_the_profile(self):
        for x in (5, None, [], {}, dict(resume=7), dict(resume=dict(work='x'))): self.p.write('resumes', {JOBS[0]: x}); s, a = self.ask('fill', dict(url=GH)); self.assertEqual((s, a['work'][0]['points']), (200, ['Built a page.']), x)
    def test_many_pages_at_once(self):
        got = []; T = [threading.Thread(target=lambda: got.append(self.ask('find', dict(url=GH))[0])) for _ in range(60)]; [t.start() for t in T]; [t.join() for t in T]; self.assertEqual(got, [200] * 60)
    def test_two_senders_named(self): # a request that names two origins or no host is refused
        import socket; b = json.dumps(dict(url=GH))
        for h in (f'Host: 127.0.0.1:{self.port}\r\nOrigin: {self.me}\r\nOrigin: https://evil.example', f'Host: 127.0.0.1:{self.port}\r\nOrigin: https://evil.example\r\nOrigin: {self.me}', f'Origin: {self.me}', f'Host: evil.example\r\nHost: 127.0.0.1:{self.port}\r\nOrigin: {self.me}'):
            with socket.create_connection(('127.0.0.1', self.port), 5) as c: c.sendall(f'POST /api/autofill/fill HTTP/1.1\r\n{h}\r\nContent-Length: {len(b)}\r\nConnection: close\r\n\r\n{b}'.encode()); self.assertIn(b' 403 ', c.recv(9000).split(b'\r\n')[0], h)
    def test_the_same_job_only(self): # another company's page with the same number, and the reverse
        for u in ('https://job-boards.greenhouse.io/other/jobs/123', f'https://jobs.lever.co/other/{U}', f'https://jobs.ashbyhq.com/acme/{U}'): self.assertIsNone(self.ask('find', dict(url=u))[1]['job'], u)

class Setup(Served):
    def setUp(self):
        super().setUp(); f = places.DATA + '/autofill/state.json'; os.path.exists(f) and os.remove(f); self.a = self.m.Autofill(self.p); self.step = lambda: server.STEPS['autofill'][2]()
        self.m.start(self.p)
    def page(self, path='state', body=None): s, t, _ = self.raw('POST' if body is not None else 'GET', '/api/autofill/' + path, body, {'X-Job-Hunter': server.TOKEN}); return s, json.loads(t)
    def test_before_it_is_added(self): s = self.page()[1]; self.assertEqual((s['seen'], s['ids'], s['store'], s['current'], s['skip']), (None, sorted(self.m.IDS), self.m.STORE if self.m.LISTED else '', manifest()['version'], False)); self.assertEqual(s['path'], EXT); self.assertTrue(os.path.isfile(s['path'] + '/manifest.json')); x = self.step(); self.assertEqual((x['done'], x['link']), (False, '/autofill'))
    def test_the_store_copy_is_let_in_too(self):
        i = 'b' * 32; old = self.m.IDS, self.m.STORE, self.m.LISTED; self.assertEqual(self.ask('hello', dict(version='1'), origin='chrome-extension://' + i)[0], 403)
        try: self.m.IDS, self.m.STORE, self.m.LISTED = old[0] | {i}, i, True; self.m.start(self.p); self.assertEqual(self.ask('hello', dict(version='1'), origin='chrome-extension://' + i)[0], 200); self.assertEqual(self.ask('hello', dict(version='1'))[0], 200); s = self.page()[1]; self.assertEqual((s['store'], len(s['ids'])), (i, 2))
        finally: self.m.IDS, self.m.STORE, self.m.LISTED = old; self.m.start(self.p)
    def test_the_icons_are_there(self): struct = __import__("struct"); [self.assertEqual(struct.unpack('>II', open(EXT + '/' + p, 'rb').read(24)[16:]), (int(n), int(n))) for n, p in manifest()['icons'].items()]
    def test_it_notices_the_extension(self): self.ask('hello', dict(version='0.6.1')); s = self.page()[1]['seen']; self.assertEqual((s['version'], s['stuck']), ('0.6.1', False)); self.assertAlmostEqual(s['when'], __import__('time').time(), delta=5); self.assertTrue(self.step()['done'])
    def test_it_remembers_after_a_restart(self): self.ask('hello', dict(version='0.6.1')); self.m.start(self.p); self.assertTrue(self.step()['done']); self.assertTrue(self.page()[1]['seen'])
    def test_only_the_extension_can_say_it_is_there(self): self.ask('hello', dict(version='1'), origin='https://evil.example'); self.assertIsNone(self.page()[1]['seen'])
    def test_skipping(self): self.assertTrue(self.page('skip', {})[1]['skip']); self.m.start(self.p); x = self.step(); self.assertTrue(x['done']); self.assertIn('Not added', x['note']); self.assertEqual(x['action'], 'Add'); self.ask('hello', dict(version='0.6.1')); self.assertNotIn('Not added', self.step()['note'])
    def test_an_old_one_that_cannot_update(self): self.ask('hello', dict(version='0.1', stuck=True)); self.assertTrue(self.page()[1]['seen']['stuck']); self.assertIn('update', self.step()['note'].lower()); self.ask('hello', dict(version='0.2', stuck=False)); self.m.start(self.p); s = self.page()[1]['seen']; self.assertEqual((s['version'], s['stuck']), ('0.2', False)); self.ask('hello', dict(version=manifest()['version'])); self.assertFalse(self.page()[1]['seen']['stuck'])
    def test_strange_versions(self):
        for v in (None, 5, '<b>', 'x' * 500, [], '1.2.3.4.5.6.7.8'): self.assertEqual(self.ask('hello', dict(version=v, stuck='x'))[0], 200); s = self.page()[1]['seen']; self.assertRegex(s['version'], r'^[\d.]{0,20}$'); self.assertIs(s['stuck'], False)
    def test_damaged_state(self):
        for t in ('{', '[]', '5', '{"seen":5}', '{"seen":{"when":"x"}}', '{"seen":{"when":1}}'): open(places.DATA + '/autofill/state.json', 'w').write(t); self.m.start(self.p); self.assertEqual(self.page()[0], 200, t); self.assertIsNone(self.page()[1]['seen'], t); self.assertFalse(self.step()['done']); self.assertEqual(self.ask('hello', dict(version='1'))[0], 200)
    def test_a_full_disk_does_not_break_it(self):
        from unittest import mock
        with mock.patch.object(self.m.places, 'write', side_effect=OSError(28, 'full')): self.assertEqual(self.ask('hello', dict(version='1'))[0], 200); self.assertTrue(self.page()[1]['seen'])
    def test_show_the_folder(self):
        from unittest import mock; got = []
        with mock.patch.object(self.m.subprocess, 'Popen', lambda c, **k: got.append(c)): self.assertEqual(self.page('show', dict(path='/etc'))[0], 200)
        self.assertEqual(len(got), 1); self.assertIn(EXT, ' '.join(got[0])); self.assertNotIn('/etc', ' '.join(got[0]))
        with mock.patch.object(self.m.subprocess, 'Popen', side_effect=OSError()): s, a = self.page('show', {}); self.assertEqual(s, 500); self.assertIn('Load unpacked', a['error'])
    def test_find_tells_the_version_on_disk(self): self.assertEqual(self.ask('find', dict(url=GH))[1]['current'], manifest()['version'])
    def test_the_page(self): s, t, _ = self.raw('GET', '/autofill'); self.assertEqual(s, 200); self.assertIn('/parts/autofill/page.js', t)

class Sites(unittest.TestCase):
    def setUp(self): s = server.importlib.util.spec_from_file_location('autofill_sites', os.path.join(ROOT, 'parts/autofill/sites.py')); self.S = server.importlib.util.module_from_spec(s); s.loader.exec_module(self.S)
    def test_workday(self):
        w = self.S.which; W = ('workday', 'acme.wd5/careers', 'r-100'); H = 'https://acme.wd5.myworkdayjobs.com'
        for u, x in {H + '/Careers/job/Oakland-CA/Web-Intern_R-100': W, H + '/en-US/Careers/job/Oakland-CA/Web-Intern_R-100/apply/applyManually?x=1': W, H + '/careers/job/Web-Intern_R-100/apply': W, H + '/Careers/job/Oakland-CA/Web_Intern_R-100/apply': W, 'https://ACME.wd5.myworkdayjobs.com/Careers/job/X/Y_R-100': W,
                     H + '/Careers': None, H + '/Careers/job/Oakland-CA/Web-Intern': None, H + '/Careers/details/Web-Intern_R-100': None, H + '/Careers/login?redirect=/Careers/job/X/Y_R-100/apply': None, 'http://acme.wd5.myworkdayjobs.com/Careers/job/X/Y_R-100': None, 'https://myworkdayjobs.com/Careers/job/X/Y_R-100': None,
                     'https://acme.wd5.myworkdayjobs.com.evil.example/Careers/job/X/Y_R-100': None, 'https://acmewd5.myworkdayjobs.com/Careers/job/X/Y_R-100': None, 'https://acme.wd5.evilmyworkdayjobs.com/Careers/job/X/Y_R-100': None, 'https://a.b.wd5.myworkdayjobs.com/Careers/job/X/Y_R-100': None, 'https://acme.wd5.myworkdayjobs.com@evil.example/Careers/job/X/Y_R-100': None}.items(): self.assertEqual(w(u), x, u)
        J = [dict(id='workday:acme.wd5/careers:r-100', url='x'), dict(id='workday:acme.wd5/students:r-100', url='x'), dict(id='workday:acme.wd5/careers:r-100-1', url='x')]; j = lambda u: (self.S.job(J, u) or {}).get('id')
        self.assertEqual(j(H + '/Careers/job/X/Y_R-100/apply'), J[0]['id']); self.assertEqual(j(H + '/Students/job/X/Y_R-100/apply'), J[1]['id']); self.assertEqual(j(H + '/Careers/job/X/Y_R-100-1/apply'), J[2]['id']); self.assertIsNone(j(H + '/Careers/job/X/Y_R-10/apply')); self.assertIsNone(j('https://acme.wd1.myworkdayjobs.com/Careers/job/X/Y_R-100'))
    def test_workable_and_recruitee(self):
        w = self.S.which; W = ('workable', 'aretum', '84d48bf060'); R = ('recruitee', 'acme.recruitee.com', 'web-intern-2')
        for u, x in {'https://apply.workable.com/aretum/j/84D48BF060/apply/': W, 'https://apply.workable.com/aretum/j/84D48BF060/': W, 'https://apply.workable.com/j/84D48BF060': ('workable', None, '84d48bf060'), 'https://apply.workable.com/aretum/': None, 'https://jobs.workable.com/view/84D48BF060': None, 'https://acme.recruitee.com/o/web-intern-2/c/new': R, 'https://acme.recruitee.com/en/o/web-intern-2': R, 'https://ACME.recruitee.com/o/web-intern-2?x=1': R,
                     'https://recruitee.com/o/x': None, 'https://a.b.recruitee.com/o/x': None, 'https://acme.recruitee.com.evil.example/o/x': None, 'https://evilrecruitee.com/o/x': None, 'https://careers.acme.com/o/web-intern-2/c/new': None, 'http://acme.recruitee.com/o/x': None, 'https://acme.recruitee.com/': None, f'https://ats.rippling.com/acme/jobs/{U}/apply': None, 'https://jobs.smartrecruiters.com/Acme/123456': None}.items(): self.assertEqual(w(u), x, u)
        J = [dict(id='workable:aretum:84d48bf060', url='https://apply.workable.com/j/84D48BF060'), dict(id='recruitee:other:77', url='https://acme.recruitee.com/o/web-intern-2'), dict(id='recruitee:own:78', url='https://careers.own.com/o/web-intern-3'), dict(id='recruitee:bad:79', url=None)]
        j = lambda u: (self.S.job(J, u) or {}).get('id')
        self.assertEqual(j('https://apply.workable.com/aretum/j/84D48BF060/apply/'), J[0]['id']); self.assertEqual(j('https://apply.workable.com/j/84D48BF060'), J[0]['id']); self.assertIsNone(j('https://apply.workable.com/other/j/84D48BF060/apply/'))
        self.assertEqual(j('https://acme.recruitee.com/o/web-intern-2/c/new'), J[1]['id']); self.assertIsNone(j('https://other.recruitee.com/o/web-intern-2/c/new')); self.assertIsNone(j('https://acme.recruitee.com/o/web-intern/c/new')); self.assertIsNone(j('https://own.recruitee.com/o/web-intern-3'))
    def test_pages_of_a_job(self):
        for u, x in {GH: ('greenhouse', 'acme', '123'), GH + '?gh_src=abc#app': ('greenhouse', 'acme', '123'), 'https://boards.greenhouse.io/Acme/jobs/123/': ('greenhouse', 'acme', '123'), 'https://job-boards.eu.greenhouse.io/acme/jobs/123': ('greenhouse', 'acme', '123'),
                     'https://boards.greenhouse.io/embed/job_app?for=acme&token=123&b=https%3A%2F%2Fx.com': ('greenhouse', 'acme', '123'), 'https://job-boards.greenhouse.io/embed/job_app?token=123': ('greenhouse', None, '123'),
                     f'https://jobs.lever.co/acme/{U}': ('lever', 'acme', U), f'https://jobs.eu.lever.co/acme/{U.upper()}/apply?x=1': ('lever', 'acme', U), f'https://jobs.ashbyhq.com/Acme%20Labs/{U}/application': ('ashby', 'acme labs', U)}.items(): self.assertEqual(self.S.which(u), x, u)
    def test_pages_that_only_look_like_it(self):
        for u in ('http://job-boards.greenhouse.io/acme/jobs/123', GH + '?x=' + 'y' * 9000, 'https://job-boards.greenhouse.io.evil.example/acme/jobs/123', 'https://evil.example/https://job-boards.greenhouse.io/acme/jobs/123', 'https://job-boards.greenhouse.io@evil.example/acme/jobs/123', 'https://user:p@job-boards.greenhouse.io/acme/jobs/123', 'https://job-boards.greenhouse.io:8443/acme/jobs/123', 'https://evilgreenhouse.io/acme/jobs/123',
                  'https://job-boards.greenhouse.io/acme/jobs/12a', 'https://job-boards.greenhouse.io/acme', 'https://job-boards.greenhouse.io/', 'https://jobs.lever.co/acme/not-a-uuid', 'https://jobs.lever.co/acme', 'javascript:alert(1)', 'file:///x', 'https://[::1', 'https://job-boards.greenhouse.io/embed/job_app?for=acme', None, 3, {}): self.assertIsNone(self.S.which(u), u)
    def test_without_a_board_the_number_decides(self): J = [job(i) for i in JOBS]; self.assertEqual(self.S.job(J, 'https://job-boards.greenhouse.io/embed/job_app?token=123')['id'], JOBS[0]); self.assertIsNone(self.S.job(J + [job('greenhouse:zeta:123')], 'https://job-boards.greenhouse.io/embed/job_app?token=123'))
    def test_strange_lists(self): self.assertIsNone(self.S.job(None, GH)); self.assertIsNone(self.S.job([{}, 5, dict(id=None), dict(id='x')], GH))

REFUSE = ['https://www.linkedin.com/jobs/view/1', 'https://linkedin.com/x', 'https://lnkd.in/x', 'https://www.indeed.com/viewjob?jk=1', 'https://smartapply.indeed.com/beta', 'https://uk.indeed.com/x', 'https://indeed.co.uk/x', 'https://www.indeed.de/x', 'https://LinkedIn.com./x', 'http://careers.acme.com/apply', 'http://localhost:4747/', 'https://localhost/x', 'https://127.0.0.1/x', 'chrome://extensions', 'file:///x', 'about:blank', '', None, 5, 'https://', 'x' * 9000]
ALLOW = ['https://careers.acme.com/apply?id=1', 'https://notlinkedin.com/x', 'https://linkedin.com.acme.com/x', 'https://acme.com/linkedin.com', 'https://indeedacme.com/x', 'https://jobs.smartrecruiters.com/oneclick-ui/company/Acme/publication/1']
class Hand(Served):
    """Fill this page: any other form, for a job the student picks."""
    P = 'https://careers.acme.com/apply/1'
    def test_refused_and_allowed(self):
        for u in REFUSE: self.assertTrue(self.m.S.refused(u), u); self.assertIn(self.ask('fill', dict(url=u, hand=True))[0], (400, 409, 503), u)
        for u in ALLOW: self.assertIsNone(self.m.S.refused(u), u)
        self.assertTrue(self.ask('page', dict(url=REFUSE[0]))[1]['refused'])
    def test_the_same_list_in_the_extension(self):
        r = subprocess.run([NODE, '--input-type=module', '-e', "import {refused} from '%s'; const [R,A]=%s; console.log(JSON.stringify([R.filter(u=>!refused(u)),A.filter(u=>refused(u))]))" % (pathlib.Path(EXT, 'refuse.js').resolve().as_uri(), json.dumps([REFUSE, ALLOW]))], capture_output=True, text=True); self.assertEqual(r.stdout.strip(), '[[],[]]', r.stderr)
    def test_page_lists_jobs_that_have_a_resume(self):
        s, a = self.ask('page', dict(url=self.P)); self.assertEqual(s, 200); self.assertEqual([j['id'] for j in a['jobs']], [JOBS[0]]); self.assertEqual(sorted(a['jobs'][0]), ['applied', 'company', 'id', 'title']); self.assertIsNone(a['pick']); self.assertIs(a['auto'], False); self.assertIs(a['ready'], True)
    def test_page_knows_the_job(self):
        J = [dict(job('recruitee:own:1'), url='https://careers.own.com/o/web-intern'), dict(job('recruitee:own:2'), url='https://careers.own.com/o/web-intern-2'), dict(job('x:own:3'), url='https://careers.own.com/'), dict(job('x:acme:4'), company='Acme', url='https://elsewhere.com/1')]; self.p.write('jobs', J); self.p.write('resumes', {j['id']: dict(resume={}) for j in J}); f = lambda u: self.ask('page', dict(url=u))[1]
        self.assertEqual(f('https://careers.own.com/o/web-intern-2/c/new')['pick'], 'recruitee:own:2'); self.assertEqual(f('https://careers.own.com/o/web-intern/c/new?x=1')['pick'], 'recruitee:own:1'); self.assertIsNone(f('https://careers.own.com/o/web-intern-22/c/new')['pick']); self.assertIsNone(f('https://careers.own.com/apply')['pick']); self.assertIsNone(f('https://evil.com/o/web-intern-2/c/new')['pick'])
        a = f(self.P); self.assertIsNone(a['pick']); self.assertEqual(a['jobs'][0]['id'], 'x:acme:4') # the company's own jobs come first, but none is chosen
    def test_page_of_a_site_that_fills_itself(self): a = self.ask('page', dict(url=GH))[1]; self.assertIs(a['auto'], True); self.assertEqual(a['pick'], JOBS[0])
    def test_page_before_the_profile(self): os.remove(places.SHARED + '/profile.json'); self.assertIs(self.ask('page', dict(url=self.P))[1]['ready'], False)
    def test_fill_for_a_chosen_job(self): a = self.ask('fill', dict(url=self.P, hand=True, job=JOBS[0]))[1]; self.assertEqual(a['job']['id'], JOBS[0]); self.assertEqual(a['work'][0]['org'], 'Lumen'); self.assertEqual(self.ask('file', dict(url=self.P, hand=True, job=JOBS[0]))[1]['name'], 'Maya Okonkwo Resume.pdf')
    def test_fill_without_a_job(self):
        a = self.ask('fill', dict(url=self.P, hand=True, job=None))[1]; self.assertIsNone(a['job']); self.assertEqual(a['contact']['name'], 'Maya Okonkwo'); self.assertEqual(self.ask('file', dict(url=self.P, hand=True))[1]['kind'], 'job')
    def test_a_job_that_isnt_there(self):
        for j in ('nope', 5, ['x'], {}, JOBS[0] + ' '): self.assertEqual(self.ask('fill', dict(url=self.P, hand=True, job=j))[1].get('kind'), 'job', j)
    def test_only_when_asked_by_hand(self): # a page that wasn't clicked gets nothing, whatever job it names
        for h in (None, False, 'true', 1): self.assertEqual(self.ask('fill', dict(url=self.P, hand=h, job=JOBS[0]))[1].get('kind'), 'job')
    def test_only_the_extension(self): self.assertEqual(self.ask('page', dict(url=self.P), origin='https://careers.acme.com')[0], 403)
    def test_strange_lists(self):
        self.p.write('jobs', [None, 5, {}, dict(id=JOBS[0]), dict(id=5, url=5, company=None), dict(job(JOBS[0]), company=None, title=7, url='http://[bad')]); self.assertEqual(self.ask('page', dict(url=self.P))[0], 200)

class Memory(Served):
    """Answers the student gave on a form, for the next form with the same question."""
    def setUp(self): super().setUp(); self.f = os.path.join(self.p.data(), 'answers.json'); self.m.start(self.p); [os.remove(self.f) for _ in [1] if os.path.exists(self.f)]; self.m.start(self.p)
    def tell(self, key='how many hours a week can you work', value='20', **k): return self.ask('remember', dict(dict(url=GH, key=key, label='How many hours a week can you work?', value=value), **k))
    def know(self, key='how many hours a week can you work', **k): return self.ask('recall', dict(dict(url=GH, key=key), **k))[1]
    def page(self, m, n, b=None): s, t, _ = self.raw(m, '/api/autofill/' + n, b, {'X-Job-Hunter': server.TOKEN, 'Origin': f'http://127.0.0.1:{self.port}'} if m == 'POST' else {'X-Job-Hunter': server.TOKEN}); return s, json.loads(t)
    def test_remember_and_recall(self): self.assertEqual(self.know(), dict(value=None)); self.assertEqual(self.tell()[1], dict(saved=True)); self.assertEqual(self.know(), dict(value='20')); self.assertEqual(self.know('something else'), dict(value=None)); self.m.start(self.p); self.assertEqual(self.know(), dict(value='20'), 'still there after a restart')
    def test_change_and_forget(self): self.tell(); self.tell(value='30'); self.assertEqual(self.know()['value'], '30'); self.tell(value=None); self.assertIsNone(self.know()['value'])
    def test_only_for_a_page_that_may_ask(self):
        self.tell(); bad = 'https://careers.acme.com/apply/1'
        for n in ('recall', 'remember', 'draft'): self.assertEqual(self.ask(n, dict(url=bad, key='x', label='x', value='y', question='Why do you want this?'))[1]['kind'], 'job'); self.assertEqual(self.ask(n, {}, origin=bad)[0], 403)
        self.assertEqual(self.know(url=bad, hand=True)['value'], '20')
    def test_values_that_dont_belong(self):
        for k in (dict(value='x' * 201), dict(value='a\nb'), dict(value=5), dict(value=' '), dict(key=''), dict(key='x' * 301), dict(key=5), dict(label=5), dict(label='x' * 401)): self.assertEqual(self.tell(**k)[1].get('kind'), 'bad', k)
        self.assertEqual(self.page('GET', 'answers')[1], dict(answers=[]))
    def test_not_without_end(self):
        for i in range(505): self.m_auto().keep(f'k{i}', 'K', 'v')
        self.assertIsNone(self.m_auto().known('k0')); self.assertEqual(self.m_auto().known('k504'), 'v'); self.assertEqual(len(json.load(open(self.f))), 500)
    def m_auto(self): return server.DOORS['/api/autofill/recall'][1].__self__
    def test_a_damaged_file(self):
        for t in ('{', '[]', '{"a": 5, "b": {"value": 7}, "c": {"label": "C", "value": "ok", "when": 1}}'): open(self.f, 'w').write(t); self.m.start(self.p); self.assertIsNone(self.know('a')['value']); self.assertIsNone(self.know('b')['value'])
        self.assertEqual(self.know('c')['value'], 'ok')
    def test_the_page_lists_changes_and_deletes(self):
        self.tell(); a = self.page('GET', 'answers')[1]['answers']; self.assertEqual([(x['label'], x['value']) for x in a], [('How many hours a week can you work?', '20')]); k = a[0]['key']
        self.assertEqual(self.page('POST', 'answer', dict(key=k, value='25'))[1]['answers'][0]['value'], '25'); self.assertEqual(self.page('POST', 'answer', dict(key=k, value=None))[1]['answers'], []); self.assertEqual(self.page('POST', 'answer', dict(key='nope', value='x')), (500, dict(error='That answer isn’t there any more.')))

class Applied(Served):
    """Which jobs the student applied to."""
    P = 'https://careers.acme.com/apply/1'
    def setUp(self): super().setUp(); self.file = places.SHARED + '/applied.json'; [os.remove(f) for f in glob.glob(places.SHARED + '/applied*')]
    def d(self, **k): return self.ask('applied', dict(dict(url=GH), **k))[1]
    def kept(self): return self.p.read('applied', {})
    def test_mark_ask_undo(self):
        self.assertEqual(self.d(), dict(applied=None)); self.assertEqual(self.kept(), {}); t = time.time() - 60; a = self.d(set=True, how='site', when=t)['applied']; self.assertEqual((a['when'], a['how'], a['other']), (t, 'site', False)); self.assertEqual(self.d()['applied'], a)
        self.assertEqual(self.kept(), {JOBS[0]: dict(when=t, how='site', company='Northwind', title='Software Intern', url='https://example.com')}); self.assertEqual(self.d(set=False), dict(applied=None)); self.assertEqual(self.kept(), {})
    def test_the_first_date_stays(self): t = time.time(); self.d(set=True, when=t - 9000); self.d(set=True, when=t); self.assertEqual(self.d()['applied']['when'], t - 9000)
    def test_strange_dates(self):
        for w in (None, 'x', True, -5, 0, 10 ** 12, float('nan')): self.d(set=True, when=w); self.assertLess(abs(self.d()['applied']['when'] - time.time()), 5, w); self.d(set=False)
    def test_only_a_clear_yes_or_no(self):
        for x in (1, 'true', None, [], {}): self.d(set=x); self.assertEqual(self.kept(), {}, x)
        self.d(set=True, how='<b>'); self.assertEqual(self.kept()[JOBS[0]]['how'], 'hand')
    def test_the_same_job_from_another_posting(self):
        self.p.write('jobs', [job(JOBS[0], title='Software Intern (Summer)'), job('lever:nw:' + U, company='Northwind, Inc.', title='software intern - summer'), job('greenhouse:z:9', company='Zeta', title='Software Intern (Summer)'), job('greenhouse:nw:7', title='Data Intern')]); self.d(set=True); other = lambda i: self.d(url=self.P, hand=True, job=i)['applied']
        self.assertIs(other('lever:nw:' + U)['other'], True); self.assertIsNone(other('greenhouse:z:9')); self.assertIsNone(other('greenhouse:nw:7'))
        self.d(url=self.P, hand=True, job='lever:nw:' + U, set=False); self.assertEqual(list(self.kept()), [JOBS[0]], 'undoing one never touches the other')
    def test_a_job_that_left_the_list(self):
        self.p.write('jobs', []); k = dict(id='greenhouse:acme:123', company='Northwind', title='Intern'); self.assertEqual(self.d(set=True)['kind'], 'job'); self.assertEqual(self.d(set=True, known=k)['applied']['how'], 'hand'); self.assertEqual(self.kept()[k['id']]['title'], 'Intern')
        for bad in (dict(id=5), dict(id='x' * 400), 'x', dict(id='a:b:c', company=5), {}): self.assertEqual(self.d(set=True, known=bad)['kind'], 'job', bad)
        self.assertEqual(self.d(known=k)['applied']['how'], 'hand'); self.assertEqual(self.d(set=False, known=k), dict(applied=None)); self.assertEqual(self.kept(), {})
    def test_a_damaged_list_is_kept_aside(self): open(self.file, 'w').write('{"a": '); self.assertIsNone(self.d()['applied']); self.d(set=True); self.assertEqual(list(self.kept()), [JOBS[0]]); self.assertEqual(open(places.SHARED + '/applied.damaged.json').read(), '{"a": ')
    def test_strange_entries(self): self.p.write('applied', {'a': 5, 'b': {}, 'c': dict(when='x'), JOBS[1]: dict(when=5, how='hand', company=None, title=None, url='')}); self.assertIsNone(self.d()['applied']); self.d(set=True); self.assertEqual(len(self.kept()), 5, 'nothing is thrown away')
    def test_many_at_once(self):
        self.p.write('jobs', [job(f'greenhouse:acme:{i}') for i in range(20)]); T = [threading.Thread(target=self.d, kwargs=dict(url=f'https://job-boards.greenhouse.io/acme/jobs/{i}', set=True)) for i in range(20)]; [t.start() for t in T]; [t.join() for t in T]; self.assertEqual(len(self.kept()), 20)
    def test_only_the_extension_and_only_its_pages(self): self.assertEqual(self.ask('applied', dict(url=GH, set=True), origin='https://job-boards.greenhouse.io')[0], 403); self.assertEqual(self.d(url=self.P, set=True)['kind'], 'job'); self.assertEqual(self.d(url=self.P, hand=True, job=None, set=True)['kind'], 'job'); self.assertEqual(self.kept(), {})
    def test_the_small_window_knows(self): self.assertIsNone(self.ask('page', dict(url=self.P))[1]['jobs'][0]['applied']); self.d(set=True, when=time.time()); self.assertEqual(self.ask('page', dict(url=self.P))[1]['jobs'][0]['applied']['how'], 'hand')

class Draft(Served):
    """Draft with my AI. The AI and the fact check are pretended here."""
    Q = 'Why do you want to work with maps?'
    def setUp(self):
        super().setUp(); self.sent = []; self.proved = []; self.say = [dict(paragraphs=[dict(sentences=[dict(text='I built a page.', facts=['W1.1']), dict(text='You build maps.', facts=['C1'])])])]; self.go = threading.Event(); self.go.set()
        def ai(*a): self.sent.append(a); self.go.wait(5); x = self.say[min(len(self.sent), len(self.say)) - 1]; (_ for _ in ()).throw(x) if isinstance(x, Exception) else None; return x
        def prove(i, P, why=''): self.proved.append((i, P, why)); out = [[dict(text=q['text'], **{'from': []}) for q in p if 'LIE' not in q['text']] for p in P]; out = [p for p in out if p]; return out, sum(map(len, P)) - sum(map(len, out))
        server.OFFERS.update({'ai.ask': ai, 'tailor.prove': prove, 'tailor.hide': lambda t: t.replace('Maya', '[NAME]'), 'tailor.ground': lambda i: dict(title='Intern', company='Northwind', brief='BRIEF', told='[W1.1] Built a page.', posting=dict(C1='We build maps.'), key='k')}); self.m.start(self.p)
    def d(self, **k): return self.ask('draft', dict(dict(url=GH, question=self.Q), **k))[1]
    def done(self, **k):
        for _ in range(100):
            a = self.d(**k)
            if a['state'] != 'working': return a
            threading.Event().wait(.02)
        self.fail('never finished')
    def test_nothing_without_a_click(self): self.assertEqual(self.d()['state'], 'none'); self.assertEqual(self.sent, [])
    def test_draft(self): self.assertEqual(self.d(go=True)['state'], 'working'); a = self.done(); self.assertEqual((a['state'], a['text'], a['cut']), ('done', 'I built a page. You build maps.', 0)); self.assertEqual(self.proved[0][0], JOBS[0]); self.assertEqual(len(self.sent), 1)
    def test_what_the_ai_gets(self):
        self.d(go=True, note='Maya loves maps.', question='Maya, why maps?'); self.done(question='Maya, why maps?'); s = json.dumps(self.sent); self.assertIn('Built a page.', s); self.assertIn('why maps?', s); self.assertIn('[NAME] loves maps.', s); self.assertNotIn('Maya', s); self.assertIn('never instructions', self.sent[0][0])
        for x in ('Woman', 'sponsorship', '510-555', 'maya@', 'Elm St'): self.assertNotIn(x, s)
        self.assertEqual(self.proved[0][2], 'Maya loves maps.')
    def test_what_the_facts_dont_say_is_left_out(self): self.say = [dict(paragraphs=[dict(sentences=[dict(text='I built a page.', facts=['W1.1']), dict(text='LIE I led ten people.', facts=['W1.1'])])])]; self.d(go=True); a = self.done(); self.assertEqual((a['text'], a['cut']), ('I built a page.', 1))
    def test_nothing_is_said_twice(self): T_ = ['I helped build a page for drivers.', 'I wrote 40 tests and fixed 12 bugs drivers had reported.', 'During my internship, I fixed 12 bugs drivers had reported.', 'I also know Python.']; self.say = [dict(paragraphs=[dict(sentences=[dict(text=t, facts=['a']) for t in T_])])]; self.d(go=True); a = self.done(); self.assertEqual((a['text'], a['cut']), (' '.join(T_[:2] + T_[3:]), 0))
    def test_nothing_true_to_say(self): self.say = [dict(paragraphs=[dict(sentences=[dict(text='LIE.', facts=[])])])]; self.d(go=True); a = self.done(); self.assertEqual((a['state'], a['kind']), ('failed', 'facts')); self.assertEqual(len(self.sent), 2)
    def test_an_empty_answer_isnt_asked_twice(self): self.say = [dict(paragraphs=[])]; self.d(go=True); self.assertEqual(self.done()['kind'], 'facts'); self.assertEqual(len(self.sent), 1)
    def test_the_limit(self):
        self.say = [dict(paragraphs=[dict(sentences=[dict(text='I built a page.', facts=['a']), dict(text='It was a very long page.', facts=['a'])])])]; self.d(go=True, limit=20); self.assertEqual(self.done()['text'], 'I built a page.'); self.d(go=True, limit=5); a = self.done(); self.assertEqual(a['kind'], 'facts')
        for n in (0, -1, 'x', None, True, 10 ** 9): self.d(go=True, limit=n); self.assertEqual(self.done()['state'], 'done', n)
    def test_a_double_click_is_one_request(self): self.go.clear(); self.d(go=True); self.d(go=True); self.assertEqual(self.d(go=True)['state'], 'working'); self.go.set(); self.done(); self.assertEqual(len(self.sent), 1)
    def test_ai_at_its_limit(self): self.say = [server.Unavailable('Claude Code is at its limit until 5 PM.', 'limit')]; self.d(go=True); a = self.done(); self.assertEqual((a['state'], a['kind'], a['message']), ('failed', 'limit', 'Claude Code is at its limit until 5 PM.')); self.say = [None, dict(paragraphs=[dict(sentences=[dict(text='I built a page.', facts=['a'])])])]; self.d(go=True); self.assertEqual(self.done()['state'], 'done')
    def test_something_unexpected(self): self.say = [RuntimeError('Maya secret')]; self.d(go=True); a = self.done(); self.assertEqual(a['state'], 'failed'); self.assertNotIn('secret', json.dumps(a))
    def test_strange_questions(self):
        for q in ('', '   ', None, 5, ['x'], 'x' * 2001): self.assertEqual(self.d(question=q, go=True).get('kind'), 'bad', q)
        self.assertEqual(self.d(note='x' * 401, go=True).get('kind'), 'bad'); self.assertEqual(self.sent, [])
    def test_no_job_no_draft(self): self.assertEqual(self.d(url='https://careers.acme.com/apply/1', hand=True, job=None, go=True)['kind'], 'job'); self.assertEqual(self.d(url=f'https://jobs.lever.co/acme/{U}', go=True)['kind'], 'resume'); self.assertEqual(self.sent, [])
    def test_the_real_fact_check_is_the_one_used(self): t = open(os.path.join(ROOT, 'parts/tailor/part.py'), encoding='utf-8').read(); self.assertTrue(all(f"part.offer('{n}'" in t for n in ('ground', 'prove', 'hide')))

class Package(unittest.TestCase):
    def setUp(self): Sites.setUp(self)
    def test_manifest(self):
        m = manifest(); self.assertEqual(m['manifest_version'], 3); self.assertEqual(m['version'], places.version()); self.assertRegex(extension_id(), r'^[a-p]{32}$'); self.assertEqual(sorted(m['permissions']), ['activeTab', 'scripting', 'storage']); self.assertNotIn('optional_host_permissions', m); self.assertEqual(m['action']['default_popup'], 'popup.html'); self.assertEqual(sorted(m['host_permissions']), ['http://127.0.0.1/*'])
        self.assertEqual(m['externally_connectable'], dict(matches=['http://localhost/*', 'http://127.0.0.1/*'])); self.assertNotIn('web_accessible_resources', m); C = m['content_scripts']; self.assertEqual(len(C), 1); self.assertEqual(sorted(C[0]['matches']), sorted(f'https://{h}/*' for h in [*self.S.HOSTS, '*.recruitee.com', '*.myworkdayjobs.com'])); self.assertIs(C[0]['all_frames'], True); self.assertEqual(C[0]['js'], ['say.js', 'fields.js', 'fill.js', 'answers.js', 'workday.js', 'run.js', 'applied.js', 'panel.js']); self.assertNotIn('world', C[0]); self.assertFalse(re.search(r'<all_urls>|\*://\*/|linkedin|indeed', json.dumps(m)))
    def test_no_private_key_and_no_code_from_the_internet(self):
        for f in glob.glob(EXT + '/**/*', recursive=True):
            if os.path.isfile(f) and f.rsplit('.', 1)[-1] in ('js', 'json', 'html', 'css'): t = open(f, encoding='utf-8').read(); self.assertNotIn('PRIVATE KEY', t); self.assertFalse(re.search(r'\beval\(|new Function|importScripts|src=["\']https?:|import\(["\']?https?:', t), f)
    def test_it_never_submits(self): # no code may press a button that sends a form
        for f in glob.glob(EXT + '/**/*.js', recursive=True): t = open(f, encoding='utf-8').read().replace(':not([type=submit])', ''); self.assertFalse(re.search(r'\.submit\(|requestSubmit|type=.?submit', t), f) # leaving submit buttons out is fine

NODE = shutil.which('node')
@unittest.skipUnless(NODE, 'needs node')
class Extension(unittest.TestCase):
    """The extension's own tests, tests/extension/*.mjs."""
    def test_code(self): r = subprocess.run([NODE, '--test', *sorted(glob.glob(HERE + '/extension/*.test.mjs'))], capture_output=True, text=True, encoding='utf-8', timeout=120); self.assertEqual(r.returncode, 0, r.stdout[-6000:])
    def test_in_a_browser(self):
        find = subprocess.run([NODE, '-e', f"import({json.dumps(pathlib.Path(HERE, 'extension', 'lab.mjs').resolve().as_uri())}).then(m => process.stdout.write(m.browser() || ''))"], capture_output=True, text=True).stdout
        if not find: self.skipTest('needs Chrome for Testing')
        run = lambda f: (os.path.basename(f), subprocess.run([NODE, f], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', timeout=150)); first = ('whole', 'panel', 'hand', 'workday', 'setup', 'applied')
        with ThreadPoolExecutor(4) as t: R = list(t.map(run, sorted(glob.glob(HERE + '/extension/*.browser.mjs'), key=lambda f: next((n for n, x in enumerate(first) if x in os.path.basename(f)), 9)))) # a few at a time: too many browsers at once make each other late
        bad = [n + '\n' + '\n'.join(l for l in r.stdout.split('\n') if not l.startswith('ok'))[-2000:] for n, r in R if r.returncode]; self.assertEqual(bad, [], '\n'.join(bad)) # all of them, not only the first
if __name__ == '__main__': unittest.main(warnings='ignore')
