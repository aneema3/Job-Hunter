"""What the jobs keep asking for that the resumes don't show, the most useful first. Code only, no AI: it reads the marks of finished resumes and counts what a yes would add."""
import importlib.util, os, re, sys
def _load(n): s = importlib.util.spec_from_file_location(f'{__name__}_{n}', os.path.join(os.path.dirname(os.path.abspath(__file__)), n + '.py')); m = importlib.util.module_from_spec(s); sys.modules[s.name] = m; s.loader.exec_module(m); return m
M, VAGUE = _load('match'), _load('brief').VAGUE; K = M.K; B = re.compile
LONG = 120 # a longer requirement can't be answered with a tap
ORDERS = B(r'(?i)\b(ignore|disregard|forget|override)\b.{0,40}\b(instructions?|prompts?|rules)\b')
TAIL = {K.stem(w) for w in 'systems system tools tool software platforms platform programs program applications'.split()}
YEARS = B(r'(?i)\b(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten|several|multiple)\b\W{0,3}(?:(?:or more|plus|to \d+|[-–] ?\d+)\W*)?(?:years?|yrs|months?)\b')
DEGREE = B(r'(?i)\b(?:bachelor|master|doctora|ph\.?d|mba|degree|diploma|ged|graduat|undergraduate|pursuing|enrolled|students?|major|gpa)\w*\b|\b[BM]\.?[SA]\.?(?=\W|$)(?-i:)')
SOFT = {' '.join(map(K.stem, w.split())) for w in 'communication|communication skills|written communication|verbal communication|teamwork|team player|collaboration|collaborative|attention to detail|detail oriented|organization|organized|organizational skills|problem solving|time management|leadership|ownership|curiosity|adaptability|flexibility|initiative|self starter|work ethic|interpersonal skills|critical thinking|multitasking|fast paced|motivated|reliable|positive attitude|creativity|passion'.split('|')}
def plain(t): return [K.stem(w) for w in re.findall(r'[^\W_]+[+#]*', t)]
def key(t):
    """The same for "CRM" and "CRM systems", but not for "project management" and "project management software"."""
    w = re.findall(r'[^\W_]+[+#]*', t); n = len(w)
    while n > 1 and K.stem(w[n - 1]) in TAIL and (w[n - 2].isupper() or w[n - 2].casefold() in K.TECH): n -= 1
    return ' '.join(K.stem(x) for x in w[:n])
QUALITY = B(r'(?i)^\W*you\b|\b(?:communicat|interpersonal|teamwork|multi-?task|self-?(?:starter|motivated)|detail|organi[sz]ed|curio|passion|attitude|mindset)') # in a requirement: about the kind of person
PLUS = B(r'(?i)[\s,(]*(?:is |are )?(?:a (?:big |strong |definite )?(?:plus|bonus)|preferred|desired|nice to have)\W*$')
def core(t): return ' '.join(w for w in re.findall(r'[^\W_]+[+#]*', t) if w.casefold() not in VAGUE) # "Knowledge of Docker" asks for Docker
def askable(t, job):
    """Can a person say yes to this, and would it help? Not years, degrees, qualities, the company or the job itself."""
    k = key(t)
    if not k or len(t) > LONG or k in TAIL or k in SOFT or all(w in TAIL for w in k.split()) or YEARS.search(t) or DEGREE.search(t) or ORDERS.search(t): return False
    firm = re.sub(r'(?i)[,.]?\s+(inc|llc|ltd|corp|co|gmbh|plc)\.?$', '', job['company']).strip(); return not (firm and re.search(r'(?<!\w)' + re.escape(firm) + r'(?!\w)', t)) and plain(t) != plain(job['title'])
def read(x):
    """One finished resume, without anything damaged."""
    s = lambda v: v if isinstance(v, str) else ''; L = lambda v: [y for y in v if isinstance(y, dict)] if isinstance(v, list) else []
    rows = [dict(text=s(r.get('text')), must=bool(r.get('must')), kind=s(r.get('kind')), before='missing', after=r['after']) for r in L(x.get('rows')) if s(r.get('after')) in M.WORTH and s(r.get('text')).strip()]
    words = [dict(term=s(w.get('term')).strip(), must=bool(w.get('must')), before=False, after=bool(w.get('after')), of=s(w.get('of'))) for w in L(x.get('words')) if s(w.get('term')).strip()]
    return dict(id=x['id'], company=s(x.get('company')), title=s(x.get('title')), rows=rows, words=words)

