"""Turns the confirmed profile into numbered facts. Every resume line has to rest on them. No AI here."""
import datetime, hashlib, json, re, unicodedata
def tidy(x):
    t = ''.join(c for c in unicodedata.normalize('NFC', '' if x is None else str(x)) if c in '\n\t\r' or unicodedata.category(c) not in ('Cc', 'Cf', 'Cs') or c == '\u200d')
    return re.sub(r'^[•●▪◦‣·∙*–—-]\s+', '', re.sub(r'\s+', ' ', t).strip())
def full(L): return [x for x in L or [] if isinstance(x, dict)]
def joined(*a): return ', '.join(x for x in a if x)
def once(L):
    seen, out = set(), []
    for x in map(tidy, L or []):
        if x and x.casefold() not in seen: seen.add(x.casefold()); out.append(x)
    return out
def dates(x): return ' to '.join(d for d in (tidy(x.get('start')), tidy(x.get('end'))) if d)

def make(profile, job, added=(), today=None):
    if profile is None: raise ValueError('Finish your profile first.')
    p, F, o = profile, [], dict(given=bool(profile.get('resume')), education=[], work=[], projects=[], skills=[], extras=[]); add = lambda i, t, of='': F.append(dict(id=i, text=t, of=of)) if t else None
    for n, e in enumerate(full(p.get('education')), 1):
        e = {k: tidy(e.get(k)) for k in 'school degree field start end gpa place'.split()}
        if any(e.values()): o['education'].append(dict(id=f'E{n}', **e)); add(f'E{n}', joined(e['degree'], e['field'], e['school'], dates(e), e['gpa'] and 'GPA ' + e['gpa']))
    for kind, letter, names in (('work', 'W', ('title', 'org')), ('projects', 'P', ('name',))):
        for n, x in enumerate(full(p.get(kind)), 1):
            i = f'{letter}{n}'; points = [dict(id=f'{i}.{k}', text=t) for k, t in enumerate(once(x.get('points')), 1)]; tools = once(x.get('tools')); head = {k: tidy(x.get(k)) for k in names + (('place',) if kind == 'work' else ('link',)) + ('start', 'end')}
            if not (points or tools or any(head[k] for k in names)): continue
            o[kind].append({'id': i, **head, 'main': bool(x.get('main')), 'points': points, **({'tools': tools} if kind == 'projects' else {})}); add(i, joined(*(head[k] for k in names), dates(x)) or 'Untitled')
            if tools: add(i + '.t', 'Tools used: ' + ', '.join(tools), i)
            for q in points: add(q['id'], q['text'], i)
    had = set()
    for n, g in enumerate(full(p.get('skills')), 1):
        items = once(g.get('items')); name = tidy(g.get('group')) or 'Skills'; new = [s for s in items if s.casefold() not in had]; had.update(s.casefold() for s in items)
        if items: o['skills'].append(dict(id=f'S{n}', group=name, items=items))
        if new: add(f'S{n}', f"{name}: {', '.join(new)}")
    for n, t in enumerate(once(p.get('extras')), 1): o['extras'].append(dict(id=f'X{n}', text=t)); add(f'X{n}', t)
    names = {}
    for x in o['work'] + o['projects']: # 'Clerk, Shop' says which job at the shop
        for k in (joined(x['title'], x['org']), x['org']) if 'org' in x else (x['name'],):
            if k: names.setdefault(k.casefold(), x['id'])
    for n, a in enumerate(full(added), 1): add(f'A{n}', tidy(a.get('text')), names.get(tidy(a.get('about')).casefold(), ''))
    now = today or datetime.date.today(); grad = [d for e in o['education'] for d in when(e['end'], now)[-1:]]; student = bool(grad) and max(grad) >= now.year * 12 + now.month - 12 # still studying, or finished within a year
    return dict(facts=F, original=o, student=student, pages=pages(o['work'], job, now), key=hashlib.sha256(json.dumps(['1', o, F], sort_keys=True).encode()).hexdigest()[:20])

