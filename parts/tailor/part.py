"""Writes a resume for each job with the person's own AI, and explains it. Reads the shared files profile and jobs. Writes the shared file resumes.
Stages: brief.py reads the posting, facts.py numbers what is true, writer.py writes, check.py checks every line, match.py compares and explains."""
import collections, copy, datetime, hashlib, importlib.util, json, os, re, secrets, sys, threading, time
from base import places
def _load(n): s = importlib.util.spec_from_file_location(f'{__name__}_{n}', os.path.join(os.path.dirname(os.path.abspath(__file__)), n + '.py')); m = importlib.util.module_from_spec(s); sys.modules[s.name] = m; s.loader.exec_module(m); return m
B, S, D = _load('brief'), _load('stories'), _load('drafts'); Q = S.Q; M = Q.M; K = M.K; W, F = K.W, K.F
SHOWN = ('name', 'email', 'phone', 'city', 'state', 'linkedin', 'github', 'website') # what a resume shows; the street stays out

QUIET = 600 # seconds without another answer before the resumes follow, when Done wasn't pressed
ANY = '*' # a story can help every resume
MOST = 20 # questions at once
TRIES = 3 # how often a failing job is tried
PAUSE = dict(limit=3600, offline=300, signin=600, setup=600, missing=600) # the AI itself is unavailable: everything waits this long, unless it says when

