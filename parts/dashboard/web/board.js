// The dashboard: Today, Jobs, Progress and Settings, all on one page.
import { call, el } from '/web/api.js';
import { interview, tales } from '/parts/dashboard/stories.js';
import { quiz, told } from '/parts/dashboard/asks.js';
import { fills, load as filled } from '/parts/dashboard/fills.js';
import { LOGO, html, icon, mono, ring } from '/web/look.js';
const DAY = 864e5, HAND = 'Manual', AUTO = 'Autofill', $ = (s, r = document) => r.querySelector(s), put = (e, ...k) => { e.append(...k.filter(x => x != null && x !== false && x !== '')); return e; }, box = (c, ...k) => put(el('div', c), ...k);
const calm = () => matchMedia('(prefers-reduced-motion:reduce)').matches, s = n => n === 1 ? '' : 's', num = n => n.toLocaleString();
const btn = (t, c, f, i) => { const b = put(el('button', 'btn ' + c), i && icon(i), t); b.type = 'button'; b.onclick = f; return b; }, link = (t, c, h, i, out) => { const a = put(el('a', 'btn ' + c), i && icon(i), t); a.href = h; if (out) { a.target = '_blank'; a.rel = 'noopener noreferrer'; } return a; };
const only = (i, name, f, c = '') => { const b = el('button', 'only ' + c); b.type = 'button'; b.append(icon(i)); b.setAttribute('aria-label', name); b.title = name; b.onclick = f; return b; }; // a button that is only an icon
const midnight = (t = Date.now()) => new Date(t).setHours(0, 0, 0, 0), back = (d, n) => { const x = new Date(d); x.setDate(x.getDate() - n); return x.getTime(); }, monday = () => { const m = midnight(); return back(m, (new Date(m).getDay() + 6) % 7); };
const ago = t => { const m = Math.max(0, (Date.now() / 1000 - t) / 60); const h = Math.round(m / 60), d = Math.floor(m / 1440); return m < 1 ? 'just now' : m < 60 ? `${Math.round(m)} min ago` : m < 1440 ? `${h} hour${h === 1 ? '' : 's'} ago` : `${d} day${d === 1 ? '' : 's'} ago`; }, day = (t, o = { month: 'short', day: 'numeric' }) => new Date(t).toLocaleDateString([], o);
const STAGES = [['applied', 'Applied'], ['interview', 'Interview'], ['offer', 'Offer']], RANK = { applied: 0, interview: 1, offer: 2 };
let T, H, D, X = {}, main, view, page, tab = 'auto', query = '', sort = 'fit', band = null, weak = false, range = 30, shown = 60, last = '', timer, clicked = null, later = new Set(), first = true;

// What the numbers come from
const open = () => H.jobs.filter(j => !j.hidden && !D.same[j.id]), made = j => j.resume?.after ?? null, match = j => made(j) ?? j.score, fits = j => j.score == null || j.score >= 40 || made(j) >= 40 || j.mine, best = (a, b) => (made(b) != null) - (made(a) != null) || match(b) - match(a), // a finished resume says more than the first look
  low = j => match(j) != null && match(j) < 60 && (made(j) != null ? j.resume.gap : j.gap) || '', ready = j => j.resume?.status === 'ready', place = j => j.places[0] || (j.remote ? 'Remote' : ''), fresh = j => Date.now() / 1000 - (j.posted || j.found) < 2 * 86400;
const worth = j => (made(j) != null ? 1000 : 0) + (match(j) ?? 30) + (ready(j) ? 8 : 0) + (j.autofill ? 4 : 0) + (fresh(j) ? 4 : 0), queue = () => open().filter(j => j.apply && fits(j)).sort((a, b) => later.has(a.id) - later.has(b.id) || worth(b) - worth(a));
const since = t => D.applied.filter(a => a.when * 1000 >= t).length, quiet = () => D.applied.filter(a => a.stage === 'applied' && Date.now() - a.when * 1000 > 21 * DAY);
const get = (p, d) => call(p).catch(() => d);
async function refresh() { [H, D] = await Promise.all([get('hunt/state', H || { jobs: [], settings: {}, counts: {}, added: [], profile: true, off: true }), get('dashboard/state', D || { applied: [], same: {}, goal: 5, name: '' })]); }
const api = async (p, b) => { const r = await call('dashboard/' + p, b); D = r; return r; };