# How long it may be
MONTHS = {m: n for n, m in enumerate('jan feb mar apr may jun jul aug sep oct nov dec'.split(), 1)}; SEASONS = dict(winter=1, spring=4, summer=6, fall=9, autumn=9)
DATE = re.compile(r'\b(present|current(?:ly)?|now|ongoing|today)\b|\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.? ?,? ?(\d{4})\b|\b(winter|spring|summer|fall|autumn) ?,? ?(\d{4})\b|\b(\d{1,2})[/.-](\d{4})\b|\b(\d{4})\b', re.I)
def when(t, today):
    """Every date in a text, as months."""
    out = []
    for now, mon, y1, sea, y2, mm, y3, y4 in DATE.findall(t):
        y = int(y1 or y2 or y3 or y4 or today.year); m = today.month if now else MONTHS[mon.lower()] if mon else SEASONS[sea.lower()] if sea else int(mm) if mm else 6
        if 1950 <= y <= today.year + 10 and 1 <= m <= 12: out.append(y * 12 + m)
    return out
def years(work, today):
    """Years of work, counting jobs held at the same time once."""
    end, months = today.year * 12 + today.month, set()
    for x in work:
        d = when(f"{x['start']} | {x['end']}", today)
        if d: months.update(range(d[0], min(d[-1], end) + 1))
    return len(months) / 12
SENIOR = re.compile(r'\b(post-?doc\w*|professor|faculty|lecturer|research (?:scientist|fellow|scholar))\b', re.I); JUNIOR = re.compile(r'\b(intern|internship|co-?op|part[- ]time|undergraduate|student)\b', re.I)
def pages(work, job, today):
    t = tidy(job.get('title'))
    if JUNIOR.search(t) or job.get('type') in ('Internship', 'Co-op', 'Part-time'): return 1
    return 2 if years(work, today) >= 10 or SENIOR.search(t) else 1

# What the AI may see
def marks(contact, keep=()):
    """[(pattern, mark, real words)], the longest and clearest first."""
    c = {k: tidy(v) for k, v in (contact or {}).items()}; n = c.get('name', '').split(); out = []; word = lambda t: r'(?<!\w)' + re.escape(t) + r'(?!\w)'
    if c.get('email'): out.append((re.compile(word(c['email']), re.I), '[EMAIL]', c['email']))
    for k in ('linkedin', 'github', 'website'):
        u = re.sub(r'(?i)^(https?://)?(www\.)?|/+$', '', c.get(k, ''))
        if u: out.append((re.compile(r'(?<![\w-])' + re.escape(u) + r'(?![\w-])', re.I), f'[{k.upper()}]', u))
    d = re.sub(r'\D', '', c.get('phone', ''))
    d = d[1:] if len(d) == 11 and d[0] == '1' else d
    if len(d) >= 7: out.append((re.compile(r'(?<!\d)' + (r'(?:\+?1\D{0,2})?' if len(d) == 10 else '') + r'\D{0,3}'.join(d) + r'(?!\d)'), '[PHONE]', c['phone']))
    if len(c.get('street', '')) > 4: out.append((re.compile(word(c['street']), re.I), '[STREET]', c['street']))
    if len(n) > 1: out.append((re.compile(word(' '.join(n)), re.I), '[FULL NAME]', ' '.join(n)))
    for x, m in ((n[-1] if len(n) > 1 else '', '[NAME]'), (n[0] if n else '', '[FIRST NAME]')):
        ways = '|'.join(re.sub("['’]", "['’]", re.escape(w)) for w in {x, x.upper(), x[:1].upper() + x[1:], x.title()} if w != w.lower() or not re.search('[a-z]', w))
        if len(x) > 1 and x.casefold() not in keep: out.append((re.compile(r'(?<!\w)(?:' + ways + r')(?!\w)(?! \d)'), m, x[:1].upper() + x[1:])) # "May 2027" stays a date
    return out
def hide(text, contact, keep=()):
    for p, m, _ in marks(contact, keep): text = p.sub(lambda _: m, text)
    return re.sub(r'(?i)(?<!\S)[^\s@<>()]{1,64}@[a-z0-9-]{1,63}(?:\.[a-z0-9-]{1,63})+', '', text) # any other address is contact detail too
def show(text, contact):
    for _, m, real in marks(contact): text = text.replace(m, real)
    return re.sub(r' ?\[(?:EMAIL|LINKEDIN|GITHUB|WEBSITE|PHONE|STREET|FULL NAME|FIRST NAME|NAME)\]', '', text) # a mark never reaches a resume
def known(start): o = start['original']; return {i.casefold() for g in o['skills'] for i in g['items']} | {t.casefold() for x in o['projects'] for t in x['tools']} # someone named Julia may also know Julia
def tell(start, contact):
    keep = known(start)
    return '\n'.join(f"[{f['id']}{', for ' + f['of'] if f['id'][0] == 'A' and f['of'] else ''}] {hide(f['text'], contact, keep)}" for f in start['facts'])
