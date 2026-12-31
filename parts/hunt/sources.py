"""Reads open jobs from public job boards. No keys, no accounts. Every reader returns the same kind of job:
{id, kind, board, company, title, url, places, remote, posted, type, text}. text is None when the board gives it only one job at a time."""
import collections, email.utils, datetime, gzip, html, ipaddress, json, os, re, socket, threading, time, urllib.error, urllib.request
from urllib.parse import parse_qs, quote, urlencode, urljoin, urlsplit
from xml.etree import ElementTree
AGENT = 'Mozilla/5.0 (compatible; JobHunter)'; BIG = 40_000_000; US = [True] # whether to ask the biggest boards only for jobs in the US
AUTOFILL = {'greenhouse', 'lever', 'ashby', 'workable', 'recruitee'} # the application pages the extension can fill in. SmartRecruiters and Rippling couldn't be tested: see docs/AUTOFILL.md, 7.6
def apply(j):
    """Where the form itself is, for a page the extension can fill in; otherwise None."""
    k, u, i = j.get('kind'), j.get('url') or '', j.get('id'); p = i.split(':') if isinstance(i, str) else []; b, n = p[1:] if len(p) == 3 else ('', '')
    if k == 'greenhouse': return u or None
    if k == 'workable': return f'https://apply.workable.com/{b}/j/{n.upper()}/apply/' if re.fullmatch(r'[\w-]+', b) and re.fullmatch(r'[0-9A-Fa-f]{8,}', n) else None
    end = dict(lever=(r'jobs\.(eu\.)?lever\.co/[^/]+/[^/?#]+', '/apply'), ashby=(r'jobs\.ashbyhq\.com/[^/]+/[^/?#]+', '/application'), recruitee=(r'[\w-]+\.recruitee\.com/o/[^/?#]+', '/c/new')).get(k); m = end and re.match(rf'(https://{end[0]})/?([?#]|$)', u); return m[1] + end[1] if m else None
def fills(j): return j.get('kind') in AUTOFILL and apply(j) is not None
CREDIT = dict(himalayas='Himalayas', remotive='Remotive', jobicy='Jobicy', remoteok='Remote OK', wwr='We Work Remotely')
class Problem(Exception):
    """kind: bad, gone, missing, blocked, busy, down, unreadable or signin."""
    def __init__(self, kind, say): super().__init__(say); self.kind = kind
def public(url):
    """Links people paste may only lead to the open internet, never to this computer or the network it is on."""
    u = urlsplit(url)
    if u.scheme not in ('http', 'https') or not u.hostname: raise Problem('bad', 'That isn’t a web link.')
    try: found = {x[4][0].split('%')[0] for x in socket.getaddrinfo(u.hostname, u.port or 443, proto=socket.IPPROTO_TCP)}
    except (socket.gaierror, UnicodeError, ValueError): raise Problem('gone', f'There’s no website at {u.hostname}. Check the spelling.')
    if not all(ipaddress.ip_address(a).is_global for a in found): raise Problem('bad', 'That link doesn’t lead to a public website.')
class Careful(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, new): public(new); return super().redirect_request(req, fp, code, msg, headers, new)
_careful = urllib.request.build_opener(Careful); _slots, _last, _lock = collections.defaultdict(lambda: threading.Semaphore(4)), {}, threading.Lock()
def _turn(host):
    """Workday counts every company together, so its requests are spaced out."""
    if not host.endswith('myworkdayjobs.com'): return host
    with _lock: at = max(time.time(), _last.get('w', 0) + .8); _last['w'] = at
    time.sleep(max(0, at - time.time())); return 'myworkdayjobs.com'
