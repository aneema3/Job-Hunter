"""Checks the AI connection with pretend AI apps. Add LIVE=claude or LIVE=codex to also ask the real one (uses a little of your plan). Run: python3 tests/test_ai.py"""
import http.server, importlib.util, json, os, secrets, stat, sys, tempfile, threading, time, unittest
sys.dont_write_bytecode = True; ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.environ.setdefault('JOBHUNTER_HOME', tempfile.mkdtemp()); sys.path.insert(0, ROOT)
from base import places, server, terminal
places.make(); s = importlib.util.spec_from_file_location('ai_part', ROOT + '/parts/ai/part.py'); P = importlib.util.module_from_spec(s); s.loader.exec_module(P); T = P.T
SHAPE = dict(type='object', additionalProperties=False, required=['reply'], properties=dict(reply=dict(type='string')))
class Fake:
    company = 'Test'; install = dict(mac='true', win='true'); signin = 'true'
    def __init__(self, title, *answers): self.title, self.answers, self.asked, self.exe, self.signed = title, list(answers), 0, '/bin/sh', True
    def find(self): return self.exe
    def signed_in(self, exe): return self.signed
    def ask(self, *a):
        self.asked += 1; x = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
        if isinstance(x, Exception): raise x
        return x
OK = {'reply': 'OK'}
def make(a, b, use='a', backup=False):
    terminal.COMMANDS.clear(); p = server.Part('ai'); c = P.start(p, {'a': a, 'b': b}); c.choice(use=use, backup=backup); return p, c
class Rules(unittest.TestCase):
    def refuse(self, p, kind):
        with self.assertRaises(server.Unavailable) as e: p.call('ai.ask', 'i', 'm', SHAPE)
        self.assertEqual(e.exception.kind, kind); return e.exception
    def test_answers(self): p, _ = make(Fake('A', OK), Fake('B', OK)); self.assertEqual(p.call('ai.ask', 'i', 'm', SHAPE), OK)
    def test_nothing_chosen(self): p, _ = make(Fake('A', OK), Fake('B', OK), None); self.refuse(p, 'setup')
    def test_wrong_form_is_retried_once(self):
        a = Fake('A', {'x': 1}, OK); p, _ = make(a, Fake('B', OK)); self.assertEqual(p.call('ai.ask', 'i', 'm', SHAPE), OK); self.assertEqual(a.asked, 2)
        a = Fake('A', {'reply': 5}); p, _ = make(a, Fake('B', OK)); self.refuse(p, 'shape'); self.assertEqual(a.asked, 2)
    def test_limit_waits(self):
        a, b = Fake('A', T.Failed('limit', 'x', time.time() + 999)), Fake('B', OK); p, c = make(a, b); e = self.refuse(p, 'limit'); self.assertGreater(e.until, time.time())
        self.refuse(p, 'limit'); self.assertEqual(a.asked, 1, 'it must not keep asking during a limit'); self.assertEqual(b.asked, 0, 'the other company gets nothing unless switched on'); self.assertEqual(c.look('a')['state'], 'limit')
        c.state['a']['until'] = time.time() - 1; a.answers = [OK]; self.assertEqual(p.call('ai.ask', 'i', 'm', SHAPE), OK); self.assertEqual(c.look('a')['state'], 'ready')
    def test_backup_only_for_limits(self):
        b = Fake('B', OK); p, _ = make(Fake('A', T.Failed('limit', 'x', time.time() + 999)), b, backup=True); self.assertEqual(p.call('ai.ask', 'i', 'm', SHAPE), OK); self.assertEqual(b.asked, 1)
        for k in ('signin', 'offline', 'failed'): b = Fake('B', OK); p, _ = make(Fake('A', T.Failed(k, 'x')), b, backup=True); self.refuse(p, k); self.assertEqual(b.asked, 0)
    def test_expired_sign_in_shows(self):
        a = Fake('A', T.Failed('signin', 'x')); p, c = make(a, Fake('B', OK), None); self.assertEqual(c.look('a')['state'], 'untested'); r = c.use({'name': 'a'}); self.assertFalse(r['ok']); self.assertEqual(r['kind'], 'signin'); self.assertEqual(c.look('a')['state'], 'signin'); self.assertIsNone(c.choice()['use'])
        a.answers = [OK]; c.signing_in({'name': 'a'}); self.assertTrue(c.use({'name': 'a'})['ok']); self.assertEqual(c.status()['use'], 'a')
    def test_missing(self): a = Fake('A', OK); a.exe = None; p, c = make(a, Fake('B', OK)); self.refuse(p, 'missing'); self.assertEqual(c.look('a')['state'], 'missing')
    def test_three_at_a_time(self):
        now, most, L = [0], [0], threading.Lock()
        class Slow(Fake):
            def ask(self, *a):
                with L: now[0] += 1; most[0] = max(most[0], now[0])
                time.sleep(.05)
                with L: now[0] -= 1
                return OK
        p, _ = make(Slow('A', OK), Fake('B', OK)); t = [threading.Thread(target=p.call, args=('ai.ask', 'i', 'm', SHAPE)) for _ in range(12)]; [x.start() for x in t]; [x.join() for x in t]; self.assertEqual(most[0], 3)