class Tailor:
    def __init__(self, part):
        self.part, self.lock, self.wake, self.queue, self.now = part, threading.RLock(), threading.Event(), [], None; self.dir = os.path.join(part.data(), 'resumes'); os.makedirs(self.dir, mode=0o700, exist_ok=True); self.file = os.path.join(part.data(), 'added.json'); self.all = {}; self.clock = time.time; self.auto_file = os.path.join(part.data(), 'auto.json')
        try: self.added = places.read(self.file, [])
        except ValueError: self.added = []
        self.answers_file = os.path.join(part.data(), 'answers.json')
        try: x = places.read(self.answers_file, {}); self.answers, self.shut = Q.saved(x); t = x.get('open') if isinstance(x, dict) else 0
        except ValueError: self.answers, self.shut, t = {}, [], 0
        self.open = t if type(t) in (int, float) and t < time.time() + 86400 else 0; self.news = 0 # when they last answered something and didn't press Done; how often what they told changed
        self.stories_file = os.path.join(part.data(), 'stories.json'); self.opened = False
        try: self.book = S.saved(places.read(self.stories_file, {}))
        except ValueError: self.book = S.saved({})
        self.state = dict(on=True, queue=[], tried={}, pause=0, wait=None)
        try: old = places.read(self.auto_file, {})
        except ValueError: old = {}
        for k, v in (old if isinstance(old, dict) else {}).items(): # a damaged value is left out
            if k in self.state and (type(v) is type(self.state[k]) or k == 'pause' and isinstance(v, (int, float)) or k == 'wait' and isinstance(v, dict)): self.state[k] = v
        self.state['tried'] = {i: x for i, x in self.state['tried'].items() if isinstance(x, list) and len(x) == 2 and all(isinstance(n, (int, float)) for n in x)}; self.queue = [i for i in self.state['queue'] if isinstance(i, str)]
        for n in os.listdir(self.dir):
            try: r = places.read(os.path.join(self.dir, n)) if n.endswith('.json') else None
            except ValueError: continue # damaged; it can be made again
            if isinstance(r, dict) and r.get('id') and r.get('job'): self.all[r['id']] = r
    def save(self, r):
        with self.lock:
            self.all[r['id']] = r; places.write(os.path.join(self.dir, hashlib.sha256(r['id'].encode()).hexdigest()[:24] + '.json'), r)
            self.part.write('resumes', {i: dict(title=x['job']['title'], company=x['job']['company'], made=x['done']['made'], resume=W.visible(mine(x)[0])) for i, x in self.all.items() if x.get('done')})
    def job(self, i):
        """The job as it is now, or as it was when it closed."""
        j = next((j for j in self.part.read('jobs') or [] if j['id'] == i), None); return (j, True) if j else ((self.all.get(i) or {}).get('job'), False)
    def told(self): return [(x['text'], x['about'], '') for x in self.added] + [(Q.fact(a), a['about'], a['term']) for a in self.answers.values() if a['yes']] + [(t, n, ANY) for t, n in S.facts(self.book['told'], self.entries())]
    def entries(self): p = self.part.read('profile'); return S.entries(F.make(p, {})['original']) if p else []
    def start(self, profile, job, added=None): return F.make(profile, job, [dict(text=t, about=w) for t, w, _ in self.told()] if added is None else added)
    def places(self): p = self.part.read('profile'); o = F.make(p, {})['original'] if p else dict(work=[], projects=[]); return [n for n in [F.joined(e['title'], e['org']) for e in o['work']] + [e['name'] for e in o['projects']] if n]

    # making one
    def make(self, b):
        i = b.get('job')
        if not isinstance(i, str) or not self.job(i)[0]: raise ValueError('This job is no longer in your list.')
        with self.lock:
            if b.get('again') and i in self.all: self.all[i].pop('draft', None); self.all[i]['again'] = True
            if i not in self.queue: self.queue.append(i)
            if (self.all.get(i) or {}).get('problem'): self.all[i]['problem'] = None
            self.keep(pause=0, wait=None)
        self.wake.set(); return self.view(dict(job=i))
    def work(self):
        """Makes everything the person asked for, one at a time."""
        while True:
            with self.lock:
                if self.now or not self.queue or self.clock() < self.state['pause']: return
                i = self.queue.pop(0); self.now = dict(id=i, step=0) # still in the saved queue until it is finished
            if self.run(i):
                with self.lock:
                    if i not in self.queue: self.queue.insert(0, i)
            self.keep()
    def run(self, i):
        """True when the AI is unavailable, so this one has to wait."""
        try: self.one(i)
        except Exception as e: # it couldn't be saved, for example on a full disk
            print('tailor:', type(e).__name__, flush=True)
            if i in self.all: self.all[i]['problem'] = dict(message='This resume could not be saved. Check that your disk has space.', kind='failed', until=None)
        finally: self.now = None
        p = (self.all.get(i) or {}).get('problem')
        if not p or p['kind'] not in PAUSE: return False
        t = self.clock(); u = p['until'] if isinstance(p['until'], (int, float)) and p['until'] > t else t + PAUSE[p['kind']]; self.keep(pause=min(u + 5, t + 7 * 86400), wait=dict(message=p['message'], kind=p['kind'], until=u if u < t + 7 * 86400 else None)); return True

    # by itself
    def keep(self, **change):
        with self.lock: self.state.update(change); self.state['queue'] = ([self.now['id']] if self.now and self.now.get('asked', True) else []) + self.queue; places.write(self.auto_file, self.state)
    def sent(self, i): A = self.part.read('applied'); return isinstance(A, dict) and isinstance(A.get(i), dict)
    def older(self, i):
        """Written by earlier rules, and not sent yet. What was sent stays as it was."""
        d = (self.all.get(i) or {}).get('done'); return bool(d) and d.get('rules') != W.RULES and not self.sent(i)
    def follows(self, i, told=None):
        """Whether what the person told since this resume was written could make it fit better, or took away something it says. What was sent stays."""
        d = (self.all.get(i) or {}).get('done') or {}; f = d.get('facts')
        if not isinstance(f, dict) or not d.get('match') or self.sent(i): return False
        now = {t: term for t, _, term in (self.told() if told is None else told)}; was = {t: k for k, t in f.items() if k[:1] == 'A'}
        if any(term == ANY or Q.helps(t, term, d['match']) for t, term in now.items() if t not in was): return True
        gone = {k: t for t, k in was.items() if t not in now}
        if not gone: return False
        c = d['content']; cited = {k for q in points(c) for k in q.get('facts') or []}; rest = '\n'.join([t for k, t in f.items() if k not in gone] + list(now)); own = [x for g in c['skills'] for x in g['items']] + [q['text'] for q in points(c)]
        return bool(cited & set(gone)) or any(M.has(t, x) and not M.has(rest, x) for t in gone.values() for x in own)
    def following(self): T = self.told(); return [j['id'] for j in self.part.read('jobs') or [] if not j.get('hidden') and self.follows(j['id'], T)]
    def changed(self, done=False):
        """The person told something new. Resumes follow once they are done, or after ten quiet minutes."""
        with self.lock:
            self.news += 1; self.open = 0 if done else self.clock(); self.hold(); self.state['tried'] = {i: x for i, x in self.state['tried'].items() if not ((self.all.get(i) or {}).get('done') or {}).get('match')}; self.keep()
        self.wake.set()
    def left(self):
        """Every job in the list that still needs a resume or a stronger one: first those without any, then best match first. The switch is all or nothing."""
        if not self.state['on'] or not self.part.read('profile'): return []
        T = self.told(); calm = self.clock() - self.open >= QUIET; has = lambda i: bool(((self.all.get(i) or {}).get('done') or {}).get('match'))
        return [j['id'] for j in sorted(self.part.read('jobs') or [], key=lambda j: (has(j['id']), -(j.get('score') or 0))) if not j.get('hidden') and (not has(j['id']) or self.older(j['id']) or calm and self.follows(j['id'], T)) and self.state['tried'].get(j['id'], (0, 0))[0] < TRIES]
    def pick(self):
        t = self.clock(); return None if t < self.state['pause'] else next((i for i in self.left() for n, last in [self.state['tried'].get(i, (0, 0))] if not n or t - last >= 3600), None)
    def automatic(self): return self.state['on']
    def tick(self):
        while True:
            self.work()
            with self.lock:
                i = None if self.now or self.queue else self.pick()
                if not i: return
                self.now = dict(id=i, step=0, asked=False); news = self.news
                self.keep()
            if self.run(i): continue
            p = (self.all.get(i) or {}).get('problem')
            if p or i in self.left() and news == self.news: # also when it says it worked but still needs one, so it can't go on forever
                self.state['tried'][i] = (TRIES if p and p['kind'] in ('thin', 'empty') else self.state['tried'].get(i, (0, 0))[0] + 1, self.clock())
            else: self.state['tried'].pop(i, None)
            self.keep()
    def auto(self, b):
        if isinstance(b.get('on'), bool): self.keep(on=b['on'])
        self.wake.set(); return self.view({})
    def one(self, i):
        j, _ = self.job(i)
        if not j: return # it closed before anything was made
        r = self.all.get(i) or dict(id=i); r['job'] = {k: j.get(k) for k in ('id', 'company', 'title', 'url', 'places', 'type', 'text')}; r['problem'] = None; ask = lambda *a: self.part.call('ai.ask', *a)
        def step(n): self.now = {**self.now, 'step': n}
        try:
            p = self.part.read('profile')
            if not p: r['problem'] = dict(message='Finish your profile first.', kind='profile', until=None); return
            c = p.get('contact') or {}; step(1)
            if (r.get('brief') or {}).get('key') != B.key(j): r['brief'] = B.make(ask, j); self.save(r)
            by_itself = (self.now or {}).get('asked') is False; up = self.older(i) and not r.get('recheck'); again = r.get('again') or up and (r.get('draft') or {}).get('rules') != W.RULES; s = self.start(p, j); key = f"{s['key']} {s['pages']} {r['brief']['key']}"; done = r.get('done')
            if not again and not up and done and done['key'] == key and done['match'] and not r.get('recheck'): return
            if again or not (r.get('draft') or {}).get('key') == key:
                step(2); d = W.write(ask, r['brief'], s, c); step(3); d, fixes = K.check(ask, d, s, c)
                r['draft'] = dict(rules=W.RULES, key=key, content=d, fixes=fixes, facts={f['id']: f['text'] for f in s['facts']}, posting=r['brief']['key'], given=s['original']['given'], profile=self.start(p, j, [])['key']); r.pop('again', None); self.save(r)
            step(4); same = done if done and done['content'] == r['draft']['content'] and done['key'] == key else None; m, seen = (same or {}).get('match'), (same or {}).get('seen', '') # an older explanation stays until there is a new one
            try: now = said(r); m, seen = M.make(ask, r['brief'], s, mine(r, 'draft')[0], c, r['draft']['fixes']), now; r.pop('recheck', None)
            finally:
                if done and (up or by_itself) and self.sent(i): r['draft'] = {k: v for k, v in done.items() if k not in ('match', 'seen', 'made')} # applied in the meantime: what was sent stays
                else: r['done'] = {**r['draft'], 'match': m, 'seen': seen, 'made': same['made'] if same else time.time()} # the resume doesn't depend on its explanation
        except self.part.Unavailable as e: r['problem'] = dict(message=str(e), kind=e.kind, until=e.until)
        except (B.Trouble, W.Trouble, M.Trouble) as e: r['problem'] = dict(message=str(e), kind=e.kind, until=None)
        except Exception as e: print('tailor:', type(e).__name__, flush=True); r['problem'] = dict(message='Something went wrong while making this resume. Try again.', kind='failed', until=None)
        finally: self.save(r)
    def loop(self):
        while True:
            self.wake.wait(30); self.wake.clear() # clock time, so what was due while the computer slept runs soon after it wakes
            try: self.prepare(); self.tick()
            except Exception as e: print('tailor:', type(e).__name__, flush=True)

    # what the jobs keep asking for
    def asks(self):
        """What the open jobs ask for that the person never told, the most useful first. Asks the AI nothing."""
        p = self.part.read('profile')
        if not p: return []
        L = [dict(id=i, company=j.get('company'), title=j.get('title'), rows=m.get('rows'), words=m.get('words')) for j in self.part.read('jobs') or [] if not j.get('hidden') for i in [j['id']] for m in [((self.all.get(i) or {}).get('done') or {}).get('match')] if m and not self.sent(i)]
        return Q.gather(L, '\n'.join(f['text'] for f in self.start(p, {})['facts']), self.answers)
    def questions(self, b):
        """The quick questions: at most 20, and everything answered so far. show: whether the card is worth showing by itself."""
        L = [x for x in self.asks() if x['points'] >= 1]; top = L[:MOST]; fresh = [x for x in top if x['key'] not in self.shut]
        return dict(ask=[dict(key=x['key'], term=x['term'], kind=x['kind'], jobs=len(x['jobs'])) for x in top], more=len(L) - len(top), jobs=len({i for x in top for i in x['jobs']}), show=len(fresh) >= (5 if self.shut else 3), places=self.places(),
                    answers=[dict(key=k, **{n: a[n] for n in ('term', 'kind', 'yes', 'about', 'words')}) for k, a in sorted(self.answers.items(), key=lambda x: -x[1]['when'])])
    def answer(self, b):
        """yes: true, false, or null to take the answer back. The words of the question come from here, never from the page."""
        k, yes, about, words = b.get('key'), b.get('yes', 0), b.get('about', ''), b.get('words', '')
        if not isinstance(k, str) or yes is not None and type(yes) is not bool or not isinstance(about, str) or not isinstance(words, str): raise ValueError('Something is missing. Reload the page.')
        if len(words) > 300: raise ValueError('Keep it under 300 characters.')
        whole(words)
        with self.lock:
            q = self.answers.get(k) or next((x for x in self.asks() if x['key'] == k), None)
            if not q: raise ValueError('This question is no longer open. Reload the page.')
            if about and about != Q.CLASS and about not in self.places() and about != q.get('about'): raise ValueError('Choose one of your jobs or projects.')
            was = self.told()
            if yes is None: self.answers.pop(k, None)
            else: self.answers[k] = dict(term=q['term'], kind=q['kind'], yes=yes, about=about if yes else '', words=F.tidy(words) if yes else '', when=self.clock())
            self.changed() if self.told() != was else self.hold()
            return dict(resumes=len(self.following()), auto=self.state['on'])
    def answered(self, b):
        """The list was closed, so the resumes may follow. The card comes back when enough new questions matter. old: only earlier answers were shown."""
        with self.lock: self.shut = self.shut if b.get('old') else list(dict.fromkeys(self.shut + [x['key'] for x in self.questions({})['ask']] + ['']))[-500:]; self.open = 0; self.hold()
        self.wake.set()
        return {}
    def hold(self): places.write(self.answers_file, dict(answers=self.answers, shut=self.shut, open=self.open))

    # the interview
    def stories(self, b):
        """Every job and project with its five questions, the ones the resumes use most first. left: questions without an answer. show: whether the card is worth showing by itself."""
        E = self.entries(); M = S.match(self.book['told'], E); used = collections.Counter(i.split('.')[0] for r in self.all.values() for q in points((r.get('done') or {}).get('content') or {}) for i in q.get('facts') or []); out = []
        for e in sorted(E, key=lambda e: (-used[e['id']], not e['main'])):
            said = (M.get(e['id']) or {}).get('said') or {}; own = self.book['asked'].get(e['sig']) or {}
            out.append(dict(key=e['name'], name=e['name'], kind=e['kind'], answered=sum(not S.EMPTY.match(x['text']) for x in said.values()), left=len(S.KINDS) - len(said), new=e['sig'] not in self.book['shut'], asked=[dict(kind=k, ask=(said.get(k) or {}).get('ask') or own.get(k) or S.fixed(e, k), text=(said.get(k) or {}).get('text', ''), done=k in said) for k in S.KINDS]))
        return dict(entries=out, left=sum(x['left'] for x in out), show=any(x['new'] and x['left'] for x in out))
    def story(self, b):
        """Saves one answer as it was typed. Empty means skipped."""
        n, k, t = b.get('key'), b.get('kind'), b.get('text')
        if not all(isinstance(x, str) for x in (n, k, t)) or k not in S.KINDS: raise ValueError('Something is missing. Reload the page.')
        if len(t) > S.LONG: raise ValueError(f'Keep it under {S.LONG} characters.')
        whole(t)
        with self.lock:
            E = self.entries(); e = next((e for e in E if e['name'] == n), None)
            if not e: raise ValueError('This is no longer on your profile. Reload the page.')
            was = self.told(); x = S.match(self.book['told'], E).get(e['id'])
            if not x: x = dict(said={}); self.book['told'].append(x)
            x.update(name=e['name'], org=e['org'], points=e['points']); x['said'][k] = dict(text=F.tidy(t), ask=(self.book['asked'].get(e['sig']) or {}).get(k) or S.fixed(e, k)); self.write()
            if self.told() != was: self.changed()
            return dict(resumes=len(self.following()), auto=self.state['on'])
    def storied(self, b):
        """The interview was closed, so the resumes may follow. The card comes back for a new job or project."""
        with self.lock: self.book['shut'] = list(dict.fromkeys(self.book['shut'] + [e['sig'] for e in self.entries()]))[-300:]; self.write(); self.open = 0; self.hold()
        self.wake.set(); return {}
    def draft(self, b):
        """Draft with AI, for every question that takes the person's own words. what: story, quick, missing or why. Saves nothing. The question comes from here, never from the page."""
        what, k, i, about, text = (b.get(n, '') for n in ('what', 'key', 'job', 'about', 'text')); lost = ValueError('This question is no longer open. Reload the page.')
        if not all(isinstance(x, str) for x in (what, k, i, about, text)) or 'text' not in b: raise ValueError('Something is missing. Reload the page.')
        if len(text) > S.LONG: raise ValueError(f'Keep it under {S.LONG} characters.')
        p = self.part.read('profile')
        if not p: raise ValueError('Finish your profile first.')
        c = p.get('contact') or {}; s = self.start(p, {}); E = self.entries(); hide = lambda t: F.hide(t, c, F.known(s)); extra, theirs, limit = [], [], S.LONG
        if what == 'story':
            e = next((e for e in E if e['name'] == k), None); kind = b.get('kind')
            if not e or not isinstance(kind, str) or kind not in S.KINDS: raise lost
            q = (self.book['asked'].get(e['sig']) or {}).get(kind) or S.fixed(e, kind); about = k
        elif what == 'quick':
            x = self.answers.get(k) or next((x for x in self.asks() if x['key'] == k), None)
            if not x: raise lost
            q, limit = f"What did you do with this: {x['term']}?", 300; extra = [Q.fact(dict(x, about=about if about == Q.CLASS or about in self.places() else '', words=''))]
        elif what == 'missing':
            x = next((x for x in (((self.all.get(i) or {}).get('done') or {}).get('match') or {}).get('missing') or [] if x['id'] == k), None)
            if not x: raise lost
            q, extra = x['ask'], ['They say they have this: ' + x['text']]
        elif what == 'why':
            j = self.job(i)[0]
            if not j: raise ValueError('This job is no longer in your list.')
            q, theirs, limit = f"Why do you want this job? ({j['title']}, {j['company']})", [hide(t) for t in list(posting(j).values())[:40]], 400
        else: raise lost
        e = next((e for e in E if e['name'] == about), None) # about one job or project: nothing from another one can slip in
        G = {}; [G.setdefault(f['of'] or (f['id'] if f['id'][0] in 'WP' else ''), []).append(hide(f['text'])) for f in s['facts'] if not e or e['id'] in (f['id'], f['of'])]; own = [g + [hide(t) for t in extra] for g in G.values()] or [[hide(t) for t in extra]]
        try: d = D.write(lambda *a: self.part.call('ai.ask', *a), hide(q), own, hide(text), theirs, limit)
        except self.part.Unavailable as x: raise ValueError(str(x))
        if not d: raise ValueError('Your AI couldn’t answer this from what you told. Type a few rough words, then try again.')
        return dict(d, text=F.show(d['text'], c), options=[dict(gap=F.show(o['gap'], c), list=[F.show(t, c) for t in o['list']]) for o in d['options']])
    def interview(self, b): self.opened = True; self.wake.set(); return self.stories({})
    def write(self): places.write(self.stories_file, self.book)
    def prepare(self):
        """Fits the questions to the work, in one request for everything new. Without it there are the fixed ones."""
        p, t = self.part.read('profile'), self.clock()
        if not p or t < self.state['pause'] or not (self.opened or self.state['on'] and self.part.read('jobs')): return
        E = self.entries(); T = self.book['tries']; todo = {e['sig'] for e in E if e['sig'] not in self.book['asked'] and T.get(e['sig'], (0, 0))[0] < S.TRIES and t - T.get(e['sig'], (0, 0))[1] >= 3600}
        if not todo: return
        c = p.get('contact') or {}; s = self.start(p, {}); wants = [x['term'] for x in self.asks()[:15]]; ok = {}
        try: ok = S.read(self.part.call('ai.ask', S.ASK, S.prompt(E, todo, s, c, wants), S.SHAPE), E, s); again = False
        except self.part.Unavailable as e: again = e.kind in PAUSE
        except Exception as e: print('tailor:', type(e).__name__, flush=True); again = False
        with self.lock:
            for g in todo:
                if again: T[g] = [T.get(g, (0, 0))[0] + 1, t]
                else: self.book['asked'][g] = {k: F.show(q, c) for k, q in (ok.get(g) or {}).items()}; T.pop(g, None)
            self.write()

    # I have this
    def add(self, b):
        t = F.tidy(b.get('text')) if isinstance(b.get('text'), str) else ''
        if not 10 <= len(t) <= 600: raise ValueError('Write what you did in a sentence or two.' if len(t) < 10 else 'Keep it under 600 characters.')
        if not isinstance(b.get('job'), str) or not self.job(b['job'])[0]: raise ValueError('This job is no longer in your list.')
        whole(t)
        with self.lock:
            if t.casefold() not in {x['text'].casefold() for x in self.added}: self.added.append(dict(id=hashlib.sha256(t.casefold().encode()).hexdigest()[:12], text=t, about=F.tidy(b.get('about')))); places.write(self.file, self.added); self.changed()
        return self.make(dict(job=b.get('job')))
    def remove(self, b):
        with self.lock: self.added = [x for x in self.added if x['id'] != b.get('id')]; places.write(self.file, self.added); self.changed()
        return self.make(dict(job=b['job'])) if b.get('job') else self.view({})

    # changing a line by hand
    def of(self, b):
        r = self.all.get(b.get('job')) if isinstance(b.get('job'), str) else None
        if not r or not r.get('done'): raise ValueError('There is no resume for this job yet.')
        return r
    def edit(self, b):
        t = b.get('text')
        if not isinstance(t, str): raise ValueError('Nothing was typed.')
        with self.lock:
            r = self.of(b); c, _ = mine(r); L = [x for x in spots(c, r['done']['facts']) if x['id'] == b.get('line')]; bold = F.tidy((re.search(r'\*\*(.+?)\*\*', t) or [0, ''])[1]); t = F.tidy(t.replace('**', '')); most = 450 if L and L[0]['kind'] in ('summary', 'skill') else 120 if L and L[0]['kind'] in ('headline', 'about') else W.LONG
            if not L or L[0]['text'] != b.get('was'): raise ValueError('This line has changed since you opened it. Try again.')
            if len(t) > most: raise ValueError(f'Keep it under {most} characters.')
            x = L[0]
            if x['kind'] == 'skill': t = ', '.join(i for i in map(str.strip, t.split(',')) if i)
            old = next((e for e in r.get('edits') or [] if e['id'] == x['q'].get('edit')), None); was = old['was'] if old else x['text']; E = [e for e in r.get('edits') or [] if e is not old]
            thick = (old.get('thick') or '') if old else x['q'].get('bold') or ''
            if x['kind'] != 'point': bold = thick = ''
            if t != was or bold != thick: E.append(dict(bold=bold, thick=thick, id=old['id'] if old else secrets.token_hex(6), kind=x['kind'], at=x['at'], facts=old['facts'] if old else x['facts'], was=was, text=t))
            r['edits'] = E; self.save(r)
        return self.view(b)
    def undo(self, b):
        with self.lock: r = self.of(b); r['edits'] = [e for e in r.get('edits') or [] if e['id'] != b.get('id')]; self.save(r)
        return self.view(b)
    def compare(self, b):
        with self.lock: self.of(b)['recheck'] = True
        return self.make(dict(job=b['job']))

    # for the cover letter
    def ground(self, i):
        """Everything a letter for this job may rest on, with name and contact details hidden."""
        r = self.of(dict(job=i)); p = self.part.read('profile')
        if not p: raise ValueError('Finish your profile first.')
        j = self.job(i)[0]; s = self.start(p, j); return dict(title=j['title'], company=j['company'], brief=W.about(r['brief']), told=F.tell(s, p.get('contact') or {}), posting=posting(j), key=f"{s['key']} {r['brief']['key']}")
    def hide(self, text):
        """The person's own words without their name and contact details."""
        p = self.part.read('profile') or {}; return F.hide(text, p.get('contact') or {})
    def prove(self, i, paragraphs, reason=''):
        """The fact check for a letter. A sentence is about the employer or about the person, never both, so a posting can't prove what the person did. -> paragraphs that may stay, how many sentences went"""
        p = self.part.read('profile') or {}; c = p.get('contact') or {}; j = self.job(i)[0]; s = self.start(p, j); C = {k: 'The posting says: ' + v for k, v in posting(j).items()}; own = {f['id']: f['text'] for f in s['facts']}; s_of = {f['id']: f['of'] for f in s['facts'] if f['of']} # a fact brings the job or project it belongs to
        if reason: own['Y1'] = reason
        T = {**own, **C}; E, n, total = [], 0, 0
        for x in paragraphs:
            P = []
            for q in x:
                total += 1; f = [k for k in dict.fromkeys(str(k).strip(' []') for k in q['facts']) if k in T]; f += [k for k in dict.fromkeys(y for k in f if k in s_of for y in (s_of[k], s_of[k] + '.t')) if k in T and k not in f]; t = F.show(W.neat(q['text'], T, True), c); about = {k in C for k in f}
                t += '' if t[-1:] in '.!?' else '.'
                if len(t) < 9 or len(t) > 400 or len(about) != 1 or about == {True} and ME.search(t): continue
                n += 1; P.append(dict(id=f'Q{n}', text=t, facts=f))
            if P: E.append(dict(id=f'L{len(E) + 1}', points=P))
        head = [dict(id=e['id'], of=e['id'], text=f"A cover letter for {j['title']} at {j['company']}") for e in E]; more = [dict(id=k, of='', text=v) for k, v in T.items() if k not in {f['id'] for f in s['facts']}]
        d, fixes = K.check(lambda *a: self.part.call('ai.ask', *a), dict(pages=9, order=['projects'], summary=None, education=[], work=[], skills=[], extras=[], projects=E), {**s, 'facts': s['facts'] + more + head}, c, True); raw = {t for f in fixes if f['how'] == 'original' for t in f['now'].split(' / ')} # a bare fact is no sentence
        fixed = {f['now'] for f in fixes if f['how'] == 'reworded'}; right = lambda q: q['text'] not in fixed or bool(ME.search(q['text'])) != any(k in C for k in q['facts']) # a corrected sentence about the person still says I
        out = [[{'text': q['text'] + ('' if q['text'][-1:] in '.!?' else '.'), 'from': [T[k] for k in q['facts'] if k in T]} for q in e['points'] if re.fullmatch(r'Q\d+', q['id']) and q['text'] not in raw and right(q)] for e in d['projects']]; out = [x for x in out if x]; return out, total - sum(map(len, out))

    def extra(self):
        """What the person told here and not in their profile, without name and contact details. For the first look at a job."""
        return [self.hide(t) for t, _, _ in self.told()]

    # what the page shows
    def status(self, i):
        if self.now and self.now['id'] == i: return 'working'
        r = self.all.get(i) or {}
        if i in self.queue and not r.get('problem'): return 'waiting'
        return 'ready' if r.get('done') else 'failed' if r.get('problem') else 'none'
    def later(self, i): return i in self.queue and self.status(i) != 'waiting'
    def list(self): return {i: dict(status='waiting' if self.later(i) and self.status(i) == 'failed' else self.status(i), **((((x or {}).get('done') or {}).get('match') or {}).get('score') or dict(before=None, after=None)), gap=lacks(x)) for i in {*self.all, *self.queue} for x in [self.all.get(i)]}
    def view(self, b):
        i = b.get('job')
        if not i: return dict(auto=dict(on=self.state['on'], left=len(self.left()), wait=self.state['wait'] if self.clock() < self.state['pause'] else None), all=[dict(id=k, title=x['job']['title'], company=x['job']['company'], made=(x.get('done') or {}).get('made'), **self.list()[k]) for k, x in sorted(self.all.items(), key=lambda x: -((x[1].get('done') or {}).get('made') or 0))])
        j, open_ = self.job(i); r = self.all.get(i) or {}
        if not j: return dict(status='gone')
        p = self.part.read('profile') or {}; c = p.get('contact') or {}; d = r.get('done'); stale = ''
        if d and p: stale = 'posting' if B.key(j) != d['posting'] else 'profile' if self.start(p, j, [])['key'] != d['profile'] else 'writer' if self.older(i) else 'answers' if self.follows(i) else ''
        s = self.start(p, j, []) if p else None; places_ = [n for e in s['original']['work'] for n in [F.joined(e['title'], e['org'])] if n] + [e['name'] for e in s['original']['projects'] if e['name']] if s else []
        return dict(status=self.status(i), later=self.later(i), step=self.now['step'] if self.now and self.now['id'] == i else 0, ahead=self.queue.index(i) if i in self.queue else 0, problem=r.get('problem'), open=open_, stale=stale, job={k: j.get(k) for k in ('id', 'company', 'title', 'url', 'places')}, contact={k: c[k] for k in SHOWN if c.get(k)},
                    sheet=sheet(d, mine(r)[0]) if d else None, plan=idea(mine(r)[0]) if d else None, match=told(r) if d else None, old=bool(d and d['match'] and d.get('seen', '') != said(r)), edits=[dict(id=e['id'], was=e['was'], text=e['text'], placed=e['id'] in mine(r)[1]) for e in r.get('edits') or []] if d else [], given=d['given'] if d else bool(p.get('resume')), made=d['made'] if d else None, added=self.added, places=places_)