def fetch(url, body=None, tries=2, careful=False, limit=25):
    if careful: public(url)
    host = _turn(urlsplit(url).netloc)
    with _slots[host]:
        r = urllib.request.Request(url, body and json.dumps(body).encode(), {'User-Agent': AGENT, 'Accept': 'application/json, text/html;q=.9, */*;q=.5', 'Accept-Encoding': 'gzip', **({'Content-Type': 'application/json'} if body else {})})
        try:
            with (_careful.open if careful else urllib.request.urlopen)(r, timeout=limit) as f:
                raw = f.read(BIG)
                if f.headers.get('Content-Encoding') == 'gzip':
                    import io
                    raw = gzip.GzipFile(fileobj=io.BytesIO(raw)).read(BIG)
                return raw.decode('utf-8', 'replace'), f.geturl()
        except urllib.error.HTTPError as e:
            if e.code == 429 and 'workday' in host: raise Problem('busy', 'Workday is limiting requests. Try again in a few minutes.')
            if e.code in (429, 502, 503) and tries: pass
            elif e.code in (404, 410): raise Problem('missing', 'That page doesn’t exist, or was taken down.')
            elif e.code in (401, 403, 451, 999): raise Problem('blocked', 'That website doesn’t let apps read it.')
            elif e.code == 429: raise Problem('busy', 'That website is limiting requests. Try again in a few minutes.')
            else: raise Problem('down', f'That website answered with an error ({e.code}). Try again later.')
        except Problem: raise
        except (OSError, EOFError, ValueError) as e: raise Problem('down', 'That website didn’t answer. Try again later.') if not isinstance(getattr(e, 'reason', None), socket.gaierror) else Problem('gone', f'There’s no website at {urlsplit(url).hostname}, or you’re offline.')
    time.sleep(5 if tries > 1 else 15); return fetch(url, body, tries - 1, careful, limit)
def read(url, body=None):
    try: return json.loads(fetch(url, body)[0])
    except ValueError: raise Problem('down', 'The job board sent something unreadable. Try again later.')
def plain(h): return re.sub(r'\n\s*\n+', '\n', re.sub(r'[ \t\xa0]+', ' ', re.sub(r'<[^>]+>', ' ', re.sub(r'(?i)<(br|/p|/li|/h\d|/div)[^>]*>', '\n', html.unescape(html.unescape(h or '')))))).strip()
def when(s):
    """Any of the boards' dates as seconds, or None."""
    if s in (None, ''): return None
    if isinstance(s, (int, float)): return s / 1000 if s > 1e11 else float(s)
    m = re.search(r'Posted (Today|Yesterday|(\d+)\+? Days? Ago)', s, re.I)
    if m: return time.time() - 86400 * (0 if m.group(1).lower() == 'today' else 1 if m.group(1).lower() == 'yesterday' else int(m.group(2)) + (1 if '+' in s else 0))
    try: d = datetime.datetime.fromisoformat(re.sub(r'\.\d+', '', s.strip()).replace('Z', '+00:00').replace(' UTC', '+00:00'))
    except ValueError:
        try: d = email.utils.parsedate_to_datetime(s)
        except (ValueError, TypeError): return None
    return (d if d.tzinfo else d.replace(tzinfo=datetime.timezone.utc)).timestamp()
def job(kind, board, jid, company, title, url, places, remote=False, posted=None, type='', text=None, **more):
    places = list(dict.fromkeys(p.strip(' ,') for p in places if p and p.strip(' ,'))); return dict(id=f'{kind}:{board}:{jid}'.lower(), kind=kind, board=board, company=(company or '').strip(), title=(title or '').strip(), url=url, places=places, remote=bool(remote or any(re.search(r'\bremote\b', p, re.I) for p in places)), posted=when(posted), type=type or '', text=text, **more)

# Each board: list(board, name, words) gives its open jobs, one(job) gives a job again with its text. words are searched for where a board is too big to read whole.
def gh_url(b, j): return j['absolute_url'] if urlsplit(j['absolute_url']).netloc.endswith('greenhouse.io') else f"https://job-boards.greenhouse.io/embed/job_app?for={b}&token={j['id']}"
def gh_job(b, n, j): return job('greenhouse', b, j['id'], n or j.get('company_name'), j['title'], gh_url(b, j), [x for x in re.split(r'\s*[;|]\s*', (j.get('location') or {}).get('name') or '')] + [o.get('location') or '' for o in j.get('offices') or []][:0], posted=j.get('first_published') or j.get('updated_at'), text=plain(j['content']) if j.get('content') else None)
def gh(b, n, w): return [gh_job(b, n, j) for j in read(f'https://boards-api.greenhouse.io/v1/boards/{b}/jobs')['jobs']]
def gh_one(j): return gh_job(j['board'], j['company'], read(f"https://boards-api.greenhouse.io/v1/boards/{j['board']}/jobs/{j['id'].rsplit(':', 1)[1]}"))
def lv_job(b, n, j): c = j.get('categories') or {}; return job('lever', b, j['id'], n or b.title(), j['text'], j['hostedUrl'], c.get('allLocations') or [c.get('location') or ''], j.get('workplaceType') == 'remote', j.get('createdAt'), c.get('commitment'), '\n'.join([j.get('descriptionPlain') or ''] + [x['text'] + '\n' + plain(x['content']) for x in j.get('lists') or []] + [j.get('additionalPlain') or '']))
def lv(b, n, w):
    try: return [lv_job(b, n, j) for j in read(f'https://api.lever.co/v0/postings/{b}?mode=json')]
    except Problem as e:
        if e.kind != 'missing': raise
        return [lv_job(b, n, j) for j in read(f'https://api.eu.lever.co/v0/postings/{b}?mode=json')]
