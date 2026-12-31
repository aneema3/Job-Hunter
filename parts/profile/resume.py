"""Gets text and links out of a resume, and finds the contact details without any AI."""
import datetime, io, os, re, unicodedata, zipfile
from urllib.parse import unquote
from xml.etree import ElementTree
KINDS = ('.pdf', '.docx', '.txt', '.md'); BIG = 10_000_000
class Problem(Exception): pass
def tidy(p):
    """Accepts a path the way people paste it: quoted, with escaped spaces, as a file link, or starting with ~ or %USERPROFILE%."""
    p = p.strip().strip('\u200e\u200f\u202a\u202c').strip()
    if len(p) > 1 and p[0] in '"\'“‘' and p[-1] in '"\'”’': p = p[1:-1].strip()
    if p.lower().startswith('file://'):
        p = unquote(p[7:]); p = p[9:] if p.startswith('localhost') else p
        if re.match(r'/[A-Za-z]:', p): p = p[1:]
    elif os.name != 'nt' and not os.path.exists(os.path.expanduser(p)): p = re.sub(r'\\(.)', r'\1', p)
    return os.path.expandvars(os.path.expanduser(p))
def load(path):
    p = tidy(path)
    if not p: raise Problem('Paste the path to your resume first.')
    if not os.path.isabs(p): raise Problem('Paste the full path, starting from the top folder.')
    kind(p)
    try:
        if os.path.isdir(p): raise Problem('That is a folder. Paste the path to the resume itself.')
        if os.path.getsize(p) > BIG: raise Problem('That file is over 10 MB. Try a smaller one.')
        with open(p, 'rb') as f: return os.path.basename(p), f.read()
    except FileNotFoundError: raise Problem('No file was found there. Check the path, or use Browse.')
    except PermissionError: raise Problem('Your computer didn’t allow Job Hunter to open that file. Use Browse instead.')
    except OSError: raise Problem('That file could not be opened. Use Browse instead.')
def kind(name):
    k = os.path.splitext(name)[1].lower()
    if k not in KINDS: raise Problem('Use a PDF or Word (.docx) file.' + (' Open this one in Word or Pages and save it as PDF.' if k in ('.doc', '.pages', '.rtf', '.odt') else ''))
    return k
def text(k, b):
    """(text, links) for everything except a PDF, which the page reads itself."""
    if k != '.docx': return b.decode('utf-8', 'replace'), []
    W, R = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}', '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
    def xml(z, n):
        if z.getinfo(n).file_size > 20_000_000: raise Problem('That Word file is too large to read.')
        d = z.read(n)
        if b'<!DOCTYPE' in d or b'<!ENTITY' in d: raise Problem('That Word file could not be read. Save it as PDF and try that.')
        return ElementTree.fromstring(d)
    try:
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            names = z.namelist(); lines, links = [], []
            for n in [*sorted(x for x in names if re.match(r'word/header\d*\.xml$', x)), 'word/document.xml', *sorted(x for x in names if re.match(r'word/footer\d*\.xml$', x))]:
                rel = n.replace('word/', 'word/_rels/') + '.rels'; to = {r.get('Id'): r.get('Target') for r in xml(z, rel)} if rel in names else {}
                root = xml(z, n); seen = set()
                for p in root.iter(W + 'p'): # text boxes hold paragraphs inside paragraphs, and may appear twice
                    inner = {id(x) for q in p.iter(W + 'p') if q is not p for x in q.iter()}
                    t = ''.join((e.text or '') if e.tag == W + 't' else '\t' if e.tag == W + 'tab' else '\n' if e.tag in (W + 'br', W + 'cr') else '' for e in p.iter() if id(e) not in inner)
                    if t.strip() and not (inner == set() and t in seen and len(t) > 25): lines.append(t.strip()); seen.add(t)
                for h in root.iter(W + 'hyperlink'):
                    u = to.get(h.get(R + 'id'))
                    if u: links.append(dict(text=''.join(e.text or '' for e in h.iter(W + 't')), url=u))
            return '\n'.join(lines), links
    except (zipfile.BadZipFile, KeyError, ElementTree.ParseError): raise Problem('That Word file could not be read. Save it as PDF and try that.')