def whole(t):
    if D.GAP.search(t): raise ValueError('Fill in or delete the parts in [brackets] first.')
def points(c): return [q for q in [c.get('headline'), c.get('summary')] + [e.get('about') for e in c.get('projects') or []] + [q for k in ('work', 'projects', 'sections') for e in c.get(k) or [] for q in e['points']] + list(c.get('extras') or []) if q]
SPAN = re.compile(r'(?i)^(?:at least |a minimum of |minimum (?:of )?)?\d+\s*(?:\+|plus|or more|(?:-|–|to)\s*\d+)?\s*(?:years|yrs)\b(?:[’\']? (?:of )?(?:[\w-]+ )?experience)?')
def lacks(r):
    """The most important thing the finished resume doesn't show, in a few words."""
    L = (((r or {}).get('done') or {}).get('match') or {}).get('missing'); L = [x for x in L if isinstance(x, dict) and isinstance(x.get('text'), str) and x['text'].strip()] if isinstance(L, list) else []
    if not L: return ''
    t = F.tidy(min(L, key=lambda x: (not x.get('must'), x.get('mark') != 'missing'))['text']).rstrip('.'); y = SPAN.match(t); t = y.group() if y else t; return t if len(t) <= 90 else re.sub(r'\W*\s\S*$', '', t[:90]) + '…'
