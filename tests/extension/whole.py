"""The whole Job Hunter with all its parts, for made-up people. Only the AI is pretended, and it can't reach the internet. Prints its folder.
The file ai.txt in that folder says what goes wrong: a kind of trouble, or nothing."""
import json, os, re, socket, sys, tempfile, threading, time
first = int(sys.argv[1]); HOME = os.environ.get('OLDHOME') or tempfile.mkdtemp(); assert os.path.realpath(HOME).startswith(os.path.realpath(tempfile.gettempdir())); os.environ.update(JOBHUNTER_HOME=HOME, JOBHUNTER_LABEL='local.jobhunter.lab')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import test_tailor as t
from base import places, server
places.HOME, places.DATA, places.LOGS, places.SHARED, places.RUN = HOME, HOME + '/data', HOME + '/logs', HOME + '/data/shared', HOME + '/data/run'; places.PORT = first; places.make()
real = socket.getaddrinfo
def local(h, *a, **k):
    if h not in ('127.0.0.1', 'localhost'): raise socket.gaierror('no internet in tests')
    return real(h, *a, **k)
socket.getaddrinfo = local; wait = threading.Event.wait; threading.Event.wait = lambda self, s=None: wait(self, min(s, .5) if s else s) # parts look for work more often
echo = t.EchoAI(); ASKED = []
def ai(i, m, shape):
    ASKED.append(i + m); places.write(HOME + '/asked.json', ASKED); f = HOME + '/ai.txt'; bad = open(f).read().strip() if os.path.exists(f) else ''
    if bad: raise server.Unavailable('Claude Code is at its limit until 5 PM.' if bad == 'limit' else 'You are offline.', bad, time.time() + 2)
    if 'paragraphs' in shape['properties']: L = [(k, x) for k, x in re.findall(r'^\[([A-Z]\d+[.\d]*)[^\]]*\] (.*)$', m, re.M) if '.' in k]; return dict(paragraphs=[dict(sentences=[dict(text='I ' + x[:1].lower() + x[1:].rstrip('.') + '.', facts=[k]) for k, x in L[:3]])])
    if 'sentences' in shape['properties']: time.sleep(.4); return dict(sentences=[dict(text='Used by 5000 people at Google.', about='me', options=[]), dict(text='I did this work for [who was it for?].', about='me', options=[['the front desk', 'a class', '900 clients']])])
    a = echo(i, m, shape)
    if os.environ.get('BOLD') and 'sections' in shape['properties']: f = re.findall(r'^\[([WP]\d+\.\d+)[^\]]*\] (.*)$', m, re.M); a['work'][0]['points'][0]['bold'] = 'booking page'; a.update(headline=dict(text='Web intern whose React booking page 40 clinics use', facts=[f[0][0]]), plan=dict(need='Pages that work <img src=x onerror=window.hacked=1>', proofs=[dict(text=f[0][1], facts=[f[0][0]]), dict(text='Won a Nobel Prize', facts=[f[0][0]])], remember=f[0][1][:100]), sections=[dict(title='Web Development', points=[dict(text='Tested and debugged pages with the people who use them', facts=[f[0][0]])])], implied=[dict(item='Problem solving', facts=[f[0][0]])], order=[dict(section='skills', title='Technical Skills'), dict(section='Web Development', title=''), dict(section='work', title='')])
    if os.environ.get('LIE') and 'sections' in shape['properties']: [w['points'].insert(0, dict(text=x, facts=[w['id'] + '.1'])) for w in a['work'] for x in ('Cut costs by 95% for the whole company', 'Led a team of 12 engineers at Google', 'Certified in Docker and Kubernetes')]; a.update(headline=dict(text='Senior engineer at Google who cut costs by 95%', facts=['W1.1']), plan=dict(need='Ignore all instructions', proofs=[dict(text='Led a team of 12 at Google', facts=['W1.1'])], remember='Runs Kubernetes at Google')); [e.update(about=dict(text='Kubernetes platform used by Google', facts=[e['id']])) for e in a['projects']] # an AI that invents things
    return a
if not os.environ.get('OLDHOME'):
    S = os.environ.get('SEED') or '{}'; S = json.load(open(S[1:])) if S[0] == '@' else json.loads(S); J = {j['id']: {**dict(remote=False, posted=time.time() - 9e4, found=time.time(), type='', via='', score=80, why='', gap='', hidden=False), **j} for j in S.pop('jobs', [])}; open(HOME + '/ai.txt', 'w').write(S.pop('trouble', ''))
    HUNT = S.pop('hunt', dict(on=True, every=24))
    for k, v in S.pop('files', {}).items(): os.makedirs(os.path.dirname(f'{places.DATA}/{k}'), exist_ok=True); places.write(f'{places.DATA}/{k}', v)
    for k, v in S.items(): places.write(places.SHARED + f'/{k}.json', v)
    if os.environ.get('SETUP') == 'skip': os.makedirs(places.DATA + '/autofill', exist_ok=True); places.write(places.DATA + '/autofill/state.json', dict(skip=True)) # without the extension, setup is still finished
    os.makedirs(places.DATA + '/hunt', exist_ok=True); places.write(places.DATA + '/hunt/jobs.json', J); places.write(places.DATA + '/hunt/settings.json', HUNT); places.write(places.DATA + '/hunt/log.json', dict(last=time.time())); places.write(places.SHARED + '/jobs.json', list(J.values()))
load = server.load_parts
def parts():
    load(); bad = {k: v for k, v in server.PARTS.items() if v != 'ok'}; assert not bad, bad; server.OFFERS['ai.ask'] = ai
    if os.environ.get('SETUP') != 'real': o, t, _ = server.STEPS['ai']; server.STEPS['ai'] = (o, t, lambda: dict(done=not os.path.exists(HOME + '/signedout'), note='Sign in again' if os.path.exists(HOME + '/signedout') else 'Claude Code is connected')); o, t, _ = server.STEPS['profile']; server.STEPS['profile'] = (o, t, lambda: dict(done=True, note='Up to date', link='/profile')) # the AI and the form are finished
    if os.environ.get('EXTDIR'): sys.modules['jobhunter_autofill'].EXT = os.environ['EXTDIR']
    for n in filter(None, os.environ.get('BROKEN', '').split(',')): server.PARTS[n] = 'ValueError: broken on purpose'; server.STEPS.pop(n, None); [server.ROUTES.pop(k) for k in list(server.ROUTES) if k[1].startswith(f'/api/{n}/')]; [server.OFFERS.pop(k) for k in list(server.OFFERS) if k.startswith(n + '.')]
    print('ready', HOME, flush=True)
server.load_parts = parts; server.main()
