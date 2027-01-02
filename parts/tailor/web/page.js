import { call as api, el } from '/web/api.js';
import { drafter } from '/web/draft.js';
import { ring } from '/web/look.js';
const page = document.getElementById('page'), id = new URLSearchParams(location.search).get('job'), call = (p, b) => api('tailor/' + p, b), put = (e, ...k) => { e.append(...k.filter(Boolean)); return e; };
const btn = (t, c, f) => { const b = el('button', 'btn ' + c, t); b.type = 'button'; b.onclick = f; return b; }, link = (t, h, c) => { const a = el('a', c, t); a.href = h; return a; };
const joined = (...a) => a.filter(Boolean).join(', '), dates = x => [x.start, x.end].filter(Boolean).join(' – '), shut = u => u.replace(/^(https?:\/\/)?(www\.)?|\/+$/gi, '');
let S, tab = 'why', timer, mark = '', still = '', chosen = [], open = '', docs = null;

// Lighting up the matching parts on both sides
function light(ids, from) {
  chosen = ids; document.querySelectorAll('[data-lines]').forEach(e => e.classList.toggle('lit', ids.length > 0 && e.dataset.lines.split(' ').some(x => ids.includes(x)))); document.querySelectorAll('.sheet [data-id]').forEach(e => e.classList.toggle('lit', ids.includes(e.dataset.id)));
  const box = document.getElementById('based'); if (from !== 'sheet' && box) box.replaceChildren();
  if (from === 'why' && ids.length) { show('resume'); (document.querySelector('.sheet .lit') || page).scrollIntoView({ block: 'center', behavior: calm() }); }
}
const calm = () => matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth';
function press(e, ids, what) { if (!ids.length) return e; e.dataset.lines = ids.join(' '); e.tabIndex = 0; e.setAttribute('role', 'button'); e.classList.add('press'); e.title = what; const f = () => light(e.classList.contains('lit') && chosen.join() === ids.join() ? [] : ids, 'why'); e.onclick = x => { if (!x.target.closest('button,textarea,select')) f(); }; e.onkeydown = x => { if (x.target === e && (x.key === 'Enter' || x.key === ' ')) { x.preventDefault(); f(); } }; return e; }