ME = re.compile(r'(?i)\b(I|my|me|mine|myself)\b')
def posting(j): L = [x for x in (F.tidy(x) for x in re.split(r'\n+', str(j.get('text') or ''))) if len(x) > 3]; return {f'C{n}': x[:400] for n, x in enumerate(L[:120], 1)}
def spots(c, T):
    """Every line that can be changed by hand, and what it can be recognized by after the resume is written again."""
    out = []; add = lambda q, kind, at, text, facts: out.append(dict(q=q, id=q['id'], kind=kind, at=at, text=text, facts=sorted(T[i] for i in facts if i in T)))
    if c.get('headline'): add(c['headline'], 'headline', '', c['headline']['text'], [])
    for e in c['projects']:
        if e.get('about'): add(e['about'], 'about', e['name'], e['about']['text'], [])
    if c['summary']: add(c['summary'], 'summary', '', c['summary']['text'], [])
    for k in ('work', 'projects'):
        for e in c[k]: [add(q, 'point', F.joined(e.get('title') or e.get('name'), e.get('org')), q['text'], q['facts']) for q in e['points']]
    for x in c.get('sections') or []: [add(q, 'own', '', q['text'], q['facts']) for q in x['points']]
    for x in c['extras']: add(x, 'extra', '', x['text'], x.get('facts') or [x['id']])
    for n, g in enumerate(c['skills'], 1): g['id'] = f'S{n}'; add(g, 'skill', g['group'], ', '.join(g['items']), [])
    return out
