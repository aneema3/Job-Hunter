"""Decides on this computer, without AI, which jobs could fit: the role, the level, the place, the date, and sponsorship."""
import datetime, re, time
SAME = [(r'full[ -]?stack', 'fullstack'), (r'front[ -]?end', 'frontend'), (r'back[ -]?end', 'backend'), (r'\bswe\b|\bsde\b', 'software engineer'), (r'\bml\b', 'machine learning'), (r'artificial intelligence|\bgen ?ai\b|\bllms?\b', 'ai'), (r'\bqa\b', 'quality assurance'), (r'\bsdet\b', 'software quality assurance engineer'), (r'\bhr\b', 'human resources'), (r'\brn\b', 'registered nurse'), (r'\bpm\b', 'product manager'), (r'\bsre\b', 'site reliability engineer'), (r'\bux/ui\b|\bui/ux\b', 'ux ui'), (r'user experience', 'ux'), (r'user interface', 'ui'), (r'\bit\b', 'it'), (r'e-commerce', 'ecommerce'), (r'\bfp&a\b', 'fpa'), (r'co-?op\b', 'intern'), (r'internship', 'intern'), (r'\bcustomer service\b', 'customer support'), (r'\bdev ?ops\b', 'devops'), (r'development engineer', 'engineer')]
KIND = {**dict.fromkeys('engineer engineering developer programmer development'.split(), 'engineer'), **dict.fromkeys('designer design'.split(), 'design'), **dict.fromkeys('analyst analytics analysis'.split(), 'analyst'), **dict.fromkeys('marketer marketing'.split(), 'marketing'), **dict.fromkeys('accountant accounting'.split(), 'accounting'), **dict.fromkeys('scientist science'.split(), 'scientist'), **dict.fromkeys('researcher research'.split(), 'research'), **dict.fromkeys('teacher teaching'.split(), 'teacher'), **dict.fromkeys('technician tech'.split(), 'technician'), **dict.fromkeys('recruiter recruiting recruitment'.split(), 'recruiter'), **dict.fromkeys('writer writing'.split(), 'writer')}
LOOSE = set('engineer specialist associate coordinator assistant representative manager analyst consultant technician administrator'.split()); SKIP = set('and of the for in a to or'.split())
def words(s):
    s = s.lower().replace('’', "'")
    for a, b in SAME: s = re.sub(a, b, s)
    return [KIND.get(w, w[:-1] if len(w) > 4 and w.endswith('s') and not w.endswith(('ss', 'sales')) else w) for w in re.findall(r"[a-z0-9+#.]*[a-z0-9+#]", s) if w not in SKIP]
OTHER = {'engineer', 'scientist', 'technician', 'consultant', 'administrator', 'design', 'representative'} # a different job, when the role is known by one word only
def role(title, roles):
    """2 when the title says the whole role, 1 when it says the part that matters, 0 when it is something else."""
    t = set(words(re.sub(r'(?i)financial services|fintech', ' ', title))); best = 0
    for r in roles:
        w = words(r); core = [x for x in w if x not in LOOSE]
        if t & {'manager', 'executive'} - set(w) or len(core) < 2 and t & OTHER - set(w): continue
        if w and all(x in t for x in w): return 2
        if core and all(x in t for x in core) and (len(core) > 1 or t & LOOSE or core[0] not in ('software', 'data', 'product', 'business', 'it', 'project', 'program', 'research', 'sale', 'sales', 'medical', 'design')): best = 1
    return best
HIGH = re.compile(r"\b(senior|sr|staff|principal|lead|leader|director|head of|vp|vice president|chief|distinguished|expert|architect|fellow|president|partner|supervisor|ii|iii|iv|[2-9]|l[3-9]|e[4-9])\b\.?", re.I)
INTERN = re.compile(r"\b(intern|interns|internship|co-?op|summer analyst|summer associate|apprentice|apprenticeship|working student|externship)\b", re.I); PART = re.compile(r'part[- ]?time|\bper diem\b|\bprn\b', re.I); NEW = re.compile(r'new[- ]?grad|early[- ]career|entry[- ]level|university grad|graduate program|campus|recent grad|\bjunior\b|\bassociate\b|\bi\b', re.I)
def limit(profile, search, today=None):
    """The most years of experience a posting may ask for."""
    d = today or datetime.date.today(); ys = [int(m) for e in profile.get('education') or [] for m in re.findall(r'\b(?:19|20)\d\d\b', e.get('end') or '')]; since = max(0, d.year - max(ys)) if ys else 0
    return since + 2 if 'Full-time' in search['types'] or since else 2
def level(j, search, cap, degree=''):
    """True when the job is the wanted type and not too senior."""
    t, k, want = j['title'], f"{j['title']} {j['type']}", set(search['types']); intern = bool(INTERN.search(k))
    if re.search(r'\bph\.?\s?d\b|doctoral|postdoc', t, re.I) and not re.search(r'ph\.?\s?d|doctor', degree, re.I): return False
    if re.search(r'\bmba\b', t, re.I) and not re.search(r'mba|business administration', degree, re.I): return False
    if intern: return bool(want & {'Internship', 'Co-op'}) and season(t, search.get('start'))
    if PART.search(k): return 'Part-time' in want
    if not want & {'New grad', 'Full-time'}: return False
    if any(HIGH.search(r) for r in search['roles']): return True
    m = HIGH.search(t); return not m or cap >= 5 or bool(cap >= 3 and re.fullmatch(r'ii|2', m.group(1), re.I))
