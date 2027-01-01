"""Checks the files a student uploads. Uses only made-up people. The AI is PRETEND. Classes named Real start your own Chrome or Edge, invisibly. Run: python3 tests/test_documents.py [Class]"""
import importlib.util, json, os, re, sys, tempfile, threading, time, unittest, zipfile
import xml.etree.ElementTree as ET
sys.dont_write_bytecode = True; ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.environ['JOBHUNTER_HOME'] = tempfile.mkdtemp(); sys.path.insert(0, ROOT)
from base import places, server
def load(n, part='documents'):
    s = importlib.util.spec_from_file_location(f'{part}_{n}', f'{ROOT}/parts/{part}/{n}.py'); m = importlib.util.module_from_spec(s); sys.modules[s.name] = m; s.loader.exec_module(m); return m
L, P, D = load('layout'), load('pdf'), load('word')
C = dict(name='Maya Okonkwo', email='maya@example.edu', phone='(415) 555-0142', street='12 Elm St', city='Oakland', state='CA', zip='94601', linkedin='https://www.linkedin.com/in/mayaok/', github='github.com/mayaok')
def resume(**k):
    return {**json.loads(json.dumps(dict(order=['summary', 'education', 'work', 'projects', 'skills', 'extras'], pages=1, summary='Computer science student who built a React page used by 40 people.',
        education=[dict(school='San Jose State University', degree='Bachelor of Science', field='Computer Science', start='Aug 2024', end='May 2028', gpa='3.7', place='San Jose, CA')],
        work=[dict(title='Software Intern', org='Lumen Freight', place='Oakland, CA', start='Jun 2026', end='Aug 2026', points=['Built a tracking page in React for 40 dispatchers', 'Cut load time from 9 seconds to 2'])],
        projects=[dict(name='Tidepool', link='tidepool.example.org', tools=['Python', 'SQLite'], start='', end='', points=['Made a tide alert app'])],
        skills=[dict(group='Languages', items=['Python', 'TypeScript', 'C++'])], extras=['Spanish, fluent']))), **k}
def big(n=9, m=6): return resume(work=[dict(title=f'Job {i}', org='Org', place='', start='2020', end='2021', points=[f'Did thing number {i}.{j} for a team, with enough words in it to take up a line and a bit more on the page of a resume' for j in range(m)]) for i in range(n)])
def read(p):
    with open(p, 'rb') as f: return f.read()
def flat(B): return '\n'.join(L.text(b) for b in B)

class Layout(unittest.TestCase):
    def test_order_and_headings(self):
        t = flat(L.resume(C, resume())); at = [t.index(x) for x in ('Maya Okonkwo', 'Oakland, CA', 'SUMMARY', 'EDUCATION', 'EXPERIENCE', 'PROJECTS', 'SKILLS', 'ADDITIONAL')]; self.assertEqual(at, sorted(at))
        t = flat(L.resume(C, resume(order=['work', 'education']))); self.assertLess(t.index('EXPERIENCE'), t.index('EDUCATION')); self.assertNotIn('SKILLS', t)
    def test_own_sections_and_headings(self):
        r = resume(order=['summary', 'projects', 'Z1', 'work'], titles=dict(projects='Software Projects'), sections=[dict(key='Z1', title='Volunteer Experience', points=['Tutored children on Saturdays'])]); t = flat(L.resume(C, r)); at = [t.index(x) for x in ('SUMMARY', 'SOFTWARE PROJECTS', 'VOLUNTEER EXPERIENCE', 'Tutored children', 'EXPERIENCE\nSoftware')]; self.assertEqual(at, sorted(at)); self.assertNotIn('\nPROJECTS', t)
    def test_one_group_called_skills_needs_no_label(self): t = flat(L.resume(C, resume(skills=[dict(group='Skills', items=['Python', 'Git'])]))); self.assertIn('SKILLS\nPython, Git', t); t = flat(L.resume(C, resume(skills=[dict(group='Skills', items=['Python']), dict(group='Tools', items=['Git'])]))); self.assertIn('Skills: Python\nTools: Git', t)
    def test_a_section_that_is_not_there(self): t = flat(L.resume(C, resume(order=['work', 'Z1', 'nonsense']))); self.assertIn('EXPERIENCE', t); self.assertNotIn('NONSENSE', t); self.assertNotIn('Z1', t)
    def test_an_odd_heading_is_only_text(self): h = L.html(L.resume(C, resume(titles=dict(work='<b>x</b>')))); self.assertNotIn('<b>X</b>', h); self.assertNotIn('<b>x</b>', h)
    def test_everything_is_on_it(self):
        t = flat(L.resume(C, resume()))
        for x in ('maya@example.edu', '(415) 555-0142', 'linkedin.com/in/mayaok', 'github.com/mayaok', 'San Jose State University', 'Bachelor of Science, Computer Science', 'GPA 3.7', 'Aug 2024 – May 2028', 'Software Intern', 'Lumen Freight', 'Jun 2026 – Aug 2026', 'Built a tracking page in React for 40 dispatchers', 'Tidepool', 'Python, SQLite', 'Languages: Python, TypeScript, C++', 'Spanish, fluent'): self.assertIn(x, t)
    def test_the_street_stays_out(self): t = flat(L.resume(C, resume())); self.assertNotIn('Elm', t); self.assertNotIn('94601', t)
    def test_empty_things_leave_no_trace(self):
        t = flat(L.resume(dict(name='Li'), resume(order=['summary', 'work', 'education'], summary='', education=[dict(school='X College', degree='', field='', start='', end='', gpa='', place='')], work=[dict(title='', org='Shop', place='', start='', end='Present', points=[])]))); self.assertNotIn('SUMMARY', t); self.assertNotIn(' – ', t); self.assertNotIn('GPA', t); self.assertNotIn(', ,', t); self.assertNotIn('None', t); self.assertIn('Shop', t)
    def test_links_work_and_only_safe_ones(self):
        h = L.html(L.resume(C, resume())); self.assertIn('href="mailto:maya@example.edu"', h); self.assertIn('href="https://www.linkedin.com/in/mayaok/"', h); self.assertIn('href="https://github.com/mayaok"', h); self.assertIn('href="https://tidepool.example.org"', h)
        h = L.html(L.resume(dict(C, website='javascript:alert(1)'), resume())); self.assertNotIn('href="javascript', h)
    def test_text_is_never_code(self):
        bad = '<img src=x onerror=alert(1)><script>1</script>&amp;'; r = resume(summary=bad); r['work'][0]['points'] = [bad]; r['work'][0]['title'] = bad; r['skills'][0]['group'] = bad; h = L.html(L.resume(dict(C, name=bad), r)); self.assertNotIn('<img', h); self.assertNotIn('<script', h); self.assertIn('&amp;amp;', h)
    def test_nothing_is_loaded_from_elsewhere(self): h = L.html(L.resume(C, resume())); self.assertIsNone(re.search(r'\bsrc=|url\(|@import|<link', h)); self.assertIn("default-src 'none'", h)
    def test_input_unchanged(self): r = resume(); a = json.dumps(r); L.html(L.resume(C, r)); self.assertEqual(a, json.dumps(r))
    def test_file_name(self):
        self.assertEqual(L.filename(C, 'Resume', 'pdf'), 'Maya Okonkwo Resume.pdf'); self.assertEqual(L.filename({}, 'Resume', 'pdf'), 'Resume.pdf'); self.assertEqual(L.filename(dict(name='José Ñúñez-O’Neil'), 'Cover Letter', 'docx'), 'José Ñúñez-O’Neil Cover Letter.docx'); self.assertEqual(L.filename(dict(name='李 明'), 'Resume', 'pdf'), '李 明 Resume.pdf')
        n = L.filename(dict(name='../../a:b*c?"<>|\\\n.' + 'x' * 400), 'Resume', 'pdf'); self.assertIsNone(re.search(r'[\\/:*?"<>|\n]', n)); self.assertLess(len(n), 100); self.assertFalse(n.startswith('.'))