def alike(a, b): a, b = set(W.words(a).split()), set(W.words(b).split()); return round(len(a & b) / len(a | b or {1}), 2)
def mine(r, which='done'):
    """The AI's resume with the person's own changes put in. -> content, ids of the changes that found their place"""
    d = r[which]; c = copy.deepcopy(d['content']); L = spots(c, d['facts']); used, gone = {}, set()
    for exact in (True, False):
        for e in r.get('edits') or []:
            if e['id'] in used.values(): continue
            fits = [x for x in L if id(x['q']) not in used and x['kind'] == e['kind'] and x['at'] == e['at'] and (x['facts'] == e['facts'] if exact else set(x['facts']) & set(e['facts']))]
            if not fits: continue
            x = max(fits, key=lambda x: (x['text'] == e['was'], alike(x['text'], e['was']), len(set(x['facts']) & set(e['facts'])))); q = x['q']; used[id(q)] = e['id']; q.update(own=True, edit=e['id'])
            if not e['text']: gone.add(id(q))
            elif e['kind'] == 'skill': q['items'] = e['text'].split(', ')
            else:
                q['text'] = e['text']; q.pop('bold', None)
                if e.get('bold') and e['bold'] in q['text']: q['bold'] = e['bold']
    if c['summary'] and id(c['summary']) in gone: c['summary'] = None
    if c.get('headline') and id(c['headline']) in gone: c['headline'] = None
    for e in c['work'] + c['projects']:
        e['points'] = [q for q in e['points'] if id(q) not in gone]
        if e.get('about') and id(e['about']) in gone: e['about'] = None
    for k in ('extras', 'skills'): c[k] = [x for x in c[k] if id(x) not in gone]
    for x in c.get('sections') or []: x['points'] = [q for q in x['points'] if id(q) not in gone]
    if c.get('sections'): c['sections'] = [x for x in c['sections'] if x['points']]
    c['order'] = [k for k in c['order'] if W.holds(c, k)]; return c, set(used.values())
