import { call as api, el } from '/web/api.js';
import { foot, load, strip } from '/web/steps.js';
import { icon } from '/web/look.js';
import { ROLES } from '/parts/profile/roles.js';
const call = (p, b) => api('profile/' + p, b), $ = i => document.getElementById(i);
const blank = { contact: {}, education: [{}], work: [], projects: [], skills: [], extras: [], search: { roles: [], types: [], cities: [], start: '' }, answers: {}, from: {}, confirmed: false };
let last = true, S, missing = [], ready = false, total = 15, fresh = new Set(), reading = false;
const at = p => p.split('.').reduce((o, k) => o?.[k], S), put = (p, v) => { const k = p.split('.'), l = k.pop(); k.reduce((o, x) => o[x] ??= {}, S)[l] = v; };
const btn = (t, c, f) => { const b = el('button', 'btn ' + c, t); b.type = 'button'; b.onclick = f; return b; };

// Saving: every change, shortly after typing stops. The answer says what is still missing.
let timer, chain = Promise.resolve();
function changed(p, ms = 350) { if (p) delete S.from[p]; clearTimeout(timer); timer = setTimeout(save, ms); }
function save() { clearTimeout(timer); timer = null; return chain = chain.then(async () => { try { const r = await call('save', { form: S }); missing = r.missing; ready = r.ready; mark(); } catch { $('left').textContent = 'Not saved. Job Hunter isn’t answering. Trying again…'; timer = setTimeout(save, 3000); } }); }
addEventListener('pagehide', () => { if (timer) save(); });
function mark() {
  const need = new Set(missing.map(m => m.at));
  document.querySelectorAll('[data-at]').forEach(f => { const p = f.dataset.at, n = need.has(p) && !!(S.resume || S.typed), t = f.querySelector('.tag'); f.classList.toggle('need', n); f.querySelector('input,select,textarea')?.setAttribute('aria-invalid', n); if (t) t.textContent = n ? 'Needed' : { resume: 'From resume', suggested: 'Suggested' }[S.from[p]] || ''; });
  tabs();
  $('left').textContent = reading ? 'Reading your resume…' : page !== 'check' || !missing.length ? '' : `${missing.length} left`;
  const n = $('next'), i = PAGES.findIndex(x => x[0] === page), end = page === 'check'; n.disabled = reading; $('prev').hidden = !i; $('prev').onclick = () => turn(PAGES[i - 1][0]); n.hidden = page === 'resume' && !S.resume && !S.typed;
  n.textContent = !end ? 'Continue' : missing.length ? 'Go to what’s left' : S.confirmed ? 'Done' : 'It’s all true'; n.onclick = async () => { if (!end) return turn(PAGES[i + 1][0]); if (missing.length) return jump(missing[0].at); if (!S.confirmed) { S.confirmed = true; draw(); await save(); } if (ready) location.assign('/'); }; sum();
}
// One small screen at a time
const PAGES = [['resume', 'Your profile', 'doc', 'Start with your resume. Most of this fills itself in.'], ['you', 'About you', 'user', ''], ['school', 'Education', 'school', ''], ['work', 'Experience', 'jobs', 'Internships, research, volunteering and clubs all count.'], ['skills', 'Skills', 'spark', ''], ['want', 'Jobs you want', 'target', ''], ['ask', 'Every form asks this', 'alert', 'Only you can answer these. They never go to your AI.'], ['self', 'Many forms ask this too', 'plus', 'Optional. Anything you skip stays blank on forms. These never go to your AI.'], ['check', 'Is this right?', 'check', 'Your resumes will use only what’s here.']]; let page = 'resume';
const pageOf = at => document.querySelector(`[data-at="${at}"]`)?.closest('[data-p]')?.dataset.p;
function tabs() {
  const bad = new Set(S.resume || S.typed ? missing.map(m => pageOf(m.at)) : []); $('tabs').replaceChildren(...PAGES.map(([k, t, i]) => { const b = el('button', bad.has(k) ? 'bad' : S.resume || S.typed ? 'full' : ''); b.type = 'button'; b.append(icon(i), el('span', 'sr', t + (bad.has(k) ? ', something is missing' : ''))); b.title = t; b.disabled = reading || !(S.resume || S.typed); if (k === page) b.setAttribute('aria-current', 'step'); b.onclick = () => turn(k); return b; }));
}
function turn(k, move = true) { if (page === 'self' && k !== 'self' && !S.asked) { S.asked = true; changed(null, 0); } page = k; const p = PAGES.find(x => x[0] === k); document.querySelectorAll('[data-p]').forEach(e => { e.hidden = e.dataset.p !== k; }); $('head').textContent = p[1]; $('lead').textContent = p[3]; $('lead').hidden = !p[3]; if (move) { scrollTo(0, 0); $('head').tabIndex = -1; $('head').focus({ preventScroll: true }); $('form').animate?.([{ opacity: 0, transform: 'translateX(24px)' }, { opacity: 1, transform: 'none' }], { duration: matchMedia('(prefers-reduced-motion:reduce)').matches ? 0 : 420, easing: 'cubic-bezier(.22,.8,.22,1)' }); } mark(); }
function sum() { // the last screen: what was filled in, and what is left
  const b = $('sum'); if (!b) return; const n = f => S[f].length, c = [['school', S.education.filter(e => e.school).length, 'school', 'schools'], ['work', n('work'), 'job', 'jobs'], ['work', n('projects'), 'project', 'projects'], ['skills', S.skills.reduce((a, g) => a + (g.items || []).length, 0), 'skill', 'skills'], ['want', (S.search.roles || []).length, 'role', 'roles'], ['want', (S.search.cities || []).length, 'place', 'places']];
  b.replaceChildren(...c.map(([p, v, a, z]) => { const x = btn('', 'num', () => turn(p)); x.append(el('b', '', v), el('span', '', v === 1 ? a : z)); return x; })); const m = $('rest'); m.hidden = !missing.length; m.replaceChildren(...missing.map(x => btn(x.label, 'small', () => jump(x.at))));
}
function jump(p) { const k = pageOf(p); if (k && k !== page) turn(k); const f = document.querySelector(`[data-at="${p}"]`); if (!f) return; f.scrollIntoView({ block: 'center', behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth' }); (f.querySelector('input,select,textarea,button') || f).focus({ preventScroll: true }); }

// Fields
let ids = 0;
function wrap(p, label, { req, span = '', hint } = {}) { const f = el('div', 'f ' + span), l = el('label', '', label); f.dataset.at = p; if (req) { const r = el('span', 'req', '*'); r.setAttribute('aria-hidden', 'true'); l.append(r); } l.append(el('span', 'tag')); f.append(l); if (hint) f.hint = hint; if (fresh.has(p)) { f.classList.add('new'); f.style.setProperty('--i', [...fresh].indexOf(p)); } return [f, l]; }
function text(p, label, o = {}) { const [f, l] = wrap(p, label, o), i = el(o.area ? 'textarea' : 'input'); i.id = l.htmlFor = 'i' + ++ids; if (!o.area) i.type = o.type || 'text'; i.value = at(p) || ''; if (o.ph) i.placeholder = o.ph; if (o.auto) i.autocomplete = o.auto; if (o.req) i.required = true; i.oninput = () => { put(p, i.value); o.on?.(i.value); changed(p); }; f.append(i); return f; }
function grow(t) { const g = () => { t.style.height = 'auto'; t.style.height = t.scrollHeight + 2 + 'px'; }; if (!CSS.supports('field-sizing', 'content')) { t.addEventListener('input', g); requestAnimationFrame(g); } return t; }
function chips(p, label, o = {}) {
  const [f, l] = wrap(p, label, o), box = el('div', 'chips'), i = el('input'); i.type = 'text'; i.id = l.htmlFor = 'i' + ++ids; i.placeholder = o.ph || 'Add another'; const list = () => at(p) || [];
  const draw = () => { box.querySelectorAll('.chip').forEach(c => c.remove()); for (const v of list()) { const c = el('span', 'chip', v), x = el('button', '', '×'); x.type = 'button'; x.setAttribute('aria-label', 'Remove ' + v); x.onclick = () => { f.set(list().filter(y => y !== v)); i.focus(); }; c.append(x); i.before(c); } };
  const add = () => { const v = (o.commas ? i.value.split(',') : [i.value]).map(x => f.fix ? f.fix(x.trim()) : x.trim()).filter((x, n, a) => x && a.indexOf(x) === n && !list().includes(x)); i.value = ''; if (v.length) f.set([...list(), ...v]); else o.onchange?.(); };
  f.set = v => { put(p, v); draw(); changed(p, 0); o.onchange?.(); }; f.add = add;
  i.onkeydown = e => { if (e.key === 'Enter' || e.key === ',' && o.commas) { e.preventDefault(); add(); } else if (e.key === 'Backspace' && !i.value && list().length) f.set(list().slice(0, -1)); }; if (!o.keep) i.onblur = add; box.append(i); f.append(box); draw(); return f;
}
// Roles: search or browse the whole list, or add your own.
function roles(p, label, o) {
  const f = chips(p, label, { ...o, keep: true, onchange: () => show() }), i = f.querySelector('input'), box = el('div', 'roles'), open = new Set(), all = Object.values(ROLES).flat(); box.id = 'i' + ++ids; box.hidden = true; i.autocomplete = 'off';
  const more = btn('', 'small', () => { box.hidden = !box.hidden; show(); }); more.style.marginTop = '10px'; more.setAttribute('aria-controls', box.id);
  const pill = v => { const b = btn(v, 'small', () => { const on = (at(p) || []).includes(v); f.set(on ? at(p).filter(x => x !== v) : [...at(p) || [], v]); }); b.dataset.role = v; return b; };
  let last;
  function show() {
    const q = i.value.trim(), words = q.toLowerCase().split(/\s+/).filter(Boolean); if (q) box.hidden = false; more.textContent = box.hidden ? `Browse all ${all.length} roles` : 'Close the list'; more.setAttribute('aria-expanded', !box.hidden);
    if (q !== last) { last = q; box.replaceChildren();
      if (q) { // roles whose title has a word starting with each typed word, best matches first
        const hit = Object.values(ROLES).flat().filter(v => { const w = v.toLowerCase().split(/[^a-z0-9+.#&]+/); return words.every(x => w.some(y => y.startsWith(x))); }).sort((a, b) => b.toLowerCase().startsWith(q.toLowerCase()) - a.toLowerCase().startsWith(q.toLowerCase())), g = el('div', 'picks');
        if (!all.some(v => v.toLowerCase() === q.toLowerCase())) g.append(btn(`Add “${q}”`, 'small pri', () => { f.add(); i.focus(); })); g.append(...hit.map(pill)); box.append(g); }
      else for (const [k, list] of Object.entries(ROLES)) { const d = el('details'), s = el('summary', '', k), g = el('div', 'picks'), n = el('span', 'mute'); s.append(n); n.dataset.group = k; g.append(...list.map(pill)); d.open = open.has(k); d.ontoggle = () => d.open ? open.add(k) : open.delete(k); d.append(s, g); box.append(d); }
    }
    const have = at(p) || []; box.querySelectorAll('[data-role]').forEach(b => b.setAttribute('aria-pressed', have.includes(b.dataset.role))); box.querySelectorAll('[data-group]').forEach(n => { const c = ROLES[n.dataset.group].filter(v => have.includes(v)).length; n.textContent = c ? ` ${c} picked` : ''; });
  }
  i.addEventListener('input', show); f.fix = v => all.find(x => x.toLowerCase() === v.toLowerCase()) || v; f.append(more, box); show(); return f;
}
const PN = 'Prefer not to say';
function picks(p, label, options, o = {}) { // one choice, or several with o.many
  const f = el('div', 'f s6'), l = el('div', 'lab', label), box = el('div', 'picks'); f.dataset.at = p; l.id = 'i' + ++ids; box.setAttribute('role', 'group'); box.setAttribute('aria-labelledby', l.id); if (o.req) l.append(el('span', 'req', '*')); l.append(el('span', 'tag'));
  const draw = () => [...box.children].forEach((b, n) => b.setAttribute('aria-pressed', o.many ? (at(p) || []).includes(options[n]) : at(p) === options[n]));
  for (const v of options) box.append(btn(v, 'small', () => { const c = at(p); put(p, o.many ? (c || []).includes(v) ? c.filter(x => x !== v) : v === PN ? [PN] : [...(c || []).filter(x => x !== PN), v] : c === v && !o.req ? '' : v); draw(); o.on?.(); changed(p, 0); })); draw(); f.append(l); if (o.hint) { const h = el('p', 'mute', o.hint); h.id = 'i' + ++ids; box.setAttribute('aria-describedby', h.id); f.append(h); } f.append(box);
  if (o.own) { const i = el('input'); i.type = 'text'; i.placeholder = o.own; i.setAttribute('aria-label', label + ': ' + o.own); i.style.marginTop = '8px'; const show = () => { i.value = options.includes(at(p)) ? '' : at(p) || ''; }; i.oninput = () => { put(p, i.value); draw(); changed(p); }; box.addEventListener('click', show); show(); f.append(i); } return f;
}
const section = (title, sub, ...kids) => { const s = el('section', 'card'); if (title) s.append(el('h2', '', title)); if (sub) s.append(el('p', 'mute', sub)); s.append(...kids); return s; }, grid = (...k) => { const g = el('div', 'grid'); g.append(...k); return g; };

function entry(kind, n) {
  const x = S[kind][n], p = `${kind}.${n}.`, job = kind === 'work', box = el('div', 'entry'), head = el('div', 'head'), acts = el('div', 'acts'), name = el('b', '', (job ? x.title || x.org : x.name) || (job ? 'New job' : 'New project')), rename = () => { name.textContent = (job ? x.title || x.org : x.name) || '…'; };
  const main = btn('Main', 'small', () => { x.main = !x.main; main.setAttribute('aria-pressed', !!x.main); changed(null, 0); }); main.setAttribute('aria-pressed', !!x.main); main.title = 'Use this first on resumes'; acts.append(main, btn('Remove', 'small plain', () => { S[kind].splice(n, 1); S.from = Object.fromEntries(Object.entries(S.from).filter(([k]) => !k.startsWith(kind + '.'))); draw(); changed(null, 0); })); head.append(name, acts);
  const f = job ? [text(p + 'title', 'Job title', { req: true, on: rename }), text(p + 'org', 'Company', { req: true, on: rename }), text(p + 'place', 'Place', { span: 's2' }), text(p + 'start', 'Start', { span: 's2', ph: 'May 2025' }), text(p + 'end', 'End', { span: 's2' })]
    : [text(p + 'name', 'Project name', { req: true, on: rename }), text(p + 'link', 'Link'), text(p + 'start', 'Start', { ph: 'Jan 2026' }), text(p + 'end', 'End'), chips(p + 'tools', 'Tools', { span: 's6', commas: true })];
  const pts = el('div'); pts.dataset.at = p + 'points'; pts.append(el('p', 'lab', 'What you did')); x.points ??= [];
  x.points.forEach((q, i) => {
    const r = el('div', 'pt' + (q.check ? ' need' : '')), t = grow(el('textarea')); t.rows = 1; t.value = q.text; t.setAttribute('aria-label', `Point ${i + 1}`); t.oninput = () => { q.text = t.value; changed(); }; if (fresh.has(p + 'points')) { r.classList.add('new'); r.style.setProperty('--i', [...fresh].indexOf(p + 'points') + i); }
    r.append(t); if (q.check) r.append(btn('This is true', 'small', () => { q.check = false; draw(); changed(null, 0); })); const del = btn(q.check ? 'Remove' : '×', 'small plain', () => { x.points.splice(i, 1); draw(); changed(null, 0); }); del.setAttribute('aria-label', `Remove point ${i + 1}`); r.append(del); pts.append(r);
  });
  const row = el('div', 'acts'), notes = el('div'); row.append(btn('Add a point', 'small', () => { x.points.push({ text: '' }); draw(); [...document.querySelectorAll(`[data-at="${p}points"] textarea`)].pop()?.focus(); }), btn('Write from my notes', 'small', () => {
    const t = grow(el('textarea')), say = el('p', 'mute', 'Say what you did in your own words. Your AI turns it into points, and you check each one.'), go = btn('Make points', 'small pri', async () => { if (!t.value.trim()) return t.focus(); go.disabled = true; go.textContent = 'Writing…'; let r; try { r = await call('facts', { title: name.textContent, notes: t.value }); } catch { r = { error: 'Something went wrong. Try again.' }; } if (r.error) { say.textContent = r.error; go.disabled = false; go.textContent = 'Try again'; return; } x.points.push(...r.points); draw(); changed(null, 0); }); t.rows = 3; t.setAttribute('aria-label', 'Your notes'); notes.replaceChildren(say, t, go); go.style.marginTop = '10px'; t.focus();
  })); box.append(head, grid(...f), pts, row, notes); return box;
}
function list(kind, title, sub, add) { const s = section(title, sub, ...S[kind].map((_, n) => entry(kind, n))), b = btn(add, 'small', () => { S[kind].push({ points: [] }); S.typed = true; draw(); changed(null, 0); jump(`${kind}.${S[kind].length - 1}.${kind === 'work' ? 'title' : 'name'}`); }); b.style.marginTop = '18px'; s.append(b); return s; }
function draw() {
  if (!S.skills.length) S.skills = [{ group: 'Skills', items: [] }];
  const e = S.education, school = n => { const p = `education.${n}.`, b = el('div', n ? 'entry' : ''), r = n === 0; b.append(grid(text(p + 'school', 'School', { req: r }), text(p + 'degree', 'Degree', { req: r, ph: 'Bachelor of Science' }), text(p + 'field', 'Major'), text(p + 'end', 'Graduation date', { req: r, ph: 'May 2027' }), text(p + 'start', 'Start'), text(p + 'gpa', 'GPA'))); if (n) b.append(btn('Remove', 'small plain', () => { e.splice(n, 1); draw(); changed(null, 0); })); return b; };
  const c = (k, l, o) => text('contact.' + k, l, o), YN = ['Yes', 'No'], asian = picks('answers.asian', 'Which part of Asia? Some forms ask', ['East Asian', 'South Asian', 'Southeast Asian', 'Central Asian']), part = () => { asian.hidden = !(at('answers.race') || []).includes('Asian'); }; part(); if (S.answers.veteran === 'Yes') S.answers.veteran = 'Protected veteran'; // an earlier version asked only about protected
  const job = section('About the work', '', grid(
    picks('answers.status', 'Your status in the United States', ['U.S. citizen', 'Green card holder', 'Student visa', 'Work visa', 'Refugee or asylee', 'Other'], { hint: 'For questions about citizenship, green cards and export rules.' }),
    picks('answers.onsite', 'Would you work in an office, full-time or some days?', YN), picks('answers.relocate', 'Would you move for a job?', YN), picks('answers.adult', 'Are you 18 or older?', YN), picks('answers.license', 'Do you have a driver’s license?', YN),
    picks('answers.before', 'Have you worked anywhere that isn’t in this profile?', YN, { hint: 'If not, “Have you worked here before?” can be answered for you.' }),
    picks('answers.heard', 'How do you usually hear about jobs?', ['Company website', 'Job board', 'LinkedIn', 'Indeed', 'Handshake', 'Glassdoor', 'Google search', 'University or career fair', 'Friend or employee', 'Social media'], { hint: 'Used on every form, so change it there when a job was different.' }),
    text('answers.preferred', 'Preferred first name', { ph: 'If it isn’t your first name' }), text('answers.salary', 'Desired yearly pay', { ph: '$70,000' })));
  const self = section('', '', grid(picks('answers.pronouns', 'Pronouns', ['She/her', 'He/him', 'They/them', PN], { own: 'Or type your own' }), picks('answers.gender', 'Gender', ['Woman', 'Man', 'Non-binary', PN]),
    picks('answers.race', 'Race and ethnicity', ['American Indian or Alaska Native', 'Asian', 'Black or African American', 'Hispanic or Latino', 'Middle Eastern or North African', 'Native Hawaiian or Pacific Islander', 'White', PN], { many: true, on: part, hint: 'Choose all that apply. If you leave out Hispanic or Latino, forms that ask get “No”.' }), asian,
    picks('answers.veteran', 'Military service', ['Not a veteran', 'Protected veteran', 'Veteran, but not protected', PN], { hint: 'Protected: disabled, recently separated, or with a wartime, campaign or service medal.' }), picks('answers.disability', 'Disability', ['Yes', 'No', PN], { hint: 'Now or in the past.' }),
    picks('answers.trans', 'Are you transgender?', ['Yes', 'No', PN]), picks('answers.orientation', 'Sexual orientation', ['Straight', 'Gay', 'Lesbian', 'Bisexual', 'Pansexual', 'Queer', 'Asexual', PN])));
  const both = el('div'); both.dataset.at = 'experience'; both.tabIndex = -1; both.append(list('work', 'Jobs and roles', 'Mark the ones that matter most as Main.', 'Add a job'), list('projects', 'Projects', '', 'Add a project'));
  const skills = section('', '', grid(...S.skills.map((g, n) => chips(`skills.${n}.items`, g.group || 'Skills', { span: 's6', commas: true })), chips('extras', 'Certifications, awards and languages', { span: 's6' })));
  const schools = section('', '', ...e.map((_, n) => school(n))), as = btn('Add a school', 'small', () => { e.push({}); draw(); changed(null, 0); }); as.style.marginTop = '16px'; schools.append(as);
  const sure = el('section', 'card'), l = el('label', 'sure'), i = el('input'), w = el('span'); sure.dataset.at = 'sure'; i.type = 'checkbox'; i.checked = S.confirmed; i.onchange = () => { S.confirmed = i.checked; changed(null, 0); }; w.append(el('b', '', 'I checked this, and it’s all true.')); l.append(i, w); const total = el('div', 'nums'), rest = el('div', 'acts'); total.id = 'sum'; rest.id = 'rest'; sure.append(total, rest, l);
  const on = (k, e) => { e.dataset.p = k; return e; };
  $('form').replaceChildren(on('you', section('', '', grid(c('name', 'Full name', { req: true, auto: 'name' }), c('email', 'Email', { req: true, type: 'email', auto: 'email' }), c('phone', 'Phone', { req: true, type: 'tel', auto: 'tel' }), c('street', 'Street address', { auto: 'street-address' }), c('city', 'City', { req: true, span: 's2' }), c('state', 'State', { req: true, span: 's2' }), c('zip', 'ZIP code', { span: 's2' }), c('linkedin', 'LinkedIn'), c('github', 'GitHub'), c('website', 'Website'), c('country', 'Country')))), on('school', schools), on('work', both), on('skills', skills),
    on('want', section('', '', grid(roles('search.roles', 'Roles', { req: true, span: 's6', commas: true, ph: 'Search roles or type your own' }), picks('search.types', 'Job type', ['Internship', 'Co-op', 'New grad', 'Full-time', 'Part-time'], { req: true, many: true }), chips('search.cities', 'Cities', { req: true, span: 's6', ph: 'Add a city, or Remote' }), text('search.start', 'Earliest start date', { req: true, type: 'date' })))),
    on('ask', section('', '', grid(picks('answers.authorized', 'Are you legally allowed to work in the country where you’re applying?', ['Yes', 'No'], { req: true }), picks('answers.sponsorship', 'Will you need visa sponsorship, now or later?', ['Yes', 'No'], { req: true })))), on('ask', job), on('self', self), on('check', sure)); turn(page, false);
}

// Reading a resume
const filled = v => Array.isArray(v) ? v.length : v && String(v).trim();
function take(r, tag = 'resume') { // puts what was found into the form and remembers where it came from
  const note = (p, v, t = tag) => { if (filled(v)) { S.from[p] = t; fresh.add(p); } };
  for (const [k, v] of Object.entries(r.contact || {})) if (filled(v)) { S.contact[k] = v; note('contact.' + k, v); }
  for (const k of ['education', 'work', 'projects']) if (r[k]?.length) { S[k] = r[k]; r[k].forEach((x, n) => Object.entries(x).forEach(([f, v]) => note(`${k}.${n}.${f}`, v))); }
  if (r.skills?.length) { S.skills = r.skills; r.skills.forEach((g, n) => note(`skills.${n}.items`, g.items)); } if (r.extras?.length) { S.extras = r.extras; note('extras', r.extras); }
  for (const [k, v] of Object.entries(r.search || {})) if (filled(v) && (!filled(S.search[k]) || S.from['search.' + k])) { S.search[k] = v; note('search.' + k, v, 'suggested'); }
}
const count = () => Object.values(S.from).filter(x => x === 'resume').length + [...S.work, ...S.projects].reduce((n, x) => n + Math.max(0, (x.points || []).length - 1), 0);
async function read(open, box) {
  const say = box.querySelector('[role=status]'), stop = m => { say.textContent = m; say.className = 'note'; }; say.className = 'mute'; say.textContent = 'Opening…'; let r, d; box.querySelectorAll('button').forEach(b => b.disabled = true); const free = () => box.querySelectorAll('button').forEach(b => b.disabled = false);
  try { r = await call('open', open); if (r.error) { free(); return stop(r.error); } d = r.pdf ? await (await import('/parts/profile/pdf.js')).readPdf(r.pdf) : r; } catch (e) { console.error(e); free(); return stop(e.name === 'PasswordException' ? 'That PDF has a password. Save a copy without one and use that.' : 'That file could not be read. Try saving it as PDF again.'); }
  if ((d.text || '').replace(/\s/g, '').length < 80) { free(); return stop('There’s no text in that file. It may be a scan. Try another copy, or fill in the form yourself.'); }
  const src = { text: d.text, links: d.links }, t0 = performance.now(); Object.assign(S, { resume: r.name, confirmed: false, from: {}, contact: {}, education: [{}], work: [], projects: [], skills: [], extras: [] }); reading = true; fresh.clear();
  const ul = el('ul', 'busy'), li = {}; for (const [k, l] of Object.entries({ about: 'You, education and skills', work: 'Jobs and roles', projects: 'Projects' })) ul.append(li[k] = el('li', '', l)); say.className = 'mute'; say.textContent = ''; say.after(ul);
  try { take(await call('scan', src)); } catch { } draw(); let bad = '', failed = [];
  await Promise.all(Object.keys(li).map(async what => {
    let a; try { a = await call('read', { ...src, what }); } catch { a = { error: 'Something went wrong. Try again.' }; }
    if (a.error) { bad = a.error; failed.push(what); li[what].className = 'bad'; return; } li[what].className = 'done'; fresh.clear(); take(a); draw();
  }));
  reading = false; const n = count(); S.summary = `Filled in ${n} things from ${r.name} in ${Math.max(1, Math.round((performance.now() - t0) / 1000))} seconds.`; await save(); resume(bad ? `${bad} ${n} things were still filled in.` : '', bad); fresh.clear();
}
function resume(msg = '', bad = false) {
  const b = $('resume'), say = el('p', bad ? 'note' : 'mute', msg); say.setAttribute('role', 'status'); b.replaceChildren();
  if (S.resume && !resume.again) { b.append(el('p', 'ok', S.summary || S.resume), say, btn(bad ? 'Try again' : 'Use a different resume', 'small', () => { resume.again = true; resume(count() ? 'A new resume replaces everything above “Jobs you want”.' : ''); })); return; } resume.again = false;
  const row = el('div', 'path'), i = el('input'), file = el('input'), acts = el('div', 'acts'); i.type = 'text'; i.placeholder = navigator.platform.startsWith('Win') ? 'C:\\Users\\you\\Documents\\resume.pdf' : '/Users/you/Documents/resume.pdf'; i.setAttribute('aria-label', 'Path to your resume'); i.spellcheck = false; file.type = 'file'; file.accept = '.pdf,.docx,.txt,.md'; file.hidden = true;
  const go = () => read({ path: i.value }, b); i.onkeydown = e => { if (e.key === 'Enter') go(); }; row.append(i, btn('Fill in my profile', 'pri', go));
  file.onchange = async () => { const f = file.files[0]; if (!f) return; if (f.size > 1e7) { say.className = 'note'; say.textContent = 'That file is over 10 MB. Try a smaller one.'; return; } const u = await new Promise(r => { const x = new FileReader(); x.onload = () => r(x.result); x.readAsDataURL(f); }); read({ name: f.name, data: u.slice(u.indexOf(',') + 1) }, b); };
  acts.append(btn('Browse', '', () => file.click()), btn('I don’t have a resume', 'plain', () => { S.typed = true; changed(null, 0); turn('you'); })); b.append(el('p', 'lab', 'Paste the path to your resume, PDF or Word'), row, acts, file, say);
}
const got = await call('form'); S = Object.assign(structuredClone(blank), got.form); if (!S.education.length) S.education = [{}]; missing = got.missing; ready = got.ready; resume(); draw();
const steps = await load(); last = steps.steps.filter(x => !x.done).every(x => x.part === 'profile'); strip(steps, 'profile'); if (steps.ready) foot(steps); if (location.hash.length > 1) jump(decodeURIComponent(location.hash.slice(1))); else if (!steps.ready && (S.resume || S.typed)) turn(missing.length ? pageOf(missing[0].at) || 'resume' : 'check', false); else mark();
