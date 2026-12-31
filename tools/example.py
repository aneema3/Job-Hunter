"""Has the AI connected on this computer write the example resume of the README's pictures, for a made-up person. Needed only when that example should change. Run: python3 tools/example.py"""
import json, os, re, shutil, subprocess, sys, tempfile, time, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = ROOT + '/tests/extension/example/'; H = tempfile.mkdtemp(prefix='job hunter example '); X = json.load(open(D + 'person.json'))
def put(n, v): os.makedirs(os.path.dirname(f'{H}/data/{n}'), exist_ok=True); json.dump(v, open(f'{H}/data/{n}.json', 'w'))
j = dict(X['job'], posted=time.time() - 9e4, found=time.time(), type='', via='', hidden=False)
for n, v in {'settings': dict(port=4790), 'shared/profile': X['profile'], 'shared/search': dict(roles=['Marketing'], types=['Internship'], cities=['New York, NY'], start='2027-06-01'), 'shared/answers': dict(authorized='Yes', sponsorship='No'), 'shared/jobs': [j], 'hunt/jobs': {j['id']: j}, 'hunt/settings': dict(on=False), 'tailor/auto': dict(on=False)}.items(): put(n, v)
p = subprocess.Popen([sys.executable, ROOT + '/run.py'], env=dict(os.environ, JOBHUNTER_HOME=H, JOBHUNTER_LABEL='local.jobhunter.example'), stdout=subprocess.DEVNULL)
def call(path, b=None):
    r = urllib.request.Request('http://localhost:%d%s' % (json.load(open(H + '/data/settings.json'))['port'], path), b is not None and json.dumps(b).encode() or None, {'X-Job-Hunter': KEY} if KEY else {})
    with urllib.request.urlopen(r, timeout=120) as f: return f.read().decode()
KEY = ''
try:
    for _ in range(50):
        try: KEY = re.search(r'name="token" content="([^"]+)"', call('/')).group(1); break
        except OSError: time.sleep(.2)
    print(call('/api/ai/use', dict(name='claude'))[:300]); print(call('/api/tailor/make', dict(job=j['id']))[:200]); done = None
    for n in range(500):
        L = os.listdir(H + '/data/tailor/resumes')
        done = json.load(open(H + '/data/tailor/resumes/' + L[0])) if L else None
        if done and done.get('done'): break
        time.sleep(1)
    print(n, 'seconds'); assert done and done.get('done'), done; json.dump(done, open(D + 'resume.json', 'w'), indent=1, ensure_ascii=False)
    print(list(done), list(done.get('done') or {}), json.dumps(done, ensure_ascii=False)[-3500:])
finally: p.terminate(); p.wait(); shutil.rmtree(H, ignore_errors=True)
