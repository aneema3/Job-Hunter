"""The private page on this computer. Loads each part separately, so a broken part can't take the others down."""
import errno, html, importlib.util, json, os, re, secrets, shlex, socket, socketserver, sys, threading, traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit
from . import places, service, terminal, update
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
TOKEN = secrets.token_urlsafe(24); ROUTES, PARTS, OFFERS, STEPS, DOORS = {}, {}, {}, {}, {}
TYPES = {'.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8', '.svg': 'image/svg+xml', '.png': 'image/png'}

class Unavailable(Exception):
    """A part can't do this right now. kind says why, until (a time, or None) says when to try again."""
    def __init__(self, message, kind='failed', until=None): super().__init__(message); self.kind, self.until = kind, until
class Part:
    """Everything a part may use. A part never imports another part; they meet only in the shared files."""
    def __init__(self, name): self.name = name; self.folder = os.path.join(ROOT, 'parts', name)
    Unavailable = Unavailable
    def offer(self, name, fn): OFFERS[f'{self.name}.{name}'] = fn
    def call(self, name, *a, **k):
        """Uses something another part offers, e.g. call('ai.ask', ...)."""
        if name not in OFFERS: raise Unavailable(f'{name} is not available.', 'setup')
        return OFFERS[name](*a, **k)
    def step(self, order, title, fn):
        """Adds a setup step to the home page. fn() -> dict(done, note, action, link). Without a link, the step shows the part's web/card.js."""
        STEPS[self.name] = (order, title, fn)
    def data(self): p = os.path.join(places.DATA, self.name); os.makedirs(p, mode=0o700, exist_ok=True); return p
    def route(self, method, path, fn): ROUTES[(method, f'/api/{self.name}/{path}')] = fn # fn(dict) -> dict
    def door(self, path, ids, fn):
        """Like a POST route, but only for our own browser extension, known by its id. The browser itself says who is asking, so a website can't fake it."""
        DOORS[f'/api/{self.name}/{path}'] = ({'chrome-extension://' + i for i in ids}, fn)
    def command(self, name, title, explain, mac, win): terminal.register(f'{self.name}-{name}', title, explain, mac, win)
    def read(self, name, default=None): return places.read(os.path.join(places.SHARED, name + '.json'), default)
    def write(self, name, value): places.write(os.path.join(places.SHARED, name + '.json'), value)

def load_parts():
    d = os.path.join(ROOT, 'parts')
    for n in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        f = os.path.join(d, n, 'part.py')
        if not os.path.exists(f): continue
        try:
            s = importlib.util.spec_from_file_location(f'jobhunter_{n}', f, submodule_search_locations=[os.path.dirname(f)]); m = importlib.util.module_from_spec(s); sys.modules[s.name] = m; s.loader.exec_module(m); m.start(Part(n)); PARTS[n] = 'ok'
        except Exception as e: traceback.print_exc(); PARTS[n] = f'{type(e).__name__}: {e}'
def own_commands():
    py, app = sys.executable, places.HOME
    terminal.register('uninstall', 'Uninstall Job Hunter', 'Deletes the Job Hunter folder with your data, and the extension in this browser. Your resumes folder stays.', f'{shlex.quote(py)} {shlex.quote(os.path.join(app, "setup.py"))} uninstall', f'"{py}" "{os.path.join(app, "setup.py")}" uninstall & pause & exit') # one line, because Windows reads the rest from a file that is gone by then
def steps():
    out = []
    for n, (_, title, fn) in sorted(STEPS.items(), key=lambda x: x[1][0]):
        if PARTS.get(n) != 'ok': continue
        try: x = fn()
        except Exception as e: traceback.print_exc(); x = dict(done=False, note=f'This step could not be checked: {e}')
        out.append({'done': False, 'note': '', 'action': 'Change', 'link': None, **x, 'part': n, 'title': title, 'card': os.path.exists(os.path.join(ROOT, 'parts', n, 'web', 'card.js'))})
    return out
def status(_=None):
    L = steps(); ready = places.settings().get('ready') is True # once setup was finished, the dashboard stays, even if a step needs attention again
    if not ready and L and all(x['done'] for x in L) and all(x == 'ok' for x in PARTS.values()): ready = places.settings(ready=True)['ready']
    return dict(app='job-hunter', version=places.version(), autostart=service.autostart(), data=places.DATA, parts=PARTS, commands=terminal.public(), steps=L, ready=ready)