def lv_one(j): return lv_job(j['board'], j['company'], read(f"https://api.{'eu.' if '.eu.' in j['url'] else ''}lever.co/v0/postings/{j['board']}/{j['id'].rsplit(':', 1)[1]}"))
def ab(b, n, w): return [job('ashby', b, j['id'], n or b.title(), j['title'], j['jobUrl'], [j.get('location') or ''] + [x.get('location') or '' for x in j.get('secondaryLocations') or []], j.get('isRemote'), j.get('publishedAt'), re.sub(r'(?<=[a-z])(?=[A-Z])', '-', j.get('employmentType') or ''), j.get('descriptionPlain') or plain(j.get('descriptionHtml'))) for j in read(f'https://api.ashbyhq.com/posting-api/job-board/{quote(b)}')['jobs'] if j.get('isListed', True)]
def again(lister):
    """For boards that can only be read whole."""
    def one(j):
        x = next((x for x in lister(j['board'], j['company'], None) if x['id'] == j['id']), None)
        if not x: raise Problem('missing', 'That job is closed.')
        return x
    return one
def sr_job(b, n, j): l = j.get('location') or {}; t = '\n'.join(s.get('title', '') + '\n' + plain(s.get('text')) for s in ((j.get('jobAd') or {}).get('sections') or {}).values()); return job('smartrecruiters', b, j['id'], n or j['company']['name'], j['name'], f"https://jobs.smartrecruiters.com/{b}/{j['id']}", [', '.join(x for x in (l.get('city'), l.get('region'), (l.get('country') or '').upper()) if x)], l.get('remote'), j.get('releasedDate'), (j.get('typeOfEmployment') or {}).get('label'), t or None)
def sr(b, n, w):
    a = f'https://api.smartrecruiters.com/v1/companies/{b}/postings?' + ('country=us&' if US[0] and w else ''); o = read(a + urlencode(dict(limit=100))); L = o['content']
    if o['totalFound'] > 100:
        for q in w or []: L += read(a + urlencode(dict(limit=100, q=q)))['content']
    return list({j['id']: sr_job(b, n, j) for j in L}.values())
def sr_one(j):
    o = read(f"https://api.smartrecruiters.com/v1/companies/{j['board']}/postings/{j['id'].rsplit(':', 1)[1]}")
    if not o.get('active', True): raise Problem('missing', 'That job is closed.')
    return sr_job(j['board'], j['company'], o)
def wk(b, n, w): o = read(f'https://apply.workable.com/api/v1/widget/accounts/{b}'); return [job('workable', b, j['shortcode'], n or o.get('name'), j['title'], j['url'], [', '.join(x for x in (l.get('city'), l.get('region'), l.get('country')) if x) for l in j.get('locations') or [dict(city=j.get('city'), region=j.get('state'), country=j.get('country'))]], j.get('telecommuting'), j.get('published_on'), j.get('employment_type')) for j in o['jobs']]
def wk_one(j): o = read(f"https://apply.workable.com/api/v2/accounts/{j['board']}/jobs/{j['id'].rsplit(':', 1)[1].upper()}"); return {**j, 'text': plain('\n'.join(o.get(k) or '' for k in ('description', 'requirements', 'benefits')))}
def rc(b, n, w): return [job('recruitee', b, j['id'], n or j.get('company_name'), j['title'], j['careers_url'], [', '.join(x for x in (l.get('city') or l.get('name'), l.get('state_code'), l.get('country')) if x) for l in j.get('locations') or []] or [j.get('location') or ''], j.get('remote'), j.get('published_at'), (j.get('employment_type_code') or '').replace('_', ' '), plain((j.get('description') or '') + '\n' + (j.get('requirements') or ''))) for j in read(f'https://{b}.recruitee.com/api/offers/')['offers']]
def rp(b, n, w): return [job('rippling', b, i, n or b.title(), L[0]['name'], L[0]['url'], [(j.get('workLocation') or {}).get('label') or '' for j in L]) for i, L in _group(read(f'https://api.rippling.com/platform/api/ats/v1/board/{b}/jobs'), 'uuid').items()]
def _group(L, k):
    d = {}
    for x in L: d.setdefault(x[k], []).append(x)
    return d
