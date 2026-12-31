"""Checks the profile part with a pretend AI. Run: python3 tests/test_profile.py"""
import base64, datetime, importlib.util, io, json, os, sys, tempfile, unittest, zipfile
sys.dont_write_bytecode = True; ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.environ['JOBHUNTER_HOME'] = tempfile.mkdtemp(); sys.path.insert(0, ROOT)
from base import places, server
places.make(); s = importlib.util.spec_from_file_location('profile_part', ROOT + '/parts/profile/part.py'); P = importlib.util.module_from_spec(s); s.loader.exec_module(P); R = P.R
part = server.Part('profile'); P.start(part); sent = []; answer = {}
def ai(prompt, material, shape):
    sent.append(prompt + material)
    if isinstance(answer['a'], Exception): raise answer['a']
    return answer['a']
server.OFFERS['ai.ask'] = ai; post = lambda n, **b: server.ROUTES[('POST', '/api/profile/' + n)](b)
TEXT = 'SAM LEE\nsam@example.com | (555) 010-0199 | Austin, TX 78701\nEDUCATION\nTexas State University\nBS Biology, May 2027\nLab Aide, River Lab\nCounted 300 samples a week\n'
def whole(): return dict(contact=dict(name='Sam Lee', email='sam@example.com', phone='555 010 0199', city='Austin', state='TX'), education=[dict(school='Texas State', degree='BS', end='May 2027')], work=[dict(title='Aide', org='River Lab', main=True, points=[dict(text='Counted samples')])], projects=[], skills=[], extras=[], search=dict(roles=['Lab Technician'], types=['New grad'], cities=['Austin, TX'], start='2027-06-01'), answers=dict(authorized='Yes', sponsorship='No', race=['Asian']), confirmed=True)
class Paths(unittest.TestCase):
    def test_pasted_paths(self):
        d = tempfile.mkdtemp() + "/My Resume's"; os.mkdir(d); f = d + '/cv (1).txt'; open(f, 'w').write(TEXT); u = 'file://' + f.replace(' ', '%20').replace("'", '%27')
        for p in (f, f'"{f}"', f"'{f}'", f'  {f}\n', *([] if os.name == 'nt' else [f.replace(' ', '\\ ').replace("'", "\\'").replace('(', '\\(').replace(')', '\\)')]), u): self.assertEqual(post('open', path=p).get('name'), 'cv (1).txt', p)
        H = 'USERPROFILE' if os.name == 'nt' else 'HOME'; os.environ[H], old = d, os.environ[H]
        try: self.assertEqual(post('open', path='~/cv (1).txt').get('name'), 'cv (1).txt')
        finally: os.environ[H] = old
        os.name == 'nt' or self.assertEqual(oct(os.stat(part.data() + '/resume.txt').st_mode)[-3:], '600')
    def test_problems_are_explained(self):
        d = tempfile.mkdtemp(); [open(d + '/' + n, 'w').write('x') for n in ('a.doc', 'a.pdf', 'a.docx', 'a.png')]; os.mkdir(d + '/b.pdf')
        for p, say in {'': 'Paste', 'cv.pdf': 'full path', d + '/no.pdf': 'No file', d + '/a.doc': 'save it as PDF', d + '/a.png': 'PDF or Word', d + '/a.pdf': 'real PDF', d + '/a.docx': 'could not be read', d + '/b.pdf': 'folder'}.items(): self.assertIn(say, post('open', path=p)['error'], p)
        self.assertIn('error', post('open', name='x.pdf', data='***')); self.assertIn('error', post('open', name='../../x.sh', data=''))
    def test_new_resume_replaces_old_copy(self): post('open', name='a.txt', data=base64.b64encode(b'hi').decode()); post('open', name='a.pdf', data=base64.b64encode(b'%PDF-1.4').decode()); self.assertEqual([f for f in os.listdir(part.data()) if f.startswith('resume')], ['resume.pdf'])
    def test_word_cannot_expand(self):
        b = io.BytesIO(); z = zipfile.ZipFile(b, 'w'); z.writestr('word/document.xml', '<!DOCTYPE a [<!ENTITY b "c">]><a>&b;</a>'); z.close(); self.assertIn('error', post('open', name='a.docx', data=base64.b64encode(b.getvalue()).decode()))
