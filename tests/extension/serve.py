"""A throwaway Job Hunter for the browser tests: only the autofill part, made-up people, and pretend neighbours. Prints its port."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import test_autofill as t
ASKED = []; first = int(sys.argv[1]); t.server.places.PORT = first; os.environ['JOBHUNTER_LABEL'] = 'local.jobhunter.lab'
class C(t.Served):
    def runTest(self): pass
def serve():
    t.places.make(); p = t.server.Part('autofill'); s = t.server.importlib.util.spec_from_file_location('autofill_test', os.path.join(t.ROOT, 'parts/autofill/part.py')); m = t.server.importlib.util.module_from_spec(s); s.loader.exec_module(m); m.EXT = os.environ.get('EXTDIR', m.EXT); m.start(p); t.server.PARTS['autofill'] = 'ok'; t.server.ROUTES[('GET', '/api/status')] = t.server.status; C.p = p; C().setUp()
    def ai(*a): # a pretend AI
        ASKED.append(a); time.sleep(.6)
        if 'LIMIT' in a[1]: raise t.server.Unavailable('Claude Code is at its limit until 5 PM.', 'limit')
        return dict(paragraphs=[dict(sentences=[dict(text='I built a page%s.' % (' because I like maps' if '[Y1] I like maps' in a[1] else ''), facts=['W1.1'])])])
    t.server.OFFERS.update({'ai.ask': ai, 'tailor.hide': lambda x: x, 'tailor.ground': lambda i: dict(title='x', company='y', brief='b', told='[W1.1] Built a page.', posting={}, key='k'), 'tailor.prove': lambda i, P, why='': ([[dict(text=q['text'], **{'from': []}) for q in p] for p in P], 0)}); m.start(p)
    if os.environ.get('FORGET'): t.server.DOORS['/api/autofill/recall'][1].__self__.keep = lambda *a: None # scenarios that share this Job Hunter must not learn from each other
    f = os.environ.get('SEED') # {shared file: contents}
    for k, v in json.loads(f or '{}').items(): p.write(k, v)
    x = t.server.Server(('127.0.0.1', first), t.server.Handler); print('ready', t.places.HOME, flush=True); x.serve_forever()
serve()