// Pieces
const pill = (t, i, c = '') => put(el('span', 'pill ' + c), i && icon(i), el('span', '', t));
const fit = (j, size, width) => ring(match(j), 100, { size, width, text: match(j) ?? '…', label: match(j) == null ? 'Not compared with your profile yet' : made(j) != null ? `Your resume shows ${made(j)} out of 100 of what they ask for` : `First look: fits you ${j.score} out of 100` });
const tile = (c, title, i, ...k) => { const e = el('section', 'tile ' + c); if (title) e.append(put(el('h2'), i && icon(i), title)); return put(e, ...k); };
function count(e, to) { // counts up once, when the page opens
  if (calm() || !first || to < 2) { e.textContent = num(to); return e; } const t0 = performance.now(), f = t => { const p = Math.min(1, (t - t0) / 900); e.textContent = num(Math.round(to * (1 - (1 - p) ** 4))); if (p < 1) requestAnimationFrame(f); }; e.textContent = '0'; requestAnimationFrame(f); setTimeout(() => { e.textContent = num(to); }, 1100); return e;
}
function toast(text, ...acts) { $('.toast')?.remove(); const t = put(box('toast'), el('span', '', text), ...acts.map(([n, f]) => btn(n, 'small', async () => { t.remove(); await f(); }))); t.setAttribute('role', 'status'); document.body.append(t); clearTimeout(toast.t); toast.t = setTimeout(() => t.remove(), acts.length ? 12000 : 5000); return t; }
const wrong = e => toast(e.message || 'Something went wrong. Try again.');
const act = f => async (...a) => { try { await f(...a); } catch (e) { wrong(e); } };
function choose(name, options, value, f) { const g = el('div', 'seg'); g.setAttribute('role', 'group'); g.setAttribute('aria-label', name); for (const [v, t, n] of options) { const b = put(el('button'), t, n != null && el('span', 'n', num(n))); b.type = 'button'; b.setAttribute('aria-pressed', v === value); b.onclick = () => f(v); g.append(b); } return g; }
function state(j) { // where the resume stands, as one small picture
  const r = j.resume?.status; if (!H.tailor) return ''; return r === 'ready' ? pill('Resume ready', 'doc', 'good') : r === 'waiting' || r === 'working' ? pill('Writing resume', 'doc', 'busy') : r === 'failed' ? pill('Resume failed', 'alert', 'warn') : j.score != null ? pill('No resume yet', 'doc') : '';
}
function resume(j, c = '') {
  if (!H.tailor) return ''; const r = j.resume?.status, to = '/tailor?job=' + encodeURIComponent(j.id);
  if (!r || r === 'none') return btn('Write my resume', c, act(async e => { e.target.disabled = true; await call('tailor/make', { job: j.id }); toast('Your AI is writing the resume.'); await again(); }), 'doc');
  return link(r === 'ready' ? 'Resume' : r === 'failed' ? 'Try the resume again' : 'Writing resume…', c, to, 'doc');
}
function apply(j, c = '') { const a = link('Apply', 'pri ' + c, j.apply, '', true); a.addEventListener('click', () => { clicked = { id: j.id, company: j.company, when: Date.now() }; }); return a; }
const did = act(async j => { await api('applied', { id: j.id, on: true }); clicked = null; $('dialog.sheet')?.close(); redraw(); const g = since(monday()); toast(g === D.goal ? `${j.company} marked. That’s your goal for this week.` : `${j.company} marked as applied.`, ['Undo', act(async () => { await api('remove', { id: j.id }); redraw(); })]); });
const hide = act(async (j, e) => { e?.closest('.job')?.classList.add('gone'); await call('hunt/hide', { id: j.id, on: true }); $('dialog.sheet')?.close(); await again(); toast(`${j.title} hidden.`, ['Undo', act(async () => { await call('hunt/hide', { id: j.id, on: false }); await again(); })]); });