class Reading(unittest.TestCase):
    def test_contact_without_ai(self):
        c = R.contact(TEXT, [dict(text='LinkedIn', url='https://www.linkedin.com/in/samlee/'), dict(text='Site', url='https://github.com/samlee/thing')]); self.assertEqual((c['name'], c['email'], c['phone'], c['city'], c['state'], c['zip'], c['linkedin'], c['github']), ('Sam Lee', 'sam@example.com', '(555) 010-0199', 'Austin', 'TX', '78701', 'https://www.linkedin.com/in/samlee', 'https://github.com/samlee'))
        self.assertEqual(R.contact('Resume\nnothing here', []), {})
    def test_invented_things_are_dropped(self):
        answer['a'] = dict(name='Sam Lee', phone='999 999 9999', street='12 Fake St', city='Austin', state='TX', zip='', country='', website='samlee.dev', education=[dict(school='Texas State University', degree='BS', field='Biology', gpa='4.0', start='', end='May 2027', place=''), dict(school='Harvard', degree='', field='', gpa='', start='', end='', place='')], skills=[dict(group='A', items=['Kubernetes'])], extras=['Nobel Prize'], roles=['Lab Technician'])
        r = post('read', what='about', text=TEXT, links=[]); self.assertEqual(r['contact']['phone'], '(555) 010-0199'); self.assertNotIn('street', r['contact']); self.assertNotIn('website', r['contact']); self.assertEqual([e['school'] for e in r['education']], ['Texas State University']); self.assertEqual(r['education'][0]['gpa'], ''); self.assertEqual((r['skills'], r['extras']), ([], [])); self.assertEqual(r['search']['cities'], ['Austin, TX']); self.assertNotIn('answers', r)
    def test_changed_points_must_be_checked(self):
        answer['a'] = dict(work=[dict(title='Lab Aide', org='River Lab', place='', start='', end='', points=['Counted 300 samples a week', 'Counted 900 samples a week', 'Led a team of scientists'])]); self.assertEqual([p['check'] for p in post('read', what='work', text=TEXT)['work'][0]['points']], [False, True, True])
    def test_notes_must_be_checked(self): answer['a'] = dict(points=['Did a thing']); self.assertTrue(post('facts', title='x', notes='did thing')['points'][0]['check'])
    def test_ai_trouble_is_passed_on(self): answer['a'] = server.Unavailable('At its limit.', 'limit'); self.assertEqual(post('read', what='work', text=TEXT)['error'], 'At its limit.')
    def test_suggestions(self):
        d = datetime.date(2026, 12, 30); f = lambda e: R.suggest([dict(end=e)], d); self.assertEqual(f('May 2028'), dict(types=['Internship'], start='2027-06-01')); self.assertEqual(f('May 2027'), dict(types=['New grad'], start='2027-06-01')); self.assertEqual(f('December 2026')['start'], '2027-01-01'); self.assertEqual(f('2019'), {}); self.assertEqual(f('May 2019')['types'], ['Full-time']); self.assertEqual(R.month('05/2027'), (2027, 5)); self.assertEqual(R.month('Spring 2027'), (2027, 5)); self.assertIsNone(R.month('soon'))