def markdown(t):
    """Just enough to show our own SETUP and PRIVACY files."""
    inline = lambda s: re.sub(r'\[(.+?)\]\((https?://[^)\s]+)\)', r'<a href="\2" target="_blank" rel="noopener">\1</a>', re.sub(r'`(.+?)`', r'<code>\1</code>', re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', html.escape(s, quote=False))))
    out, kind = [], None
    for l in t.splitlines() + ['']:
        m = re.match(r'(- |\d+\. )(.*)', l); k = m and ('ul' if m.group(1) == '- ' else 'ol')
        if kind and k != kind and l.strip(): out.append(f'</{kind}>'); kind = None
        if m:
            if not kind: out.append(f'<{k}>'); kind = k
            out.append(f'<li>{inline(m.group(2))}</li>')
        elif l.startswith('#'): n = len(l) - len(l.lstrip('#')); out.append(f'<h{n}>{inline(l[n:].strip())}</h{n}>')
        elif l.strip(): out.append(f'<p>{inline(l)}</p>')
    return '\n'.join(out + ([f'</{kind}>'] if kind else []))

class Handler(BaseHTTPRequestHandler):
    server_version, sys_version = 'JobHunter', ''
    def log_message(self, *a): pass
    def reply(self, code, body, kind='application/json', more={}):
        b = body if isinstance(body, bytes) else (body if isinstance(body, str) else json.dumps(body)).encode()
        self.send_response(code)
        for k, v in {'Content-Type': kind, 'Content-Length': len(b), 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff', 'Referrer-Policy': 'no-referrer', 'X-Frame-Options': 'DENY', 'Cross-Origin-Resource-Policy': 'same-origin',
                     'Content-Security-Policy': "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'", **more}.items(): self.send_header(k, str(v))
        self.end_headers(); self.wfile.write(b)
    def names(self): p = self.server.server_address[1]; return {f'127.0.0.1:{p}', f'localhost:{p}'}
    def ours(self):
        """Refuses other websites, including ones that point their own name at this computer."""
        ok = self.names(); o = self.headers.get('Origin')
        return self.headers.get('Host') in ok and (o is None or o in {'http://' + x for x in ok})
    def do_GET(self):
        u = urlsplit(self.path); p = u.path; page = self.headers.get('Origin') == 'null' and p == '/ping' # START HERE, opened as a file, may ask only whether we are here
        if not self.ours() and not (page and self.headers.get('Host') in self.names()): return self.reply(403, {'error': 'Not allowed'})
        if p == '/ping': return self.reply(200, dict(app='job-hunter', version=places.version()), more={'Access-Control-Allow-Origin': 'null'} if page else {})
        if p.startswith('/api/'): return self.api('GET', p, {k: v[-1] for k, v in parse_qs(u.query).items()})
        if self.headers.get('Sec-Fetch-Dest') not in (None, 'document'): return self.reply(403, {'error': 'Not allowed'}) if not re.match(r'/(web|parts)/', p) else self.asset(p) # pages hold the key, so only a person opening them gets one
        doc = {'/setup': 'SETUP.md', '/privacy': 'PRIVACY.md'}.get(p)
        with open(os.path.join(HERE, 'web', 'doc.html' if doc else 'home.html'), encoding='utf-8') as f: page = f.read()
        if doc:
            with open(os.path.join(ROOT, doc), encoding='utf-8') as f: return self.reply(200, page.replace('{{BODY}}', markdown(f.read())), TYPES['.html'])
        if p == '/': return self.reply(200, page.replace('{{TOKEN}}', TOKEN), TYPES['.html'])
        own = re.match(r'/([a-z0-9]+)$', p); f = own and os.path.join(ROOT, 'parts', own.group(1), 'web', 'page.html') # a part's own page
        if own and PARTS.get(own.group(1)) == 'ok' and os.path.isfile(f):
            with open(f, encoding='utf-8') as h: return self.reply(200, h.read().replace('{{TOKEN}}', TOKEN), TYPES['.html'])
        self.asset(p)
    def asset(self, p):
        m = re.match(r'/(?:web|parts/([a-z0-9]+))/(.+)$', p) # each part serves only its own web folder
        web = os.path.join(ROOT, 'parts', m.group(1), 'web') if m and m.group(1) else os.path.join(HERE, 'web'); f = os.path.realpath(os.path.join(web, m.group(2))) if m else ''
        if m and f.startswith(os.path.realpath(web) + os.sep) and os.path.isfile(f):
            with open(f, 'rb') as h: return self.reply(200, h.read(), TYPES.get(os.path.splitext(f)[1], 'application/octet-stream'))
        self.reply(404, {'error': 'Not found'})
    def do_POST(self):
        n = self.headers.get('Content-Length') or '0'
        if not re.fullmatch(r'\d{1,12}', n): self.close_connection = True; return self.reply(400, {'error': 'Bad request'})
        n = int(n)
        if (self.headers.get('Origin') or '').startswith('chrome-extension://'): return self.door(n)
        if not self.ours() or not secrets.compare_digest(self.headers.get('X-Job-Hunter') or '', TOKEN): return self.refuse(n)
        if n > 20_000_000: return self.reply(413, {'error': 'Too large'})
        try: b = json.loads(self.rfile.read(n) or b'{}')
        except ValueError: return self.reply(400, {'error': 'Bad request'})
        self.api('POST', urlsplit(self.path).path, b)
    def refuse(self, n):
        """Reads what was sent before saying no. Windows cuts a connection that is closed with something unread, and the answer with it."""
        try: self.connection.settimeout(2); n <= 65536 and self.rfile.read(n)
        except OSError: pass
        self.reply(403, {'error': 'Not allowed'})
    def door(self, n):
        ids, fn = DOORS.get(self.path, ((), None))
        if self.headers.get('Host') not in self.names() or len(self.headers.get_all('Origin')) != 1 or self.headers.get('Origin') not in ids: return self.refuse(n)
        if n > 1_000_000: return self.reply(413, {'error': 'Too large'})
        try: b = json.loads(self.rfile.read(n) or b'{}'); assert isinstance(b, dict)
        except (ValueError, AssertionError): return self.reply(400, {'error': 'Bad request'})
        try: self.reply(200, fn(b) or {})
        except Unavailable as e: self.reply(409, dict(error=str(e), kind=e.kind))
        except Exception as e: print('door:', self.path, type(e).__name__, flush=True); self.reply(500, dict(error='Something went wrong in Job Hunter. Try again.', kind='failed')) # never the message, which could hold an answer
    def api(self, method, path, body):
        if method == 'GET' and (method, path) not in ROUTES: return self.reply(404, {'error': 'Not found'})
        if method == 'GET' and not secrets.compare_digest(self.headers.get('X-Job-Hunter') or '', TOKEN): return self.reply(403, {'error': 'Not allowed'})
        fn = ROUTES.get((method, path))
        if not fn: return self.reply(404, {'error': 'Not found'})
        try: self.reply(200, fn(body) or {})
        except Exception as e: traceback.print_exc(); self.reply(500, {'error': str(e) or type(e).__name__})

class Server(ThreadingHTTPServer):
    request_queue_size = 128; daemon_threads = True; allow_reuse_address = os.name != 'nt'
    def server_bind(self): socketserver.TCPServer.server_bind(self); self.server_name, self.server_port = 'localhost', self.server_address[1] # Python would look up this computer's name first, which can take seconds
class Server6(Server): address_family = socket.AF_INET6
def listen(p):
    """Both of this computer's own addresses. Browsers try the second one first for localhost, and Windows makes them wait when nobody answers there."""
    s = Server(('127.0.0.1', p), Handler)
    try: t = Server6(('::1', p), Handler)
    except OSError as e:
        if e.errno in (errno.EADDRINUSE, 10048): s.server_close(); raise # another program has it, and localhost would lead there
        return s # no IPv6 on this computer
    threading.Thread(target=t.serve_forever, daemon=True).start(); return s
def only_one():
    """Held until this process ends, so a second copy steps aside."""
    f = open(os.path.join(places.RUN, 'lock'), 'a+')
    try:
        if os.name == 'nt': import msvcrt; f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else: import fcntl; fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError: sys.exit('Job Hunter is already running.')
    return f
def main():
    places.make(); lock = only_one(); own_commands()
    def autostart(b): service.set_autostart(bool(b['on'])); return status()
    def run(b): terminal.run(b['name']); return {}
    ROUTES.update({('GET', '/api/status'): status, ('POST', '/api/autostart'): autostart, ('POST', '/api/run'): run, ('GET', '/api/ran'): lambda q: dict(code=terminal.result(q['name']), leaving=q['name'] == 'uninstall' and places.leaving())})
    update.start(ROUTES); load_parts(); port = places.settings().get('port', places.PORT)
    for p in [port] + [x for x in range(places.PORT, places.PORT + 30) if x != port]:
        try: s = listen(p); break
        except OSError: continue # another program has this address; use the next one
    else: sys.exit('No free address was found.')
    if p != port: port = p; places.settings(port=p)
    places.write(os.path.join(places.RUN, 'server.json'), dict(pid=os.getpid(), port=port))
    print('Job Hunter', places.version(), 'on port', port, flush=True); s.serve_forever()