// Today
function hello() {
  const n = since(monday()), g = D.goal, w = box('hello'), h = el('h1'); h.id = 'title'; w.append(el('p', 'mute', new Date().toLocaleDateString([], { weekday: 'long', month: 'long', day: 'numeric' })), h);
  h.textContent = !open().length && H.now ? 'Finding jobs for you.' : n >= g ? `Goal reached${D.name ? ', ' + D.name : ''}.` : n ? `${g - n} more this week${D.name ? ', ' + D.name : ''}.` : `${D.name ? D.name + ', your' : 'Your'} next job starts here.`; return w;
}
function next() {
  const Q = queue(), t = tile('next', '', ''), j = Q[0]; t.setAttribute('aria-label', 'Next job');
  if (!j) { const e = tile('next empty', '', '', html(`<svg class="none" viewBox="0 0 200 130" aria-hidden="true"><rect x="38" y="30" width="124" height="80" rx="16"/><rect x="26" y="20" width="148" height="80" rx="16"/><circle cx="58" cy="50" r="12"/><path d="M82 46h60M82 60h38M46 80h108"/></svg>`), el('h2', 'big', H.now ? 'Looking through job boards' : 'You’re all caught up'), el('p', 'mute', H.now ? 'Matches appear here by themselves.' : 'New matches appear here by themselves.')); if (!H.now) e.append(link('Look for more roles', 'small', '/profile#search.roles', 'plus')); return e; }
  const top = box('who', mono(j.company, 'huge'), box('', el('p', 'mute', j.company), el('h2', 'big', j.title), box('pills', place(j) && pill(place(j), 'pin'), pill(ago(j.posted || j.found), 'clock', fresh(j) ? 'new' : ''), state(j)))), a = apply(j, 'big');
  const go = act(async x => { later.delete(x.id); later.add(x.id); keep(); const c = $('.next'); if (!calm()) { c.classList.add('away'); await new Promise(r => setTimeout(r, 260)); } draw(); $('.next .skip')?.focus({ preventScroll: true }); });
  put(t, box('top', el('span', 'tag', later.has(j.id) ? 'You saw this one' : 'Up next'), box('', only('open', 'See details', () => sheet(j)), only('hide', 'Hide this job', () => hide(j)))), box('mid', top, fit(j, 112, 11)), j.why && el('p', 'why', j.why), box('acts', a, resume(j, 'big'), Q.length > 1 && put(btn('Later', 'plain big skip', () => go(j)), icon('later')))); t.style.setProperty('--h', $('.mono', t).style.getPropertyValue('--h'));
  return box('deck' + (Q.length > 2 ? ' more' : Q.length > 1 ? ' two' : ''), t);
}
function week() {
  const n = since(monday()), g = D.goal, m = monday(), today = midnight(), r = ring(n, g, { kind: 'aim', size: 184, width: 20, label: `${n} of ${g} applications this week` }), b = $('b', r); b.replaceChildren(count(el('span', 'huge'), n), el('small', '', `of ${g}`));
  const days = box('week'); for (let i = 0; i < 7; i++) { const a = back(m, -i), z = back(m, -i - 1), k = D.applied.filter(x => x.when * 1000 >= a && x.when * 1000 < z).length, d = el('span', (k ? 'on' : '') + (a === today ? ' now' : ''), 'MTWTFSS'[i]); d.title = `${day(a, { weekday: 'long' })}: ${k}`; days.append(d); } days.setAttribute('aria-hidden', 'true');
  const set = act(async d => { await api('goal', { goal: g + d }); draw(); $(d > 0 ? '.goalup' : '.goaldown')?.focus({ preventScroll: true }); }), dn = only('minus', 'Lower the goal', () => set(-1), 'goaldown'), up = only('plus', 'Raise the goal', () => set(1), 'goalup'); dn.disabled = g <= 1; up.disabled = g >= 100; dn.replaceChildren(html('<svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M5.5 12h13"/></svg>'));
  return tile('goal' + (n >= g ? ' met' : ''), 'This week', 'target', box('steppers', dn, up), r, days);
}
// Bars with the exact number on hover, and a table for screen readers
function bars(L, { every = 1, name = '', tall = 150 } = {}) {
  const top = Math.max(4, ...L.map(x => x.n)), c = box('bars'), plot = box('plot'), tip = el('div', 'tip'); plot.style.height = tall + 'px'; plot.setAttribute('aria-hidden', 'true'); tip.hidden = true; plot.append(el('span', 'max', num(top)));
  L.forEach((x, i) => { const w = box('b' + (x.n ? '' : ' zero') + (x.now ? ' now' : '')), b = el('i'); b.style.height = x.n ? Math.max(4, x.n / top * 100) + '%' : ''; b.style.setProperty('--i', i / L.length); w.append(b); if (i % every === (L.length - 1) % every) w.append(el('small', '', x.short)); plot.append(w); const on = () => { tip.replaceChildren(el('b', '', num(x.n)), ' ' + x.label); tip.hidden = false; tip.style.left = Math.min(92, Math.max(8, (i + .5) / L.length * 100)) + '%'; }; w.onpointerenter = on; w.onpointerdown = on; });
  plot.onpointerleave = () => { tip.hidden = true; }; const t = el('table', 'sr'); t.append(el('caption', '', name)); for (const x of L) if (x.n) t.append(put(el('tr'), el('th', '', x.label), el('td', '', x.n))); return put(c, plot, tip, t);
}
const daily = n => { const t = midnight(), C = {}; for (const a of D.applied) { const k = midnight(a.when * 1000); C[k] = (C[k] || 0) + 1; } return Array.from({ length: n }, (_, i) => { const d = back(t, n - 1 - i); return { n: C[d] || 0, label: day(d, { weekday: 'short', month: 'short', day: 'numeric' }), short: n > 14 ? day(d, { month: 'numeric', day: 'numeric' }) : day(d, { weekday: 'narrow' }), now: d === t }; }); };
const monthly = () => Array.from({ length: 12 }, (_, i) => { const x = new Date(), a = new Date(x.getFullYear(), x.getMonth() - 11 + i, 1).getTime(), z = new Date(x.getFullYear(), x.getMonth() - 10 + i, 1).getTime(); return { n: D.applied.filter(y => y.when * 1000 >= a && y.when * 1000 < z).length, label: day(a, { month: 'long', year: 'numeric' }), short: day(a, { month: 'short' }), now: i === 11 }; });
// How applications narrow down. The heights are to scale.
function flow() {
  const N = STAGES.map(([k]) => D.applied.filter(a => RANK[a.best] >= RANK[k]).length), top = Math.max(1, N[0]), h = N.map(n => n ? Math.max(5, n / top * 116) : 0), X0 = [0, 142, 284], W = 16, mid = 62, c = box('flow'); let g = '<defs>';
  STAGES.forEach(([k], i) => { if (i < 2) g += `<linearGradient id="f${i}"><stop stop-color="var(--${k})" stop-opacity=".34"/><stop offset="1" stop-color="var(--${STAGES[i + 1][0]})" stop-opacity=".34"/></linearGradient>`; }); g += '</defs>';
  for (const i of [0, 1]) { const a = X0[i] + W, z = X0[i + 1], m = (a + z) / 2, p = h[i] / 2, q = h[i + 1] / 2; if (h[i] && h[i + 1]) g += `<path class="band" fill="url(#f${i})" d="M${a} ${mid - p}C${m} ${mid - p} ${m} ${mid - q} ${z} ${mid - q}V${mid + q}C${m} ${mid + q} ${m} ${mid + p} ${a} ${mid + p}z"/>`; else g += `<path class="wish" d="M${a + 8} ${mid}H${z - 8}"/>`; }
  STAGES.forEach(([k], i) => { g += h[i] ? `<rect class="post" x="${X0[i]}" y="${mid - h[i] / 2}" width="${W}" height="${h[i]}" rx="${Math.min(8, h[i] / 2)}" fill="var(--${k})"/>` : `<rect class="hollow" x="${X0[i] + 1}" y="${mid - 9}" width="${W - 2}" height="18" rx="7"/>`; });
  c.append(html(`<svg viewBox="0 0 300 124" aria-hidden="true">${g}</svg>`)); const l = box('legend'); STAGES.forEach(([k, t], i) => l.append(box(k, count(el('b'), N[i]), el('span', '', t)))); return put(c, l);
}
function radar() {
  const n = H.now, w = box('scan' + (n ? ' live' : '')), v = box('dish'); v.setAttribute('aria-hidden', 'true'); v.append(el('i'), el('i'), el('i'), icon('search')); const L = open().filter(fits).length, m = box('');
  if (n) m.append(el('b', '', n.step), el('p', 'mute', n.total ? `${n.done} of ${n.total}` : 'Starting')); else m.append(el('b', '', `${num(L)} open match${L === 1 ? '' : 'es'}`), el('p', 'mute', H.off ? 'The job hunt isn’t answering.' : !H.last ? 'Starting' : `Checked ${ago(H.last)}`));
  put(w, v, m); if (n && n.total) { const t = el('div', 'track'), i = el('i'); i.style.transform = `scaleX(${n.done / n.total})`; t.append(i); w.append(t); } else if (!n && !H.off) w.append(btn('Check now', 'small', act(async e => { e.currentTarget.disabled = true; await call('hunt/scan', {}); setTimeout(poll, 700); }), 'refresh')); return w;
}
function care() { // only what needs the person
  const L = []; for (const x of T.steps) if (!x.done) L.push(['alert', x.title, x.note || 'Needs your attention', x.link || '/?step=' + x.part, 'Fix', true]);
  if (H.problem && !H.now) L.push(['alert', 'The last search failed', H.problem]); if (H.note && !H.now) L.push(['spark', 'Your AI is busy', H.note]); if (X.place && (!X.place.path || X.place.problem)) L.push(['folder', X.place.path ? 'Your resume folder' : 'Where should resumes be saved?', X.place.problem || 'They stay there, even if you uninstall Job Hunter.', '/hunt#folder', 'Choose', !!X.place.problem]);
  if (X.ext && !X.ext.seen) L.push(['puzzle', 'Autofill is off', 'Add the extension, and it fills in forms for you.', '/autofill', 'Add']);
  if (X.up?.new && !X.up.code) L.push(['down', `Job Hunter ${X.up.new} is ready`, 'Takes about a minute. Your data stays.', '#settings', 'Update']);
  if (X.tales?.show) L.push(['spark', 'Tell the story behind your work', 'A few short questions about your jobs and projects. This is what makes a resume stand out.', () => talk(''), 'Start']);
  if (X.quick?.show) L.push(['target', 'Your jobs keep asking for these', `${X.quick.ask.length} quick questions. Each yes makes your resumes stronger.`, () => quick(false), 'Answer']);
  if (X.ask > 0) L.push(['doc', 'Fill in more of every form', `${X.ask} question${X.ask === 1 ? '' : 's'} many forms ask. Answer once, or skip.`, '/profile#answers.status', 'Answer']);
  const q = quiet().length; if (q > 2) L.push(['clock', `${q} have been quiet for 3 weeks`, 'Most employers never reply. It isn’t about you.', '#progress', 'See']);
  const w = box('care'); w.append(...L.slice(0, 4).map(([i, t, p, h, a, bad]) => { const e = box('ask' + (bad ? ' bad' : ''), icon(i), box('', el('b', '', t), el('p', 'mute', p))); if (h) e.append(typeof h === 'function' ? btn(a, 'small', h) : link(a, 'small', h)); return e; })); return L.length ? w : '';
}
const quick = old => quiz(X.quick, old, async (n, r) => { await extra(); if (n) toast(!r.resumes ? 'Saved.' : r.auto ? `Saved. ${r.resumes === 1 ? 'One resume is' : r.resumes + ' resumes are'} being rewritten, best match first.` : 'Saved. Resumes aren’t written by themselves, so press Update resume on a job you want.'); });
const talk = async only => { X.tales = await get('tailor/stories', X.tales); call('tailor/interview', {}).catch(() => {}); interview(X.tales, only, async (n, r) => { await extra(); if (n) toast(!r.resumes ? 'Saved.' : r.auto ? `Saved. ${r.resumes === 1 ? 'One resume is' : r.resumes + ' resumes are'} being rewritten with your answers.` : 'Saved. Resumes aren’t written by themselves, so press Update resume on a job you want.'); }); };
const today = () => [hello(), care(), box('bento', next(), week(), tile('daily', 'Last 14 days', 'chart', bars(daily(14), { name: 'Applications in the last 14 days', tall: 132 })), tile('path', 'Your applications', 'later', flow()), tile('search', 'Job search', 'search', radar()))];