class Saving(unittest.TestCase):
    def test_empty_form(self): r = post('save', form={}); self.assertEqual(len(r['missing']), 15); self.assertFalse(r['ready'])
    def test_shared_only_when_confirmed(self):
        for n in ('profile', 'search', 'answers'):
            if os.path.exists(f'{places.SHARED}/{n}.json'): os.remove(f'{places.SHARED}/{n}.json')
        f = whole(); f['confirmed'] = False; self.assertEqual(post('save', form=f), dict(missing=[], ready=False)); self.assertIsNone(part.read('profile'))
        f['confirmed'] = True; self.assertTrue(post('save', form=f)['ready']); self.assertEqual(part.read('profile')['work'][0]['points'], ['Counted samples']); self.assertEqual(part.read('answers')['race'], ['Asian']); self.assertNotIn('Asian', json.dumps(part.read('profile')))
        f['contact']['email'] = 'sam@'; self.assertFalse(post('save', form=f)['ready']); self.assertEqual(part.read('profile')['contact']['email'], 'sam@example.com', 'the last complete version stays'); self.assertEqual(server.ROUTES[('GET', '/api/profile/form')]({})['form']['contact']['email'], 'sam@')
    def test_one_thing_changed_in_settings(self):
        post('save', form=dict(whole(), **{'from': {'contact.phone': 'resume', 'contact.city': 'resume'}})); say = lambda at, v: post('set', at=at, value=v)
        self.assertTrue(say('contact.phone', ' 555 222 3333 ')['ready']); self.assertEqual(part.read('profile')['contact']['phone'], '555 222 3333', 'forms get it at once'); self.assertEqual(part.read('profile')['contact']['name'], 'Sam Lee'); form = server.ROUTES[('GET', '/api/profile/form')]({})['form']; self.assertEqual((form['contact']['phone'], form['from']), ('555 222 3333', {'contact.city': 'resume'}))
        say('answers.race', ['Asian', 'White']); say('answers.gender', 'Woman'); say('education.0.gpa', '3.9'); say('work.0.place', 'Austin'); say('search.start', '2027-07-01'); self.assertEqual((part.read('answers')['race'], part.read('answers')['gender'], part.read('profile')['education'][0]['gpa'], part.read('profile')['work'][0]['place'], part.read('search')['start']), (['Asian', 'White'], 'Woman', '3.9', 'Austin', '2027-07-01')); say('answers.gender', ''); self.assertEqual(part.read('answers')['gender'], '')
        for at, v in (('contact.email', 'sam@'), ('contact.name', ' '), ('education.0.end', ''), ('work.0.org', ''), ('answers.authorized', ''), ('answers.sponsorship', 'Maybe'), ('search.start', 'soon')): self.assertIn('error', say(at, v), at)
        self.assertEqual(part.read('profile')['contact']['email'], 'sam@example.com'); self.assertEqual(part.read('answers')['authorized'], 'Yes')
        for at, v in (('confirmed', True), ('contact.x', 'a'), ('contact', 'a'), ('contact.name.x', 'a'), ('education.9.gpa', '4'), ('education.-1.gpa', '4'), ('work.0.points', 'a'), ('resume', 'x'), ('', ''), (None, ''), ('contact.name', 5), ('contact.name', 'a\nb'), ('contact.name', 'a' * 201), ('answers.race', 'Asian'), ('answers.race', [1]), ('answers.gender', ['Woman'])):
            with self.assertRaises(ValueError, msg=at): say(at, v)
    def test_says_if_a_resume_was_given(self): post('save', form=dict(whole(), resume='cv.pdf')); self.assertIs(part.read('profile')['resume'], True); post('save', form=dict(whole(), typed=True)); self.assertIs(part.read('profile')['resume'], False)
    def test_unchecked_points_block(self): f = whole(); f['work'][0]['points'].append(dict(text='Won an award', check=True)); self.assertEqual([m['at'] for m in post('save', form=f)['missing']], ['work.0.points'])
    def test_personal_answers_never_reach_the_ai(self):
        post('save', form=whole()); sent.clear(); answer['a'] = dict(points=[]); post('facts', title='x', notes='y'); answer['a'] = dict(work=[]); post('read', what='work', text=TEXT, form=whole()); self.assertTrue(sent); self.assertFalse(any('Asian' in x or 'sponsorship' in x.lower() for x in sent))
if __name__ == '__main__': unittest.main(warnings='ignore')
