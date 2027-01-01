"""Makes the files a student uploads: the resume as PDF and Word, and a cover letter when asked. Reads the shared files profile and resumes.
layout.py describes the page, pdf.py and word.py write it, letter.py writes a letter with the person's own AI. The tailoring part offers the facts for it, and checks it."""
import base64, hashlib, importlib.util, json, os, re, sys, threading, time
from base import places
def _load(n): s = importlib.util.spec_from_file_location(f'{__name__}_{n}', os.path.join(os.path.dirname(os.path.abspath(__file__)), n + '.py')); m = importlib.util.module_from_spec(s); sys.modules[s.name] = m; s.loader.exec_module(m); return m
P, D, T = _load('pdf'), _load('word'), _load('letter'); L = P.L; V = _load('save')
LOOK = '1' # goes up when the design changes, so files are made again
PAUSE = dict(limit=3600, offline=300, signin=600, setup=600, missing=600); TRIES = 3 # as in the tailoring part
NAMES = dict(resume='Resume', letter='Cover Letter')

class Documents:
    def __init__(self, part):
        self.part, self.lock, self.turn, self.writing, self.busy, self.info = part, threading.RLock(), threading.Lock(), {}, set(), {}; self.dir, self.letters = (os.path.join(part.data(), n) for n in ('files', 'letters'))
        for d in (self.dir, self.letters): os.makedirs(d, mode=0o700, exist_ok=True)
        self.clock = time.time; self.auto_file = os.path.join(part.data(), 'auto.json'); x = self.saved(self.auto_file); self.pause = x['pause'] if isinstance(x.get('pause'), (int, float)) else 0
        self.tried = {i: v for i, v in (x['tried'] if isinstance(x.get('tried'), dict) else {}).items() if isinstance(v, list) and len(v) == 2 and all(isinstance(n, (int, float)) for n in v)}; self.wake = threading.Event()
        self.lettered = {x.get('job') for n in os.listdir(self.letters) if n.endswith('.json') for x in [self.saved(os.path.join(self.letters, n))] if x.get('text')}
        self.saver = V.Saver(part.data()); self.ask = V.ask
        self.troubles = {} # why a letter could not be written, until the next try
    def code(self, i): return hashlib.sha256(i.encode()).hexdigest()[:24]
    def contact(self): return (self.part.read('profile') or {}).get('contact') or {}
    def saved(self, f):
        try: x = places.read(f, {})
        except ValueError: x = {} # damaged; it can be made again
        return x if isinstance(x, dict) else {}
    def kept(self, i): return self.saved(os.path.join(self.letters, self.code(i) + '.json')) if isinstance(i, str) else {}
    def words(self, x): return x.get('mine') or x.get('text') or ''

    # files
    def source(self, i, what):
        """What a file is made from, or None when there is nothing yet."""
        if what == 'resume': return ((self.part.read('resumes') or {}).get(i) or {}).get('resume')
        x = self.kept(i); return dict(text=self.words(x), made=x.get('made') or 0) if self.words(x) else None
    def key(self, c, x): return hashlib.sha256(json.dumps([LOOK, L.top(c), x], sort_keys=True, ensure_ascii=False).encode('utf-8', 'replace')).hexdigest()[:20]
    def make(self, i, what, retry=False):
        """Makes the files if they are missing or old. Each one is made on its own, so one failing doesn't stop the other. -> what is known about them"""
        with self.lock:
            c, x = self.contact(), self.source(i, what)
            if not x: raise ValueError('There is no resume for this job yet.' if what == 'resume' else 'There is no cover letter for this job yet.')
            d = os.path.join(self.dir, self.code(i), what); f = os.path.join(d, 'info.json'); key = self.key(c, x); os.makedirs(d, mode=0o700, exist_ok=True); info = self.info.get((i, what)) or self.saved(f); names = {k: L.filename(c, NAMES[what], k) for k in ('pdf', 'docx')}; path = {k: os.path.join(d, n) for k, n in names.items()}
            if info.get('key') == key and all(os.path.isfile(path[k]) or info.get('problems', {}).get(k) and not retry for k in path): return {**info, 'path': path}
            info = dict(key=key, pages=None, left=[], problems={}); level = 0; title = names['pdf'][:-4]
            try:
                if what == 'resume': x, level, info['left'], info['pages'] = P.make(c, x, path['pdf'])
                else:
                    for level in range(len(L.LEVELS)):
                        info['pages'] = P.save(L.html(T.blocks(c, x['text'], x['made']), level, title), path['pdf'])
                        if info['pages'] == 1: break
            except P.Trouble as e: info['problems']['pdf'] = dict(message=str(e), kind=e.kind); level = 0
            except Exception as e: print('documents:', type(e).__name__, flush=True); info['problems']['pdf'] = dict(message='The PDF could not be saved. Check that your disk has space.', kind='failed'); level = 0
            try: D.save(L.resume(c, x) if what == 'resume' else T.blocks(c, x['text'], x['made']), level, path['docx'], title)
            except Exception as e: print('documents:', type(e).__name__, flush=True); info['problems']['docx'] = dict(message='The Word file could not be saved. Check that your disk has space.', kind='failed')
            for n in os.listdir(d): # files of an older version, which must never be sent by mistake
                if n != 'info.json' and (n not in names.values() or n.rsplit('.', 1)[1] in info['problems']):
                    try: os.remove(os.path.join(d, n))
                    except OSError: pass
            self.info[(i, what)] = info
            try: places.write(f, info)
            except OSError: pass # it is only made again next time
            return {**info, 'path': path}
    def file(self, b):
        i, what, kind = b.get('job'), b.get('what'), b.get('kind')
        if not isinstance(i, str) or what not in NAMES or kind not in ('pdf', 'docx'): raise ValueError('There is no such file.')
        info = self.make(i, what, True)
        if info['problems'].get(kind): raise ValueError(info['problems'][kind]['message'])
        with open(info['path'][kind], 'rb') as f: return dict(name=os.path.basename(info['path'][kind]), data=base64.b64encode(f.read()).decode())
    def files(self, i, letter=False):
        """For the extension: where the finished files are. With letter, one is written if there is none yet; with 'kept' never."""
        have = bool(self.words(self.kept(i))) if letter else False
        if letter and letter != 'kept' and not have: self.compose(i, ''); have = True
        out = dict(letter=None, writing=i in self.writing) if letter == 'kept' else {}
        for what in ('resume', 'letter') if have else ('resume',):
            x = self.make(i, what, True); out[what] = {k: None if x['problems'].get(k) else p for k, p in x['path'].items()}
        if have: out['letter']['text'] = self.words(self.kept(i))
        return out

    # cover letter
    def compose(self, i, why):
        with self.turn: # one at a time
            g = self.part.call('tailor.ground', i); P_ = T.write(lambda *a: self.part.call('ai.ask', *a), g, lambda p, w: self.part.call('tailor.prove', i, p, w), why)
            places.write(os.path.join(self.letters, self.code(i) + '.json'), dict(job=i, key=g['key'], why=why, made=time.time(), paragraphs=P_, text=T.text(g, P_, self.contact().get('name')), mine=None)); self.lettered.add(i)
    def letter(self, b):
        i, why = b.get('job'), L.clean(b.get('why') if isinstance(b.get('why'), str) else '')
        if not isinstance(i, str) or not self.source(i, 'resume'): raise ValueError('There is no resume for this job yet.')
        if len(why) > 400: raise ValueError('Keep it under 400 characters.')
        if re.search(r'\[[^\[\]]{2,90}\?\]', why): raise ValueError('Fill in or delete the parts in [brackets] first.') # a draft with a gap only the person can fill
        with self.lock:
            if i in self.writing: return self.state(b)
            self.writing[i] = True; self.troubles.pop(i, None)
        threading.Thread(target=self.attempt, args=(i, why), daemon=True).start(); return self.state(b)
    def attempt(self, i, why):
        try: self.compose(i, why)
        except self.part.Unavailable as e: self.troubles[i] = dict(message=str(e), kind=e.kind, until=e.until)
        except (T.Trouble, ValueError) as e: self.troubles[i] = dict(message=str(e), kind='letter', until=None)
        except Exception as e: print('documents:', type(e).__name__, flush=True); self.troubles[i] = dict(message='Something went wrong while writing this letter. Try again.', kind='failed', until=None)
        finally: self.writing.pop(i, None)

    # by itself
    def on(self):
        try: return self.part.call('tailor.auto') is True
        except self.part.Unavailable: return False
    def next(self):
        """The best match that has a resume but no cover letter."""
        t, R = self.clock(), self.part.read('resumes') or {}
        if t < self.pause or not self.on(): return None
        for j in sorted(self.part.read('jobs') or [], key=lambda j: -(j.get('score') or 0)):
            i = j['id']; n, last = self.tried.get(i, (0, 0))
            if i in R and not j.get('hidden') and i not in self.lettered and i not in self.writing and n < TRIES and (not n or t - last >= 3600): return i
        return None
    def files_for_all(self):
        """Uses no AI, so it doesn't depend on the switch."""
        missed = False
        for i, x in list((self.part.read('resumes') or {}).items()):
            for what in ('resume', 'letter') if i in self.lettered else ('resume',):
                try:
                    info = self.make(i, what)
                    with self.lock: self.saver.put(i, x.get('company'), x.get('title'), what, info)
                except OSError: missed = True; self.saver.problem = 'Some files could not be saved in your folder. Close them if they are open in another program. Job Hunter tries again by itself.'
                except ValueError: pass # it went away meanwhile
                except Exception as e: print('documents:', type(e).__name__, flush=True)
        if not missed and self.saver.path and os.path.isdir(self.saver.path): self.saver.problem = None
    def place(self, _=None): s = self.saver; return dict(path=s.path, suggested=V.suggested(), problem=s.problem)
    def folder(self, b):
        with self.lock: self.saver.choose(b.get('path'))
        self.wake.set(); return self.place()
    def choose(self, _=None):
        p = self.ask()
        if p: p = p if os.path.basename(os.path.normpath(p)) == V.NAME else os.path.join(p, V.NAME); return self.folder(dict(path=p))
        return self.place()
    def tick(self):
        while True:
            self.files_for_all(); i = self.next()
            if not i: return
            with self.lock:
                if i in self.writing: continue # the person just asked for it
                self.writing[i] = True; self.troubles.pop(i, None)
            self.attempt(i, ''); p = self.troubles.get(i); t = self.clock()
            if not p: self.tried.pop(i, None)
            elif p['kind'] in PAUSE: u = p['until'] if isinstance(p['until'], (int, float)) and p['until'] > t else t + PAUSE[p['kind']]; self.pause = min(u + 5, t + 7 * 86400)
            else: self.tried[i] = [self.tried.get(i, (0, 0))[0] + 1, t]
            try: places.write(self.auto_file, dict(pause=self.pause, tried=self.tried))
            except OSError: pass
    def loop(self):
        while True:
            self.wake.wait(20); self.wake.clear()
            try: self.tick()
            except Exception as e: print('documents:', type(e).__name__, flush=True)
    def letteredit(self, b):
        t = b.get('text'); x = self.kept(b.get('job'))
        if not x.get('text'): raise ValueError('There is no cover letter for this job yet.')
        if t is not None and (not isinstance(t, str) or not t.strip()): raise ValueError('The letter is empty.')
        if t and len(t) > 6000: raise ValueError('This is too long for one page.')
        t = t and t.replace('\r', '').strip(); x['mine'] = t if t and t != x['text'] else None; places.write(os.path.join(self.letters, self.code(b['job']) + '.json'), x); return self.state(b)

    # what the page shows
    def about(self, i, what):
        """What is known now, without waiting. Starts making the files when they are missing or old."""
        x = self.source(i, what)
        if not x: return None
        info = self.info.get((i, what)) or self.saved(os.path.join(self.dir, self.code(i), what, 'info.json'))
        if info.get('key') != self.key(self.contact(), x):
            if (i, what) not in self.busy:
                self.busy.add((i, what))
                def go():
                    try: self.make(i, what)
                    except Exception as e: print('documents:', type(e).__name__, flush=True)
                    finally: self.busy.discard((i, what))
                threading.Thread(target=go, daemon=True).start()
            return dict(ready=False, pages=None, left=[], problem=None)
        p = info['problems']; return dict(ready=True, pages=info['pages'], left=info['left'], problem=p.get('pdf') or p.get('docx'))
    def state(self, b):
        i = b.get('job')
        if not isinstance(i, str): return dict(resume=None, letter=dict(status='none'), busy=False)
        writing = i in self.writing # first, because a letter is saved before this ends
        r = self.about(i, 'resume'); x = self.kept(i) if r else {}; w = self.words(x); files = self.about(i, 'letter') if w else None; old = False
        if w:
            try: old = self.part.call('tailor.ground', i)['key'] != x.get('key')
            except Exception: pass # it can't be compared now, for example without a profile
        return dict(name=L.filename(self.contact(), 'Resume', 'pdf')[:-4], resume=r, busy=any(k[0] == i for k in list(self.busy)), letter=dict(status='writing' if writing else 'ready' if w else 'none', text=w, own=bool(x.get('mine')), paragraphs=x.get('paragraphs') or [], why=x.get('why') or '', old=old, files=files, problem=self.troubles.get(i)))

def start(part):
    a = Documents(part); part.route('GET', 'state', a.state); part.route('GET', 'file', a.file); part.route('POST', 'letter', a.letter); part.route('POST', 'letteredit', a.letteredit); part.offer('files', a.files); part.route('GET', 'place', a.place); part.route('POST', 'folder', a.folder); part.route('POST', 'choose', a.choose)
    threading.Thread(target=a.loop, daemon=True).start()
