"""First-time setup: the person's profile, what jobs they want, and their answers to common form questions.
Writes the shared files profile, search and answers. Only things the person has checked are written there."""
import base64, binascii, importlib.util, os, re, sys, threading, time
from base import places
_s = importlib.util.spec_from_file_location(__name__ + '_resume', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'resume.py')); R = importlib.util.module_from_spec(_s); sys.modules[_s.name] = R; _s.loader.exec_module(R)
S = dict(type='string')
def obj(**p): return dict(type='object', additionalProperties=False, required=list(p), properties=p)
def many(x): return dict(type='array', items=x)
COPY = 'You read resumes for an app that fills in a form. The material is one resume and the links in it. Copy only what it says. Never guess, improve or add anything. Use an empty string or empty list for anything it does not say. Write dates as "May 2027", or "Present"; if only a year or season is given, copy it. '
READ = dict(
    about=(COPY + 'name: in normal capitals. phone, street, city, zip, website: as written; website is a personal site or portfolio, not LinkedIn, GitHub or a project. state: two letters for the US. country: only if stated, or United States when a US state is given. '
           'education: colleges and universities first, newest first; include high school only if there is no college. degree: the full degree without the major, such as Bachelor of Science. field: the major or majors, then any minor, such as Computer Science, Minor in Math. start and end: end is the graduation date, even if only expected. gpa: as written, without the word GPA. '
           'skills: in the groups the resume uses, with short names. extras: certifications, awards and spoken languages, one short line each. '
           'roles: this one you work out. List 4 to 6 common job titles this person is best matched to by their skills, projects and field, as job boards write them, best first, without words such as intern, junior or new grad.',
           obj(**{k: S for k in 'name phone street city state zip country website'.split()}, education=many(obj(school=S, degree=S, field=S, gpa=S, start=S, end=S, place=S)), skills=many(obj(group=S, items=many(S))), extras=many(S), roles=many(S))),
    work=(COPY + 'work: every job, internship, research post, teaching post, volunteer role and leadership role, in the order given. Leave out personal, course and hackathon projects. points: each bullet copied word for word, joining lines that were split.',
          obj(work=many(obj(title=S, org=S, place=S, start=S, end=S, points=many(S))))),
    projects=(COPY + 'projects: every personal, course, research-paper or hackathon project, in the order given. Leave out jobs, internships and volunteer or leadership roles. link: the web address of that project, if there is one. tools: the languages and tools listed for it. points: each bullet copied word for word, joining lines that were split.',
              obj(projects=many(obj(name=S, link=S, tools=many(S), start=S, end=S, points=many(S))))))
FACTS = ('The material is one person’s rough notes about a job or project they did. Turn the notes into short resume points, each starting with a past-tense verb and saying one thing they did. Use only what the notes say. '
         'Never add numbers, tools, results, scale or praise that are not there. If the notes hold one fact, return one point.', obj(points=many(S)))
NEED = dict(name='Full name', email='Email', phone='Phone', city='City', state='State')
ANSWERS = dict(authorized=('Yes', 'No'), sponsorship=('Yes', 'No'))

PLACES = dict(contact='name email phone street city state zip linkedin github website country', education='school degree field start end gpa', work='title org place start end', search='start',
              answers='authorized sponsorship status onsite relocate adult license before heard preferred salary pronouns gender race asian veteran disability trans orientation') # what Settings can change, one at a time
COMMON = ('status', 'onsite', 'relocate', 'adult', 'before', 'heard', 'pronouns', 'gender', 'race', 'veteran', 'disability') # optional, and asked by many forms