class Look(unittest.TestCase):
    """The headline, what a project is, and words in bold: the same in the PDF and in Word."""
    def r(self, **k): r = resume(headline='Student whose page 40 dispatchers use', **k); r['projects'][0].update(about='Tide alerts <for> surfers', bold=['tide alert']); r['work'][0]['bold'] = ['40 dispatchers', '']; return r
    def word(self, r): d = tempfile.mkdtemp(); D.save(L.resume(C, r), 0, d + '/x.docx'); return zipfile.ZipFile(d + '/x.docx').read('word/document.xml').decode('utf-8')
    def test_where_they_stand(self): B = L.resume(C, self.r()); self.assertEqual([b[0] for b in B[:3]], ['name', 'tag', 'contact']); t = flat(B).split('\n'); n = next(i for i, x in enumerate(t) if x.startswith('Tidepool')); self.assertEqual(t[n + 1:n + 3], ['Tide alerts <for> surfers', 'Made a tide alert app'])
    def test_bold_in_the_line(self): b = next(b for b in L.resume(C, self.r()) if b[0] == 'bullet'); self.assertEqual(b[1], [('Built a tracking page in React for ', False, None), ('40 dispatchers', True, None)]); self.assertEqual(L.text(b), 'Built a tracking page in React for 40 dispatchers')
    def test_html(self): h = L.html(L.resume(C, self.r())); [self.assertIn(x, h) for x in ('<p class=t>Student whose page 40 dispatchers use</p>', '<b>40 dispatchers</b>', 'Made a <b>tide alert</b> app', 'Tide alerts &lt;for&gt; surfers')]
    def test_word(self): x = self.word(self.r()); self.assertRegex(x, r'<w:b/></w:rPr><w:t xml:space="preserve">40 dispatchers'); self.assertIn('Student whose page', x); self.assertIn('Tide alerts &lt;for&gt; surfers', x); __import__('xml.dom.minidom').dom.minidom.parseString(x)
    def test_a_resume_from_before(self): self.assertEqual(L.resume(C, resume()), L.resume(C, resume(headline='', projects=[dict(resume()['projects'][0], about='', bold=[''])]))); self.assertNotIn('tag', [b[0] for b in L.resume(C, resume())])
    def test_bold_that_is_not_there(self): r = self.r(); r['work'][0]['bold'] = ['moon', 'sun', 'x']; self.assertEqual(len(next(b for b in L.resume(C, r) if b[0] == 'bullet')[1]), 1)
    def test_still_fits_one_page_and_keeps_bold_with_its_line(self): r = big(3, 9); r['headline'] = 'Student'; [x.update(bold=['thing number'] * 9) for x in r['work']]; x, _, out, n = P.fit(C, r, lambda B, level: 1 if len(B) < 25 else 2); self.assertEqual(n, 1); self.assertTrue(out); self.assertEqual(x['headline'], 'Student')