// Right: the resume
const part = (e, i) => { e.dataset.id = i; return e; };
function line(tag, q) { // a line that says what it is based on
  const e = part(el(tag, 'q', q.bold ? '' : q.text), q.id), at = q.bold ? q.text.indexOf(q.bold) : -1; if (q.bold) put(e, document.createTextNode(q.text.slice(0, at)), el('strong', '', q.bold), document.createTextNode(q.text.slice(at + q.bold.length))); e.tabIndex = 0; e.setAttribute('role', 'button'); e.setAttribute('aria-label', q.text + '. Show what this is based on.');
  const f = () => { const off = e.classList.contains('lit') && chosen.length === 1; light(off ? [] : [q.id], 'sheet'); const box = document.getElementById('based'); box.replaceChildren(); if (off) return; const used = S.match ? S.match.rows.filter(r => r.lines.includes(q.id)).map(r => r.text) : []; put(box, q.own ? el('p', '', 'You changed this line. The fact check doesn’t cover your own words.') : q.from.length && el('b', '', 'Based on what you gave'), ...(q.own ? [] : q.from.map(t => el('p', '', t))), used.length && el('b', '', 'What it shows them'), ...used.map(t => el('p', '', t)), btn(q.skill ? 'Change these skills' : 'Change this line', 'small', () => change(box, q))); };
  e.onclick = f; e.onkeydown = x => { if (x.key === 'Enter' || x.key === ' ') { x.preventDefault(); f(); } }; return e;
}
function change(box, q) { // the student's own words
  open = 'edit'; const f = el('form', 'add'), l = el('label', 'f', q.skill ? `${q.skill}, separated by commas` : 'In your words'), t = el('textarea'), m = el('p'), close = () => { open = ''; light([]); }; m.setAttribute('role', 'alert'); t.value = q.bold ? q.text.replace(q.bold, () => `**${q.bold}**`) : q.text; t.maxLength = q.id === S.sheet.summary?.id || q.skill ? 450 : q.short ? 120 : 304; l.append(t);
  const save = text => async () => { try { S = await call('edit', { job: id, line: q.id, was: q.text, text: text ?? t.value }); open = ''; mark = JSON.stringify(S); draw(); } catch (x) { m.className = 'note'; m.textContent = x.message; } }; f.onsubmit = e => { e.preventDefault(); if (t.value.trim()) save()(); else { m.className = 'note'; m.textContent = 'To remove it, choose Take it out.'; } }; f.onkeydown = e => { if (e.key === 'Escape') close(); };
  put(f, l, el('p', 'mute', 'Only write what’s true. You may be asked about it.' + (q.bold ? ' Words between ** are printed bold.' : '')), m, put(el('div', 'acts'), el('button', 'btn small pri', 'Save'), btn('Take it out', 'small', save('')), btn('Cancel', 'small plain', close))); box.replaceChildren(f); t.focus({ preventScroll: true }); document.querySelector('.sheet .lit')?.scrollIntoView({ block: innerWidth > 900 ? 'start' : 'center', behavior: calm() });
}
function entry(x, a, b) { const e = el('div', 'entry'), h = part(el('div', 'eh'), x.id); put(h, put(el('span'), el('strong', '', a), b && document.createTextNode(', ' + b)), el('span', 'when', dates(x))); e.append(h); if (x.about) e.append(line('p', { ...x.about, short: true })); if (x.points?.length) e.append(put(el('ul'), ...x.points.map(q => put(el('li'), line('span', q))))); return e; }
function sheet() {
  const s = S.sheet, c = S.contact, p = el('article', 'sheet'); p.setAttribute('aria-label', 'Resume'); p.append(el('h1', '', c.name || ''), ...(s.headline ? [line('p', { ...s.headline, short: true })] : []), el('p', 'contact', [joined(c.city, c.state), c.phone, c.email, ...['linkedin', 'github', 'website'].map(k => c[k] && shut(c[k]))].filter(Boolean).join('  |  ')));
  const T = { summary: 'Summary', education: 'Education', work: 'Experience', projects: 'Projects', skills: 'Skills', extras: 'Additional' };
  const draw = { summary: () => [line('p', s.summary)], education: () => s.education.map(e => put(entry(e, e.school, e.place), el('p', '', joined(e.degree, e.field, e.gpa && 'GPA ' + e.gpa)))), work: () => s.work.map(e => entry(e, e.title || e.org, joined(e.title && e.org, e.place))), projects: () => s.projects.map(e => entry(e, e.name, (e.tools || []).join(', '))), skills: () => s.skills.map(g => put(el('p'), (s.skills.length > 1 || g.group !== 'Skills') && el('strong', '', g.group + ': '), line('span', { id: g.id, text: g.items.join(', '), from: [], own: g.own, skill: g.group }))), extras: () => [put(el('ul'), ...s.extras.map(x => put(el('li'), line('span', x))))] };
  const own = Object.fromEntries((s.sections || []).map(x => [x.id, x])), names = { ...T, ...s.titles };
  for (const k of s.order) if (own[k]) p.append(part(el('h2', '', own[k].title), k), put(el('ul'), ...own[k].points.map(q => put(el('li'), line('span', q))))); else if (draw[k]) p.append(el('h2', '', names[k]), ...draw[k]()); return p;
}