// Jobs
function row(j) {
  const a = el('article', 'job'), t = el('button', 'open', j.title); t.type = 'button'; t.onclick = () => sheet(j); const meta = el('p', 'mute', [j.company, place(j)].filter(Boolean).join(' · ')), acts = box('acts'); a.dataset.id = j.id; if (D.same[j.id]) a.classList.add('done'); if (j.apply) acts.append(apply(j, 'small')); else acts.append(btn('Details', 'small', () => sheet(j)));
  acts.append(only('hide', 'Hide ' + j.title, e => hide(j, e.currentTarget))); return put(a, mono(j.company), box('what', put(el('h3'), t), meta, low(j) && el('p', 'mute gap', 'Asks for ' + low(j))), box('pills', fresh(j) && pill(ago(j.posted || j.found), 'clock', 'new'), state(j)), fit(j, 50, 5), acts, D.same[j.id] && pill('Applied', 'check', 'good')); // everything keeps its size, so the rows below don't move
}
const rows = new Map(), kept = j => { const s = JSON.stringify([j, ago(j.posted || j.found), D.same[j.id]]), r = rows.get(j.id); if (r?.s === s) return r.n; const n = row(j); rows.set(j.id, { s, n }); return n; };
const inside = (j, lo) => match(j) != null && match(j) >= lo && match(j) < (lo === 90 ? 101 : lo ? lo + 10 : 40);
function spread(L) { // how many jobs fit how well; a bar shows only those
  const B = [0, 40, 50, 60, 70, 80, 90].map(lo => ({ lo, n: L.filter(j => inside(j, lo)).length })), top = Math.max(1, ...B.map(b => b.n)), g = box('spread'); g.setAttribute('role', 'group'); g.setAttribute('aria-label', 'Show only jobs that fit this well');
  for (const b of B) { const e = el('button'), i = el('i'); e.type = 'button'; i.style.height = b.n ? Math.max(6, b.n / top * 100) + '%' : '3px'; e.append(el('span', 'n', b.n || ''), box('col', i), el('small', '', b.lo ? b.lo + '+' : '<40')); e.disabled = !b.n; e.setAttribute('aria-pressed', band === b.lo); e.setAttribute('aria-label', `${b.n} job${s(b.n)} from ${b.lo} to ${b.lo === 90 ? 100 : b.lo ? b.lo + 9 : 39}`); e.onclick = () => { band = band === b.lo ? null : b.lo; list(); }; g.append(e); } return g;
}
function jobs() {
  const i = el('input'), f = el('label', 'find'); i.type = 'search'; i.placeholder = 'Search'; i.value = query; i.setAttribute('aria-label', 'Search jobs'); i.oninput = () => { query = i.value; shown = 60; list(); }; f.append(icon('search'), i); const h = el('h1', '', 'Jobs'); h.id = 'title';
  setTimeout(list); return [box('head', h, link('Add a job', 'small', '/hunt#add', 'plus')), box('tools', box('tabs'), f, box('order')), tile('fits', 'How well they fit', 'target', box('here')), box('list')];
}
function list() {
  const L = $('.list'); if (!L) return; const here = new Set([...L.children].map(c => c.dataset.id)), all = H.jobs.filter(j => !j.hidden && (!D.same[j.id] || here.has(j.id))), A = all.filter(j => j.autofill), B = all.filter(j => !j.autofill), W = query.toLowerCase().split(/\s+/).filter(Boolean), mine = tab === 'auto' ? A : B, good = j => fits(j), n = x => x.filter(j => good(j) && !D.same[j.id]).length; // one that was just applied to stays in its place, so nothing moves under the pointer
  $('.tabs').replaceChildren(choose('How you apply', [['auto', AUTO, n(A)], ['hand', HAND, n(B)]], tab, v => { tab = v; band = null; shown = 60; list(); })); $('.order').replaceChildren(choose('Order', [['fit', 'Best match'], ['new', 'Newest']], sort, v => { sort = v; list(); }));
  const G = mine.filter(good); $('.fits .here').replaceChildren(spread(G.filter(j => !D.same[j.id]))); $('.fits').hidden = !G.some(j => match(j) != null);
  const has = j => W.every(w => `${j.title} ${j.company} ${j.places.join(' ')} ${j.remote ? 'remote' : ''}`.toLowerCase().includes(w)), hit = G.filter(j => has(j) && (band == null || inside(j, band))), bad = mine.filter(j => !good(j) && has(j)); hit.sort(best); if (sort === 'new') hit.sort((a, b) => (b.posted || b.found) - (a.posted || a.found));
  const N = hit.slice(0, shown).map(kept), sure = new Set(N); for (const c of [...L.children]) if (!sure.has(c)) c.remove(); N.forEach((n, i) => { if (L.children[i] !== n) L.insertBefore(n, L.children[i] || null); }); // rows that didn't change are never touched, so a click on one always counts
  if (hit.length > shown) L.append(btn(`Show ${Math.min(60, hit.length - shown)} more`, '', () => { shown += 60; list(); }));
  if (!hit.length) L.append(box('nothing', el('p', '', W.length || band != null ? 'No jobs match that.' : H.now ? 'Jobs appear here as they’re found.' : 'Nothing here yet.'), W.length || band != null ? btn('Show all', 'small', () => { query = ''; band = null; $('.find input').value = ''; list(); }) : link('Look for more roles', 'small', '/profile#search.roles', 'plus')));
  if (bad.length && band == null) L.append(btn(weak ? 'Hide weak matches' : `Show ${bad.length} weak match${bad.length === 1 ? '' : 'es'}`, 'plain', () => { weak = !weak; list(); }), ...(weak ? bad.map(kept) : []));
}
function sheet(j) { // everything about one job
  $('dialog.sheet')?.remove(); const d = el('dialog', 'sheet'), r = j.resume, shut = only('x', 'Close', () => d.close(), 'shut'), h = el('h2', 'big', j.title); h.id = 'sheet'; d.setAttribute('aria-labelledby', 'sheet');
  const say = (i, c, t) => t && box('say ' + c, icon(i), el('p', '', t)), bar = (t, v, c) => { const w = box('cmp ' + c), k = el('div', 'track'), i = el('i'); i.style.transform = `scaleX(${v / 100})`; k.append(i); return put(w, el('span', '', t), el('b', '', v), k); };
  put(d, shut, box('who', mono(j.company, 'huge'), box('', el('p', 'mute', j.company), h)), box('pills', ...j.places.slice(0, 4).map(p => pill(p, 'pin')), j.places.length > 4 && pill(`${j.places.length - 4} more`, 'pin'), !j.places.length && j.remote && pill('Remote', 'pin'), pill((j.posted ? 'Posted ' : 'Found ') + ago(j.posted || j.found), 'clock'), pill(j.autofill ? AUTO : HAND, j.autofill ? 'puzzle' : 'user')),
    box('match', fit(j, 96, 10), box('', el('b', '', match(j) == null ? 'Not compared yet' : match(j) >= 80 ? 'Strong fit' : match(j) >= 60 ? 'Good fit' : match(j) >= 40 ? 'A stretch' : 'Weak fit'), say('check', 'yes', j.why), say('dot', 'no', made(j) != null ? j.resume.gap && 'Asks for ' + j.resume.gap : j.gap && 'Not on your profile: ' + j.gap))),
    j.unknown && say('alert', 'warn', `This is on ${j.unknown}. Make sure it’s really the company’s website, and never pay to apply.`), r?.status === 'ready' && r.after != null && box('compare', el('h3', '', 'Your resume for this job'), r.before != null && bar('Before', r.before, ''), bar('Tailored', r.after, 'now')),
    box('acts', j.apply && apply(j, 'big'), resume(j, 'big')), box('minor', D.same[j.id] ? pill('Applied', 'check', 'good') : btn('I applied', 'plain', () => did(j), 'check'), j.url && link(j.via ? 'View on ' + j.via : 'Posting', 'plain', j.url, 'open', true), btn('Hide', 'plain', () => hide(j), 'hide')));
  d.onclick = e => { if (e.target === d) d.close(); }; d.onclose = () => d.remove(); document.body.append(d); d.showModal();
}