def said(r): return hashlib.sha256(json.dumps(sorted((e['was'], e['text']) for e in r['edits'])).encode()).hexdigest()[:16] if r.get('edits') else ''
def told(r):
    """The explanation, where the person's own lines are called theirs."""
    m = r['done']['match']; own = {x['id'] for x in spots(*(mine(r)[0], {})) if x['q'].get('own')}; return m and {**m, 'changed': [{**x, 'what': 'yours', 'reason': ''} if x['line'] in own else x for x in m['changed']]}
def idea(c):
    """The plan behind a resume, with the lines that carry each proof."""
    p = c.get('plan'); return p and dict(need=p['need'], remember=p['remember'], proofs=[dict(text=x['text'], lines=[q['id'] for k in ('work', 'projects', 'sections') for e in c.get(k) or [] for q in e['points'] if set(q.get('facts') or []) & set(x['facts'])]) for x in p['proofs']])
def sheet(d, c):
    """The resume with an id on every part, and under each line the person's own words it rests on."""
    T = d['facts']; spots(c, T); q = lambda x: x and dict(id=x['id'], text=x['text'], bold=x.get('bold') or '', own=bool(x.get('own')), **{'from': [T[i] for i in x.get('facts') or [] if i in T]}); e = lambda x: {**x, 'points': [q(y) for y in x['points']], **({'about': q(x['about'])} if x.get('about') else {'about': None})}
    return dict(order=c['order'], pages=c['pages'], headline=q(c.get('headline')), summary=q(c['summary']) if c['summary'] else None, education=c['education'], work=[e(x) for x in c['work']], projects=[e(x) for x in c['projects']], skills=[dict(id=g['id'], group=g['group'], items=g['items'], own=bool(g.get('own'))) for g in c['skills']], extras=[q(x) for x in c['extras']], sections=[e(x) for x in c.get('sections') or []], titles=c.get('titles') or {})

def start(part):
    t = Tailor(part); part.route('GET', 'state', t.view); part.route('POST', 'make', t.make); part.route('POST', 'add', t.add); part.route('POST', 'remove', t.remove); part.route('POST', 'auto', t.auto); part.route('GET', 'questions', t.questions); part.route('GET', 'stories', t.stories); part.route('POST', 'interview', t.interview); part.route('POST', 'story', t.story); part.route('POST', 'storied', t.storied); part.route('POST', 'draft', t.draft); part.route('POST', 'answer', t.answer); part.route('POST', 'answered', t.answered); part.offer('list', t.list)
    part.route('POST', 'edit', t.edit); part.route('POST', 'undo', t.undo); part.route('POST', 'compare', t.compare); part.offer('ground', t.ground); part.offer('prove', t.prove); part.offer('hide', t.hide); part.offer('auto', t.automatic); part.offer('told', t.extra)
    threading.Thread(target=t.loop, daemon=True).start()