// Left: the explanation
const DO = { shown: ['✓', 'Shown'], partly: ['◐', 'Partly shown'], missing: ['–', 'Not shown'] };
function sec(title, what, ...kids) { const s = el('section', 'sec'); return put(s, el('h2', '', title), what && el('p', 'mute', what), ...kids); }
function have(m) { // "I have this"
  const w = el('div', 'have'), go = btn('I have this', 'small', () => form()); go.setAttribute('aria-label', 'I have this: ' + m.text); w.append(go);
  function form() {
    open = m.id; const f = el('form', 'add'), t = el('textarea'), l = el('label', 'f', m.ask), w2 = el('label', 'f', 'Where was this?'), s = el('select'), msg = el('p'); msg.setAttribute('role', 'alert'); t.maxLength = 600; t.placeholder = 'What you really did, in your own words'; l.append(t); s.append(new Option('Somewhere else', ''), ...S.places.map(x => new Option(x, x))); w2.append(s);
    const ok = el('button', 'btn small pri', 'Add and update resume'); f.onsubmit = async e => { e.preventDefault(); ok.disabled = true; try { await call('add', { job: id, text: t.value, about: s.value }); open = ''; await poll(true); } catch (x) { msg.className = 'note'; msg.textContent = x.message; ok.disabled = false; } };
    f.append(l, drafter(t, () => ({ what: 'missing', job: id, key: m.id, about: s.value })).bar, w2, msg, put(el('div', 'acts'), ok, btn('Cancel', 'small plain', () => { open = ''; f.remove(); go.hidden = false; go.focus(); }))); go.hidden = true; w.append(f); t.focus();
  } return w;
}
// The explanation in four short tabs: what matters first, the rest one press away
const NAME = { reworded: 'Reworded', summary: 'New summary', headline: 'New headline', 'project line': 'What the project is', 'moved first': 'Moved first', 'skill added': 'Skill added from your own words', 'skill shown': 'Skill your work shows', 'new point': 'New point', 'section added': 'New section', renamed: 'Heading changed', reordered: 'New order', 'left out': 'Left out', yours: 'Your change' };
const GROUPS = [['Yours', ['yours']], ['New', ['headline', 'summary', 'new point', 'section added', 'project line', 'skill added', 'skill shown']], ['Reworded', ['reworded']], ['Order and headings', ['moved first', 'renamed', 'reordered']]];
let topic = 'overview';
const chips = (L, c) => put(el('p', 'chips'), ...L.map(w => el('span', c, w.term))), proof = w => put(el('li'), press(put(el('div', 'go'), el('span', '', w.text)), w.lines, 'Show on the resume')), plural = (n, a, b = a + 's') => `${n} ${n === 1 ? a : b}`;
const opened = new Set(), cap = t => /^[a-z]+\b/.test(t) ? t[0].toUpperCase() + t.slice(1) : t, title = (t, n) => { const h = el('h2', '', t); if (n != null) h.append(' ', el('span', 'n', n)); return h; };
const group = (t, n, ...kids) => put(el('section', 'sec'), title(t, n), ...kids);
function item({ key, mark, text, tag, lines, more }) { // one short row; the rest is in the row, and several can be open
  const e = el('div', 'item' + (mark ? ' ' + mark : '')), b = el('button', 'line'), x = el('div', 'more'); b.type = 'button'; if (lines.length) e.dataset.lines = lines.join(' ');
  if (mark) { const k = el('span', 'mk', DO[mark][0]); k.setAttribute('aria-hidden', 'true'); b.append(k, el('span', 'sr', DO[mark][1] + ': ')); } put(b, el('span', 'say', cap(text)), tag && el('small', '', tag)); x.append(...more.filter(Boolean)); x.id = 'x-' + key; b.setAttribute('aria-controls', x.id);
  const set = on => { b.setAttribute('aria-expanded', on); x.hidden = !on; on ? opened.add(key) : opened.delete(key); }; set(opened.has(key)); b.onclick = () => { const on = x.hidden; set(on); if (on && lines.length) light(lines, innerWidth > 900 ? 'why' : 'row'); else light([]); }; return put(el('li'), put(e, b, x));
}
const quote = ids => ids.map(i => { const q = [S.sheet.headline, S.sheet.summary, ...S.sheet.extras, ...['work', 'projects', 'sections'].flatMap(k => S.sheet[k].flatMap(e => [e.about, ...e.points]))].find(q => q?.id === i); return q && press(el('p', 'quote', q.text), [i], 'Show on the resume'); });
function glance(m, real) { // the answer in one look: how well it fits, what changed, and how each requirement stands
  const s = m.score, c = el('section', 'sec glance'), t = el('div', 'tell'), n = k => real.filter(r => r.after === k).length, mine = S.given ? 'your original resume' : 'your profile';
  if (s) {
    const r = ring(s.after, 100, { size: 116, width: 10, text: String(s.after), label: `Resume match ${s.after} of 100, before ${s.before}` }), up = s.after - s.before;
    put(t, el('h2', '', 'Resume match'), up > 0 ? put(el('p', 'up'), el('b', '', `+${up}`), document.createTextNode(` ${up === 1 ? 'point' : 'points'} over ${mine} (${s.before})`)) : el('p', '', m.note)); put(c, put(el('div', 'score'), r, t));
  } else put(c, el('h2', '', 'Resume match'), el('p', '', m.note));
  if (real.length) { const b = el('button', 'cells'), g = el('span', 'strip'), key = el('span', 'key'); b.type = 'button'; b.onclick = () => turn('asks', true); g.setAttribute('aria-hidden', 'true'); for (const k of ['shown', 'partly', 'missing']) for (const r of real.filter(r => r.after === k)) g.append(el('i', k + (r.must ? ' must' : ''))); for (const [k, x] of [['shown', 'shown'], ['partly', 'partly'], ['missing', 'not shown']]) if (n(k)) key.append(el('span', k, `${n(k)} ${x}`)); put(c, put(b, el('b', '', `${plural(real.length, 'requirement')}`), g, key)); }
  if (S.old) c.append(put(el('div', 'note'), el('p', '', 'You changed the resume since this was counted.'), btn('Compare again', 'small', async e => { e.target.disabled = true; await call('compare', { job: id }); await poll(true); })));
  if (s) c.append(put(el('details', 'how'), el('summary', '', 'How it’s counted'), el('p', 'mute', 'How much of what they ask for a recruiter sees when skimming the resume, out of 100: 70 points for their requirements, 30 for their search words. Must-haves count three times.')));
  return c;
}
function why() {
  const m = S.match, d = el('div', 'why'); if (!m) return d;
  const real = m.rows.filter(r => r.kind !== 'trait').sort((a, b) => b.must - a.must), traits = m.rows.filter(r => r.kind === 'trait'), lack = new Map(m.missing.map(x => [x.id, x])), known = new Set(m.rows.map(r => r.id)), on = m.words.filter(w => w.after), off = m.words.filter(w => !w.after), kept = m.changed.filter(c => c.what !== 'left out'), out = m.changed.filter(c => c.what === 'left out');
  const ask = r => { const x = lack.get(r.id), e = el('div', 'req ' + r.after), a = el('span', 'mk', DO[r.after][0]); a.setAttribute('aria-hidden', 'true'); put(e, a, put(el('div'), el('span', 'sr', DO[r.after][1] + ': '), document.createTextNode(r.text), el('small', '', [r.kind !== 'trait' && (r.must ? 'Must-have' : 'Nice to have'), r.before !== r.after && `was ${DO[r.before][1].toLowerCase()}`].filter(Boolean).join(' · '))), x && have(x)); return put(el('li'), press(e, r.lines, 'Show on the resume')); };
  const P = { overview: [], asks: [], changes: [], talk: [] };
  // Overview
  P.overview.push(glance(m, real)); const gaps = real.filter(r => r.after !== 'shown' && lack.has(r.id)), first = [...gaps].sort((a, b) => b.must - a.must || (b.after === 'missing') - (a.after === 'missing')).slice(0, 2);
  if (first.length) P.overview.push(put(sec('Raise your match', 'They ask for this, and the resume doesn’t show it well. Add it only if it’s true.', put(el('ul', 'rows'), ...first.map(ask))), gaps.length > first.length && btn(`See all ${gaps.length}`, 'small plain', () => turn('asks', true))));
  if (m.why.length) P.overview.push(sec('Why you fit', '', put(el('ol', 'rows num'), ...m.why.map(proof))));
  if (m.who || S.plan?.remember) P.overview.push(sec('Who they want', '', m.who && el('p', 'who', m.who), S.plan?.remember && put(el('p', 'keep'), el('small', '', 'What they should remember about you'), document.createTextNode(S.plan.remember))));
  // What they ask for
  const row = r => item({ key: 'r' + r.id, mark: r.after, text: r.text, tag: r.kind !== 'trait' && !r.must ? 'Nice to have' : '', lines: r.lines, more: [...quote(r.lines), el('p', 'mute', r.after === 'missing' ? 'Nothing you gave shows this. Add it only if it’s true.' : r.after === 'partly' ? 'This shows part of it. Add more only if it’s true.' : r.before !== 'shown' ? 'Your resume didn’t show this clearly before.' : 'Your resume showed this already.'), lack.has(r.id) && have(lack.get(r.id))] });
  for (const [k, t] of [['missing', 'Not shown'], ['partly', 'Partly shown'], ['shown', 'Shown']]) { const L = real.filter(r => r.after === k); if (L.length) P.asks.push(group(t, L.length, put(el('ul', 'rows'), ...L.map(row)))); }
  const lost = m.missing.filter(x => !known.has(x.id)); if (lost.length) P.asks.push(group('Also missing', lost.length, put(el('ul', 'rows'), ...lost.map(x => item({ key: 'r' + x.id, mark: 'missing', text: x.text, lines: [], more: [have(x)] })))));
  P.asks.push(added());
  if (m.words.length) P.asks.push(group('Search words', `${on.length} of ${m.words.length}`, on.length && chips(on, 'on'), off.length && put(el('details'), el('summary', '', `${off.length} not on it, because nothing you gave shows them`), chips(off, ''))));
  if (traits.length) P.asks.push(group('Personal qualities', traits.length, el('p', 'mute', 'Not counted in the match.'), put(el('ul', 'rows'), ...traits.map(row))));
  if (m.other.length) P.asks.push(group('Check these yourself', m.other.length, el('p', 'mute', 'A resume doesn’t show these.'), put(el('ul'), ...m.other.map(t => el('li', '', t)))));
  // What changed
  P.changes.push(edits());
  const chg = (c, i) => item({ key: 'c' + i + c.what + c.line, text: c.now || c.was, tag: NAME[c.what] || c.what, lines: c.line ? [c.line] : [], more: [c.now && c.was && put(el('p', 'was'), el('b', '', 'Before'), el('span', '', c.was)), c.now && !c.was && el('p', 'mute', 'This wasn’t on your resume in these words.'), c.reason && put(el('p', 'was'), el('b', '', 'Why'), el('span', '', c.reason))] }), named = new Set(GROUPS.flatMap(g => g[1]));
  for (const [t, L] of [...GROUPS.map(([t, K]) => [t, kept.filter(c => K.includes(c.what) && !(c.what === 'yours' && S.edits?.length))]), ['Other', kept.filter(c => !named.has(c.what))]]) if (L.length) { const g = group(t, L.length, put(el('ul', 'rows tagged'), ...L.map(chg))); if (L.every(c => c.what === L[0].what) && /^(Reworded|Yours)$/.test(t)) g.classList.add('same'); P.changes.push(g); }
  if (out.length) P.changes.push(group('Left out', out.length, el('p', 'mute', 'To keep it short and relevant.'), put(el('details'), el('summary', '', 'Show them'), put(el('ul'), ...out.map(c => el('li', '', c.was))))));
  if (S.plan) P.changes.push(sec('The plan for this job', 'What decided the order, and what got the most room.', put(el('dl', 'plan'), S.plan.need && el('dt', '', 'What they need done'), S.plan.need && el('dd', '', S.plan.need), el('dt', '', 'Your strongest proof'), put(el('dd'), put(el('ol', 'rows num'), ...S.plan.proofs.map(proof))))));
  if (!m.changed.length) P.changes.push(sec('Nothing changed', 'It already fits.')); if (m.fixed > 0) P.changes.push(el('p', 'mute hint', `The fact check corrected ${plural(m.fixed, 'line')} that claimed something you never gave.`));
  if (m.talk.length) P.talk.push(sec('Be ready to talk about', 'What they may ask you in an interview.', put(el('ul', 'rows'), ...m.talk.map(proof))));
  // The tabs
  const T = [['overview', 'Overview'], ['asks', 'Requirements', real.length], ['changes', 'Changes', m.changed.length], ['talk', 'Interview', m.talk.length]].filter(([k]) => P[k].some(Boolean)), bar = el('div', 'topics'); bar.setAttribute('role', 'tablist'); bar.setAttribute('aria-label', 'About this resume'); if (!T.some(([k]) => k === topic)) topic = 'overview';
  T.forEach(([k, t, n], i) => { const b = el('button', '', t); if (n) b.append(' ', el('span', '', n)); b.type = 'button'; b.id = 'k-' + k; b.dataset.k = k; b.setAttribute('role', 'tab'); b.setAttribute('aria-controls', 'w-' + k); b.onclick = () => turn(k); b.onkeydown = e => { const j = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: T.length - 1 }[e.key]; if (j === undefined) return; e.preventDefault(); turn(T[(j + T.length) % T.length][0]); document.getElementById('k-' + topic).focus(); }; bar.append(b); });
  d.append(bar, ...T.map(([k]) => { const x = put(el('div', 'topic'), ...P[k]); x.id = 'w-' + k; x.setAttribute('role', 'tabpanel'); x.setAttribute('aria-labelledby', 'k-' + k); return x; })); turn(topic, false, d); return d;
}
function turn(k, focus, at = document) { topic = k; at.querySelectorAll('.topics button').forEach(b => { const on = b.dataset.k === k; b.setAttribute('aria-selected', on); b.tabIndex = on ? 0 : -1; if (on && focus) b.focus(); }); at.querySelectorAll('.topic').forEach(x => { x.hidden = x.id !== 'w-' + k; }); if (at === document) { const L = document.querySelector('.left'), y = document.querySelector('.topics'); if (L) L.scrollTop = 0; if (y && y.getBoundingClientRect().top < 0) y.scrollIntoView({ block: 'start' }); } }
function added() { if (!S.added?.length) return null; return sec('What you added', 'Used for every resume from now on.', put(el('ul', 'rows'), ...S.added.map(x => put(el('li'), put(el('div', 'row'), el('span', '', x.text), btn('Remove', 'small plain', async e => { e.target.disabled = true; await call('remove', { job: id, id: x.id }); await poll(true); })))))); }