// Progress
const PICK = { all: 'All', applied: 'Waiting', interview: 'Interview', offer: 'Offer', closed: 'Closed' }; let pick = 'all', more = 12;
function line(a) {
  const r = el('article', 'app ' + a.stage), at = RANK[a.best], days = Math.floor((Date.now() - a.when * 1000) / DAY), c = a.stage === 'closed', set = v => act(async () => { await api('stage', { id: a.id, stage: v }); draw(); $(`[data-app="${CSS.escape(a.id)}"] [data-s="${v}"]`)?.focus({ preventScroll: true }); if (v === 'offer') cheer(); });
  r.dataset.app = a.id; const t = box('steps3'); t.setAttribute('role', 'group'); t.setAttribute('aria-label', `How far ${a.title} at ${a.company} got`);
  STAGES.forEach(([k, n], i) => { const b = put(el('button', 'st ' + k + (i <= at ? ' on' : '')), icon('check'), el('span', '', n)); b.type = 'button'; b.dataset.s = k; b.setAttribute('aria-pressed', a.stage === k); b.onclick = set(k); t.append(b); });
  const x = btn(c ? 'Closed' : 'Close', 'small plain end', set(c ? a.best : 'closed')); x.dataset.s = 'closed'; x.setAttribute('aria-pressed', c); x.title = c ? 'Open it again' : 'They said no, or it’s over';
  const n = el(a.url ? 'a' : 'span', '', a.title || 'Job'); if (a.url) { n.href = a.url; n.target = '_blank'; n.rel = 'noopener noreferrer'; }
  return put(r, mono(a.company), box('what', put(el('h3'), n), el('p', 'mute', [a.company, day(a.when * 1000)].filter(Boolean).join(' · '))), a.stage === 'applied' && days > 20 ? pill(`Quiet ${Math.floor(days / 7)} weeks`, 'clock') : '', t, x, only('x', `Remove ${a.title} at ${a.company}`, act(async () => { const o = { ...a }; await api('remove', { id: a.id }); draw(); toast(`${o.company} removed.`, ['Undo', act(async () => { await undo(o); draw(); })]); }), 'rm'));
}
async function undo(o) { const has = H.jobs.some(j => j.id === o.id); await api(has ? 'applied' : 'add', has ? { id: o.id, on: true } : { company: o.company, title: o.title, url: o.url, when: o.when }); const id = has ? o.id : D.applied.find(a => a.company === o.company && a.title === o.title)?.id; if (id && o.best !== 'applied') await api('stage', { id, stage: o.best }); if (id && o.stage === 'closed') await api('stage', { id, stage: 'closed' }); }
function progress() {
  const y = new Date(), stats = [['Today', since(midnight())], ['This month', since(new Date(y.getFullYear(), y.getMonth(), 1).getTime())], ['This year', since(new Date(y.getFullYear(), 0, 1).getTime())]], h = el('h1', '', 'Progress'), L = D.applied.filter(a => pick === 'all' || a.stage === pick), chart = range === 365 ? monthly() : daily(range); h.id = 'title';
  const t = tile('when', 'Applications', 'chart', choose('Period', [[14, '2 weeks'], [30, '30 days'], [365, '12 months']], range, v => { range = v; draw(); }), bars(chart, { every: range === 30 ? 5 : 1, name: 'Applications over time', tall: 190 })), all = tile('apps', 'All applications', 'mail');
  all.append(D.applied.length ? choose('Show', Object.entries(PICK).map(([k, v]) => [k, v, k === 'all' ? D.applied.length : D.applied.filter(a => a.stage === k).length]), pick, v => { pick = v; more = 12; draw(); }) : '', ...L.slice(0, more).map(line)); if (L.length > more) all.append(btn('Show more', '', () => { more += 30; draw(); }));
  if (!L.length) all.append(box('nothing', el('p', '', D.applied.length ? 'None right now.' : 'Jobs you apply to appear here by themselves.')));
  return [box('head', h, btn('Add one', 'small', adding, 'plus')), box('bento', ...stats.map(([n, v]) => tile('stat', '', '', count(el('b', 'huge'), v), el('span', 'mute', n))), t, tile('path', 'How far they got', 'later', flow()), all)];
}
function adding() { // an application made outside Job Hunter
  const d = el('dialog', 'small'), f = el('form'), F = {}, field = (k, l, o = {}) => { const w = el('label', 'f', l), i = F[k] = el('input'); i.type = 'text'; Object.assign(i, o); w.append(i); return w; }, m = el('p', 'note'), x = new Date(), iso = `${x.getFullYear()}-${String(x.getMonth() + 1).padStart(2, '0')}-${String(x.getDate()).padStart(2, '0')}`; m.hidden = true; m.setAttribute('role', 'alert'); const h = el('h2', '', 'Add an application'); h.id = 'adding'; d.setAttribute('aria-labelledby', 'adding');
  f.onsubmit = async e => { e.preventDefault(); const w = F.when.value; try { await api('add', { company: F.company.value, title: F.title.value, url: F.url.value, when: w && w !== iso ? new Date(w + 'T12:00').getTime() / 1000 : undefined }); } catch (e) { m.textContent = e.message; m.hidden = false; return; } d.close(); draw(); };
  const ok = el('button', 'btn pri', 'Add'); put(f, h, field('company', 'Company', { required: true, maxLength: 300 }), field('title', 'Job title', { required: true, maxLength: 300 }), field('when', 'Applied on', { type: 'date', value: iso, max: iso }), field('url', 'Link (optional)'), m, box('acts', ok, btn('Cancel', 'plain', () => d.close()))); d.append(f); d.onclose = () => d.remove(); document.body.append(d); d.showModal(); F.company.focus();
}