def rp_one(j): o = read(f"https://api.rippling.com/platform/api/ats/v1/board/{j['board']}/jobs/{j['id'].rsplit(':', 1)[1]}"); d = o.get('description') or {}; return {**j, 'text': plain('\n'.join(d.values()) if isinstance(d, dict) else str(d)), 'posted': j['posted'] or when(o.get('createdOn')), 'type': j['type'] or str((o.get('employmentType') or {}).get('label') or '')}
def wd_job(b, n, p, title, places, posted, type='', text=None): h, s = b.split('/'); return job('workday', b, p.rsplit('_', 1)[-1], n or h.split('.')[0].title(), title, f'https://{h}.myworkdayjobs.com/{s}{p}', places, posted=posted, type=type, text=text, path=p)
def wd(b, n, w):
    h, s = b.split('/'); a = f"https://{h}.myworkdayjobs.com/wday/cxs/{h.split('.')[0]}/{s}/jobs"; out = {}
    for q in w or ['']:
        for j in read(a, dict(appliedFacets={}, limit=20, offset=0, searchText=q)).get('jobPostings') or []:
            if j.get('externalPath'): x = wd_job(b, n, j['externalPath'], j.get('title'), [re.sub(r'^\d+ Locations?$', '', j.get('locationsText') or '')], j.get('postedOn'), j.get('timeType')); out[x['id']] = x
    return list(out.values())
def wd_one(j):
    h, s = j['board'].split('/'); o = read(f"https://{h}.myworkdayjobs.com/wday/cxs/{h.split('.')[0]}/{s}{j['path']}")['jobPostingInfo']
    if o.get('canApply') is False: raise Problem('missing', 'That job is closed.')
    return wd_job(j['board'], j['company'], j['path'], o['title'], [o.get('location') or '', *(o.get('additionalLocations') or [])], o.get('startDate') or j['posted'], o.get('timeType'), plain(o.get('jobDescription')))
BOARDS = dict(greenhouse=(gh, gh_one), lever=(lv, lv_one), ashby=(ab, again(ab)), smartrecruiters=(sr, sr_one), workable=(wk, wk_one), recruitee=(rc, again(rc)), rippling=(rp, rp_one), workday=(wd, wd_one))

def hm(q): return [job('himalayas', '', j['guid'].split('/companies/')[-1], j['companyName'], j['title'], j['applicationLink'], j.get('locationRestrictions') or ['Remote'], True, j.get('pubDate'), j.get('employmentType'), plain(j.get('description'))) for j in read('https://himalayas.app/jobs/api/search?' + urlencode(dict(q=q, country='US', sort='recent')))['jobs']]
def rm(q): return [job('remotive', '', j['id'], j['company_name'], j['title'], j['url'], [j.get('candidate_required_location') or 'Remote'], True, j.get('publication_date'), (j.get('job_type') or '').replace('_', '-'), plain(j.get('description'))) for j in read('https://remotive.com/api/remote-jobs?' + urlencode(dict(search=q)))['jobs']]
def jc(q): return [job('jobicy', '', j['id'], j['companyName'], html.unescape(j['jobTitle']), j['url'], [j.get('jobGeo') or 'Remote'], True, j.get('pubDate'), ', '.join(j.get('jobType') or []), plain(j.get('jobDescription'))) for j in read('https://jobicy.com/api/v2/remote-jobs?' + urlencode(dict(count=50, geo='usa', tag=q))).get('jobs') or []]
def ro(q): return [job('remoteok', '', j['id'], j['company'], j['position'], j['url'], [j.get('location') or 'Remote'], True, j.get('date'), '', plain(j.get('description'))) for j in read('https://remoteok.com/api') if j.get('id') and j.get('position')]
def ww(q):
    t = fetch('https://weworkremotely.com/remote-jobs.rss')[0]
    if '<!DOCTYPE' in t or '<!ENTITY' in t: raise Problem('down', 'Unreadable')
    out = []
    for i in ElementTree.fromstring(t.encode()).iter('item'):
        g = lambda k: (i.findtext(k) or '').strip(); c, _, title = g('title').partition(': '); out.append(job('wwr', '', g('link').rsplit('/', 1)[-1], c, title or c, g('link'), [g('region') or 'Remote'], True, g('pubDate'), g('type'), plain(g('description'))))
    return out
