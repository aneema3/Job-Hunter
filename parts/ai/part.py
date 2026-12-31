"""AI connection: other parts ask, the person's own Claude Code or Codex answers.
Use: part.call('ai.ask', instructions, material, shape) -> the answer, in exactly that shape. Raises part.Unavailable when it can't.
There are no prompts here. Each part keeps its own."""
import importlib.util, os, sys, threading, time
from base import places
_s = importlib.util.spec_from_file_location(__name__ + '_tools', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tools.py')); T = importlib.util.module_from_spec(_s); sys.modules[_s.name] = T; _s.loader.exec_module(T)
TEST = dict(type='object', additionalProperties=False, required=['reply'], properties=dict(reply=dict(type='string')))

def fits(v, s, at='answer'):
    """The first thing wrong with an answer, or None. Neither AI is trusted to have kept to the shape."""
    kinds = dict(object=dict, array=list, string=str, boolean=bool, integer=int, number=(int, float), null=type(None)); want = s.get('type')
    want = want if isinstance(want, list) else [want] if want else []
    if want and not any(isinstance(v, kinds[k]) and not (isinstance(v, bool) and k in ('integer', 'number')) for k in want): return f'{at} should be {" or ".join(want)}'
    if 'enum' in s and v not in s['enum']: return f'{at} is not one of the choices'
    if isinstance(v, dict):
        for k in s.get('required', []):
            if k not in v: return f'{at}.{k} is missing'
        for k, x in v.items():
            if k in s.get('properties', {}): e = fits(x, s['properties'][k], f'{at}.{k}')
            else: e = f'{at}.{k} was not asked for' if s.get('additionalProperties') is False else None
            if e: return e
    if isinstance(v, list) and 'items' in s:
        for i, x in enumerate(v):
            e = fits(x, s['items'], f'{at}[{i}]')
            if e: return e

class Connection:
    def __init__(self, part, tools):
        self.part, self.tools, self.busy, self.lock = part, tools, threading.Semaphore(3), threading.RLock()
        self.folder = os.path.join(part.data(), 'empty'); os.makedirs(self.folder, exist_ok=True)
        self.path = os.path.join(part.data(), 'choice.json'); self.state = {n: {} for n in tools} # why each one last failed, and until when
    def choice(self, **change):
        import json
        with self.lock:
            try:
                with open(self.path) as f: c = json.load(f)
            except (OSError, ValueError): c = dict(use=None, backup=False)
            if change:
                c.update(change)
                with open(self.path + '.tmp', 'w') as f: json.dump(c, f)
                places.swap(self.path + '.tmp', self.path)
            return c
    def look(self, n):
        """ready is only said once it has really answered; 'signed in' alone can be out of date."""
        t, s = self.tools[n], self.state[n]; exe = t.find(); c = self.choice(); until = s.get('until')
        now = 'missing' if not exe else 'signin' if s.get('kind') == 'signin' or not t.signed_in(exe) else 'limit' if until and until > time.time() else 'problem' if s.get('kind') else 'ready' if s.get('ok') or c['use'] == n else 'untested'
        return dict(name=n, title=t.title, needs=getattr(t, 'needs', ''), state=now, until=until if now == 'limit' else None, used=c['use'] == n)
    def status(self, _=None):
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(2) as x: L = list(x.map(self.look, self.tools))
        return dict(tools=L, use=self.choice()['use'], backup=self.choice()['backup'])
    def once(self, n, instructions, material, shape):
        t = self.tools[n]; exe = t.find()
        if not exe: raise T.Failed('missing', f'{t.title} is not installed.')
        until = self.state[n].get('until')
        if until and until > time.time(): raise T.Failed('limit', f'{t.title} reached its usage limit.', until)
        try:
            for attempt in (0, 1):
                try: a = t.ask(exe, instructions, material, shape, self.folder); bad = fits(a, shape)
                except T.Failed as e:
                    if e.kind != 'shape': raise
                    bad = str(e)
                if not bad: self.state[n] = dict(ok=True); return a
            raise T.Failed('shape', f'{t.title} answered in the wrong form twice ({bad}).')
        except T.Failed as e:
            if e.kind in ('signin', 'limit'): self.state[n] = dict(kind=e.kind, until=e.until)
            raise
    def ask(self, instructions, material, shape):
        c = self.choice(); order = [c['use']] if c['use'] else []
        if not order: raise self.part.Unavailable('Connect Claude Code or Codex first.', 'setup')
        if c['backup']: order += [n for n in self.tools if n != c['use']]
        first = None
        with self.busy:
            for n in order:
                try: return self.once(n, instructions, material, shape)
                except T.Failed as e:
                    first = first or (n, e)
                    if e.kind != 'limit' and n == c['use']: break # the backup is only for usage limits
        n, e = first; t = self.tools[n].title
        say = dict(limit=f'{t} reached its usage limit. Job Hunter will try again later.', signin=f'{t} needs you to sign in again.', missing=f'{t} is not installed.', offline=f'{t} could not be reached.').get(e.kind, str(e))
        raise self.part.Unavailable(say, e.kind, e.until)
    def use(self, b):
        """Proves it answers before choosing it."""
        n = b['name']; t = self.tools[n]; self.state[n] = {}
        try: self.once(n, 'You are testing a connection.', 'Reply with OK.', TEST)
        except T.Failed as e:
            print('ai:', n, e.kind, str(e)[:300], flush=True)
            return dict(ok=False, kind=e.kind, message=dict(signin=f'{t.title}’s sign-in has expired. Sign in again.', limit=f'{t.title} is at its usage limit. Try again later.', missing=f'{t.title} isn’t installed.', offline=f'{t.title} couldn’t be reached. Check your internet connection.').get(e.kind, f'{t.title} didn’t answer. Try again.'))
        self.choice(use=n); return dict(ok=True)
    def signing_in(self, b): self.state[b['name']] = {}; return {}
    def backup(self, b): return self.choice(backup=bool(b['on']))

def start(part, tools=None):
    c = Connection(part, tools or T.TOOLS)
    for n, t in c.tools.items():
        part.command(n + '-install', f'Install {t.title} and sign in', f'Uses {t.company}’s official installer, then opens the sign-in page.', t.install['mac'], t.install['win'])
        part.command(n + '-signin', f'Sign in to {t.title}', 'Opens the sign-in page in your browser.', t.signin, t.signin)
    part.route('GET', 'status', c.status); part.route('POST', 'use', c.use); part.route('POST', 'backup', c.backup); part.route('POST', 'signing-in', c.signing_in)
    def step():
        n = c.choice()['use']; t = c.tools.get(n); kind = c.state[n].get('kind') if t else None
        if not t: return dict(done=False, note='Job Hunter uses the plan you already have. No API key.' if any(x.find() for x in c.tools.values()) else 'Pick the one you have an account for. Job Hunter installs it for you.')
        if not t.find(): return dict(done=False, note=f'{t.title} is no longer installed.')
        return dict(done=False, note=f'{t.title} needs you to sign in again.') if kind == 'signin' else dict(done=True, note=t.title)
    part.step(10, 'Connect your AI', step); part.offer('ask', c.ask); return c