// Settings
function updates(one) {
  const u = X.up; if (!u) return ''; const p = u.going ? 'Updating. This page opens again by itself.' : u.problem || (u.code ? 'This folder holds the source code. Update it with git.' : u.new ? `Version ${u.new} is ready. Takes about a minute, and your data stays.` : `You have version ${u.version}.`);
  const b = u.code ? '' : btn(u.going ? 'Updating' : u.new ? 'Update' : 'Check now', 'small' + (u.new ? ' pri' : ''), act(async () => { b.disabled = true; const had = u.new; try { X.up = await call(had ? 'update/install' : 'update/check', {}); } finally { b.disabled = false; } redraw(); if (X.up.going) watch(); else if (!had && !X.up.new && !X.up.problem) toast('You have the newest version.'); })); if (b) b.disabled = u.going;
  const e = one(['down', '#0f7a6c', '#2fc3a8'], 'Updates', p, b); e.classList.add('updates'); if (u.problem) e.classList.add('bad'); e.querySelector('p').setAttribute('role', 'status'); return e;
}
let watching = false;
async function watch() { // until the new version answers, or this one says why it stayed
  if (watching) return; watching = true;
  for (;;) {
    await new Promise(r => setTimeout(r, 1500));
    try { const u = await call('update'); if (!u.going) { X.up = u; watching = false; return redraw(); } } catch { try { if ((await fetch('/ping')).ok) return location.reload(); } catch { /* it is restarting */ } }
  }
}
function settings() {
  const h = el('h1', '', 'Settings'); h.id = 'title'; const ICON = { ai: ['spark', '#8a35d0', '#d1338f'], profile: ['user', '#ff8a1f', '#f0436a'], hunt: ['search', '#067a4b', '#22b98b'], autofill: ['puzzle', '#3b3fd8', '#2f9bff'] }, badge = ([i, a, b]) => { const e = put(el('span', 'badge'), icon(i)); e.style.background = `linear-gradient(145deg,${a},${b})`; return e; };
  const go = (k, t, p, href, bad) => { const a = el('a', 'tile set' + (bad ? ' bad' : '')); a.href = href; return put(a, badge(k), box('', el('b', '', t), el('p', 'mute', p))); }, one = (k, t, p, c) => { const e = tile('set wide', '', '', badge(k), box('', el('b', '', t), p && el('p', 'mute', p)), c); return e; };
  let theme = 'auto'; try { theme = localStorage.getItem('theme') || 'auto'; } catch { /* storage is off */ }
  const sw = el('input', 'switch'); sw.type = 'checkbox'; sw.setAttribute('role', 'switch'); sw.setAttribute('aria-label', 'Write resumes and cover letters by themselves'); sw.checked = !!X.auto; sw.onchange = act(async () => { try { await call('tailor/auto', { on: sw.checked }); X.auto = sw.checked; } catch (e) { sw.checked = !sw.checked; throw e; } });
  const NAME = { ai: 'Your AI', profile: 'Your profile', hunt: 'Job search', autofill: 'Extension and saved answers' }, f = el('nav', 'foot'); f.setAttribute('aria-label', 'About'); for (const [t, u] of [['Setup directions', '/setup'], ['Privacy', '/privacy'], ['Uninstall', '/?uninstall']]) { const a = el('a', '', t); a.href = u; f.append(a); } f.append(el('span', '', 'Version ' + T.version));
  return [box('head', h), box('sets', ...T.steps.map(x => go(ICON[x.part] || ['gear', '#63636a', '#8a8a90'], NAME[x.part] || x.title, x.done ? x.part === 'hunt' ? 'Sources, schedule and resume folder' : x.note || 'Ready' : x.note || 'Needs your attention', x.link || '/?step=' + x.part, !x.done)),
    H.tailor && one(['doc', '#0062cc', '#21b4ff'], 'Write resumes by themselves', 'For every new job, with a cover letter. Uses your AI plan.', sw), one(['sun', '#48484c', '#8a8a90'], 'Appearance', '', choose('Appearance', [['auto', 'Auto'], ['light', 'Light'], ['dark', 'Dark']], theme, v => { try { v === 'auto' ? localStorage.removeItem('theme') : localStorage.setItem('theme', v); } catch { /* storage is off */ } document.documentElement.style.colorScheme = v === 'auto' ? '' : v; draw(); })), updates(one)), tales(X.tales, talk), told(X.quick, quick), fills(() => { if (view === 'settings') draw(); extra(); }, toast), f];
}
function cheer() { // for an offer, and nothing else
  if (calm()) return; const c = box('cheer'); c.setAttribute('aria-hidden', 'true'); for (let i = 0; i < 46; i++) { const p = el('i'); p.style.cssText = `--x:${Math.random() * 100}vw;--d:${(Math.random() * .5).toFixed(2)}s;--r:${Math.round(Math.random() * 900)}deg;--k:var(--${['applied', 'interview', 'offer', 'fit'][i % 4]})`; c.append(p); } document.body.append(c); setTimeout(() => c.remove(), 3200);
}

