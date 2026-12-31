// Decides which of the person's own answers belongs to a question. It never guesses: when it isn't sure, the question stays empty.
const Answers = (() => {
  const { norm } = Fields, own = (o, k) => o && typeof o === 'object' && !Array.isArray(o) && Object.hasOwn(o, k) ? o[k] : undefined, str = v => typeof v === 'string' ? v.trim() : '', one = L => L.length === 1 ? L[0] : -1;
  const where = (T, test) => T.map((t, i) => test(t) ? i : -1).filter(i => i >= 0), bare = s => s.replace(/\((?![^)]*without)[^)]*\)/g, ' ').replace(/\s+/g, ' ').replace(/ ([?.!,:])/g, '$1').trim();
  const text = s => norm(String(s).replace(/\bU\.\s?S\.?(\s?A\.?)?(?=\W|$)/g, 'United States').replace(/\bUSA?\b/g, 'United States').replace(/([a-z])(Status)\b/g, '$1 $2'));
  const STATES = Object.fromEntries('AL Alabama,AK Alaska,AZ Arizona,AR Arkansas,CA California,CO Colorado,CT Connecticut,DE Delaware,DC District of Columbia,FL Florida,GA Georgia,HI Hawaii,ID Idaho,IL Illinois,IN Indiana,IA Iowa,KS Kansas,KY Kentucky,LA Louisiana,ME Maine,MD Maryland,MA Massachusetts,MI Michigan,MN Minnesota,MS Mississippi,MO Missouri,MT Montana,NE Nebraska,NV Nevada,NH New Hampshire,NJ New Jersey,NM New Mexico,NY New York,NC North Carolina,ND North Dakota,OH Ohio,OK Oklahoma,OR Oregon,PA Pennsylvania,PR Puerto Rico,RI Rhode Island,SC South Carolina,SD South Dakota,TN Tennessee,TX Texas,UT Utah,VT Vermont,VA Virginia,WA Washington,WV West Virginia,WI Wisconsin,WY Wyoming'.split(',').map(x => [x.slice(0, 2), x.slice(3)]));
  const MONTHS = 'january february march april may june july august september october november december'.split(' '), cap = s => s[0].toUpperCase() + s.slice(1);
  const LAND = /\b(canada|mexico|united kingdom|uk|great britain|england|scotland|wales|ireland|germany|france|spain|portugal|italy|netherlands|belgium|luxembourg|switzerland|austria|poland|sweden|norway|denmark|finland|iceland|estonia|latvia|lithuania|czech republic|czechia|slovakia|romania|bulgaria|serbia|croatia|hungary|greece|turkey|israel|qatar|united arab emirates|uae|dubai|saudi arabia|egypt|morocco|nigeria|kenya|ghana|south africa|india|pakistan|bangladesh|sri lanka|nepal|china|hong kong|taiwan|japan|korea|singapore|malaysia|indonesia|philippines|thailand|vietnam|australia|new zealand|brazil|argentina|chile|colombia|peru|costa rica|uruguay|europe|european union|eu|eea|emea|apac|latam|asia|africa|iran|cuba|syria|russia|ukraine|belarus)\b/g, ABROAD = /\b(london|toronto|vancouver|montreal|bengaluru|bangalore|hyderabad|berlin|munich|paris|amsterdam|dublin|madrid|barcelona|lisbon|stockholm|zurich|tel aviv|tokyo|seoul|sydney|melbourne|s[aã]o paulo|warsaw)\b/;
  const lands = s => [...new Set(text(s).replace(/new mexico|new england/g, '').match(LAND) || [])], far = (p, home) => { const L = lands(p); return L.length ? L.some(x => x !== home) : ABROAD.test(text(p)); };

  // Questions only the person can answer. If one of these can't be matched for certain, nothing else is tried.
  const SENSITIVE = /\bgender|pronouns?\b|\bsex\b|sexual|transgender|lgbt|\brace\b|racial|ethnic|hispanic|latin[aox]|veteran|military|armed forces|disabilit|citizen|national(ity|s)\b|immigra|\bvisa|sponsor|authori[sz]|right to work|eligib\w+ to work|legally|work permit|permanent resid|refugee|export control/;
  const sensitive = label => SENSITIVE.test(text(label));
  const TOLD = /\b(answer|select|choose|respond|enter|type|check|put|mark|say)\s*["']?(yes|no)\b|\b(yes|no)["']? if\b/, IF = /\bif (you|yes|no|so|other|not|applicable|["'])/; // told how to answer, or only for some people
  const DECLINE = /\b(decline|prefer not|rather not|choose not|(do not|don't) (wish|want)|not (to )?(disclose|say|answer|state|specify))\b/, declines = T => one(where(T, t => DECLINE.test(t) && !/^(yes|no)\b/.test(t)));
  const options = fn => ({ any: L => fn(L.map(o => bare(text(o)))) }), word = v => ({ any: L => one(where(L.map(o => norm(o)), t => t === v.toLowerCase() || t.startsWith(v.toLowerCase() + ','))) });

  function work(full, f, d) {
    const said = k => ['Yes', 'No'].includes(own(d.answers, k)) ? own(d.answers, k) : '', b = bare(full), S = b.split(/(?<=[.?!])\s+/).filter(s => s.endsWith('?')), ask = S.length === 1 ? S[0] : S.length ? '' : b; if (!ask || TOLD.test(full) || IF.test(ask)) return null;
    if (/\b(not|unable|cannot|can't|don't|won't|aren't|isn't|haven't|never|no longer|unless|except|neither|ignore|agree)\b/.test(ask)) return null; // turned around: too easy to get wrong
    if (/\b(have you|did you|were you|had you|has|needed|dependents?|child(ren)?|employees|relocat\w*|housing|travel|visit|attend|interview|conference|offsite|lift|weekends?|18|age|(next|within) .*\d|indefinite\w*|entire|duration|throughout|until|(north|south|latin|central) america)\b|\band (able|willing|available|do you|are you|can)\b/.test(ask)) return null; // about the past, a limit, somebody else, or two questions in one
    if (/\b(is|are|was|does|do|has|have|will|can) your (?!(current |present )?(work|employment|visa|immigration|authoriz|legal|status|right))/.test(full)) return null; // about someone else
    if (/\b(citizen\w*|national(s|ity)?|permanent|resident|export\w*|refugee|clearance|revoked|expir\w+|proof|spouse|family|partner|experience|willing|open to|explain|describe|list|previous|selected|eligible for|optional practical|current employer|drive|access)\b|^\W*((in|for|from|of|to) )?(which|what|how|whose|where|why|when)\b/.test(ask)) return null;
    // the answers are about the country the job is in
    const named = lands(ask), us = /united states|\bamerica\b/.test(ask), here = [].concat(d.job.places || []).filter(p => typeof p === 'string'), away = here.some(p => far(p, d.home));
    if (named.some(x => x !== d.home) || us && d.home !== 'united states' || !us && !named.length && (d.nojob || away || !d.home && here.length || d.home && d.home !== 'united states' && !here.some(p => lands(p).includes(d.home)))) return null;
    const kind = /\b(opt|cpt|ead|h-?1b|f-?1|j-?1|tn|green card)\b/.test(ask), a = said('authorized'), s = said('sponsorship'), later = /\b(future|ever|at any (point|time)|will you|would you|eventually)\b/.test(full);
    const asksNeed = ask.search(/\b(require|need|seek)\w*\b.*(sponsor|\bvisa\b|immigration|work authori[sz]ation|work permit)/), asksMay = ask.search(/\b(authori[sz]ed|authori[sz]ation|eligible|right|permitted|allowed)\b.{0,30}\bwork\b/), needs = asksNeed >= 0 && !/\bor (are|do) you\b/.test(ask), may = /\b(authori[sz]ed|authori[sz]ation|eligible|right|permitted|allowed)\b.{0,30}\bwork\b/.test(ask) && /legal|lawful|authori[sz]|right to work|country|united states/.test(ask) && !/\bwork\w* (with|on|night|weekend|overtime|remote)/.test(ask), list = /^(united states )?work authori[sz]ation( status)?:?$/.test(ask);
    const abroad = T => { const L = new Set(T.flatMap(lands)); return L.size === 1 && !L.has(d.home) && !T.some(t => t.includes(d.home)); }, home = (T, i) => i >= 0 && lands(T[i]).some(x => x !== d.home) ? -1 : i; // choices about another country say something the person never did
    const verdict = t => { // what choosing this would say
      const yes = /^yes\b/.test(t), no = /^no\b/.test(t), free = /without.{0,40}(sponsor|visa|immigration)|(\bnot|don't|won't|no longer) (\w+ ){0,4}(need|requir)\w*\b.{0,40}(sponsor|visa|immigration)/.test(t), must = !free && /(need|requir)\w*\b.{0,60}(sponsor|visa|immigration|renewal)/.test(t);
      return { yes, no, free, must, later: /future|will/.test(t), barred: /\b(not|no)\b.{0,25}(authori[sz]ed|eligible|permitted|right)/.test(t), limited: /\b(only|present employer|current employer|unknown|unsure|not sure|permit|nationality|citizen|permanent(ly)?)\b/.test(t), may: /(authori[sz]ed|eligible|right|permitted)\b.*\bwork/.test(t) };
    };
    if (needs && (!may || asksNeed < asksMay)) {
      if (!s || /without/.test(ask) || s === 'Yes' && (!later || kind)) return null; if (/^(text|tel)$/.test(f.kind)) return { any: [s] };
      return options(T => { if (abroad(T)) return -1; const V = T.map(verdict); if (V.some(v => v.yes && v.free || v.no && v.must)) return -1; return home(T, one(where(V, v => s === 'Yes' ? v.must || v.yes : v.free || v.no))); });
    }
    if (!a || kind || asksNeed >= 0 || !(may || list)) return null;
    if (/without|any employer/.test(ask) && !(a === 'No' || s === 'No')) return null; if (/^(text|tel)$/.test(f.kind)) return list ? null : { any: [a] };
    return options(T => {
      if (abroad(T)) return -1; const V = T.map(verdict), plain = T.every(t => /^(yes|no)$/.test(t)); if (list && plain) return -1; if (a === 'No') return one(where(V, v => !v.must && (v.no || v.barred)));
      const must = where(V, v => v.must); if (must.length && s !== 'No') return s === 'Yes' && must.length === 1 && V[must[0]].later ? must[0] : -1; return home(T, one(where(V, v => !v.must && !v.barred && !v.limited && !v.no && (v.yes || v.may))));
    });
  }
  const RACES = { 'American Indian or Alaska Native': /^(american indian|native american|indigenous|alaskan? native)(?!.*pacific)/, Asian: /^asian\b(?! -)/, 'Black or African American': /^(black|african american)\b(?! -)/, 'Hispanic or Latino': /^(hispanic|latin[aox]\b|latine\b)/, 'Native Hawaiian or Pacific Islander': /^(native hawaiian|hawaiian|pacific islander)/, White: /^(white|caucasian)\b(?! -)/ };
  const PN = 'Prefer not to say', WHO = { she: 'she', her: 'she', hers: 'she', he: 'he', him: 'he', his: 'he', they: 'they', them: 'they', their: 'they', theirs: 'they' };
  function personal(full, f, d) {
    const A = k => own(d.answers, k), typed = /^(text|tel)$/.test(f.kind), short = /^(what is your |your )?(gender( identity)?|race|ethnicity|race ?(\/|and|or|&) ?ethnicity)[?:]?$/.test(full); if (IF.test(full) || TOLD.test(full) || full.length > 400 || /\b(gender|race|ethnicity|pronouns|disability|veteran) (or \w+ )?of (?!race|gender)|\b(emergency|contact|child|manager|partner|roommate|customers?|clients?|communit\w+|students?|patients?|(?<!our )teams?|prefer to|requires?|do you (want|like)|or do you)\b/.test(full)) return null;
    if (/\b(experience|worked|working|support\w*|serving|comfortable|passion\w*|commit\w*|train\w*|program|why|explain|famil\w+|anyone|spouse|household|relatives?|accommodat\w*|benefits?|insurance|studies|course|research|condition of|affect your work)\b/.test(full)) return null;
    if (/\bpronouns?\b/.test(full)) {
      const p = str(A('pronouns')); if (!p || /\bname\b/.test(full)) return null; if (typed) return { any: [p] };
      const key = t => { const w = t.match(/[\p{L}]+/gu) || [], k = w.map(x => WHO[x]); return k.length && k.every(Boolean) ? [...new Set(k)].join('/') : w.join('/'); }, k = key(norm(p)); return options(T => DECLINE.test(norm(p)) ? declines(T) : one(where(T, t => key(t) === k)));
    }
    if (/transgender|sexual|lgbt|\bsex\b|assigned|orientation/.test(full)) return null;
    if (/\bgender\b/.test(full)) {
      const g = A('gender'), M = { Woman: /^(woman|female)\b/, Man: /^(man|male)\b/, 'Non-binary': /\bnon ?-? ?binary\b/ }; if (g === PN) return typed ? null : options(declines); if (typeof g !== 'string' || !Object.hasOwn(M, g)) return null; if (typed) return short ? { any: [g] } : null;
      return options(T => one(where(T, t => M[g].test(t) && !/\b(trans|cis)/.test(t) && !(/\b(wo|fe)?male\b|\b(wo)?man\b/.test(t) && g === 'Non-binary'))));
    }
    if (/\b(race|racial|ethnicity|ethnicities|ethnic|hispanic|latin[aox])\b/.test(full)) {
      const R = Array.isArray(A('race')) ? [...new Set(A('race'))] : []; if (!R.length) return null; if (R.length === 1 && R[0] === PN) return typed ? null : options(declines); if (!R.every(r => typeof r === 'string' && Object.hasOwn(RACES, r))) return null;
      if (typed) return short ? { any: [R.join(', ')] } : null; if (/^are you .*(hispanic|latin)/.test(full)) return R.includes('Hispanic or Latino') ? word('Yes') : null; // not chosen doesn't mean no
      const clean = L => L.map(o => bare(text(o)).split(':')[0]), hit = (T, r) => T.some(t => /\b(british|irish|english|welsh|scottish)\b/.test(t)) || r === 'Asian' && T.some(t => /\b(east|south|southeast|central) ?asian/.test(t)) ? -1 : one(where(T, t => RACES[r].test(t)));
      if (R.length === 1) return { any: L => hit(clean(L), R[0]) };
      if (f.kind === 'checks' || /all that apply|select all|mark all/.test(full)) { let ok = false; return { many: R.map(r => L => { const T = clean(L); ok ||= R.every(x => hit(T, x) >= 0); return ok ? hit(T, r) : -1; }) }; } // all of them, or none
      return R.includes('Hispanic or Latino') ? null : { any: L => one(where(clean(L), t => /^(two or more|multi-?racial|more than one)/.test(t))) };
    }
    const v = k => ['Yes', 'No', PN].includes(A(k)) ? A(k) : '';
    if (/veteran/.test(full)) {
      const x = v('veteran'); if (!x || typed) return null; if (x === PN) return options(declines); const asks = /^(are you|do you identify as) (a |an )?(\w+ )?veteran\??$/.test(full);
      return options(T => { const plain = T.some(t => t === 'yes'); if (plain) return asks && (x === 'Yes' || /protected veteran/.test(full)) ? T.indexOf(x.toLowerCase()) : -1; return one(where(T, t => x === 'Yes' ? /\b(identify as|am) (a protected veteran|one o[rf] more of the classifications? of (a )?protected veterans?)/.test(t) && !/\bnot\b/.test(t) : /^(no,? )?i am not a protected veteran\b/.test(t))); });
    }
    if (/^(voluntary self-identification of )?disability( status)?:?$|^(do you|i) (have|identify as|consider yourself|live with)\b.*\bdisabilit|^are you (a person )?living with a disability|^what is your disability status/.test(full)) {
      const x = v('disability'); if (!x || typed) return null; if (x === PN) return options(declines); return options(T => one(where(T, t => new RegExp(`^${x.toLowerCase()}\\b`).test(t) && !DECLINE.test(t))));
    }
    return null;
  }

  // Ordinary questions. A label counts only if every word in it belongs to that question.
  const SMALL = new Set('your the my a an of to is are what please enter provide share us with optional required if'.split(' ').filter(x => x !== 'if'));
  const words = s => s.replace(/\((e\.?g|i\.?e|ex|for example)\b[^)]*\)/g, ' ').replace(/what's/g, 'what is').replace(/e-mail/g, 'email').replace(/linked[ -]in\b/g, 'linkedin').replace(/git hub/g, 'github').replace(/[^\p{L}\p{N}.']+/gu, ' ').split(' ').map(w => w.replace(/^\.+|\.+$/g, '')).filter(w => w && !SMALL.has(w));
  const LIST = Object.entries({ // topic: [one of these must be there, these may be there]
    links: ['linkedin github website portfolio site blog', 'url link links profile account page web address personal public professional online or and'], email: ['email', 'address confirm personal primary preferred contact re-enter repeat again verify'], phone: ['phone telephone mobile cell cellphone contact', 'number primary home preferred best'],
    first: ['first given', 'legal name'], last: ['last family surname', 'legal name'], full: ['name', 'full legal first last and'], fulladdress: ['full', 'address current home mailing street'], street: ['street address', 'home mailing current residential line 1 one'], city: ['city town', 'current home address residence mailing'], state: ['state province', 'current home address residence mailing or territory'], zip: ['zip postal postcode', 'code current home address primary residence mailing or'], country: ['country', 'current home address residence region or mailing'],
    location: ['location city', 'current state home and or country'], school: ['school university college institution', 'name current or most recent attending'], degree: ['degree', 'type current name'], major: ['major majors discipline field area', 'study academic current or'], gpa: ['gpa', 'undergraduate cumulative current overall college university scale out 4 4.0 on'], graduate: ['graduation graduate', 'expected anticipated estimated projected date month year and or when do you expect plan will timeline term season semester'],
    start: ['start starting begin', 'earliest available availability date desired preferred when can could you would want be soonest work working for this role position target anticipated ideal'], employer: ['employer company', 'current most recent or previous present name who'], role: ['title', 'job current most recent or previous present']
  }).map(([k, [must, may]]) => [k, new Set(must.split(' ')), new Set((must + ' ' + may).split(' '))]);
  function topic(full) {
    const w = words(full); if (!w.length) return ['', w]; const has = (...x) => x.some(y => w.includes(y));
    for (const [k, must, may] of LIST) {
      if (!w.some(x => must.has(x)) || !w.every(x => may.has(x))) continue;
      if (k === 'phone' && !has('phone', 'telephone', 'mobile', 'cell', 'cellphone') && !(has('contact') && has('number'))) continue; if ((k === 'first' || k === 'last') && (has('last', 'family', 'surname') && has('first', 'given') || !has('name', 'surname') || k === 'first' && !has('first', 'given'))) continue;
      if (k === 'fulladdress' && !has('address') || k === 'major' && has('field', 'area') && !has('study') || k === 'major' && w.join(' ') === 'study' || k === 'location' && !has('location') && !(has('city') && has('state')) || k === 'city' && has('state')) continue;
      if (k === 'start' && !has('earliest', 'soonest', 'available', 'availability', 'desired', 'preferred', 'when', 'target', 'anticipated', 'ideal') || (k === 'employer' || k === 'role') && !has('current', 'recent', 'previous', 'present')) continue;
      return [k, w];
    }
    if (/\byou\b/.test(full) && /^(please )?(which|what|in which|in what|where|select the|select)\b/.test(full) && /\b(reside|live|located|living|based)\b/.test(full) && !/\b(plan|work\w*|office|prefer\w*|would|will|want|relocat\w*|school|company|employer|manager|intend|job|role|position|born|from)\b/.test(full)) return [/\b(state|province)\b/.test(full) ? 'state' : /\bcountry\b/.test(full) && !/\bcity\b/.test(full) ? 'country' : /^where\b|\bcity\b/.test(full) ? 'location' : '', w];
    return ['', w];
  }
  function names(n) { // -> [first, last]; more than two names can be split in different ways, so then neither
    let w = n.split(/\s+/).filter(Boolean), tail = ''; if (/^[^,]+,\s*[^,]+$/.test(n) && !/,\s*(jr|sr|i{2,3}|iv)\.?$/i.test(n)) { const [b, a] = n.split(','); w = [...a.trim().split(/\s+/), ...b.trim().split(/\s+/)]; } else w = n.replace(/,/g, ' ').split(/\s+/).filter(Boolean);
    if (w.length > 2 && /^(jr|sr|ii|iii|iv)\.?$/i.test(w.at(-1))) tail = ' ' + w.pop(); if (w.length === 3 && /^\p{L}\.?$/u.test(w[1])) w.splice(1, 1); const p = w.findIndex((x, i) => i && /^(de|del|della|di|da|dos|la|las|los|van|von|der|den|bin|al|el|le|st\.?)$/i.test(x)); if (p === 1) w = [w[0], w.slice(1).join(' ')];
    return w.length === 2 ? [w[0], w[1] + tail] : w.length === 1 ? [w[0], ''] : ['', ''];
  }
  const link = v => { v = str(v); return !/^(https?:\/\/)?[\w-]+(\.[\w-]+)+([:/?#]\S*)?$/i.test(v) ? '' : /^https?:\/\//i.test(v) ? v : 'https://' + v.replace(/^\/+/, ''); };
  function when(s) { const m = /^([a-z]+)\.? (\d{4})$/i.exec(str(s)), i = m ? MONTHS.findIndex(x => m[1].length > 2 && x.startsWith(m[1].toLowerCase())) : -1; return i < 0 ? null : { y: m[2], m: i + 1 }; }
  function season(T, { y, m }, start) { // "May 2027" among "Spring/Summer 2027" and the like
    const ok = i => (T[i].match(/\b(19|20)\d\d\b/g) || []).join() === y && !/\b(before|after|earlier|later|or)\b/.test(T[i]), at = i => where(T, () => true).filter(ok).filter(i), name = at(i => new RegExp(`\\b(${MONTHS[m - 1]}|${MONTHS[m - 1].slice(0, 3)})\\b`).test(T[i])); if (name.length) return one(name);
    const S = m < 3 ? /winter|spring/ : m < 6 ? /spring/ : m < 7 ? start ? /summer/ : /spring|summer/ : m < 9 ? /summer/ : m < 12 ? /fall|autumn/ : /fall|autumn|winter/, hit = one(at(i => S.test(T[i]))); return hit >= 0 ? hit : T.indexOf(y);
  }
  const plain = s => norm(s).replace(/^the /, '').replace(/[^\p{L}\p{N}+#]+/gu, ' ').trim();
  const LEVEL = [[/^bachelor|^b\.?(s|a|sc)\b/i, /^bachelor'?s?( degree)?$/], [/^master|^m\.?(s|a|sc)\b/i, /^master'?s?( degree)?$/], [/^associate/i, /^associate'?s?( degree)?$/], [/^(doctor of philosophy|ph\.?d)/i, /^(ph\.?d\.?|doctorate|doctor of philosophy|doctoral degree)$/]];
  function ordinary(full, f, d) {
    const [t, w] = topic(full), C = k => str(own(d.contact, k)), typed = /^(text|tel)$/.test(f.kind), give = v => v ? { any: [v] } : null, E = Array.isArray(d.education) ? d.education[0] : null, S = k => str(own(E, k)), code = C('state').toUpperCase(), state = STATES[code] || Object.values(STATES).find(x => x.toLowerCase() === C('state').toLowerCase()) || '', ab = Object.keys(STATES).find(k => STATES[k] === state) || '';
    if (/^are you (currently )?(located|based|living|residing) in the united states\?$/.test(full)) return d.home === 'united states' && !typed ? word('Yes') : null;
    switch (t) {
      case 'links': { const site = ['website', 'portfolio', 'site', 'blog'].some(x => w.includes(x)); return give((w.includes('linkedin') && link(C('linkedin'))) || (site && link(C('website'))) || (w.includes('github') && link(C('github')))); }
      case 'email': return give(/^[^@\s]+@[^@\s]+$/.test(C('email')) ? C('email') : ''); case 'phone': { const a = give(C('phone')); return a && d.home === 'united states' ? { ...a, dial: '1' } : a; } case 'first': return give(names(C('name'))[0]); case 'last': return give(names(C('name'))[1]); case 'full': return give(C('name'));
      case 'fulladdress': return C('street') && C('city') && C('state') ? give(`${C('street')}, ${C('city')}, ${C('state')} ${C('zip')}`.trim()) : null; case 'street': return typed || f.kind === 'select' ? give(C('street')) : C('street') && C('city') ? { any: L => one(where(L.map(plain), x => x.startsWith(plain(C('street')) + ' ') && ` ${x} `.includes(` ${plain(C('city'))} `))), search: `${C('street')}, ${C('city')}, ${C('state')}` } : null; // the same street exists in many cities
 case 'city': return typed ? give(C('city')) : C('city') ? { any: [C('city')], search: C('city') } : null; case 'zip': return give(C('zip'));
      case 'state': return typed ? give(C('state')) : state ? { any: [state, ab, `US ${state}`, `${ab} ${state}`, `${state} ${ab}`] } : give(C('state'));
      case 'country': return typed ? give(d.home === 'united states' ? 'United States' : C('country')) : d.home === 'united states' ? { any: ['United States', 'United States of America', 'USA', 'US', 'United States +1', 'United States (+1)', 'United States of America +1'] } : give(C('country'));
      case 'location': { const c = C('city'); if (!c || !C('state')) return null; if (typed) return give(`${c}, ${C('state')}${/\bcountry\b/.test(full) && d.home === 'united states' ? ', United States' : ''}`); return !state ? null : { any: [`${c}, ${state}, United States`, `${c}, ${ab}, USA`, `${c}, ${ab}, United States`, `${c}, ${state}, USA`, `${c}, ${ab}, US`, `${c}, ${state}`, `${c}, ${ab}`], search: c }; }
      case 'school': return typed ? give(S('school')) : S('school') ? { any: L => one(where(L.map(plain), x => x === plain(S('school')))), search: S('school') } : null;
      case 'degree': { const v = S('degree'), l = LEVEL.find(([r]) => r.test(v)); return typed ? give(v) : v ? { any: L => { const T = L.map(o => norm(bare(norm(o)))), i = T.indexOf(norm(v)); return i >= 0 ? i : l ? one(where(T, x => l[1].test(x))) : -1; } } : null; }
      case 'major': { const v = S('field').split(/,|;|\/| and | with | minor /i).map(x => x.trim()).filter(x => x && !/^minor/i.test(x)); return typed ? give(v[0]) : v.length ? { any: L => { const T = L.map(plain); for (const x of [S('field'), ...v]) { const i = T.indexOf(plain(x)); if (i >= 0) return i; } return -1; }, search: v[0] } : null; }
      case 'gpa': return typed ? give(S('gpa')) : null;
      case 'graduate': { const g = when(S('end')); if (!g) return null; if (w.includes('year') && !w.includes('month') && !w.includes('date')) return give(g.y); if (w.includes('month') && !w.includes('year') && !w.includes('date')) return { any: [cap(MONTHS[g.m - 1])] }; if (f.kind === 'date') return { date: `${g.y}-${String(g.m).padStart(2, '0')}-01`, month: true }; return typed ? give(`${cap(MONTHS[g.m - 1])} ${g.y}`) : options(T => season(T, g)); }
      case 'start': { const m = /^(\d{4})-(\d\d)-(\d\d)$/.exec(str(d.start)); if (!m || !MONTHS[m[2] - 1]) return null; if (f.kind === 'date') return { date: m[0] }; return typed ? give(`${cap(MONTHS[m[2] - 1])} ${+m[3]}, ${m[1]}`) : options(T => season(T, { y: m[1], m: +m[2] }, true)); }
      case 'employer': case 'role': { if (!typed) return null; const J = (Array.isArray(d.work) ? d.work : []).filter(x => str(own(x, 'org'))), now = J.find(x => /^(present|current|now|today)$/i.test(str(own(x, 'end')))), past = ['recent', 'previous'].some(x => w.includes(x)), last = past ? J.map(x => [x, when(own(x, 'end'))]).filter(x => x[1]).sort((a, b) => b[1].y * 12 + b[1].m - a[1].y * 12 - a[1].m)[0]?.[0] : null; return give(str(own(now || last, t === 'role' ? 'title' : 'org'))); }
    }
    return null;
  }
  const home = data => { const c = str(own(own(data, 'contact'), 'country')), u = text(c.toUpperCase() === 'US' ? 'US' : c); return /^(united states( of america)?|america)$/.test(u) || !c && Object.hasOwn(STATES, str(own(own(data, 'contact'), 'state')).toUpperCase()) ? 'united states' : u; };
  /** make(what Job Hunter gave) -> decide(field) -> an answer for Fill, or null */
  function make(data) {
    const x = k => own(data, k), d = { contact: x('contact'), education: x('education'), work: x('work'), answers: x('answers'), start: x('start'), job: { places: own(x('job'), 'places') }, nojob: !x('job') }, asked = new Map();
    d.home = home(data);
    return f => {
      if (f.as) f = { ...f, label: f.as };
      if (f.kind === 'long') return String(f.label).length < 200 && topic(text(f.label))[0] === 'links' ? ordinary(text(f.label), { ...f, kind: 'text' }, d) : null; // everything else in a large box is in their own words
      if (!/^(text|tel|date|select|menu|radio|checks|yesno)$/.test(f.kind)) return null; if (String(f.label).length > 1500) return null; const full = text(f.label); if (SENSITIVE.test(full)) return /sponsor|\bvisa|immigra|authori[sz]|\bwork\b/.test(full) && !/\b(gender|race|racial|ethnic\w*|veteran|disabilit\w*|pronouns?)\b/.test(full) ? work(full, f, d) : personal(full, f, d);
      const t = topic(full)[0]; let a = ordinary(full, f, d); if (!a && f.required && /^preferred (first )?name$/.test(full)) a = names(str(own(d.contact, 'name')))[0] ? { any: [names(str(own(d.contact, 'name')))[0]] } : null;
      if (a && /^(email|phone|first|last|full|street|city|zip)$/.test(t) && !/\b(confirm|re-?enter|repeat|again|verify)\b/.test(full)) { const k = asked.get(t); if (k && k !== f.key) return null; asked.set(t, f.key); } // a second one is about somebody else
      return a;
    };
  }
  const DROP = 'upload attach or choose file drop drag and here select browse add'.split(' ');
  const file = label => { const w = words(text(label).normalize('NFD').replace(/\p{M}/gu, '')); return !w.length ? null : w.every(x => ['resume', 'cv', ...DROP].includes(x)) && (w.includes('resume') || w.includes('cv')) ? 'resume' : w.includes('cover') && w.every(x => ['cover', 'letter', ...DROP].includes(x)) ? 'letter' : null; };
  // What may be remembered for the same question on another form. Left out: what is about one company, job or moment, and what is nobody else's business.
  const ONCE = /\b(our|ours|us|here|this|why|the (role|position|job|company|team|organi[sz]ation)|relat(ed|ives?|ions?|ionships?)|famil\w+|spouse|know (any|some)one|employees?|refer\w*|hear|heard|found|find out|source|previous\w*|applied|interview\w*|offers?|offices?|locations?|events?|attend\w*|current\w*|other,|salar\w+|compensation|pay|paid|wages?|hourly|expect\w*|dates?|when|start\w*|availab\w*|notice|deadlines?|non-?compete|agreements?|contract\w*)\b/;
  const PRIVATE = /\b(age|years old|1[68]|21|birth\w*|born|height|weight|waist|chest|bust|hips?|convict\w*|felon\w*|misdemeanou?r|criminal|crimes?|arrest\w*|background|drugs?|religio\w*|marital|married|pregnan\w*|health|medical|accommodat\w*|politic\w*|clearance|polygraph)\b/;
  const FOREIGN = /\b(jouw|jij|je|uw|een|het|wij|ihre?|dein\w*|und|der|ist|votre|vos|ton|quel\w*|est|une|tu|su|los|las|cu[aá]l|qual|seu|sua|il|della|din|ditt|og|och)\b/; // the page may say it is English when its questions are not
  const key = label => { const k = text(label).replace(/[\s?.:!]+$/, '').trim(); return k.length <= 300 ? k : ''; };
  const keep = (f, names = []) => { const l = f.as || f.label, k = key(l), t = text(l); return !!k && /^(text|tel|select|menu|radio|yesno)$/.test(f.kind) && !/[^\x00-\x7f]/.test(k) && !FOREIGN.test(k) && !IF.test(t) && !SENSITIVE.test(t) && !ONCE.test(k) && !PRIVATE.test(k) && !names.some(n => norm(n).split(/[^\p{L}\p{N}]+/u).some(w => w.length > 3 && ` ${k.replace(/[^\p{L}\p{N}]+/gu, ' ')} `.includes(` ${w} `))) && !Fields.never({ ...f, label: l, els: f.els || [{ getAttribute: () => null }] }); };
  const OWN = /\b(why|describe|explain|tell (us|me)|what (interests|excites|motivates|draws|attracts|makes|inspires)|proud|resonates|challenge)\b/;
  /** A question to answer in their own words, that the facts of their profile may help with. */
  const wordy = f => { const l = f.as || f.label, t = text(l); return !!t && (f.kind === 'long' || f.kind === 'text' && OWN.test(t)) && !file(l) && !topic(t)[0] && !/\b(name|links?|urls?|upload|phone|email)\b/.test(t) && !SENSITIVE.test(t) && !PRIVATE.test(t) && !/\b(salar\w+|compensation|hear about|referred)\b/.test(t) && !Fields.never({ ...f, label: l, els: f.els || [{ getAttribute: () => null }] }); };
  return { key, keep, wordy, make, file, sensitive, link, when, usa: data => home(data) === 'united states' };
})();
