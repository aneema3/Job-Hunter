"""The dashboard: how far each application got, and the weekly goal. Writes the shared file progress. What was applied to is kept by the autofill part."""
import os, re, threading, time, uuid
from base import places
STAGES = ('applied', 'interview', 'offer', 'closed')
number = lambda x: type(x) in (int, float)

class Dashboard:
    def __init__(self, part):
        self.part, self.lock, self.file = part, threading.Lock(), os.path.join(part.data(), 'settings.json')
        try: g = places.read(self.file, {}).get('goal')
        except (ValueError, AttributeError): g = None
        self.goal = g if self.fits(g) else 5
    def fits(self, g): return type(g) is int and 1 <= g <= 100
    def read(self, name, kind):
        try: x = self.part.read(name)
        except ValueError: x = None
        return x if isinstance(x, kind) else kind()
    def log(self, P, i):
        """The stages an application went through, without anything damaged."""
        x = P.get(i); L = x.get('log') if isinstance(x, dict) else None
        return [y[:2] for y in L if isinstance(y, list) and len(y) >= 2 and isinstance(y[0], str) and y[0] in STAGES[1:] and number(y[1])] if isinstance(L, list) else []
    def sent(self): return {k: v for k, v in self.read('applied', dict).items() if isinstance(v, dict) and number(v.get('when'))}
    def state(self, _=None):
        A, P = self.sent(), self.read('progress', dict); text = lambda v, k: v[k] if isinstance(v.get(k), str) else ''; out = []
        for i, v in A.items():
            L = self.log(P, i); gone = [s for s, _ in L if s != 'closed']; out.append(dict(id=i, **{k: text(v, k) for k in ('company', 'title', 'url')}, when=v['when'], how='site' if v.get('how') == 'site' else 'hand', own=i.startswith('own:'), stage=L[-1][0] if L else 'applied', best=max(gone, key=STAGES.index) if gone else 'applied', log=L))
        try: same = self.part.call('autofill.same', self.read('jobs', list))
        except self.part.Unavailable: same = {}
        c = self.read('profile', dict).get('contact'); name = c.get('name') if isinstance(c, dict) else ''
        return dict(applied=sorted(out, key=lambda x: -x['when']), same=same, goal=self.goal, name=(name.split() or [''])[0] if isinstance(name, str) else '')
    def set_goal(self, b):
        if not self.fits(b.get('goal')): raise ValueError('Choose a number from 1 to 100.')
        self.goal = b['goal']; places.write(self.file, dict(goal=self.goal)); return self.state()
    def applied(self, b):
        i = b.get('id'); j = next((j for j in self.read('jobs', list) if isinstance(j, dict) and isinstance(i, str) and j.get('id') == i), None)
        if not j: raise ValueError('That job isn’t in the list any more.')
        if b.get('on') is not True: return self.remove(b)
        self.part.call('autofill.mark', j, True); return self.state()
    def add(self, b):
        """An application made somewhere else."""
        c, t, u, w = b.get('company'), b.get('title'), b.get('url') or '', b.get('when') or time.time()
        if not all(isinstance(x, str) and 0 < len(x.strip()) <= 300 for x in (c, t)): raise ValueError('Add the company and the job title.')
        if not isinstance(u, str) or u and not re.match(r'https?://[^\s]+\.[^\s]+$', u.strip()): raise ValueError('That isn’t a web link. Leave it empty if you don’t have one.')
        if not number(w) or not time.time() - 366 * 86400 < w < time.time() + 86400: raise ValueError('Choose a day in the last year.')
        j = dict(id='own:' + uuid.uuid4().hex[:12], company=c.strip(), title=t.strip(), url=u.strip())
        if not self.part.call('autofill.same', [j]): self.part.call('autofill.mark', j, True, w)
        return self.state()
    def stage(self, b):
        i, s = b.get('id'), b.get('stage')
        if not isinstance(i, str) or i not in self.sent(): raise ValueError('That application isn’t there any more.')
        if s not in STAGES: raise ValueError('Choose one of the stages.')
        def change(P):
            L = self.log(P, i)
            if s != 'closed': L = [x for x in L if x[0] != 'closed' and STAGES.index(x[0]) < STAGES.index(s)] # going back undoes a wrong click
            elif L and L[-1][0] == 'closed': L.pop()
            P[i] = dict(log=L + ([[s, time.time()]] if s != 'applied' else []))
        self.save(change); return self.state()
    def remove(self, b):
        i = b.get('id')
        if not isinstance(i, str) or i not in self.sent(): raise ValueError('That application isn’t there any more.')
        self.part.call('autofill.mark', dict(id=i), False); self.save(lambda P: P.pop(i, None)); return self.state()
    def save(self, change):
        with self.lock:
            f = os.path.join(places.SHARED, 'progress.json')
            try: P = self.part.read('progress', {}); assert isinstance(P, dict)
            except (ValueError, AssertionError): os.replace(f, f[:-5] + '.damaged.json'); P = {} # kept, not thrown away
            change(P); self.part.write('progress', P)

def start(part):
    d = Dashboard(part); part.route('GET', 'state', d.state)
    for n, f in dict(goal=d.set_goal, applied=d.applied, add=d.add, stage=d.stage, remove=d.remove).items(): part.route('POST', n, f)