STATES = 'AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY PR'.split()
def web(u): u = u.strip().rstrip('.,;)|/'); return u if re.match(r'https?://', u, re.I) else 'https://' + u
def contact(t, links):
    """What can be found for certain, right away."""
    c = {}; urls = [x['url'] for x in links]; top = '\n'.join([l for l in t.splitlines() if l.strip()][:8]); every = t + '\n' + '\n'.join(urls)
    m = re.search(r'[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}', every); c['email'] = m.group(0) if m else ''
    m = re.search(r'(?<![\w/.-])(\+?\d{1,3}[ .-]?)?\(?\d{3}\)?[ .-]?\d{3}[ .-]?\d{4}(?![\w/-])', top) or re.search(r'\+\d[\d ().-]{8,16}\d', top); c['phone'] = m.group(0).strip() if m else ''
    m = re.search(r'(?:https?://)?(?:[a-z]{2,3}\.)?linkedin\.com/in/[\w%-]+', every, re.I); c['linkedin'] = web(m.group(0)) if m else ''
    m = re.search(r'(?:https?://)?(?:www\.)?github\.com/([\w-]+)', every, re.I); c['github'] = 'https://github.com/' + m.group(1) if m else ''
    m = re.search(r'([A-Z][A-Za-z.\' -]{2,30}),[ \t]+(' + '|'.join(STATES) + r')\b(?:[ \t]+(\d{5}))?', top)
    if m: c.update(city=m.group(1).strip(), state=m.group(2), zip=m.group(3) or '')
    first = next((l.strip() for l in t.splitlines() if l.strip()), ''); first = re.split(r'\t|\s{3,}|[|•·]', first)[0].strip()
    if re.fullmatch(r"[^\W\d_][\w.'’-]*(?: [^\W\d_][\w.'’-]*){1,3}", first) and not re.search(r'resume|vitae|curriculum', first, re.I): c['name'] = first.title() if first.isupper() else first
    return {k: v for k, v in c.items() if v}
MONTHS = 'jan feb mar apr may jun jul aug sep oct nov dec'.split()
def month(s):
    """'May 2027', '05/2027' or '2027-05' as (2027, 5). A year or season alone gets its usual month."""
    s = (s or '').lower(); y = re.search(r'\b(19|20)\d\d\b', s)
    if not y: return None
    y = int(y.group(0)); n = next((i + 1 for i, m in enumerate(MONTHS) if re.search(r'\b' + m, s)), None)
    if not n: a = re.search(r'\b(\d{1,2})/(?:\d{1,2}/)?\d{4}|\b\d{4}-(\d{1,2})', s); n = int(a.group(1) or a.group(2)) if a else {'spring': 5, 'summer': 8, 'fall': 12, 'autumn': 12, 'winter': 12}.get(next(iter(re.findall('spring|summer|fall|autumn|winter', s)), ''))
    return (y, n) if n and 1 <= n <= 12 else None
def suggest(education, today=None):
    """Job type and start date that usually fit someone graduating then. Shown as suggestions."""
    d = today or datetime.date.today(); ends = [m for e in education for m in [month(e.get('end'))] if m]
    if not ends: return {}
    y, m = max(ends); left = (y - d.year) * 12 + m - d.month
    if left > 7: s = datetime.date(d.year, 6, 1); s = s if (s - d).days > 45 else datetime.date(d.year + 1, 6, 1); return dict(types=['Internship'], start=s.isoformat())
    if left >= 0: return dict(types=['New grad'], start=datetime.date(y + m // 12, m % 12 + 1, 1).isoformat())
    return dict(types=['New grad', 'Full-time'] if left > -13 else ['Full-time'], start=(d + datetime.timedelta(14)).isoformat())
def plain(s): return re.sub(r'[^a-z0-9]+', ' ', unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower()).strip()
def found(s, whole):
    """Is this really in the resume? Numbers must all be there, and nearly all the words."""
    w = plain(s).split(); have = set(plain(whole).split()); joined = plain(whole).replace(' ', '')
    ok = [x in have or (len(x) > 3 and x in joined) for x in w]
    return bool(w) and all(o for x, o in zip(w, ok) if re.search(r'\d', x)) and sum(ok) >= .9 * len(w)