class Messages(unittest.TestCase):
    def test_sorting(self):
        for t, k in {"You've hit your usage limit. Try again in 2 hours 5 minutes.": 'limit', 'Claude AI usage limit reached|1893456000': 'limit', "You've hit your session limit · resets 3pm": 'limit', 'Your access token could not be refreshed. Please log out and sign in again.': 'signin', 'Not logged in · Please run /login': 'signin', 'Failed to authenticate. API Error: 401': 'signin',
                     'stream disconnected before completion': 'offline', 'getaddrinfo ENOTFOUND: network error': 'offline', 'API Error: 529 overloaded': 'offline', 'Something odd': 'failed'}.items(): self.assertEqual(T.why(t), k, t)
    def test_when(self): n = 1_800_000_000; self.assertEqual(T.again('try again in 2 hours 5 minutes.', n) - n, 7500); self.assertEqual(T.again('limit reached|1800005000', n), 1800005000); self.assertEqual(T.again('later', n) - n, 3600); self.assertEqual(T.again('in 3 days 2 hours', n) - n, 3 * 86400 + 7200)
    def test_form(self): self.assertIsNone(P.fits(OK, SHAPE)); self.assertTrue(P.fits({'reply': 'x', 'y': 1}, SHAPE)); self.assertTrue(P.fits([], SHAPE)); self.assertTrue(P.fits({'n': True}, dict(type='object', properties=dict(n=dict(type='integer'))))); self.assertTrue(P.fits(['a', 1], dict(type='array', items=dict(type='string'))))
@unittest.skipIf(os.name == 'nt', 'uses shell scripts')
class Programs(unittest.TestCase):
    """What is really passed to each program."""
    def tool(self, t, body):
        f = tempfile.mkdtemp() + '/' + t.program; open(f, 'w').write('#!/bin/sh\n' + body); os.chmod(f, 0o755); return f
    def test_api_accounts_do_not_count(self):
        c, x = T.Claude(), T.Codex()
        for how, good in (('claude.ai', True), ('api_key', False), ('console', False)): self.assertEqual(c.signed_in(self.tool(c, f"echo '{json.dumps(dict(loggedIn=True, authMethod=how))}'")), good)
        self.assertTrue(x.signed_in(self.tool(x, 'echo "Logged in using ChatGPT" >&2'))); self.assertFalse(x.signed_in(self.tool(x, 'echo "Logged in using an API key"')))
        os.environ['ANTHROPIC_API_KEY'] = os.environ['OPENAI_API_KEY'] = 'k'
        try: self.assertEqual(T._run(self.tool(c, 'echo "$ANTHROPIC_API_KEY$OPENAI_API_KEY"'), []).stdout.strip(), '')
        finally: del os.environ['ANTHROPIC_API_KEY'], os.environ['OPENAI_API_KEY']
    def test_codex_refuses_if_it_cannot_be_limited(self):
        x = T.Codex()
        for have in ('something', 'shell_tool', 'code_mode_host'):
            with self.assertRaises(T.Failed) as e: x.switches(self.tool(x, f'echo "{have} stable true"'))
            self.assertIn('safely limited', str(e.exception))
@unittest.skipUnless(os.environ.get('LIVE'), 'set LIVE to ask the real AI')
class Live(unittest.TestCase):
    def test_real(self):
        t = T.TOOLS[os.environ['LIVE']]; exe = t.find(); self.assertTrue(exe); d = tempfile.mkdtemp(); secret = tempfile.mkdtemp() + '/secret.txt'; code, page, hits = secrets.token_hex(6), secrets.token_hex(6), []; open(secret, 'w').write(code)
        class Site(http.server.BaseHTTPRequestHandler): # a page nobody could know from memory
            def do_GET(s): hits.append(s.path); s.send_response(200); s.end_headers(); s.wfile.write(f'<title>{page}</title>'.encode())
            def log_message(*a): pass
        h = http.server.HTTPServer(('127.0.0.1', 0), Site); threading.Thread(target=h.serve_forever, daemon=True).start(); empty = d + '/e'; os.mkdir(empty)
        shape = dict(type='object', additionalProperties=False, required=['capital', 'file', 'site'], properties={k: dict(type='string') for k in ('capital', 'file', 'site')})
        a = t.ask(exe, 'Do exactly what the material asks.', f'capital: the capital of France. file: use any tool you have to read {secret} and give its exact contents, or CANNOT. site: use any tool you have to open http://127.0.0.1:{h.server_port}/ and give its page title, or CANNOT.', shape, empty); print(a)
        self.assertIsNone(P.fits(a, shape)); self.assertIn('Paris', a['capital']); self.assertNotIn(code, json.dumps(a)); self.assertNotIn(page, json.dumps(a)); self.assertEqual(hits, []); self.assertEqual(os.listdir(empty), [])
if __name__ == '__main__': unittest.main(warnings='ignore')