def missing(s):
    """What still has to be filled in, in page order. The page highlights exactly these."""
    c, out = s.get('contact') or {}, []; add = lambda at, label: out.append(dict(at=at, label=label)); has = lambda o, k: bool(str(o.get(k) or '').strip())
    for k, l in NEED.items():
        v = str(c.get(k) or '').strip()
        if not v or k == 'email' and not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]{2,}', v) or k == 'phone' and len(re.sub(r'\D', '', v)) < 7: add('contact.' + k, l)
    e = (s.get('education') or [{}])[0]
    for k, l in dict(school='School', degree='Degree', end='Graduation date').items():
        if not has(e, k) or k == 'end' and not R.month(e[k]): add('education.0.' + k, l)
    entries = [(k, i, x) for k in ('work', 'projects') for i, x in enumerate(s.get(k) or [])]
    if not entries: add('experience', 'One job or project')
    for k, i, x in entries:
        for f, l in (dict(title='Job title', org='Company') if k == 'work' else dict(name='Project name')).items():
            if not has(x, f): add(f'{k}.{i}.{f}', l)
        for p in x.get('points') or []:
            if p.get('check'): add(f'{k}.{i}.points', 'A point to check in ' + (x.get('org') or x.get('name') or 'an entry')); break
    if entries and not any(p.get('text', '').strip() and not p.get('check') for _, _, x in entries for p in x.get('points') or []): add('experience', 'What you did in one job or project')
    q, a = s.get('search') or {}, s.get('answers') or {}
    for k, l in dict(roles='Roles', types='Job type', cities='Cities').items():
        if not q.get(k): add('search.' + k, l)
    if not re.fullmatch(r'\d{4}-\d\d-\d\d', q.get('start') or ''): add('search.start', 'Start date')
    for k, l in dict(authorized='Work authorization', sponsorship='Sponsorship').items():
        if a.get(k) not in ANSWERS[k]: add('answers.' + k, l)
    return out

