// Settings: everything autofill fills in, and a way to change each thing right there.
import { call, el } from '/web/api.js';
import { icon } from '/web/look.js';
import { CONTACT, JOB, MUST, SCHOOL, SELF, START, WORK, press, veteran } from '/parts/profile/fields.js';
const open = new Set(); let F = null, told = [], short = [], ready = true, broken = false;
export async function load() { // the profile, and what the person answered on forms
  const [p, a] = await Promise.all([call('profile/form').catch(() => null), call('autofill/answers').catch(() => null)]); broken = !p; if (p) { F = p.form; short = p.missing; ready = p.ready; } told = a?.answers || [];
}
const at = p => p.split('.').reduce((o, k) => o?.[k], F), rows = (M, pre) => Object.entries(M).map(([k, [label, o = {}]]) => ({ at: pre + k, label, o }));
const value = r => { if (r.key) return r.value; const v = at(r.at); return r.at === 'answers.veteran' ? veteran(v) : v; }, has = v => Array.isArray(v) ? v.length > 0 : !!String(v ?? '').trim();
const say = r => { const v = value(r); if (!has(v)) return ''; if (r.o.type === 'date' && /^\d{4}-\d\d-\d\d$/.test(v)) return new Date(v + 'T12:00').toLocaleDateString([], { month: 'long', day: 'numeric', year: 'numeric' }); return Array.isArray(v) ? v.join(', ') : String(v); };
function groups() {
  const E = F.education || [], W = F.work || [], self = rows(SELF, 'answers.').filter(r => r.at !== 'answers.asian' || (F.answers?.race || []).includes('Asian'));
  return [['Contact', 'user', rows(CONTACT, 'contact.')], ['Education', 'school', E.flatMap((e, n) => rows(SCHOOL, `education.${n}.`).map((r, i) => ({ ...r, head: !i && E.length > 1 ? e.school || 'School' : '' })))],
    ['Experience', 'jobs', W.flatMap((w, n) => rows(JOB, `work.${n}.`).map((r, i) => ({ ...r, head: i || W.length < 2 ? '' : w.org || 'Job' }))), 'When a job has its own resume, these come from that resume, so the two match.'],
    ['About the work', 'target', [...rows(MUST, 'answers.'), { at: 'search.start', label: START[0], o: START[1] }, ...rows(WORK, 'answers.')]], ['About you', 'plus', self, 'Optional. What you leave blank stays blank on forms.'],
    ['Your answers from forms', 'doc', told.map(a => ({ key: a.key, value: a.value, label: a.label, o: {} })), told.length ? 'Used again when exactly the same question comes up.' : 'None yet. What you answer on a form is kept here for the next one.']];
}
/** The section for Settings. again: draws the page anew. */
export function fills(again, toast) {
  const s = el('section', 'tile fills'), h = el('h2', '', 'What autofill fills in'); s.id = 'fills'; s.append(h); if (broken || !F) { s.append(el('p', 'mute', broken ? 'Your profile can’t be read right now.' : 'Loading…')); return s; }
  s.append(el('p', 'mute', 'Press anything to change it. The next form uses it. Each job’s own resume and cover letter are attached too.'));
  if (!ready) { const n = el('p', 'note'), a = el('a', '', 'Finish your profile'); a.href = '/profile'; n.append('Changes aren’t used on forms yet. ', a, short.length ? `. Still missing: ${short.map(x => x.label).join(', ')}.` : ', and confirm it.'); s.append(n); }
  for (const [name, i, R, note] of groups()) {
    const d = el('details'), sum = el('summary'), n = R.filter(r => has(value(r))).length, own = name === 'Your answers from forms', blank = R.length - n; d.dataset.group = name; sum.append(icon(i), el('b', '', name), el('span', 'mute', own ? String(n) : blank ? `${blank} blank` : 'All filled')); d.open = open.has(name); d.ontoggle = () => d.open ? open.add(name) : open.delete(name); d.append(sum); if (note) d.append(el('p', 'mute', note));
    const u = el('div', 'rows'); for (const r of R) { if (r.head) u.append(el('h3', '', r.head)); const v = say(r), b = el('button', 'row' + (v ? '' : ' blank')); b.type = 'button'; b.dataset.at = r.at || 'told.' + r.key; b.append(el('span', '', r.label), el('b', '', v || 'Blank')); b.onclick = () => edit(r, again, toast); u.append(b); } d.append(u); s.append(d);
  }
  return s;
}
function edit(r, again, toast) {
  const d = el('dialog', 'small fill'), f = el('form'), h = el('h2', '', r.label), m = el('p', 'note'), o = r.o, id = r.at || 'told.' + r.key; let v = value(r); h.id = 'filling'; d.setAttribute('aria-labelledby', 'filling'); m.hidden = true; m.setAttribute('role', 'alert'); f.noValidate = true; f.append(h); if (o.hint) f.append(el('p', 'mute', o.hint));
  let i = null; if (!o.options || o.own) { i = el('input'); i.type = o.type || 'text'; i.maxLength = 200; i.setAttribute('aria-label', o.own ? r.label + ': ' + o.own : r.label); i.placeholder = o.own || o.ph || ''; i.value = !o.options || !o.options.includes(v) ? v || '' : ''; i.oninput = () => { v = i.value; draw(); }; }
  const g = el('div', 'picks'), draw = () => [...g.children].forEach(b => b.setAttribute('aria-pressed', o.many ? (v || []).includes(b.textContent) : v === b.textContent)); if (o.options) { g.setAttribute('role', 'group'); g.setAttribute('aria-labelledby', 'filling'); for (const x of o.options) { const b = el('button', 'btn small', x); b.type = 'button'; b.onclick = () => { v = press(v, x, o); if (i) i.value = ''; draw(); }; g.append(b); } draw(); f.append(g); } if (i) f.append(i);
  const done = async (x, words) => { for (const b of f.querySelectorAll('.acts button')) b.disabled = true; try { const a = r.key ? await call('autofill/answer', { key: r.key, value: x }) : await call('profile/set', { at: r.at, value: x }); if (a.error) throw new Error(a.error); await load(); d.close(); again(); document.querySelector(`#fills [data-at="${CSS.escape(id)}"]`)?.focus({ preventScroll: true }); toast(words); } catch (e) { m.textContent = e.message || 'Something went wrong. Try again.'; m.hidden = false; for (const b of f.querySelectorAll('.acts button')) b.disabled = false; } };
  const acts = el('div', 'acts'), ok = el('button', 'btn pri', 'Save'), no = el('button', 'btn plain', 'Cancel'); no.type = 'button'; no.onclick = () => d.close(); acts.append(ok, no); if (r.key) { const x = el('button', 'btn plain', 'Delete'); x.type = 'button'; x.onclick = () => done(null, 'Deleted. Forms won’t get it any more.'); acts.append(x); }
  f.onsubmit = e => { e.preventDefault(); done(v ?? '', ready || r.key ? 'Saved. The next form uses it.' : 'Saved.'); }; f.append(m, acts); d.append(f); d.onclose = () => d.remove(); document.body.append(d); d.showModal(); (i && !o.own ? i : g.querySelector('[aria-pressed=true]') || g.firstElementChild).focus();
}