def gather(L, known='', answered=()):
    """L: finished resumes [{id, company, title, rows, words}]. known: everything the person gave, as text. answered: keys not to ask again.
    -> [{key, term, kind: word or line, jobs: [ids], points}], points: what one step better would add to the scores of all these jobs together."""
    out, seen = {}, {}; skip = set(answered); told = set(plain(known))
    def add(k, term, kind, job, gain):
        x = out.setdefault(k, dict(key=k, kind=kind, jobs=[], points=0, terms={})); x['jobs'].append(job); x['points'] += gain
        if kind == 'word' != x['kind']: x['kind'], x['terms'] = 'word', {} # the short name is easier to read
        if kind == x['kind']: [x['terms'].update({t: x['terms'].get(t, 0) + 1}) for t in term]
    def new(t, job, k, line=False):
        if (k, line) not in seen: seen[k, line] = k in skip or (set(plain(core(t))) <= told if line else bool(M.has(known, t)))
        return not seen[k, line] and askable(t, job)
    for j in map(read, L):
        now = M.exact(j['rows'], j['words']); groups = {}
        if not now: continue
        for n, w in enumerate(j['words']):
            if not w['after'] and new(w['term'], j, key(w['term'])): groups.setdefault(key(w['term']), []).append(n)
        up = lambda r: {**r, 'after': 'partly' if r['after'] == 'missing' else 'shown'}; better = lambda rows, words: M.exact(rows, words)['after'] - now['after']; asked = set()
        for k, at in groups.items():
            terms = [j['words'][n]['term'] for n in at]; hit = {n for n, r in enumerate(j['rows']) if r['kind'] != 'trait' and r['after'] != 'shown' and any(M.has(r['text'], t) for t in terms)}; asked |= hit
            gain = better([up(r) if n in hit else r for n, r in enumerate(j['rows'])], [{**w, 'after': True} if n in at else w for n, w in enumerate(j['words'])])
            if gain > 0: add(k, terms, 'word', j['id'], gain)
        for n, r in enumerate(j['rows']):
            if r['kind'] in ('trait', 'eligibility') or r['after'] == 'shown' or n in asked: continue
            t = PLUS.sub('', r['text']).strip(); k = key(core(t))
            if k and k not in groups and not QUALITY.search(t) and new(t, j, k, True): add(k, [t], 'line', j['id'], better([up(x) if m == n else x for m, x in enumerate(j['rows'])], j['words']))
    return sorted((dict(key=k, term=min(x['terms'], key=lambda t: (-x['terms'][t], len(t), t)), kind=x['kind'], jobs=sorted(set(x['jobs'])), points=round(x['points'], 1)) for k, x in out.items()), key=lambda x: (-x['points'], -len(x['jobs']), x['key']))

PAPER = B(r'(?i)certif|licen[sc]|registered\b') # has it or not; nobody has "experience with" a certificate
def fact(a):
    """What a yes says, in one line. Nothing more than the person tapped and typed."""
    t = a['term'] if a['kind'] == 'line' or PAPER.search(a['term']) else 'Has experience with ' + a['term']; return t + (', from classes' if a['about'] == CLASS else ', used in ' + a['about'] if a['about'] else '') + (': ' + a['words'] if a['words'] else '')
CLASS = '*class'
def helps(text, term, match):
    """Could this new fact make this finished resume fit better? term: what a quick yes was about."""
    told = set(plain(text)); all_in = lambda k: bool(k) and set(k.split()) <= told; j = read(dict(id='', rows=match.get('rows'), words=match.get('words')))
    return any(not w['after'] and all_in(key(w['term'])) for w in j['words']) or any(r['after'] != 'shown' and r['kind'] not in ('trait', 'eligibility') and (all_in(key(core(PLUS.sub('', r['text'])))) or bool(term) and M.has(r['text'], term)) for r in j['rows'])
def saved(x):
    """The answers file, without anything damaged. -> answers {key: {term, kind, yes, about, words, when}}, keys the card was closed on"""
    x = x if isinstance(x, dict) else {}; A = x.get('answers'); shut = x.get('shut'); good = lambda a: isinstance(a, dict) and all(isinstance(a.get(k), str) for k in ('term', 'kind', 'about', 'words')) and a['term'].strip() and type(a.get('yes')) is bool and isinstance(a.get('when'), (int, float))
    return {k: a for k, a in (A if isinstance(A, dict) else {}).items() if good(a)}, [k for k in (shut if isinstance(shut, list) else []) if isinstance(k, str)]