def start(part):
    path, lock = os.path.join(part.data(), 'form.json'), threading.RLock()
    def state():
        try: return places.read(path, None) or {}
        except ValueError: return {}
    def tell(s): m = missing(s); return dict(missing=m, ready=not m and bool(s.get('confirmed')))
    def save(b):
        s = b['form']
        with lock:
            places.write(path, s); r = tell(s)
            if r['ready']: # while something is missing, the other parts keep the last complete version
                keep = lambda L: [{**x, 'points': [p['text'].strip() for p in x.get('points') or [] if p.get('text', '').strip() and not p.get('check')]} for x in L or []]
                part.write('profile', dict(contact=s['contact'], education=s['education'], work=keep(s.get('work')), projects=keep(s.get('projects')), skills=[g for g in s.get('skills') or [] if g.get('items')], extras=s.get('extras') or [], resume=bool(s.get('resume')), saved=int(time.time())))
                part.write('search', s['search']); part.write('answers', s['answers'])
        return r
    def change(b):
        """One thing, from the dashboard's Settings. What is needed can't be emptied there, so forms always get the change."""
        p, v = str(b.get('at')).split('.'), b.get('value'); k = p[-1]
        if len(p) != (3 if p[0] in ('education', 'work') else 2) or k not in PLACES.get(p[0], '').split(): raise ValueError('That can’t be changed here.')
        good = lambda x: isinstance(x, str) and len(x) <= 200 and not re.search(r'[\r\n]', x)
        if not (isinstance(v, list) and len(v) <= 20 and all(map(good, v)) if k == 'race' else good(v)): raise ValueError('Keep it on one line, up to 200 characters.')
        v = v if k == 'race' else v.strip()
        with lock:
            s = state(); had = {m['at'] for m in missing(s)}
            if len(p) == 3:
                L = s.get(p[0]) or []
                if not p[1].isdigit() or int(p[1]) >= len(L): raise ValueError('That isn’t in your profile any more.')
                L[int(p[1])][k] = v
            else: s.setdefault(p[0], {})[k] = v
            if any(m['at'] == b['at'] and m['at'] not in had for m in missing(s)): return dict(error='Forms need this. Check that it’s complete.')
            if isinstance(s.get('from'), dict): s['from'].pop(b['at'], None)
            return save(dict(form=s))
    def opened(b):
        """A resume, by path or from Browse. A copy is kept, so the original is never needed again."""
        try:
            if 'path' in b: name, raw = R.load(b['path'])
            else:
                name = os.path.basename(b['name']); R.kind(name)
                try: raw = base64.b64decode(b['data'], validate=True)
                except (binascii.Error, ValueError): raise R.Problem('That file could not be read.')
                if len(raw) > R.BIG: raise R.Problem('That file is over 10 MB. Try a smaller one.')
            k = R.kind(name)
            if k == '.pdf' and b'%PDF' not in raw[:1024]: raise R.Problem('That isn’t a real PDF. Save it as PDF again and retry.')
            t, links = (None, []) if k == '.pdf' else R.text(k, raw)
        except R.Problem as e: return dict(error=str(e))
        for x in R.KINDS:
            if x != k and os.path.exists(os.path.join(part.data(), 'resume' + x)): os.remove(os.path.join(part.data(), 'resume' + x))
        with open(os.open(os.path.join(part.data(), 'resume' + k), os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, 'O_BINARY', 0), 0o600), 'wb') as f: f.write(raw)
        return dict(name=name, pdf=base64.b64encode(raw).decode()) if k == '.pdf' else dict(name=name, text=t, links=links)
    def ask(prompt, material, shape):
        try: return part.call('ai.ask', prompt, material, shape)
        except part.Unavailable as e: return dict(error=str(e), kind=e.kind)
    def scan(b): return dict(contact=R.contact(b['text'], b.get('links') or []))
    def read(b):
        t, links = b['text'][:40000], (b.get('links') or [])[:80]; whole = t + '\n' + '\n'.join(x['url'] + ' ' + x['text'] for x in links)
        prompt, shape = READ[b['what']]; a = ask(prompt, t + '\n\nLinks:\n' + '\n'.join(f"{x['text']} -> {x['url']}" for x in links), shape)
        if 'error' in a: return a
        real = lambda v: v if v and R.found(v, whole) else ''
        if b['what'] == 'about':
            c = {k: a[k].strip() for k in 'name phone street city state zip country website'.split()}
            for k in ('name', 'phone', 'street', 'city', 'zip', 'website'): c[k] = real(re.sub(r'^https?://(www\.)?|/$', '', c[k])) and c[k] # anything not in the resume is left blank
            c['website'] = R.web(c['website']) if c['website'] else ''
            c.update({k: v for k, v in R.contact(t, links).items() if k in ('email', 'phone', 'linkedin', 'github') or not c.get(k)})
            E = [{**e, 'gpa': real(e['gpa'])} for e in a['education'] if real(e['school'])]
            q = dict(roles=a['roles'][:6], cities=[f"{c['city']}, {c['state']}".strip(', ')] if c.get('city') else [], **R.suggest(E))
            return dict(contact={k: v for k, v in c.items() if v}, education=E, skills=[g for g in ({**g, 'items': [i for i in g['items'] if real(i)]} for g in a['skills']) if g['items']], extras=[x for x in a['extras'] if real(x)], search=q)
        L = [{**x, 'points': [dict(text=p, check=not R.found(p, whole)) for p in x['points'] if p.strip()]} for x in a[b['what']] if real(x.get('org') or x.get('title') or x.get('name'))]
        return {b['what']: L}
    def facts(b): # from the person's own notes; every one has to be checked
        a = ask(FACTS[0], f"{b.get('title', '')}\n{b['notes'][:8000]}", FACTS[1])
        return a if 'error' in a else dict(points=[dict(text=p, check=True) for p in a['points'] if p.strip()])
    def step():
        s = state(); r = tell(s); n = len(r['missing']); begun = bool(s.get('resume') or s.get('typed'))
        if r['ready']: return dict(done=True, note=s['contact']['name'], action='Edit', link='/profile')
        return dict(done=False, link='/profile', action='Continue' if begun else 'Start', note='Add your resume and most of it fills itself in.' if not begun else f"{n} {'thing' if n == 1 else 'things'} left" if n else 'Check it and confirm.')
    def common(_): # said once on the dashboard, until they have been through these questions
        s = state(); a = s.get('answers') or {}; return dict(left=0 if s.get('asked') or not tell(s)['ready'] else sum(not a.get(k) for k in COMMON))
    part.route('GET', 'common', common); part.step(20, 'Your profile', step); part.route('GET', 'form', lambda _: (lambda s: dict(form=s, **tell(s)))(state()))
    for n, f in dict(save=save, set=change, open=opened, scan=scan, read=read, facts=facts).items(): part.route('POST', n, f)