function edits() { if (!S.edits?.length) return null; return sec('Your changes', 'They stay when the resume is written again.', put(el('ul', 'rows'), ...S.edits.map(x => put(el('li'), put(el('div', 'chg'), el('del', '', x.was), el('span', '', x.text || 'Taken out'), !x.placed && el('p', 'mute', 'Not on this version, because its line is gone.'), btn('Undo', 'small plain', async e => { e.target.disabled = true; await call('undo', { job: id, id: x.id }); await poll(true); })))))); }

// Around both
const busy = () => ['waiting', 'working'].includes(S.status);
const STEPS = ['Waiting to start', 'Reading the posting', 'Writing your resume', 'Checking every line against your facts', 'Comparing it with the posting'];
const make = again => async e => { e.target.disabled = true; try { await call('make', { job: id, again }); await poll(true); } catch (x) { e.target.disabled = false; e.target.after(el('p', 'note', x.message)); } };
function progress() { const c = el('section', 'card'), i = el('i'); c.setAttribute('role', 'status'); i.style.transform = `scaleX(${S.status === 'waiting' ? 0.02 : S.step / 5})`; put(c, el('b', '', S.status === 'waiting' && S.ahead ? `Waiting for ${S.ahead} other ${S.ahead === 1 ? 'resume' : 'resumes'}` : STEPS[S.step] + '…'), put(el('div', 'track'), i), el('p', 'mute', S.sheet ? 'You can keep reading the current one.' : 'This usually takes about a minute. You can leave this page.')); return c; }
function trouble() {
  const p = S.problem, c = el('div', 'note'); c.setAttribute('role', 'alert'); const when = S.later ? ` It goes on by itself${p.until ? ' after ' + at(p.until) : ''}.` : p.until ? ` You can try again after ${at(p.until)}.` : '';
  put(c, el('p', '', p.message + (S.sheet && !S.match ? ' Your resume is ready; only the explanation is missing.' : '') + when)); const a = el('div', 'acts'); if (p.kind === 'profile') a.append(link('Finish your profile', '/profile', 'btn small')); else if (['setup', 'signin', 'missing'].includes(p.kind)) a.append(link('Connect your AI', '/?step=ai', 'btn small')); if (p.kind !== 'profile') a.append(btn('Try again', 'small', make(false))); return put(c, a);
}
function automatic() { // only on the list
  const c = el('section', 'card'), a = S.auto, r = el('label', 'row auto'), w = el('span'), s = el('input', 'switch'); s.type = 'checkbox'; s.setAttribute('role', 'switch'); s.checked = a.on; s.onchange = async () => { S = await call('auto', { on: s.checked }); mark = ''; await poll(true); };
  put(r, put(w, el('b', '', 'Make resumes and cover letters automatically'), el('span', 'mute', a.on ? 'For every new job, whatever its match. It uses your AI plan.' : 'Off. You choose: click “Tailor my resume” on a job.')), s);
  return put(c, r, a.on && a.left > 0 && el('p', 'mute', `${a.left} ${a.left === 1 ? 'resume' : 'resumes'} still to be written.`), a.wait && el('p', 'note', `${a.wait.message} It goes on by itself${a.wait.until ? ' after ' + at(a.wait.until) : ''}.`));
}
const at = t => new Date(t * 1000).toLocaleString([], { weekday: 'short', hour: 'numeric', minute: '2-digit' });
function show(t) { tab = t; page.dataset.tab = t; page.querySelectorAll('.tabs [role=tab]').forEach(b => { b.setAttribute('aria-selected', b.dataset.t === t); b.tabIndex = b.dataset.t === t ? 0 : -1; }); }
const doing = () => { const d = el('div', 'doing'), i = el('i'); d.setAttribute('role', 'status'); i.style.transform = `scaleX(${S.status === 'waiting' ? 0.02 : S.step / 5})`; return put(d, el('span', '', S.status === 'waiting' && S.ahead ? `Waiting for ${S.ahead} other ${S.ahead === 1 ? 'resume' : 'resumes'}` : STEPS[S.step] + '…'), put(el('div', 'track'), i)); }; // one line, so the resume can be read meanwhile
function head() { // what the page is about, and what is happening
  const now = busy(), top = el('header', 'top'), h = el('div');
  if (S.sheet) { const k = link('', '/#jobs', 'home'); k.setAttribute('aria-label', 'Jobs'); k.title = 'Jobs'; top.append(k); } put(h, el('h1', '', S.job.title), el('p', 'mute', [S.job.company, (S.job.places || []).slice(0, 2).join('; ')].filter(Boolean).join(' · '))); const a = el('div', 'acts'); if (S.sheet && !now) a.append(btn('Rewrite resume', 'small plain', make(true))); if (S.job.url && /^https?:/.test(S.job.url)) { const o = link('View job', S.job.url, 'btn small'); o.target = '_blank'; o.rel = 'noopener noreferrer'; a.append(o); } put(top, h, now && S.sheet && doing(), a);
  const said = []; if (!S.open) said.push(el('p', 'note', 'This job is no longer listed. Your resume stays here.')); if (now && !S.sheet) said.push(progress()); else if (!now && S.problem) said.push(trouble()); if (S.stale && !now) said.push(put(el('div', 'note'), el('p', '', S.stale === 'writer' ? 'Job Hunter writes stronger resumes now. This one was made before that.' : S.stale === 'posting' ? 'The posting changed since this resume was written.' : S.stale === 'answers' ? 'You told Job Hunter something new that this resume can use.' : 'Your profile changed since this resume was written.'), btn('Update resume', 'small', make(false))));
  if (S.status === 'none') said.push(put(el('section', 'card'), el('p', '', (S.given ? 'Your AI will rewrite your resume for this job.' : 'You have no resume yet, so your AI will write one from your profile for this job.') + ' It presents your real work at its strongest, and never makes up employers, degrees, tools or numbers.'), btn('Tailor my resume', 'pri', make(false))));
  return put(el('div', 'head'), ...(S.sheet ? [] : [link('Jobs', '/#jobs', 'back')]), top, ...said);
}
const core = () => JSON.stringify({ ...S, status: '', step: 0, ahead: 0 }); // all but how far the writing is
function draw() {
  still = core();
  page.className = S.sheet ? 'split' : ''; document.title = (S.job ? `${S.job.title}, ${S.job.company}` : 'Resumes') + ' · Job Hunter';
  if (!id) { const L = S.all; page.replaceChildren(link('Jobs', '/#jobs', 'back'), el('h1', '', 'Your resumes'), automatic(), L.length ? put(el('section', 'card'), ...L.map(r => { const a = link('', '/tailor?job=' + encodeURIComponent(r.id), 'row item'); return put(a, put(el('div'), el('b', '', r.title), el('span', 'mute', r.company)), el('span', 'mute', r.status === 'ready' ? (r.after != null ? `Match ${r.after}` : 'Ready') : { failed: 'Try again', waiting: 'Waiting' }[r.status] || 'Writing…')); })) : el('p', '', 'None yet. Choose “Tailor my resume” on a job.')); return; }
  if (S.status === 'gone') return page.replaceChildren(link('Jobs', '/#jobs', 'back'), el('h1', '', 'This job is no longer in your list'), el('p', '', 'It closed before a resume was made for it.'));
  const H = head(); if (!S.sheet) return page.replaceChildren(H);
  const tabs = el('div', 'tabs'); tabs.setAttribute('role', 'tablist'); for (const [t, x] of [['why', 'Explanation'], ['resume', 'Resume']]) { const b = el('button', '', x); b.type = 'button'; b.dataset.t = t; b.id = 't-' + t; b.setAttribute('role', 'tab'); b.setAttribute('aria-controls', 'p-' + t); b.onclick = () => show(t); b.onkeydown = e => { if (/^Arrow(Left|Right)$/.test(e.key)) { show(t === 'why' ? 'resume' : 'why'); document.getElementById('t-' + tab).focus(); } }; tabs.append(b); }
  const L = el('div', 'left'), R = el('div', 'right'), based = el('div', 'based'); for (const [e, t] of [[L, 'why'], [R, 'resume']]) { e.id = 'p-' + t; e.setAttribute('role', 'tabpanel'); e.setAttribute('aria-labelledby', 't-' + t); } based.id = 'based'; based.setAttribute('role', 'status');
  put(L, why(), ...(S.match ? [] : [edits(), added()])); if (docs) { R.dataset.view = docs.view(); docs.refresh(); } put(R, docs?.bar, S.match?.changed.some(c => ['new point', 'skill shown'].includes(c.what)) ? el('p', 'note first', 'Read it before you apply. Some points go beyond your own words. Select a line to check or change it.') : el('p', 'mute hint', 'Select a line to see what it’s based on, or to change it.'), sheet(), based, docs?.panel); const keep = page.querySelector('.left')?.scrollTop; page.replaceChildren(H, tabs, put(el('div', 'cols'), L, R)); show(tab); if (keep) L.scrollTop = keep;
}
async function poll(now) { clearTimeout(timer); try { S = await call(id ? 'state?job=' + encodeURIComponent(id) : 'state'); const m = JSON.stringify(S); if (m !== mark && (now === true || !open)) { mark = m; const k = core(), H = page.querySelector(':scope>.head'); if (k === still && S.sheet && H) H.replaceWith(head()); else draw(); } } catch (e) { if (!S) page.replaceChildren(el('p', 'note', 'Job Hunter isn’t answering. Open START HERE to start it.')); } timer = setTimeout(poll, S && ['waiting', 'working'].includes(S.status) ? 1200 : 8000); }
if (id) import('/parts/documents/files.js').then(m => { docs = m.files(id); if (S?.sheet && !open) draw(); }).catch(() => {}); // without that part, the page works without downloads
poll(true);
