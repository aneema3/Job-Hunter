"""Which job an application page belongs to. Only the exact websites of the job systems count, never one that looks like them."""
import re
from urllib.parse import parse_qs, unquote, urlsplit
UUID = r'([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})'
HOSTS = {**{h: 'greenhouse' for h in ('boards.greenhouse.io', 'job-boards.greenhouse.io', 'boards.eu.greenhouse.io', 'job-boards.eu.greenhouse.io')}, 'jobs.lever.co': 'lever', 'jobs.eu.lever.co': 'lever', 'jobs.ashbyhq.com': 'ashby', 'apply.workable.com': 'workable'} # and <company>.recruitee.com, <company>.wd<number>.myworkdayjobs.com
PATHS = dict(greenhouse=r'/([^/]+)/jobs/(\d+)(?:/|$)', lever=rf'/([^/]+)/{UUID}(?:/|$)', ashby=rf'/([^/]+)/{UUID}(?:/|$)', workable=r'/(?:([\w-]+)/)?j/([0-9A-F]{8,})(?:/|$)', workday=r'(?:/[a-z]{2}-[a-z]{2})?/([\w-]+)/job/(?:[^/]+/)?[^/]*_([^/_]+)(?:/|$)', recruitee=r'(?:/[a-z]{2}(?:-[a-z]{2})?)?/o/([\w%.-]+)(?:/|$)')
def which(url):
    """-> (kind, board or None, number), or None for any other page"""
    if not isinstance(url, str) or len(url) > 8000: return None
    try: u = urlsplit(url); port = u.port
    except ValueError: return None
    host = u.hostname or ''; kind = HOSTS.get(host) or ('recruitee' if re.fullmatch(r'[a-z0-9-]+\.recruitee\.com', host) else 'workday' if re.fullmatch(r'[a-z0-9-]+\.wd\d+\.myworkdayjobs\.com', host) else None)
    if u.scheme != 'https' or not kind or port not in (None, 443) or '@' in u.netloc: return None
    if kind == 'greenhouse' and u.path.rstrip('/') == '/embed/job_app': # the form inside a company's own page
        q = parse_qs(u.query); n = q.get('token', [''])[0]; b = q.get('for', [''])[0].lower()
        return (kind, b or None, n) if re.fullmatch(r'\d+', n) else None
    m = re.match(PATHS[kind], u.path, re.I)
    if kind == 'recruitee': return m and (kind, host, unquote(m.group(1)).lower())
    if kind == 'workday': return m and (kind, f"{host[:-len('.myworkdayjobs.com')]}/{m.group(1).lower()}", unquote(m.group(2)).lower())
    return m and (kind, unquote(m.group(1) or '').lower() or None, m.group(2).lower())
def refused(url):
    """Why the extension never works on this page, or None. The extension checks the same list (refuse.js)."""
    try: u = urlsplit(url if isinstance(url, str) and len(url) <= 8000 else ''); h = (u.hostname or '').rstrip('.')
    except ValueError: h = ''
    if re.search(r'(^|\.)(linkedin\.com|lnkd\.in)$', h): return 'Job Hunter never works on LinkedIn.'
    if re.search(r'(^|\.)indeed\.(com|jobs|[a-z]{2}|com?\.[a-z]{2})$', h): return 'Job Hunter never works on Indeed.'
    if not h or h in ('localhost', '127.0.0.1') or u.scheme not in ('http', 'https'): return 'The extension can’t work on this page.'
    return None if u.scheme == 'https' else 'This page isn’t secure, so your details stay here.'
def belongs(jobs, url):
    """The one job whose own address this page is under, or None: /o/intern/apply belongs to /o/intern."""
    def parts(x):
        try: u = urlsplit(x if isinstance(x, str) else ''); return (u.hostname or '', [p for p in unquote(u.path).lower().split('/') if p])
        except ValueError: return ('', [])
    h, p = parts(url); hit = [j for j in jobs for a, q in [parts(j.get('url'))] if a and a == h and q and p[:len(q)] == q]; return hit[0] if len(hit) == 1 else None
def job(jobs, url):
    """The one job in the list this page is for, or None."""
    w = which(url)
    if not w: return None
    kind, board, n = w; found = {}
    for j in jobs if isinstance(jobs, list) else []:
        i = j.get('id') if isinstance(j, dict) else None; p = i.split(':', 1) if isinstance(i, str) else []
        if kind == 'recruitee': # its pages have a name where the list has a number
            if p and p[0] == kind and which(j.get('url')) == w: found[i] = j
        elif len(p) == 2 and p[0] == kind and ':' in p[1]:
            b, x = unquote(p[1]).lower().rsplit(':', 1)
            if x == n and board in (None, b): found[i] = j
    return next(iter(found.values())) if len(found) == 1 else None