REMOTE = dict(himalayas=(hm, True), remotive=(rm, True), jobicy=(jc, True), remoteok=(ro, False), wwr=(ww, False)) # True: asked once per role

# Working out what a pasted link is
U = r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}'
FORMS = [('greenhouse', r'greenhouse\.io/embed/job_(?:board|app)(?:/js)?\?(?:[^"\'\s<>]*?&(?:amp;)?)?for=([\w-]+)(?:[^"\'\s<>]*?token=(\d+))?'), ('greenhouse', r'boards-api\.greenhouse\.io/v1/boards/([\w-]+)(?:/jobs/(\d+))?'), ('greenhouse', r'(?:job-)?boards(?:\.eu)?\.greenhouse\.io/(?!embed)([\w-]+)(?:/jobs/(\d+))?'),
    ('lever', r'(?:jobs|api)(?:\.eu)?\.lever\.co/(?:v0/postings/)?([\w.-]+)(?:/(' + U + '))?'), ('ashby', r'(?:jobs\.ashbyhq\.com|api\.ashbyhq\.com/posting-api/job-board)/([\w.%-]+)(?:/(' + U + '))?'), ('smartrecruiters', r'(?:jobs|careers)\.smartrecruiters\.com/(?!oneclick)([\w-]+)(?:/(\d{6,}))?'),
    ('workable', r'apply\.workable\.com/(?!api/|j/)([\w-]+)(?:/j/([0-9A-F]{8,}))?'), ('workable', r'apply\.workable\.com/api/v\d/(?:widget/)?accounts/([\w-]+)()'), ('recruitee', r'([\w-]+)\.recruitee\.com(?:/o/([\w-]+))?'), ('rippling', r'ats\.rippling\.com/(?:[a-z]{2}-[A-Z]{2}/)?([\w-]+)/jobs(?:/(' + U + '))?')]
def spot(s):
    """(kind, board, job or '') for every known job board mentioned in a link or page, most mentioned first."""
    n = collections.Counter()
    for m in re.finditer(r'([\w-]+\.wd\d+)\.myworkday(?:jobs|site)\.com/(?:wday/cxs/[\w-]+/)?(?:[a-z]{2}-[A-Z]{2}/)?([\w-]+)(/job/[^\s"\'<>?#]+)?', s): n[('workday', f'{m.group(1)}/{m.group(2)}', re.sub(r'/apply.*$', '', m.group(3) or ''))] += 1
    for k, r in FORMS:
        for m in re.finditer(r, s): # the site's own pages aren't companies
            if m.group(1).lower() not in ('www', 'api', 'js', 'assets', 'static', 'embed', 'jobs', 'support', 'help', 'docs', 'careers', 'recruiting', 'v1'): n[(k, m.group(1), m.group(2) or '')] += 1
    return [x for x, _ in n.most_common()]
CLOSED = {'linkedin.com': 'LinkedIn', 'indeed.com': 'Indeed', 'glassdoor.com': 'Glassdoor', 'joinhandshake.com': 'Handshake', 'ziprecruiter.com': 'ZipRecruiter', 'wellfound.com': 'Wellfound'}
def posting(page, url):
    """A job described in the page itself, the way search engines read it."""
    for m in re.finditer(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', page, re.S | re.I):
        try: o = json.loads(m.group(1).strip(), strict=False)
        except ValueError: continue
        L = o if isinstance(o, list) else o.get('@graph', [o]) if isinstance(o, dict) else []
        for j in L:
            if not isinstance(j, dict) or 'JobPosting' not in str(j.get('@type')) or not j.get('title'): continue
            loc = j.get('jobLocation') or []; ps = []
            for l in loc if isinstance(loc, list) else [loc]:
                a = l.get('address') if isinstance(l, dict) else None; ps.append(a if isinstance(a, str) else ', '.join(str(a[k]) for k in ('addressLocality', 'addressRegion') if a.get(k)) if isinstance(a, dict) else '')
            end = when(j.get('validThrough')) if isinstance(j.get('validThrough'), str) else None
            if end and end < time.time() - 86400: raise Problem('missing', 'That job’s closing date has passed.')
            org = j.get('hiringOrganization'); t = j.get('employmentType') or ''
            return job('site', urlsplit(url).hostname, re.sub(r'\W+', '-', urlsplit(url).path + '-' + urlsplit(url).query).strip('-'), org.get('name') if isinstance(org, dict) else org if isinstance(org, str) else urlsplit(url).hostname, html.unescape(str(j['title'])), url, ps, 'TELECOMMUTE' in str(j.get('jobLocationType')), j.get('datePosted'), ', '.join(t) if isinstance(t, list) else str(t), plain(str(j.get('description') or '')))
def companies():
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'companies.txt'), encoding='utf-8') as f: return [tuple(l.rstrip('\n').split(' ', 2)) for l in f if l.strip() and l[0] != '#']
def home(host):
    """The board of a company's own website, when we know it or its jobs link back to that website."""
    p = host.split('.'); name, site = p[-2], '.'.join(p[-2:]); L = companies(); k = next((x for x in L if x[1].split('.')[0].lower() == name or re.sub(r'\W', '', x[2]).lower() == name), None)
    if k: return k[0], k[1]
    try: return ('greenhouse', name) if any(('.' + (urlsplit(j['absolute_url']).hostname or '')).endswith('.' + site) for j in read(f'https://boards-api.greenhouse.io/v1/boards/{quote(name)}/jobs')['jobs'][:3]) else None
    except Problem: return None
