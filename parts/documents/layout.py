"""6.1 One description of the page, as simple blocks, so the PDF and the Word file always say the same.
Blocks: ('name', text), ('contact', [(text, link)]), ('head', text), ('row', runs, right), ('para', runs), ('bullet', runs), ('gap',). A run is (text, bold, link)."""
import html as H, re
# The page is US letter. size and gap are in points, line is a multiple of size. The last one is the smallest text that is still easy to read.
LEVELS = [dict(size=11, line=1.4, gap=10), dict(size=11, line=1.25, gap=7), dict(size=10.5, line=1.25, gap=6), dict(size=10, line=1.22, gap=5)]
EDGE = dict(side=.7, top=.6, bottom=.6) # inches
FONT = 'Georgia'
TITLES = dict(summary='Summary', education='Education', work='Experience', projects='Projects', skills='Skills', extras='Additional')

def clean(t): return re.sub(r'\s+', ' ', re.sub(r'[^\t\n\r\x20-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]', '', str(t or ''))).strip() # only what a Word file may hold
def joined(*a): return ', '.join(x for x in map(clean, a) if x)
def link(u):
    u = clean(u)
    if re.match(r'(?i)https?://[^\s]+$', u): return u
    return 'https://' + u if re.match(r'(?i)[a-z0-9-]+(\.[a-z0-9-]+)+([/?#][^\s]*)?$', u) else None
def short(u): return re.sub(r'(?i)^(https?://)?(www\.)?|/+$', '', clean(u))
def top(c):
    e = clean(c.get('email')); L = [(joined(c.get('city'), c.get('state')), None), (clean(c.get('phone')), None), (e, 'mailto:' + e if re.match(r'[^\s@?&]+@[^\s@?&]+$', e) else None)] + [(short(c.get(k)), link(c.get(k))) for k in ('linkedin', 'github', 'website')]
    return [('name', clean(c.get('name'))), ('contact', [x for x in L if x[0]])]
def resume(c, r):
    B = top(c); B[1:1] = [('tag', clean(r.get('headline')))] if clean(r.get('headline')) else []; dates = lambda x: ' – '.join(x for x in (clean(x.get('start')), clean(x.get('end'))) if x); 
    def runs(p, b): # the words that should catch the eye
        p, b = clean(p), clean(b); i = p.find(b) if b else -1; return [(p, False, None)] if i < 0 else [(t, t is b, None) for t in (p[:i], b, p[i + len(b):]) if t]
    points = lambda x: [('bullet', runs(p, (x.get('bold') or [])[n:n + 1] and x['bold'][n])) for n, p in enumerate(x.get('points') or []) if clean(p)]
    def entry(x, a, b, url=None): return [('row', [(a, True, url)] + ([((', ' if a else '') + b, False, None)] if b else []), dates(x))]
    def draw(k):
        if k == 'summary': return [('para', [(clean(r['summary']), False, None)])] if clean(r['summary']) else []
        if k == 'skills': return [('para', ([] if len(r[k]) == 1 and clean(g['group']) == 'Skills' else [(clean(g['group']) + ': ', True, None)]) + [(joined(*g['items']), False, None)]) for g in r[k] if joined(*g['items'])]
        if k == 'extras': return [('bullet', [(clean(x), False, None)]) for x in r[k] if clean(x)]
        out = []
        for x in r[k]:
            if k == 'education': d = joined(x.get('degree'), x.get('field'), x.get('gpa') and 'GPA ' + clean(x['gpa'])); out += entry(x, clean(x.get('school')), clean(x.get('place'))) + ([('para', [(d, False, None)])] if d else [])
            elif k == 'work': out += entry(x, clean(x.get('title') or x.get('org')), joined(x.get('title') and x.get('org'), x.get('place'))) + points(x)
            else: out += entry(x, clean(x.get('name')), joined(*(x.get('tools') or [])), link(x.get('link'))) + ([('para', [(clean(x['about']), False, None)])] if clean(x.get('about')) else []) + points(x)
        return out
    own = {x['key']: x for x in r.get('sections') or []}
    for k in r['order']:
        b = draw(k) if k in TITLES else points(own[k]) if k in own else []; t = clean(own[k]['title']) if k in own else clean((r.get('titles') or {}).get(k)) or TITLES.get(k, '')
        if b: B += [('head', t.upper())] + b
    return B
def text(b):
    if b[0] in ('name', 'head', 'tag'): return b[1]
    if b[0] == 'contact': return '  |  '.join(t for t, _ in b[1])
    return '' if b[0] == 'gap' else ''.join(t for t, _, _ in b[1]) + ('\t' + b[2] if b[0] == 'row' and b[2] else '')
def html(B, level=0, title='Resume'):
    s = LEVELS[level]; E = H.escape; a = lambda t, u: f'<a href="{E(u)}">{E(t)}</a>' if u else E(t); runs = lambda R: ''.join(f'<b>{a(t, u)}</b>' if b else a(t, u) for t, b, u in R); out, ul = [], False
    for b in B:
        if ul and b[0] != 'bullet': out.append('</ul>'); ul = False
        if b[0] == 'bullet':
            if not ul: out.append('<ul>'); ul = True
            out.append(f'<li>{runs(b[1])}</li>')
        elif b[0] == 'name': out.append(f'<h1>{E(b[1])}</h1>')
        elif b[0] == 'tag': out.append(f'<p class=t>{E(b[1])}</p>')
        elif b[0] == 'contact': out.append(f'<p class=c>{"&nbsp; | &nbsp;".join(a(*x) for x in b[1])}</p>')
        elif b[0] == 'head': out.append(f'<h2>{E(b[1])}</h2>')
        elif b[0] == 'row': out.append(f'<p class=r><span>{runs(b[1])}</span><span>{E(b[2])}</span></p>')
        elif b[0] == 'para': out.append(f'<p>{runs(b[1])}</p>')
        elif b[0] == 'gap': out.append('<p class=g></p>')
        else: raise ValueError(b[0])
    z, l, g = s['size'], s['size'] * s['line'], s['gap']
    css = f'@page{{size:8.5in 11in;margin:{EDGE["top"]}in {EDGE["side"]}in {EDGE["bottom"]}in}}body{{margin:0;font:{z}pt/{l:.2f}pt {FONT},"Times New Roman",serif;color:#000;overflow-wrap:anywhere}}h1{{font-size:{z * 1.8:.1f}pt;line-height:{z * 2.2:.1f}pt;text-align:center;margin:0}}h2{{font-size:{z}pt;letter-spacing:.06em;margin:{g}pt 0 {g * .3:.1f}pt;border-bottom:.75pt solid #777;break-after:avoid}}p{{margin:0}}a{{color:inherit;text-decoration:none}}.t{{text-align:center;font-weight:bold;margin:{g * .15:.1f}pt 0 {g * .3:.1f}pt}}.c{{text-align:center;font-size:{z - 1}pt}}.r{{display:flex;justify-content:space-between;gap:12pt;margin-top:{g * .35:.1f}pt;break-after:avoid}}.r span+span{{flex:none}}h2+.r{{margin-top:0}}ul{{margin:0;padding-left:14pt}}.g{{height:{l:.2f}pt}}'
    return f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'"><title>{E(clean(title))}</title><style>{css}</style></head><body>' + ''.join(out) + ('</ul>' if ul else '') + '</body></html>'
def filename(c, what, ext):
    n = clean(re.sub(r'[\\/:*?"<>|\x00-\x1f\x7f]', ' ', str(c.get('name') or ''))).strip('. ')[:70].strip('. '); return f'{n} {what}.{ext}'.strip()
