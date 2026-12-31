"""Job Hunter's side of the browser extension. The extension asks about the page that is open, and gets only what that one form needs."""
import base64, hashlib, importlib.util, json, os, re, subprocess, sys, threading, time
from base import places
HERE = os.path.dirname(os.path.abspath(__file__))
def _load(n): s = importlib.util.spec_from_file_location(f'{__name__}_{n}', os.path.join(HERE, n + '.py')); m = importlib.util.module_from_spec(s); sys.modules[s.name] = m; s.loader.exec_module(m); return m
S, D = _load('sites'), _load('draft')
EXT = os.path.join(HERE, 'extension')
def manifest():
    with open(os.path.join(EXT, 'manifest.json'), encoding='utf-8') as f: return json.load(f)
def own_id(key): return ''.join(chr(97 + int(c, 16)) for c in hashlib.sha256(base64.b64decode(key)).hexdigest()[:32]) # how Chrome works out an extension's id
STORE, LISTED = '', False # the id the Chrome Web Store gives the extension, and whether people can get it there. Then setup offers Add to Chrome
IDS = {own_id(manifest()['key'])} | ({STORE} if STORE else set())

class Autofill:
    def __init__(self, part):
        self.part, self.lock = part, threading.Lock(); self.file_ = os.path.join(part.data(), 'state.json')
        try: x = places.read(self.file_, {})
        except ValueError: x = {}
        x = x if isinstance(x, dict) else {}; s = x.get('seen'); self.skipped = x.get('skip') is True
        self.seen = dict(when=s['when'], version=s['version'], stuck=s.get('stuck') is True) if isinstance(s, dict) and isinstance(s.get('when'), (int, float)) and isinstance(s.get('version'), str) else None
        self.told_ = os.path.join(part.data(), 'answers.json'); self.drafts = {}
        try: x = places.read(self.told_, {})
        except ValueError: x = {}
        self.told = {k: x[k] for k in x if isinstance(x[k], dict) and all(isinstance(x[k].get(n), str) for n in ('label', 'value')) and isinstance(x[k].get('when'), (int, float))} if isinstance(x, dict) else {}
    def save(self):
        try: places.write(self.file_, dict(seen=self.seen, skip=self.skipped))
        except OSError: pass # it is only asked again next time
    def read(self, name, kind):
        """A shared file, or an empty one when it is missing or damaged."""
        try: x = self.part.read(name)
        except ValueError: x = None
        return x if isinstance(x, kind) else kind()
    def stop(self, message, kind): raise self.part.Unavailable(message, kind)
    def page(self, b):
        """For the button Fill this page: which jobs have a resume, the company's own first, and the one this page certainly belongs to."""
        no = S.refused(b.get('url'))
        if no: return dict(refused=no)
        has, A = self.read('resumes', dict), self.read('applied', dict); J = {j['id']: j for j in self.read('jobs', list) if isinstance(j, dict) and isinstance(j.get('id'), str) and j['id'] in has}; auto = S.job(self.read('jobs', list), b['url']); pick = auto or S.belongs(J.values(), b['url'])
        t = re.sub(r'[^a-z0-9]+', ' ', b['url'].lower()).split(); near = lambda j: bool(j.get('company')) and re.sub(r'[^a-z0-9]+', '', str(j['company']).lower()) in t
        return dict(jobs=[{**{k: j.get(k) if isinstance(j.get(k), str) else '' for k in ('id', 'company', 'title')}, 'applied': self.sent(j, A)} for j in sorted(J.values(), key=lambda j: not near(j))][:500], pick=pick and pick['id'], auto=bool(auto), ready=bool(self.read('profile', dict)))
    def job(self, b):
        if b.get('hand') is True: # the person clicked Fill this page there
            no = S.refused(b.get('url')); i = b.get('job')
            if no: self.stop(no, 'refused')
            if i is None: return None
            return next((j for j in self.read('jobs', list) if isinstance(j, dict) and isinstance(i, str) and j.get('id') == i), None) or self.stop('That job isn’t in Job Hunter any more.', 'job')
        return S.job(self.read('jobs', list), b.get('url')) or self.stop('This page isn’t one of the jobs in Job Hunter.', 'job')
    def hello(self, b):
        v = b.get('version'); now = dict(when=time.time(), version=v if isinstance(v, str) and re.fullmatch(r'[0-9.]{1,20}', v) else '', stuck=b.get('stuck') is True)
        with self.lock:
            old, self.seen = self.seen, now
            if not old or now['when'] - old['when'] > 60 or (old['version'], old['stuck']) != (now['version'], now['stuck']): self.save()
        if places.leaving(): # Uninstall was confirmed: the extension removes itself when it hears this
            with open(os.path.join(places.RUN, 'left'), 'w'): pass
            return dict(app='job-hunter', version=places.version(), current=manifest()['version'], leave=True)
        return dict(app='job-hunter', version=places.version(), current=manifest()['version'], ready=bool(self.read('profile', dict)))
    def find(self, b):
        j = S.job(self.read('jobs', list), b.get('url')); return dict(job=j and {k: j.get(k) for k in ('id', 'company', 'title')}, resume=bool(j) and j['id'] in self.read('resumes', dict), current=manifest()['version'])
    def fill(self, b):
        j = self.job(b); p = self.read('profile', dict)
        if not p: self.stop('Finish your profile in Job Hunter first.', 'profile')
        r = self.read('resumes', dict).get(j['id']) if j else None; r = r.get('resume') if isinstance(r, dict) else None; W = r.get('work') if isinstance(r, dict) else None
        P = j.get('places') if j else None; return dict(job=j and dict({k: j.get(k) for k in ('id', 'company', 'title')}, places=[x for x in P if isinstance(x, str) and len(x) <= 200][:50] if isinstance(P, list) else []), contact=p.get('contact') or {}, education=p.get('education') or [], work=W if W and isinstance(W, list) else p.get('work') or [], answers=self.read('answers', dict), start=self.read('search', dict).get('start') or '')
    def file(self, b):
        j = self.job(b) or self.stop('No job was chosen, so there is no resume to attach.', 'job')
        if j['id'] not in self.read('resumes', dict): self.stop('There is no resume for this job yet.', 'resume')
        what = b.get('what', 'resume')
        if what not in ('resume', 'letter'): self.stop('Ask for the resume or the letter.', 'bad')
        if what == 'resume': x = self.part.call('documents.files', j['id'])['resume']
        else: # only one that is already there: this never makes the AI write
            a = self.part.call('documents.files', j['id'], 'kept'); x = a.get('letter')
            if not x: return dict(none=True, writing=a.get('writing') is True)
        try:
            with open(x['pdf'], 'rb') as f: return dict(name=os.path.basename(x['pdf']), data=base64.b64encode(f.read()).decode(), **(dict(text=x.get('text') or '') if what == 'letter' else {}))
        except (OSError, TypeError): self.stop('The PDF of this %s could not be made.' % ('resume' if what == 'resume' else 'cover letter'), what)

    # answers the person gave on a form, for the same question on another one. The extension decides which questions may be kept.
    def known(self, key): return (self.told.get(key) or {}).get('value')
    def keep(self, key, label, value):
        with self.lock:
            new = {k: v for k, v in self.told.items() if k != key}
            if value: new[key] = dict(label=label, value=value, when=time.time())
            new = dict(list(new.items())[-500:]); places.write(self.told_, new); self.told = new
    def recall(self, b): self.job(b); k = b.get('key'); return dict(value=self.known(k) if isinstance(k, str) else None)
    def fit(self, v): return isinstance(v, str) and 0 < len(v.strip()) <= 200 and not re.search(r'[\r\n]', v)
    def remember(self, b):
        self.job(b); k, l, v = b.get('key'), b.get('label'), b.get('value')
        if not (isinstance(k, str) and 0 < len(k) <= 300 and isinstance(l, str) and len(l) <= 400 and (v is None or self.fit(v))): self.stop('That answer can’t be kept.', 'bad')
        self.keep(k, l.strip(), v and v.strip()); return dict(saved=v is not None)
    def answers(self, _=None): return dict(answers=[dict(key=k, label=v['label'], value=v['value']) for k, v in sorted(self.told.items(), key=lambda x: -x[1]['when'])])
    def answer(self, b): # from Job Hunter's own page
        k, v = b.get('key'), b.get('value')
        if not isinstance(k, str) or k not in self.told: raise ValueError('That answer isn’t there any more.')
        if v is not None and not self.fit(v): raise ValueError('Keep it on one line, up to 200 characters.')
        self.keep(k, self.told[k]['label'], v and v.strip()); return self.answers()

    # jobs they applied to
    good = staticmethod(lambda x: isinstance(x, dict) and type(x.get('when')) in (int, float))
    plain = staticmethod(lambda x: (re.sub(r'\W+', ' ', re.sub(r'(?i)[\s,]+(inc|llc|ltd|corp|co|gmbh)\b\.?', '', str(x.get('company') or ''))).strip().lower(), re.sub(r'\W+', ' ', str(x.get('title') or '')).strip().lower()))
    def sent(self, j, A):
        """When they applied to this job, or to one with the same title at the same company."""
        x = A.get(j['id']); say = lambda x, other: dict(when=x['when'], how=x.get('how'), other=other)
        if self.good(x): return say(x, False)
        me = self.plain(j); return next((say(x, True) for x in A.values() if self.good(x) and all(me) and self.plain(x) == me), None)
    def mark(self, j, on, when=None, how='hand'):
        """Remembers, or forgets, that they applied. The first time wins, so clicking twice changes nothing."""
        with self.lock:
            f = os.path.join(places.SHARED, 'applied.json')
            try: A = self.part.read('applied', {}); assert isinstance(A, dict)
            except (ValueError, AssertionError): os.replace(f, f[:-5] + '.damaged.json'); A = {} # kept, not thrown away
            w, t = when, time.time()
            if on is True and not isinstance(A.get(j['id']), dict): A[j['id']] = dict(when=w if type(w) in (int, float) and t - 366 * 86400 < w < t + 86400 else t, how='site' if how == 'site' else 'hand', **{n: j.get(n) or '' for n in ('company', 'title', 'url')}); self.part.write('applied', A)
            elif on is False and j['id'] in A: del A[j['id']]; self.part.write('applied', A)
        return A
    def same(self, jobs):
        """{job id: the application that belongs to it}, for the jobs in the list they applied to, here or in another place."""
        A = {k: x for k, x in self.read('applied', dict).items() if self.good(x)}; twin = {self.plain(x): k for k, x in reversed(list(A.items())) if all(self.plain(x))}
        L = [j for j in jobs if isinstance(j, dict) and isinstance(j.get('id'), str)]; return {j['id']: k for j in L for k in [j['id'] if j['id'] in A else twin.get(self.plain(j)) if A else None] if k}
    def applied(self, b):
        try: j = self.job(b)
        except self.part.Unavailable:
            k = b.get('known') # it left the list in the meantime
            if not (isinstance(k, dict) and all(isinstance(k.get(n), str) and len(k[n]) <= 300 for n in ('id', 'company', 'title')) and k['id']): raise
            j = dict(id=k['id'], company=k['company'], title=k['title'])
        if not j: self.stop('Choose the job first.', 'job')
        A = self.mark(j, b.get('set'), b.get('when'), b.get('how'))
        return dict(applied=self.sent(j, A))

    # a draft for a question in their own words
    def draft(self, b):
        """With go it starts one; without, it only says how far it is. It runs here, so the page may be closed meanwhile."""
        j = self.job(b) or self.stop('Choose the job first: click the Job Hunter button, then Fill this page.', 'job'); q, note, n = b.get('question'), b.get('note') or '', b.get('limit'); q = re.sub(r'\s+', ' ', q).strip() if isinstance(q, str) else ''; limit = n if type(n) is int and 0 < n < 100000 else None
        if not 0 < len(q) <= 2000 or not isinstance(note, str) or len(note) > 400: self.stop('That question can’t be drafted.' if not 0 < len(q) <= 2000 else 'Keep your own words under 400 characters.', 'bad')
        if j['id'] not in self.read('resumes', dict): self.stop('There is no resume for this job yet. Make it in Job Hunter first.', 'resume')
        k = (j['id'], q)
        with self.lock:
            x = self.drafts.get(k)
            if b.get('go') is True and (x or {}).get('state') != 'working':
                x = self.drafts[k] = dict(state='working')
                for old in [o for o in self.drafts if self.drafts[o]['state'] != 'working'][:-30]: del self.drafts[old]
                threading.Thread(target=self.write, args=(k, limit, re.sub(r'\s+', ' ', note).strip()), daemon=True).start()
        return x or dict(state='none')
    def write(self, k, limit, note):
        i, q = k; call = self.part.call; no = lambda e, kind: dict(state='failed', message=str(e), kind=kind)
        try: g = call('tailor.ground', i); text, cut = D.write(lambda *a: call('ai.ask', *a), g, lambda P, _: call('tailor.prove', i, P, note), call('tailor.hide', q), limit, note and call('tailor.hide', note)); x = dict(state='done', text=text, cut=cut)
        except self.part.Unavailable as e: x = no(e, e.kind)
        except D.Trouble as e: x = no(e, 'facts')
        except ValueError as e: x = no(e, 'failed')
        except Exception as e: print('autofill:', type(e).__name__, flush=True); x = no('Something went wrong while writing. Try again.', 'failed')
        with self.lock: self.drafts[k] = x

    # setup
    def state(self, _=None): return dict(seen=self.seen, skip=self.skipped, ids=sorted(IDS), store=STORE if LISTED else '', path=EXT, current=manifest()['version'])
    def skip(self, _=None):
        with self.lock: self.skipped = True; self.save()
        return self.state()
    def show(self, _=None):
        try: subprocess.Popen(['/usr/bin/open', '-R', EXT] if sys.platform == 'darwin' else ['explorer', '/select,', EXT] if os.name == 'nt' else ['xdg-open', os.path.dirname(EXT)])
        except OSError: raise ValueError('The folder could not be opened. Use Load unpacked instead.')
        return {}
    def step(self):
        s = self.seen; note = 'Needs an update by hand' if s and s['stuck'] else 'Connected' if s else 'Not added yet' if self.skipped else ''
        return dict(done=bool(s) or self.skipped, link='/autofill', action='See' if s else 'Add', note=note)

def start(part):
    a = Autofill(part); part.offer('mark', a.mark); part.offer('same', a.same); part.route('GET', 'state', a.state); part.route('POST', 'skip', a.skip); part.route('POST', 'show', a.show); part.route('GET', 'answers', a.answers); part.route('POST', 'answer', a.answer); part.step(40, 'Add the extension', a.step)
    for n in ('hello', 'find', 'fill', 'file', 'page', 'recall', 'remember', 'draft', 'applied'): part.door(n, IDS, getattr(a, n))