class Fit(unittest.TestCase):
    """A pretend printer: pages are counted from the amount of text and its size."""
    def printer(self, room): self.seen = []; return lambda blocks, level: self.seen.append(level) or max(1, -(-int(sum(1 + len(L.text(b)) // 100 for b in blocks) * L.LEVELS[level]['size'] * L.LEVELS[level]['line'] * 10) // room))
    def test_a_short_one_stays_large(self): r, level, out, n = P.fit(C, resume(), self.printer(9000)); self.assertEqual((level, out, n, self.seen), (0, [], 1, [0])); self.assertEqual(r, resume())
    def test_smaller_before_anything_goes(self):
        x = sum(1 + len(L.text(b)) // 100 for b in L.resume(C, big(3, 5))); S = L.LEVELS[-1]; r, level, out, n = P.fit(C, big(3, 5), self.printer(int(x * S['size'] * S['line'] * 10) + 5)); self.assertEqual((level, out, n), (len(L.LEVELS) - 1, [], 1))
    def test_then_the_least_relevant_line_goes_and_is_said(self):
        b = big(); r, level, out, n = P.fit(C, b, self.printer(5000)); self.assertEqual(n, 1); self.assertTrue(out); self.assertEqual(level, len(L.LEVELS) - 1); self.assertIn(b['work'][0]['points'][0], r['work'][0]['points']); self.assertEqual(b, big())
        have = flat(L.resume(C, r)); [self.assertNotIn(x, have) for x in out]; every = [q for e in b['work'] for q in e['points']]; self.assertEqual(sorted([q for e in r['work'] for q in e['points']] + [x for x in out if x in every]), sorted(every))
    def test_two_pages_may_be_two(self): r, level, out, n = P.fit(C, dict(big(4, 5), pages=2), self.printer(5000)); self.assertLessEqual(n, 2); self.assertEqual(out, [])
    def test_smallest_text_is_readable(self): self.assertGreaterEqual(min(x['size'] for x in L.LEVELS), 10); self.assertEqual([x['size'] for x in L.LEVELS], sorted((x['size'] for x in L.LEVELS), reverse=True))
    def test_own_sections_get_shorter_too(self):
        r = resume(order=['work', 'Z1'], sections=[dict(key='Z1', title='Design', points=[f'Point {i}' for i in range(5)])]); out = []
        while (x := P.shorten(r)) is not None: out.append(x)
        self.assertEqual(out[:4], ['Point 4', 'Point 3', 'Point 2', 'Point 1']); self.assertIn('Point 0', out); self.assertEqual(r['sections'], []); self.assertTrue(r['work'][0]['points'])
    def test_it_always_ends(self): r, level, out, n = P.fit(C, big(), lambda b, l: 3); self.assertEqual(n, 3); self.assertTrue(r['work'][0]['title'])
    def test_few_prints(self): P.fit(C, big(9, 6), self.printer(3500)); self.assertLessEqual(len(self.seen), 14)
    def test_an_unordered_section_is_not_counted_as_removed(self): r, l, out, n = P.fit(C, dict(big(), order=['work']), self.printer(3000)); self.assertNotIn('Spanish, fluent', out)

class Word(unittest.TestCase):
    def make(self, B=None, level=0): f = os.path.join(tempfile.mkdtemp(), 'a.docx'); D.save(B or L.resume(C, resume()), level, f, 'Maya Okonkwo Resume'); return zipfile.ZipFile(f)
    def text(self, z): N = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'; return '\n'.join(''.join('\t' if t.tag == N + 'tab' else t.text or '' for r in p.iter(N + 'r') for t in r if t.tag in (N + 't', N + 'tab')) for p in ET.fromstring(z.read('word/document.xml')).iter(N + 'p'))
    def test_every_file_inside_is_valid(self):
        z = self.make(); self.assertIsNone(z.testzip()); [ET.fromstring(z.read(n)) for n in z.namelist()]
        for n in ('[Content_Types].xml', '_rels/.rels', 'word/document.xml', 'word/_rels/document.xml.rels', 'word/styles.xml', 'word/numbering.xml'): self.assertIn(n, z.namelist())
    def test_same_words_as_the_page(self): B = L.resume(C, resume()); self.assertEqual(re.sub(r'\s+', ' ', self.text(self.make(B))).strip(), re.sub(r'\s+', ' ', flat(B)).strip())
    def test_links_point_somewhere(self):
        z = self.make(); used = set(re.findall(r'<w:hyperlink r:id="(\w+)"', z.read('word/document.xml').decode())); rel = z.read('word/_rels/document.xml.rels').decode(); self.assertTrue(used)
        for i in used: self.assertRegex(rel, rf'Id="{i}"[^>]*TargetMode="External"')
        self.assertIn('mailto:maya@example.edu', rel)
    def test_real_headings_and_bullets(self): x = self.make().read('word/document.xml').decode(); self.assertIn('w:val="Heading1"', x); self.assertIn('<w:numPr>', x)
    def test_odd_characters_cannot_break_it(self): r = resume(summary='A \x00\x0b\x1f & <b> "q" \ud800 \ufffe 李 🙂 é'); t = self.text(self.make(L.resume(C, r))); self.assertIn('& <b> "q"', t); self.assertIn('李 🙂 é', t)
    def test_size_follows_the_pdf(self): self.assertIn(f'<w:sz w:val="{int(L.LEVELS[0]["size"] * 2)}"/>', self.make().read('word/styles.xml').decode()); self.assertIn(f'<w:sz w:val="{int(L.LEVELS[-1]["size"] * 2)}"/>', self.make(level=len(L.LEVELS) - 1).read('word/styles.xml').decode())
    def test_a_full_disk_leaves_nothing_behind(self):
        from unittest import mock; d = tempfile.mkdtemp()
        with mock.patch.object(D.os, 'replace', side_effect=OSError('No space')), self.assertRaises(OSError): D.save(L.resume(C, resume()), 0, os.path.join(d, 'a.docx'), 'x')
        self.assertEqual(os.listdir(d), [])
    def test_a_failed_save_keeps_the_old_file(self):
        d = tempfile.mkdtemp(); f = os.path.join(d, 'a.docx'); D.save(L.resume(C, resume()), 0, f, 'x'); old = read(f)
        with self.assertRaises(Exception): D.save([('nonsense', 1)], 0, f, 'x')
        self.assertEqual(read(f), old); self.assertEqual(os.listdir(d), ['a.docx'])

@unittest.skipUnless(P.browser(), 'needs Chrome or Edge')
class RealPdf(unittest.TestCase):
    def test_one_page_with_real_text_and_links(self):
        f = os.path.join(tempfile.mkdtemp(), 'Maya Résumé.pdf'); n = P.save(L.html(L.resume(C, resume())), f); b = read(f); self.assertEqual(n, 1); self.assertTrue(b.startswith(b'%PDF')); self.assertIn(b'mailto:maya@example.edu', b); self.assertIn(b'/Font', b)
    def test_pages_are_counted(self): self.assertEqual(P.save('<style>@page{size:letter}</style>' + '<p style="break-after:page">x</p>' * 4 + 'y', os.path.join(tempfile.mkdtemp(), 'a.pdf')), 5)
    def test_a_long_resume_comes_to_one_page(self):
        f = os.path.join(tempfile.mkdtemp(), 'a.pdf'); t = time.time(); r, level, out, n = P.make(C, big(), f); self.assertEqual(n, 1); self.assertTrue(out); self.assertLess(time.time() - t, 45)
    def test_what_a_crash_left_behind_goes_later(self):
        a, b = (tempfile.mkdtemp(prefix=P.MARK) for _ in range(2)); other = tempfile.mkdtemp(prefix='somebody-elses-'); [os.utime(x, (1, 1)) for x in (a, other)]; P.sweep(); self.assertEqual([os.path.exists(x) for x in (a, b, other)], [False, True, True]); os.rmdir(b); os.rmdir(other)
    def test_nothing_of_ours_keeps_running_and_no_folder_stays(self):
        import glob; was, tempfile.tempdir = tempfile.tempdir, tempfile.mkdtemp(); self.addCleanup(setattr, tempfile, 'tempdir', was) # other tests make PDFs at the same time
        ours = lambda: set(glob.glob(os.path.join(tempfile.gettempdir(), P.MARK + '*'))); had = ours(); f = os.path.join(tempfile.mkdtemp(), 'a.pdf'); P.save('x', f); end = time.time() + 20 # a letter that an earlier test started may still be printing
        while ours() - had and time.time() < end: time.sleep(.2)
        self.assertEqual(ours() - had, set()) # one that was there before belongs to a program that was stopped
class Pdf(unittest.TestCase):
    def test_no_browser_is_said(self):
        old, P.browser = P.browser, lambda: None
        try:
            with self.assertRaises(P.Trouble) as e: P.save('x', os.path.join(tempfile.mkdtemp(), 'a.pdf'))
        finally: P.browser = old
        self.assertEqual(e.exception.kind, 'browser')
    def test_a_browser_that_does_nothing_ends_and_keeps_the_old_file(self):
        d = tempfile.mkdtemp(); f = os.path.join(d, 'a.pdf'); open_write(f, b'old'); fake = os.path.join(d, 'fake.py'); open_write(fake, b'import time; time.sleep(60)'); old, P.command, w = P.command, lambda *a: [sys.executable, fake], P.WAIT; P.WAIT = 1
        b, P.browser = P.browser, lambda: 'x'
        try:
            t = time.time()
            with self.assertRaises(P.Trouble): P.save('x', f)
            self.assertLess(time.time() - t, 8)
        finally: P.command, P.WAIT, P.browser = old, w, b
        self.assertEqual(read(f), b'old')
T = load('letter'); R = load('part'); J = 'greenhouse:nw:1'
class PretendAI:
    """Not a real AI. Hands out prepared letters."""
    def __init__(self, *answers): self.answers, self.sent = list(answers), []
    def __call__(self, i, m, s):
        self.sent.append(i + m); a = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
        if isinstance(a, Exception): raise a
        return json.loads(json.dumps(a))
def ln(t, *f): return dict(text=t, facts=list(f))
def answer(*P): return dict(paragraphs=[dict(sentences=list(p)) for p in P])
GOOD = answer([ln('You need someone who can build internal tools in React.', 'C3'), ln('At Lumen Freight, I built a tracking page in React for 40 dispatchers.', 'W1.1')], [ln('I also cut its load time from 9 seconds to 2.', 'W1.2')])
GROUND = dict(title='Software Intern', company='Northwind', brief='JOB: Software Intern', told='[W1.1] Built a tracking page', posting=dict(C1='We ship food', C3='Build internal tools in React'), key='k1')
class Letter(unittest.TestCase):
    def write(self, *a, why='', prove=None): self.ai = PretendAI(*(a or (GOOD,))); return T.write(self.ai, GROUND, prove or (lambda P, why: ([[{'text': q['text'], 'from': q['facts']} for q in p] for p in P], 0)), why)
    def test_a_whole_letter(self): t = T.text(GROUND, self.write(), 'Maya Okonkwo'); P = t.split('\n\n'); self.assertEqual(P[0], 'Dear Northwind hiring team,'); self.assertTrue(P[1].startswith('I am applying for the Software Intern role. You need someone')); self.assertEqual(P[2], 'I also cut its load time from 9 seconds to 2.'); self.assertEqual(P[-1], 'Sincerely,\nMaya Okonkwo')
    def test_what_is_sent(self): self.write(why='I grew up nearby'); m = self.ai.sent[0]; [self.assertIn(x, m) for x in ('[W1.1] Built a tracking page', '[C3] Build internal tools', '[Y1] I grew up nearby', 'JOB: Software Intern')]; self.write(); self.assertNotIn('[Y1]', self.ai.sent[0])
    def test_asks_once_more_then_says_so(self):
        n = []
        def prove(P, why): n.append(1); return ([], 3) if len(n) == 1 else ([[{'text': 'I built it.', 'from': []}, {'text': 'I ran it.', 'from': []}]], 0)
        self.write(prove=prove); self.assertEqual(len(self.ai.sent), 2)
        with self.assertRaises(T.Trouble): self.write(prove=lambda P, w: ([], 3))
        self.assertEqual(len(self.ai.sent), 2)
    def test_too_much_is_cut(self): out = self.write(answer(*[[ln(f'I did thing {i}.{j}.', 'W1.1') for j in range(9)] for i in range(9)])); self.assertLessEqual(len(out), 4); self.assertLessEqual(sum(map(len, out)), 14)
    def test_blocks(self):
        B = T.blocks(C, 'Dear X,\n\nOne.\n\n\nTwo\nlines.\n\nSincerely,\nMaya', time.mktime((2026, 12, 3, 12, 0, 0, 0, 0, -1))); t = flat(B); self.assertIn('December 3, 2026', t); self.assertNotIn('Elm', t); self.assertEqual([L.text(b) for b in B if b[0] == 'para'][1:], ['Dear X,', 'One.', 'Two', 'lines.', 'Sincerely,', 'Maya'])

class Files(unittest.TestCase):
    """The whole part, with a pretend AI, a pretend tailoring part and a pretend printer."""
    def setUp(self): # every test gets its own new temporary folder; nothing is ever deleted
        d = tempfile.mkdtemp(); places.HOME, places.DATA, places.LOGS, places.SHARED, places.RUN = d, d + '/data', d + '/logs', d + '/data/shared', d + '/data/run'; places.make(); self.p = server.Part('documents'); self.p.write('profile', dict(contact=C)); self.p.write('resumes', {J: dict(title='Software Intern', company='Northwind', made=1, resume=resume())})
        self.ai = PretendAI(GOOD); server.OFFERS.clear(); server.OFFERS.update({'ai.ask': lambda *a: self.ai(*a), 'tailor.ground': lambda i: dict(GROUND), 'tailor.prove': lambda i, P, why='': ([[{'text': q['text'], 'from': q['facts']} for q in p] for p in P], 0)}); self.prints = []; self.error = None
        def save(page, out):
            self.prints.append(page)
            if self.error: raise self.error
            open_write(out, b'%PDF fake'); return 1
        R.P.save = save; self.a = R.Documents(self.p)
    def tearDown(self): R.P.save = REAL
    def settle(self, b=None):
        for _ in range(300):
            s = self.a.state(b or dict(job=J))
            if not s['busy'] and s['letter']['status'] != 'writing': return s
            time.sleep(.01)
        self.fail('never finished')
    def get(self, what='resume', kind='pdf'): import base64; x = self.a.file(dict(job=J, what=what, kind=kind)); return x['name'], base64.b64decode(x['data'])
    def test_both_files(self): self.assertEqual(self.get()[0], 'Maya Okonkwo Resume.pdf'); n, b = self.get(kind='docx'); self.assertEqual((n, b[:2]), ('Maya Okonkwo Resume.docx', b'PK')); self.assertEqual(len(self.prints), 1)
    def test_looking_makes_them(self): s = self.settle(); self.assertEqual((s['resume']['ready'], s['resume']['pages'], s['resume']['left'], s['resume']['problem'], s['name']), (True, 1, [], None, 'Maya Okonkwo Resume')); self.settle(); self.assertEqual(len(self.prints), 1)
    def test_a_change_makes_new_ones(self):
        self.get(); self.p.write('resumes', {J: dict(title='x', company='y', made=1, resume=resume(summary='New words.'))}); self.assertIn('New words.', zipfile.ZipFile(__import__('io').BytesIO(self.get(kind='docx')[1])).read('word/document.xml').decode()); self.p.write('profile', dict(contact=dict(C, name='Maya O'))); self.assertEqual(self.get()[0], 'Maya O Resume.pdf')
        L_ = [n for _, _, x in os.walk(places.DATA + '/documents') for n in x if n.endswith('.pdf')]; self.assertEqual(L_, ['Maya O Resume.pdf'])
    def test_no_browser_still_gives_word(self):
        self.error = R.P.Trouble('Needs Chrome.', 'browser'); self.assertEqual(self.get(kind='docx')[1][:2], b'PK'); s = self.settle(); self.assertEqual((s['resume']['ready'], s['resume']['problem']['kind'], s['resume']['pages']), (True, 'browser', None)); n = len(self.prints); self.settle(); self.assertEqual(len(self.prints), n); self.assertRaises(ValueError, self.get); self.error = None; self.assertEqual(self.get()[1][:4], b'%PDF'); self.assertIsNone(self.settle()['resume']['problem'])
    def test_after_a_restart(self): self.get(); self.a = R.Documents(self.p); self.assertTrue(self.settle()['resume']['ready']); self.assertEqual(len(self.prints), 1)
    def test_a_missing_file_is_made_again(self):
        self.get(); f = [os.path.join(d, n) for d, _, x in os.walk(places.DATA + '/documents') for n in x if n.endswith('.pdf')][0]; os.remove(f); self.assertEqual(self.get()[1][:4], b'%PDF')
    def test_no_resume_yet(self): s = self.a.state(dict(job='other')); self.assertEqual((s['resume'], s['busy']), (None, False)); self.assertRaises(ValueError, self.a.file, dict(job='other', what='resume', kind='pdf'))
    def test_odd_requests(self):
        for b in ({}, dict(job=J), dict(job=J, what='../x', kind='pdf'), dict(job=J, what='resume', kind='exe'), dict(job=['x'], what='resume', kind='pdf'), dict(job=J, what='letter', kind='pdf')): self.assertRaises(ValueError, self.a.file, b)
        for b in ({}, dict(job=None), dict(job=5)): self.a.state(b)
    def test_strange_ids_stay_in_the_folder(self): i = '../../../evil'; self.p.write('resumes', {i: dict(title='x', company='y', made=1, resume=resume())}); self.a.file(dict(job=i, what='resume', kind='docx')); self.assertEqual(len(os.listdir(places.DATA + '/documents/files')), 1); self.assertFalse(os.path.exists(os.path.join(places.HOME, 'evil')))
    # letters
    def test_a_letter_finished_while_the_page_asks(self): # it must never say there is none
        self.a.writing[J] = True; real = self.a.kept
        def kept(i): x = real(i); self.a.kept = real; self.a.attempt(i, ''); return x
        self.a.kept = kept; self.assertEqual(self.a.state(dict(job=J))['letter']['status'], 'writing'); self.assertEqual(self.a.state(dict(job=J))['letter']['status'], 'ready')
    def test_a_letter_only_when_asked(self): self.settle(); self.assertEqual(self.ai.sent, []); self.assertEqual(self.settle()['letter']['status'], 'none'); self.a.letter(dict(job=J, why='')); s = self.settle(); self.assertEqual(s['letter']['status'], 'ready'); self.assertIn('Dear Northwind', s['letter']['text']); self.assertEqual(self.get('letter')[0], 'Maya Okonkwo Cover Letter.pdf'); self.assertEqual(self.get('letter', 'docx')[1][:2], b'PK'); self.assertEqual(len(self.ai.sent), 1)
    def test_letter_sentences_say_what_they_rest_on(self): self.a.letter(dict(job=J)); self.assertEqual(self.settle()['letter']['paragraphs'][0][1]['from'], ['W1.1'])
    def test_editing_a_letter(self):
        self.a.letter(dict(job=J)); s = self.settle(); old = s['letter']['text']; self.get('letter'); self.a.letteredit(dict(job=J, text='Dear you,\n\nMy own words.')); s = self.settle(); self.assertEqual((s['letter']['text'], s['letter']['own']), ('Dear you,\n\nMy own words.', True)); self.get('letter'); self.assertIn('My own words.', self.prints[-1]); self.a.letteredit(dict(job=J, text=None)); s = self.settle(); self.assertEqual((s['letter']['text'], s['letter']['own']), (old, False))
        for t in ('', '  ', 5, 'x' * 6001): self.assertRaises(ValueError, self.a.letteredit, dict(job=J, text=t))
    def test_saving_a_letter_unchanged_is_no_change(self): self.a.letter(dict(job=J)); s = self.settle(); self.a.letteredit(dict(job=J, text=s['letter']['text'] + '\n')); self.assertFalse(self.settle()['letter']['own'])
    def test_a_long_letter_gets_smaller_text(self):
        old = R.P.save
        def save(page, out): old(page, out); return 1 if ':10pt/' in page.replace('font', '') else 2
        R.P.save = save; self.a.letter(dict(job=J)); self.settle(); self.get('letter'); self.assertEqual(self.settle()['letter']['files']['pages'], 1)
    def test_a_failed_letter_is_explained_and_keeps_the_old(self):
        self.ai = PretendAI(server.Unavailable('At its limit.', 'limit', 99)); self.a.letter(dict(job=J)); s = self.settle(); self.assertEqual((s['letter']['status'], s['letter']['problem']['message'], s['letter']['problem']['until']), ('none', 'At its limit.', 99)); self.assertTrue(s['resume']['ready']); self.ai = PretendAI(GOOD); self.a.letter(dict(job=J)); s = self.settle(); self.assertIsNone(s['letter']['problem']); old = s['letter']['text']
        self.ai = PretendAI(KeyError('secret')); self.a.letter(dict(job=J)); s = self.settle(); self.assertEqual((s['letter']['status'], s['letter']['text']), ('ready', old)); self.assertNotIn('secret', json.dumps(s))
    def test_letter_after_a_restart_and_when_old(self): self.a.letter(dict(job=J, why='I grew up nearby')); self.settle(); self.a = R.Documents(self.p); s = self.settle(); self.assertEqual((s['letter']['status'], s['letter']['old'], s['letter']['why']), ('ready', False, 'I grew up nearby')); server.OFFERS['tailor.ground'] = lambda i: dict(GROUND, key='k2'); self.assertTrue(self.settle()['letter']['old'])
    def test_many_clicks_write_one_letter(self):
        real = self.ai; self.ai = lambda *a: time.sleep(.05) or real(*a); L_ = [threading.Thread(target=lambda: self.a.letter(dict(job=J))) for _ in range(9)]; [t.start() for t in L_]; [t.join() for t in L_]; self.settle(); time.sleep(.6); self.assertEqual(len(real.sent), 1)
    def test_without_the_tailoring_part(self): server.OFFERS.pop('tailor.ground'); self.assertEqual(self.get()[1][:4], b'%PDF'); self.a.letter(dict(job=J)); self.assertTrue(self.settle()['letter']['problem'])
    def test_damaged_files(self):
        self.a.letter(dict(job=J)); self.settle(); self.get('letter')
        for d, _, x in os.walk(places.DATA + '/documents'):
            for n in x:
                if n.endswith('.json'): open_write(os.path.join(d, n), b'{"a')
        self.a = R.Documents(self.p); s = self.settle(); self.assertEqual((s['resume']['ready'], s['letter']['status']), (True, 'none'))
    def test_full_disk(self):
        old = R.D.save; R.D.save = lambda *a: (_ for _ in ()).throw(OSError('No space'))
        try: s = self.settle(); self.assertTrue(s['resume']['problem']); self.assertRaises(ValueError, self.get, 'resume', 'docx')
        finally: R.D.save = old
        self.assertEqual(self.get(kind='docx')[1][:2], b'PK')
    # by itself
    def many(self, n, on=True, **k): I = [f'j{i}' for i in range(n)]; self.p.write('resumes', {i: dict(title='x', company='y', made=1, resume=resume()) for i in I}); self.p.write('jobs', [dict(id=i, score=x, hidden=False, **k) for x, i in enumerate(I)]); server.OFFERS['tailor.auto'] = lambda: on; self.t = 1e9; self.a.clock = lambda: self.t; self.order = []; g = server.OFFERS['tailor.ground']; server.OFFERS['tailor.ground'] = lambda i: self.order.append(i) or g(i)
    def lettered(self): return sorted(i for i in self.p.read('resumes') if self.a.kept(i).get('text'))
    def have(self): return sorted(n for _, _, x in os.walk(places.DATA + '/documents/files') for n in x if n != 'info.json')
    def test_on_makes_everything_for_every_job(self): self.many(3); self.a.tick(); self.assertEqual(self.lettered(), ['j0', 'j1', 'j2']); self.assertEqual(len(self.have()), 12); self.assertEqual(self.order, ['j2', 'j1', 'j0']); n = len(self.prints); self.a.tick(); self.assertEqual((len(self.ai.sent), len(self.prints)), (3, n))
    def test_off_makes_files_but_no_letters(self): self.many(2, on=False); self.a.tick(); self.assertEqual((self.ai.sent, len(self.have())), ([], 4)); self.a.letter(dict(job='j0')); self.settle(dict(job='j0')); self.assertEqual(self.lettered(), ['j0'])
    def test_turned_off_halfway(self): self.many(3); on = [True, True]; server.OFFERS['tailor.auto'] = lambda: bool(on and on.pop()); self.a.tick(); self.assertEqual(len(self.lettered()), 2)
    def test_hidden_and_closed_jobs_get_no_letter(self): self.many(2, hidden_=1); self.p.write('jobs', [dict(id='j0', hidden=True)]); self.a.tick(); self.assertEqual(self.ai.sent, []); self.assertEqual(len(self.have()), 4)
    def test_a_limit_waits_and_goes_on(self): self.many(2); self.ai = PretendAI(server.Unavailable('At its limit.', 'limit', self.t + 7200)); self.a.tick(); self.assertEqual(len(self.ai.sent), 1); self.a.tick(); self.t += 7000; self.a.tick(); self.assertEqual(len(self.ai.sent), 1); self.a = R.Documents(self.p); self.a.clock = lambda: self.t; self.a.tick(); self.assertEqual(len(self.ai.sent), 1); self.ai = PretendAI(GOOD); self.t += 300; self.a.tick(); self.assertEqual(self.lettered(), ['j0', 'j1']); self.assertIsNone(self.a.state(dict(job='j1'))['letter']['problem'])
    def test_one_bad_job_is_tried_three_times(self):
        self.many(2); g = server.OFFERS['tailor.ground']; bad = []
        def ground(i):
            if i == 'j1': bad.append(1); raise KeyError('x')
            return g(i)
        server.OFFERS['tailor.ground'] = ground; self.a.tick(); self.assertEqual((self.lettered(), len(bad)), (['j0'], 1))
        for n in (2, 3, 3, 3): self.a.tick(); self.t += 3700; self.a.tick(); self.assertEqual(len(bad), n)
    def test_a_letter_of_their_own_is_never_replaced(self): self.many(1); self.a.tick(); self.a.letteredit(dict(job='j0', text='Mine.')); server.OFFERS['tailor.ground'] = lambda i: dict(GROUND, key='k9'); self.a.tick(); self.assertEqual(self.a.kept('j0')['mine'], 'Mine.')
    def test_clicking_while_it_is_written(self):
        self.many(1); real = self.ai; begun, clicked = threading.Event(), threading.Event(); self.ai = lambda *a: (begun.set(), clicked.wait(9)) and real(*a); t = threading.Thread(target=self.a.tick); t.start(); self.assertTrue(begun.wait(9)); self.a.letter(dict(job='j0')); clicked.set(); t.join(); self.settle(dict(job='j0')); time.sleep(.3); self.assertEqual(len(real.sent), 1)
    def test_damaged_or_missing_things(self):
        self.many(1); open_write(places.DATA + '/documents/auto.json', b'{"pause": "x", "tried": [1]}'); self.a = R.Documents(self.p); self.a.tick(); self.assertEqual(self.lettered(), ['j0']); server.OFFERS.pop('tailor.auto'); self.p.write('jobs', None); self.p.write('resumes', None); self.a.tick()
    # the student's own folder
    def saving(self, n=1, **k): self.many(n, **k); R_ = self.p.read('resumes'); [x.update(company=f'Acme {i}', title='Sales: A/B') for i, x in R_.items()]; self.p.write('resumes', R_); self.out = os.path.join(tempfile.mkdtemp(), 'My resumes'); self.a.folder(dict(path=self.out)); self.a.tick()
    def tree(self): return sorted(os.path.relpath(os.path.join(d, n), self.out).replace(os.sep, '/') for d, _, x in os.walk(self.out) for n in x)
    def rewrite(self, **k): R_ = self.p.read('resumes'); R_['j0']['resume'] = resume(**k); self.p.write('resumes', R_); self.a.tick()
    def test_nothing_is_saved_outside_until_a_folder_is_chosen(self): self.many(1); self.a.tick(); s = self.a.place({}); self.assertEqual((s['path'], s['problem']), (None, None)); self.assertTrue(s['suggested'].endswith('Job Hunter Resumes')); self.assertFalse(os.path.exists(s['suggested']) and not EXISTED)
    def test_a_folder_for_each_job(self): self.saving(2); D_ = 'Acme j0 - Sales A B'; self.assertEqual([x for x in self.tree() if 'j0' in x], [f'{D_}/Maya Okonkwo {n}' for n in ('Cover Letter.docx', 'Cover Letter.pdf', 'Resume.docx', 'Resume.pdf')]); self.assertEqual(len(self.tree()), 8); self.assertEqual(self.a.place({})['path'], self.out)
    def test_resumes_made_before_are_saved_too(self): self.many(2, on=False); self.a.tick(); self.out = os.path.join(tempfile.mkdtemp(), 'x'); self.a.folder(dict(path=self.out)); self.a.tick(); self.assertEqual(len(self.tree()), 4)
    def test_an_update_replaces_our_own_file(self): self.saving(); f = os.path.join(self.out, 'Acme j0 - Sales A B', 'Maya Okonkwo Resume.docx'); old = read(f); self.rewrite(summary='New.'); self.assertNotEqual(read(f), old); self.assertEqual(len(self.tree()), 4)
    def test_a_file_the_student_changed_is_never_touched(self): self.saving(); d = os.path.join(self.out, 'Acme j0 - Sales A B'); f = os.path.join(d, 'Maya Okonkwo Resume.docx'); open_write(f, b'my own work'); self.rewrite(summary='New.'); self.rewrite(summary='Newer.'); self.assertEqual(read(f), b'my own work'); self.assertIn('Maya Okonkwo Resume 2.docx', os.listdir(d)); self.assertEqual(len(self.tree()), 5)
    def test_a_file_that_was_there_before_is_never_touched(self):
        self.many(1); R_ = self.p.read('resumes'); self.out = tempfile.mkdtemp(); os.makedirs(self.out + '/y - x'); open_write(self.out + '/y - x/Maya Okonkwo Resume.pdf', b'old'); self.a.folder(dict(path=self.out)); self.a.tick(); self.assertEqual(read(self.out + '/y - x/Maya Okonkwo Resume.pdf'), b'old'); self.assertEqual(len(self.tree()), 5)
    def test_two_jobs_with_the_same_name(self): self.many(2); self.out = os.path.join(tempfile.mkdtemp(), 'x'); self.a.folder(dict(path=self.out)); self.a.tick(); self.assertEqual(sorted(os.listdir(self.out)), ['y - x', 'y - x 2'])
    def test_what_the_student_deleted_stays_deleted(self): self.saving(); f = os.path.join(self.out, 'Acme j0 - Sales A B', 'Maya Okonkwo Resume.docx'); os.remove(f); self.a.tick(); self.a = R.Documents(self.p); self.a.clock = lambda: self.t; self.a.tick(); self.assertFalse(os.path.exists(f))
    def test_a_missing_folder_is_said_and_not_made_again(self): self.saving(); moved = self.out + ' moved'; os.rename(self.out, moved); self.rewrite(summary='New.'); self.assertFalse(os.path.exists(self.out)); self.assertIn('find', self.a.place({})['problem']); os.rename(moved, self.out); self.a.tick(); self.assertIsNone(self.a.place({})['problem']); self.assertEqual(len(self.tree()), 4)
    def test_choosing_another_folder(self): self.saving(); one = self.out; n = len(self.tree()); self.out = os.path.join(tempfile.mkdtemp(), 'b'); self.a.folder(dict(path=self.out)); self.a.tick(); self.assertEqual(len(self.tree()), n); self.out = one; self.assertEqual(len(self.tree()), n)
    def test_folders_that_are_refused(self):
        f = os.path.join(tempfile.mkdtemp(), 'file'); open_write(f, b'x')
        for p in ('', 'relative/x', 5, None, places.HOME, places.DATA + '/x', f, f + '/x'): self.assertRaises(ValueError, self.a.folder, dict(path=p))
        self.assertIsNone(self.a.place({})['path']); os.symlink(places.DATA, f + '-link'); self.assertRaises(ValueError, self.a.folder, dict(path=f + '-link/x'))
    def test_a_file_open_in_word_is_saved_later(self):
        from unittest import mock; self.saving(); real = os.replace
        def busy(a, b):
            if str(b).startswith(self.out): raise PermissionError(13, 'in use')
            return real(a, b)
        with mock.patch.object(R.V.os, 'replace', busy): self.rewrite(summary='New.'); self.assertTrue(self.a.place({})['problem'])
        self.a.tick(); self.assertIsNone(self.a.place({})['problem']); self.assertIn('New.', zipfile.ZipFile(os.path.join(self.out, 'Acme j0 - Sales A B', 'Maya Okonkwo Resume.docx')).read('word/document.xml').decode()); self.assertEqual(len(self.tree()), 4)
    def test_names_that_are_not_safe(self):
        for c, t in (('../../..', '..'), ('CON', 'a' * 300), ('', None), ('A\n\0B', 'x. '), ('.hidden', '李 明 🙂')): n = R.V.name(c, t); self.assertTrue(n and len(n) <= 110 and not re.search(r'[\\/:*?"<>|\x00-\x1f]', n) and n[0] != '.' and n[-1] not in '. ', repr(n))
    def test_the_window_for_choosing(self): self.a.ask = lambda: None; self.assertIsNone(self.a.choose({})['path']); d = tempfile.mkdtemp(); self.a.ask = lambda: d; self.assertEqual(self.a.choose({})['path'], os.path.join(d, 'Job Hunter Resumes')); self.assertTrue(os.path.isdir(os.path.join(d, 'Job Hunter Resumes')))
    def test_the_uninstaller_can_say_where_they_are(self): self.saving(); self.assertEqual(places.settings()['saved'], self.out)
    # for the extension
    def test_offered_to_part_seven(self):
        x = self.a.files(J); self.assertEqual(sorted(x), ['resume']); self.assertTrue(os.path.isfile(x['resume']['pdf'])); self.assertTrue(x['resume']['docx'].endswith('Maya Okonkwo Resume.docx')); x = self.a.files(J, letter=True); self.assertTrue(os.path.isfile(x['letter']['pdf'])); self.assertIn('Dear', x['letter']['text']); self.a.files(J, letter=True); self.assertEqual(len(self.ai.sent), 1)
    def test_only_a_letter_that_is_there(self):
        x = self.a.files(J, 'kept'); self.assertEqual((x['letter'], x['writing'], len(self.ai.sent)), (None, False, 0)); self.a.writing[J] = True; self.assertIs(self.a.files(J, 'kept')['writing'], True); self.a.writing.clear()
        self.a.files(J, letter=True); x = self.a.files(J, 'kept'); self.assertIn('Dear', x['letter']['text']); self.assertTrue(os.path.isfile(x['letter']['pdf'])); self.assertEqual(len(self.ai.sent), 1)
    def test_routes(self):
        from unittest import mock
        with mock.patch.object(R.threading, 'Thread') as T: R.start(self.p) # a real one would wake up in the middle of later tests
        self.assertEqual(T.call_args.kwargs['target'].__name__, 'loop'); T.return_value.start.assert_called_once(); self.assertIn('documents.files', server.OFFERS); self.assertTrue({('GET', '/api/documents/state'), ('GET', '/api/documents/file'), ('POST', '/api/documents/letter'), ('POST', '/api/documents/letteredit'), ('GET', '/api/documents/place'), ('POST', '/api/documents/folder'), ('POST', '/api/documents/choose')} <= set(server.ROUTES))
REAL = R.P.save; EXISTED = os.path.exists(os.path.expanduser('~/Job Hunter Resumes'))
def open_write(p, b):
    with open(p, 'wb') as f: f.write(b)
if __name__ == '__main__': unittest.main()