// The page around them
const VIEWS = { today: ['Today', 'home', today], jobs: ['Jobs', 'jobs', jobs], progress: ['Progress', 'chart', progress], settings: ['Settings', 'gear', settings] }, where = () => VIEWS[location.hash.slice(1)] ? location.hash.slice(1) : 'today';
const keep = () => { try { sessionStorage.setItem('later', JSON.stringify([...later].slice(-200))); } catch { /* storage is off */ } };
let down = false, held = false; // nothing is redrawn between pressing and letting go
for (const [e, v] of [['pointerdown', true], ['pointerup', false], ['pointercancel', false]]) addEventListener(e, () => { if (v) down = true; else setTimeout(() => { down = false; if (held) { held = false; redraw(); } }, 60); }, true);
function draw() { last = print(); calmed = still(); page.classList.toggle('still', !first); page.dataset.view = view; page.replaceChildren(...VIEWS[view][2]().filter(Boolean)); document.title = VIEWS[view][0] + ' · Job Hunter'; document.querySelectorAll('.bar a').forEach(a => a.hash === '#' + view ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current')); }
function go() { const v = where(); if (v === view) return; const f = () => { view = v; first = true; draw(); first = false; scrollTo(0, 0); }; if (document.startViewTransition && !calm() && view) { const t = document.startViewTransition(f); for (const p of [t.ready, t.finished]) p.catch(() => {}); } else f(); }
const still = () => JSON.stringify([X, H.last, H.note, H.problem, D, H.jobs.map(j => [j.id, j.score, j.hidden, j.resume])]); let calmed = '';
const print = () => JSON.stringify([H.now, H.last, H.note, H.problem, D, H.jobs.map(j => [j.id, j.score, j.hidden, j.resume])]);
async function again() { await refresh(); if (print() !== last) redraw(); }
const name = e => e && [e.closest('[data-app]')?.dataset.app, e.getAttribute('aria-label') || e.textContent].join('|');
function redraw() {
  if (down) { held = true; return; } const y = scrollY, f = page.contains(document.activeElement) ? name(document.activeElement) : null, t = $('.tile.search');
  if (view === 'jobs') { last = print(); list(); } else if (view === 'today' && t && queue().length && still() === calmed) { last = print(); t.replaceChildren(t.firstElementChild, radar()); } else draw(); // while it searches, only that tile moves
  if (f && !page.contains(document.activeElement)) [...page.querySelectorAll('button,a')].find(e => name(e) === f)?.focus({ preventScroll: true }); scrollTo(0, y);
}
async function poll() { clearTimeout(timer); await refresh(); if (print() !== last && !document.querySelector('dialog[open]') && !(document.activeElement?.closest('.board') && document.activeElement.matches('input'))) redraw(); asked(); timer = setTimeout(poll, H.now ? 1500 : 15000); }
function asked() { // back from a form that the extension couldn't mark
  if (!clicked || document.hidden || Date.now() - clicked.when < 8000) return; const c = clicked; clicked = null; const j = H.jobs.find(j => j.id === c.id); if (j && !D.same[c.id]) toast(`Did you apply to ${c.company}?`, ['Yes', () => did(j)], ['Not yet', () => {}]);
}
export default async function (m, status) {
  T = status; main = m; document.head.append(html('<link rel="stylesheet" href="/parts/dashboard/board.css">')); document.body.classList.add('free', 'dash'); try { later = new Set(JSON.parse(sessionStorage.getItem('later')) || []); } catch { /* storage is off */ }
  for (const i of ['title', 'sub', 'box', 'steps']) document.getElementById(i)?.remove(); main.classList.add('board'); page = el('div'); page.id = 'page'; const n = el('nav', 'bar'), a = el('a', 'home'); n.setAttribute('aria-label', 'Dashboard'); a.href = '#today'; a.append(html(LOGO), el('b', '', 'Job Hunter')); const g = box('go'); for (const [k, [t, i]] of Object.entries(VIEWS)) { const x = put(el('a'), icon(i), el('span', '', t)); x.href = '#' + k; g.append(x); } n.append(a, g); document.body.prepend(n); main.append(page);
  await refresh(); addEventListener('hashchange', go); addEventListener('visibilitychange', () => { if (!document.hidden) poll(); }); go(); timer = setTimeout(poll, H.now ? 1500 : 15000);
  extra(true); addEventListener('visibilitychange', () => { if (!document.hidden) extra(); });
}
async function extra(first) { // what isn't about jobs, again whenever the person comes back
  const before = JSON.stringify(X), [p, e, t, c, up, quick, S] = await Promise.all([get('documents/place'), get('autofill/state'), get('tailor/state'), get('profile/common'), get('update'), get('tailor/questions'), get('tailor/stories'), filled()]); X = { place: p, ext: e && { ...e, seen: !!e.seen }, auto: t?.auto?.on, ask: c?.left, up, quick, tales: S }; if (up?.going) watch();
  if ((first || view === 'settings' || JSON.stringify(X) !== before) && ['today', 'settings'].includes(view) && !$('dialog[open]')) redraw();
}