def look(link):
    """Checks a pasted link for real. Gives {'job': ...} for one job, {'board': ...} for a company, or raises Problem saying what is wrong."""
    link = link.strip().strip('<>"\''); link = link if re.match(r'[a-z][a-z0-9+.-]*:', link, re.I) else 'https://' + link
    try: host = (urlsplit(link).hostname or '').lower()
    except ValueError: raise Problem('bad', 'That isn’t a web link.')
    if ' ' in link or '.' not in host: raise Problem('bad', 'That isn’t a web link. It should look like https://company.com/careers.')
    for h, n in CLOSED.items():
        if host == h or host.endswith('.' + h): raise Problem('signin', f'{n} doesn’t allow apps to read its jobs. Paste the job description instead, or the link to the same job on the company’s own website.')
    hits, page = spot(link), None
    if not hits:
        page, link = fetch(link, careful=True, tries=0, limit=15); j = posting(page, link)
        if j: return dict(job=j, unknown=urlsplit(link).hostname)
        hits = spot(link) or spot(page); known = None if hits else home(urlsplit(link).hostname); hits = hits or ([(*known, '')] if known else []); g = parse_qs(urlsplit(link).query).get('gh_jid')
        if g: hits = [(k, b, g[0]) for k, b, _ in hits if k == 'greenhouse'] or hits
    if not hits: raise Problem('unreadable', 'That page opened, but it has no job list Job Hunter can read. Paste the link to one job on it, or paste the job description instead.')
    k, b, i = hits[0]; own = page is None or 'gh_jid=' in link or len({x[2] for x in hits if x[2]}) == 1 and len({(x[0], x[1].lower()) for x in hits}) == 1 # a page naming many jobs is a list
    if i and own:
        stub = wd_job(b, '', i, '', [], None) if k == 'workday' else dict(id=f'{k}:{b}:{i}'.lower(), board=b, company='', url=link, posted=None, type='', kind=k)
        if k in ('workable', 'rippling', 'recruitee', 'ashby'):
            stub = next((x for x in BOARDS[k][0](b, '', None) if x['id'] == stub['id'] or k == 'recruitee' and x['url'].rstrip('/').endswith('/' + i)), None)
            if not stub: raise Problem('missing', 'That job is closed, or the link is wrong.')
        try: return dict(job=stub if stub.get('text') else BOARDS[k][1](stub))
        except Problem as e: raise Problem('missing', 'That job is closed, or the link is wrong.') if e.kind == 'missing' else e
    try: L = BOARDS[k][0](b, '', None)
    except (KeyError, TypeError): raise Problem('down', 'That job board sent something unreadable. Try again later.')
    except Problem as e: raise Problem('missing', 'There’s no company at that job board. Check the link.') if e.kind == 'missing' else e
    if k == 'smartrecruiters' and not L: raise Problem('missing', 'No open jobs were found there. The link may be wrong, or the company isn’t hiring right now.')
    return dict(board=dict(kind=k, board=b, name=L[0]['company'] if L else b.split('.')[0].replace('-', ' ').title(), count=len(L), more=k == 'workday' and len(L) >= 20 or k == 'smartrecruiters' and len(L) >= 100))