def season(title, start):
    """False for an internship that ends before the person can start."""
    m = re.search(r'\b(spring|summer|fall|autumn|winter)\b\D{0,12}(20\d\d)|(20\d\d)\D{0,12}\b(spring|summer|fall|autumn|winter)\b', title, re.I)
    if not m or not start: return True
    y, s = int(m.group(2) or m.group(3)), (m.group(1) or m.group(4)).lower(); return (y, dict(spring=5, summer=8, fall=12, autumn=12, winter=3)[s]) >= (int(start[:4]), int(start[5:7]))
STATES = dict(zip('AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY'.split(), 'alabama,alaska,arizona,arkansas,california,colorado,connecticut,delaware,district of columbia,florida,georgia,hawaii,idaho,illinois,indiana,iowa,kansas,kentucky,louisiana,maine,maryland,massachusetts,michigan,minnesota,mississippi,missouri,montana,nebraska,nevada,new hampshire,new jersey,new mexico,new york,north carolina,north dakota,ohio,oklahoma,oregon,pennsylvania,rhode island,south carolina,south dakota,tennessee,texas,utah,vermont,virginia,washington,west virginia,wisconsin,wyoming'.split(',')))
METRO = [('CA', 'san francisco,bay area,sf,oakland,berkeley,san jose,palo alto,mountain view,sunnyvale,santa clara,menlo park,redwood city,san mateo,cupertino,south san francisco,foster city,fremont,milpitas,burlingame,san carlos,san bruno,los gatos,pleasanton,emeryville,hayward,alameda,san ramon,walnut creek,campbell,silicon valley,stanford'), ('NY NJ', 'new york,nyc,new york city,brooklyn,manhattan,queens,bronx,long island city,jersey city,hoboken,newark,staten island'), ('IL', 'chicago,evanston,oak brook,schaumburg,naperville,rosemont,deerfield,skokie'), ('AZ', 'phoenix,tempe,scottsdale,chandler,mesa,gilbert,glendale,peoria'), ('CA', 'los angeles,santa monica,culver city,burbank,pasadena,long beach,el segundo,hawthorne,glendale,torrance,venice,west hollywood,beverly hills,inglewood,playa vista'), ('CA', 'irvine,costa mesa,anaheim,santa ana,newport beach,orange county'), ('CA', 'san diego,la jolla,carlsbad'), ('WA', 'seattle,bellevue,redmond,kirkland,bothell,renton,everett,tacoma'), ('MA', 'boston,cambridge,somerville,waltham,burlington,watertown,lexington,quincy,newton,needham,woburn'), ('TX', 'austin,round rock,cedar park'), ('TX', 'dallas,fort worth,plano,irving,frisco,richardson,arlington,dfw,addison'), ('TX', 'houston,the woodlands,sugar land,katy'), ('CO', 'denver,boulder,broomfield,aurora,golden,englewood,centennial,westminster,louisville,longmont'), ('GA', 'atlanta,alpharetta,marietta,sandy springs,duluth'), ('DC VA MD', 'washington,arlington,alexandria,mclean,tysons,reston,herndon,bethesda,rockville,silver spring,fairfax,chantilly,gaithersburg'), ('PA NJ', 'philadelphia,king of prussia,conshohocken,camden,malvern'), ('FL', 'miami,fort lauderdale,boca raton,coral gables,doral'), ('FL', 'tampa,st. petersburg,clearwater'), ('FL', 'orlando,lake mary'), ('MN', 'minneapolis,st. paul,saint paul,bloomington,eden prairie,minnetonka'), ('MI', 'detroit,ann arbor,dearborn,troy,southfield,auburn hills,warren'), ('NC', 'raleigh,durham,chapel hill,cary,morrisville,research triangle park,rtp'), ('NC', 'charlotte'), ('OR', 'portland,beaverton,hillsboro'), ('UT', 'salt lake city,lehi,provo,draper,sandy,south jordan,american fork'), ('PA', 'pittsburgh'), ('TN', 'nashville,franklin,brentwood'), ('OH', 'columbus,dublin,new albany'), ('OH', 'cleveland,beachwood,independence'), ('OH KY', 'cincinnati,mason'), ('MO KS', 'kansas city,overland park,olathe'), ('MO', 'st. louis,saint louis,clayton,chesterfield'), ('MD', 'baltimore,columbia,towson'), ('IN', 'indianapolis,carmel,fishers')]
ABROAD = re.compile(r'\b(canada|united kingdom|england|u\.?k\.?|india|germany|france|ireland|spain|mexico|brazil|singapore|japan|china|australia|poland|netherlands|israel|philippines|emea|apac|latam|europe|european|korea|taiwan|italy|sweden|switzerland|portugal|argentina|colombia|romania|ontario|british columbia|toronto|vancouver, bc|montreal|london|bangalore|bengaluru|hyderabad|dublin, ireland|paris|berlin|munich|sydney|tokyo|costa rica|malaysia|vietnam|thailand|turkey|ukraine|serbia|hungary|czech|austria|belgium|denmark|norway|finland|greece|new zealand|south africa|nigeria|kenya|egypt|uae|dubai|saudi)\b', re.I)
TWINS = set('dublin cambridge lexington troy peoria newton columbia sandy burlington orange aurora mason warren franklin duluth glendale arlington clayton camden venice lexington melbourne naperville'.split()) # also elsewhere, so the name alone isn't enough
def states(p):
    s = _states(p)
    if s or ABROAD.search(p): return s
    return {a.split()[0] for a, m in METRO for c in m.split(',') if c not in TWINS and re.search(r'(?<!\w)' + re.escape(c) + r'(?!\w)', p, re.I)}
def _states(p): return {s for s, n in STATES.items() if re.search(r'(?:^|[,\s(/-])' + s + r'(?:$|[,\s)/;-])', p) or re.search(r'(?<!lake )\b' + n + r'\b(?!,? (?:city|d\.?c))', p, re.I)}
def usa(p): return bool(re.search(r'\bunited states\b|\bu\.?s\.?a?\b|\bamericas?\b|north america', p, re.I))
def place(places, remote, cities, title=''):
    """True, False, or None when the posting doesn't really say."""
    known = [p for p in places if p and not re.fullmatch(r'(?i)(remote|hybrid|multiple locations|various|flexible.*|in[- ]office|on[- ]?site)', p.strip())]
    if not known and not remote: known = [title] if states(title) else []
    if known and all(re.fullmatch(r'(?i)\s*(the )?(united states( of america)?|usa?|u\.s\.a?\.?)\s*', p) for p in known) and any(states(c) or usa(c) for c in cities): return True # somewhere in the US, and it doesn't say where
    for c in cities:
        q = re.sub(r'\s+', ' ', c.lower()).strip()
        if re.fullmatch(r'remote.*|anywhere.*|work from home', q):
            if remote and (not known or any(usa(p) or states(p) or re.search('anywhere|worldwide', p, re.I) or not ABROAD.search(p) for p in known)): return True
            continue
        if re.fullmatch(r'(the )?(united states|usa?|u\.s\.a?\.?)', q):
            if any(usa(p) or states(p) for p in known) or remote and not known: return True
            continue
        whole = next((s for s, n in STATES.items() if q in (s.lower(), n) and q != 'new york' and q != 'washington'), None)
        if whole:
            if any(whole in states(p) for p in known): return True
            continue
        city, _, st = q.partition(','); st = st.strip().upper(); st = next((s for s, n in STATES.items() if st in (s, n.upper())), st[:2] if st[:2] in STATES else '')
        area = [(a.split(), m.split(',')) for a, m in METRO if city in m.split(',') and (not st or st in a.split())] or [([st] if st else [], [city])]
        for ok, names in area:
            for p in known:
                has = states(p) # 'Oakland, CA' must not match an Oakland in another state or country
                if any(re.search(r'(?<![\w])' + re.escape(n) + r'(?![\w])', p, re.I) for n in names if has or n not in TWINS or n == city != 'dublin') and (not has or not ok or has & set(ok)) and (_states(p) or not ABROAD.search(p)): return True
    return False if any(states(p) or usa(p) or ABROAD.search(p) or ',' in p for p in known) or remote and not known else None
NO_VISA = re.compile(r"(\bnot(?! only)|unable to|cannot|can't|won't|don't|no longer)[^.\n]{0,60}(sponsor|provide (visa|immigration))|without[^.\n]{0,50}sponsorship|sponsorship[^.\n]{0,30}(not (available|offered|provided)|unavailable)|no (visa )?sponsorship|must be (a |an )?(u\.?s\.?|united states) (citizen|person)|(u\.?s\.?|united states) citizenship (is )?required|active (secret|top secret|ts/sci|security) clearance", re.I)
def visa(text): m = NO_VISA.search(text or ''); return not m
def years(text):
    """The least experience a posting asks for, or 0 when it doesn't say."""
    n = [int(m.group(1)) for m in re.finditer(r'(?<![\d$.,-])(\d{1,2})\s*(?:\+|plus|or more|-\s*\d{1,2}|–\s*\d{1,2}|to \d{1,2})?\s*(?:years|yrs)\b[^.\n]{0,60}(?:experience|exp\b|working|building|in )', text or '', re.I)]; n = [x for x in n if 0 < x < 21]
    return min(n) if n else 0
def fresh(j, days): return j['posted'] is None or time.time() - j['posted'] < days * 86400 + 43200
def key(j): return ' '.join(words(j['company']))[:40] + '|' + ' '.join(words(re.sub(r'\([^)]*\)', '', j['title'])))
