import { call as api, el } from '/web/api.js';
const page = document.getElementById('page'), id = new URLSearchParams(location.search).get('job'), call = (p, b) => api('tailor/' + p, b), put = (e, ...k) => { e.append(...k.filter(Boolean)); return e; };
const btn = (t, c, f) => { const b = el('button', 'btn ' + c, t); b.type = 'button'; b.onclick = f; return b; }, link = (t, h, c) => { const a = el('a', c, t); a.href = h; return a; };
const joined = (...a) => a.filter(Boolean).join(', '), dates = x => [x.start, x.end].filter(Boolean).join(' – '), shut = u => u.replace(/^(https?:\/\/)?(www\.)?|\/+$/gi, '');
let S, tab = 'why', timer, mark = '', chosen = [], open = '', docs = null;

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
  const e = part(el(tag, 'q', q.text), q.id); e.tabIndex = 0; e.setAttribute('role', 'button'); e.setAttribute('aria-label', q.text + '. Show what this is based on.');
  const f = () => { const off = e.classList.contains('lit') && chosen.length === 1; light(off ? [] : [q.id], 'sheet'); const box = document.getElementById('based'); box.replaceChildren(); if (off) return; const used = S.match ? S.match.rows.filter(r => r.lines.includes(q.id)).map(r => r.text) : []; put(box, q.own ? el('p', '', 'You changed this line. The fact check doesn’t cover your own words.') : q.from.length && el('b', '', 'Based on what you gave'), ...(q.own ? [] : q.from.map(t => el('p', '', t))), used.length && el('b', '', 'What it shows them'), ...used.map(t => el('p', '', t)), btn(q.skill ? 'Change these skills' : 'Change this line', 'small', () => change(box, q))); };
  e.onclick = f; e.onkeydown = x => { if (x.key === 'Enter' || x.key === ' ') { x.preventDefault(); f(); } }; return e;
}
function change(box, q) { // the student's own words
  open = 'edit'; const f = el('form', 'add'), l = el('label', 'f', q.skill ? `${q.skill}, separated by commas` : 'In your words'), t = el('textarea'), m = el('p'), close = () => { open = ''; light([]); }; m.setAttribute('role', 'alert'); t.value = q.text; t.maxLength = q.id === S.sheet.summary?.id || q.skill ? 450 : 300; l.append(t);
  const save = text => async () => { try { S = await call('edit', { job: id, line: q.id, was: q.text, text: text ?? t.value }); open = ''; mark = JSON.stringify(S); draw(); } catch (x) { m.className = 'note'; m.textContent = x.message; } }; f.onsubmit = e => { e.preventDefault(); if (t.value.trim()) save()(); else { m.className = 'note'; m.textContent = 'To remove it, choose Take it out.'; } }; f.onkeydown = e => { if (e.key === 'Escape') close(); };
  put(f, l, el('p', 'mute', 'Only write what’s true. You may be asked about it.'), m, put(el('div', 'acts'), el('button', 'btn small pri', 'Save'), btn('Take it out', 'small', save('')), btn('Cancel', 'small plain', close))); box.replaceChildren(f); t.focus({ preventScroll: true }); document.querySelector('.sheet .lit')?.scrollIntoView({ block: innerWidth > 900 ? 'start' : 'center', behavior: calm() });
}
function entry(x, a, b) { const e = el('div', 'entry'), h = part(el('div', 'eh'), x.id); put(h, put(el('span'), el('strong', '', a), b && document.createTextNode(', ' + b)), el('span', 'when', dates(x))); e.append(h); if (x.points?.length) e.append(put(el('ul'), ...x.points.map(q => put(el('li'), line('span', q))))); return e; }
function sheet() {
  const s = S.sheet, c = S.contact, p = el('article', 'sheet'); p.setAttribute('aria-label', 'Resume'); p.append(el('h1', '', c.name || ''), el('p', 'contact', [joined(c.city, c.state), c.phone, c.email, ...['linkedin', 'github', 'website'].map(k => c[k] && shut(c[k]))].filter(Boolean).join('  |  ')));
  const T = { summary: 'Summary', education: 'Education', work: 'Experience', projects: 'Projects', skills: 'Skills', extras: 'Additional' };
  const draw = { summary: () => [line('p', s.summary)], education: () => s.education.map(e => put(entry(e, e.school, e.place), el('p', '', joined(e.degree, e.field, e.gpa && 'GPA ' + e.gpa)))), work: () => s.work.map(e => entry(e, e.title || e.org, joined(e.title && e.org, e.place))), projects: () => s.projects.map(e => entry(e, e.name, (e.tools || []).join(', '))), skills: () => s.skills.map(g => put(el('p'), el('strong', '', g.group + ': '), line('span', { id: g.id, text: g.items.join(', '), from: [], own: g.own, skill: g.group }))), extras: () => [put(el('ul'), ...s.extras.map(x => put(el('li'), line('span', x))))] };
  for (const k of s.order) p.append(el('h2', '', T[k]), ...draw[k]()); return p;
}

// Left: the explanation
const DO = { shown: ['✓', 'Shown'], partly: ['◐', 'Partly shown'], missing: ['–', 'Not shown'] };
function sec(title, what, ...kids) { const s = el('section', 'sec'); return put(s, el('h2', '', title), el('p', 'mute', what), ...kids); }
function have(m) { // "I have this"
  const w = el('div', 'have'), go = btn('I have this', 'small', () => form()); go.setAttribute('aria-label', 'I have this: ' + m.text); w.append(go);
  function form() {
    open = m.id; const f = el('form', 'add'), t = el('textarea'), l = el('label', 'f', m.ask), w2 = el('label', 'f', 'Where was this?'), s = el('select'), msg = el('p'); msg.setAttribute('role', 'alert'); t.maxLength = 600; t.placeholder = 'What you really did, in your own words'; l.append(t); s.append(new Option('Somewhere else', ''), ...S.places.map(x => new Option(x, x))); w2.append(s);
    const ok = el('button', 'btn small pri', 'Add and update resume'); f.onsubmit = async e => { e.preventDefault(); ok.disabled = true; try { await call('add', { job: id, text: t.value, about: s.value }); open = ''; await poll(true); } catch (x) { msg.className = 'note'; msg.textContent = x.message; ok.disabled = false; } };
    f.append(l, w2, msg, put(el('div', 'acts'), ok, btn('Cancel', 'small plain', () => { open = ''; f.remove(); go.hidden = false; go.focus(); }))); go.hidden = true; w.append(f); t.focus();
  } return w;
}
function why() {
  const m = S.match, d = el('div', 'why'), mine = S.given ? 'Your original resume' : 'Your profile'; if (!m) return d;
  const s = m.score, box = el('div', 'match'); if (s) { for (const [t, v, c] of [[mine, s.before, ''], ['Tailored for this job', s.after, ' now']]) { const b = el('div', 'bar' + c), i = el('i'); i.style.transform = `scaleX(${v / 100})`; put(b, el('span', '', t), el('b', '', v), put(el('div', 'track'), i)); box.append(b); } }
  const words = m.words.filter(w => w.after), rest = m.words.filter(w => !w.after), chips = (L, c) => put(el('p', 'chips'), ...L.map(w => el('span', c, w.term)));
  d.append(sec('Resume match', 'How much of what they ask for each resume shows, out of 100. Must-haves count three times.', box, S.old ? put(el('div', 'note'), el('p', '', 'You changed the resume since this was counted.'), btn('Compare again', 'small', async e => { e.target.disabled = true; await call('compare', { job: id }); await poll(true); })) : el('p', '', m.note), m.words.length && put(el('details'), el('summary', '', `${words.length} of ${m.words.length} of their search words are on it`), words.length && chips(words, 'on'), rest.length && el('p', 'mute', 'Not on it, because nothing you gave shows them:'), rest.length && chips(rest, ''))));
  if (m.who) d.append(sec('Who they’re looking for', 'The person this posting describes.', el('p', '', m.who)));
  if (m.why.length) d.append(sec('Why this resume fits', 'Your strongest points for this job. Select one to see it on the resume.', put(el('ul', 'rows'), ...m.why.map(w => put(el('li'), press(el('div', '', w.text), w.lines, 'Show on the resume'))))));
  const row = r => { const [i, t] = DO[r.after], x = el('div', 'req ' + r.after), a = el('span', 'mk', i); a.setAttribute('aria-hidden', 'true'); put(x, a, put(el('div'), el('span', 'sr', t + ': '), document.createTextNode(r.text), el('small', '', [t, r.kind === 'trait' ? 'personal quality, not counted' : r.must ? 'must-have' : 'nice to have', r.before !== r.after && `was ${DO[r.before][1].toLowerCase()}`].filter(Boolean).join(' · ')))); return put(el('li'), press(x, r.lines, 'Show on the resume')); };
  const order = [...m.rows].sort((a, b) => (a.kind === 'trait') - (b.kind === 'trait') || b.must - a.must);
  if (order.length || m.other.length) d.append(sec('What the job asks for', 'Each requirement, and whether this resume shows it. Select one to see where.', put(el('ul', 'rows'), ...order.map(row)), m.other.length && put(el('details'), el('summary', '', 'Check these yourself'), el('p', 'mute', 'A resume doesn’t show these, so they aren’t counted.'), put(el('ul'), ...m.other.map(t => el('li', '', t))))));
  const NAME = { reworded: 'Reworded', summary: 'New summary', 'moved first': 'Moved first', 'skill added': 'Skill added from your own words', 'left out': 'Left out', yours: 'Your change' }, kept = m.changed.filter(c => c.what !== 'left out'), out = m.changed.filter(c => c.what === 'left out');
  const chg = c => put(el('li'), press(put(el('div', 'chg'), el('small', '', NAME[c.what]), c.was && el('del', '', c.was), c.now && el('span', '', c.now), c.reason && el('p', 'mute', c.reason)), c.line ? [c.line] : [], 'Show on the resume'));
  d.append(sec('What I changed', S.given ? 'Every difference from your resume.' : 'How what you typed became this resume.', put(el('ul', 'rows'), ...kept.map(chg)), out.length && put(el('details'), el('summary', '', `Left out ${out.length}, to keep it short and relevant`), put(el('ul'), ...out.map(c => el('li', '', c.was)))), !m.changed.length && el('p', '', 'Nothing. It already fits.'), m.fixed > 0 && el('p', 'mute', `The fact check corrected ${m.fixed} ${m.fixed === 1 ? 'line' : 'lines'} that said more than you gave.`)));
  const gap = L => put(el('ul', 'rows'), ...L.map(x => put(el('li'), put(el('div', 'gap'), el('span', '', x.text), el('small', '', x.mark === 'partly' ? 'Only partly shown' : 'Not shown'), have(x))))), traits = new Set(m.rows.filter(r => r.kind === 'trait').map(r => r.id)), G = m.missing.filter(x => !traits.has(x.id)), Q = m.missing.filter(x => traits.has(x.id));
  if (m.missing.length) d.append(sec('What’s missing', 'They ask for it, and nothing you gave shows it. Add it only if it’s true.', G.length && gap(G), Q.length && put(el('details'), el('summary', '', `${Q.length} personal ${Q.length === 1 ? 'quality' : 'qualities'}`), gap(Q))));
  if (m.talk.length) d.append(sec('Be ready to talk about', 'What they may ask you in an interview.', put(el('ul', 'rows'), ...m.talk.map(w => put(el('li'), press(el('div', '', w.text), w.lines, 'Show on the resume'))))));
  return d;
}
function added() { if (!S.added?.length) return null; return sec('What you added', 'Used for every resume from now on.', put(el('ul', 'rows'), ...S.added.map(x => put(el('li'), put(el('div', 'row'), el('span', '', x.text), btn('Remove', 'small plain', async e => { e.target.disabled = true; await call('remove', { job: id, id: x.id }); await poll(true); })))))); }

function edits() { if (!S.edits?.length) return null; return sec('Your changes', 'They stay when the resume is written again.', put(el('ul', 'rows'), ...S.edits.map(x => put(el('li'), put(el('div', 'chg'), el('del', '', x.was), el('span', '', x.text || 'Taken out'), !x.placed && el('p', 'mute', 'Not on this version, because its line is gone.'), btn('Undo', 'small plain', async e => { e.target.disabled = true; await call('undo', { job: id, id: x.id }); await poll(true); })))))); }

// Around both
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
  return put(c, r, a.on && a.left > 0 && el('p', 'mute', `${a.left} ${a.left === 1 ? 'resume' : 'resumes'} still to be made.`), a.wait && el('p', 'note', `${a.wait.message} It goes on by itself${a.wait.until ? ' after ' + at(a.wait.until) : ''}.`));
}
const at = t => new Date(t * 1000).toLocaleString([], { weekday: 'short', hour: 'numeric', minute: '2-digit' });
function show(t) { tab = t; page.dataset.tab = t; page.querySelectorAll('[role=tab]').forEach(b => { b.setAttribute('aria-selected', b.dataset.t === t); b.tabIndex = b.dataset.t === t ? 0 : -1; }); }
function draw() {
  const busy = ['waiting', 'working'].includes(S.status), top = el('header', 'top'), h = el('div'); page.className = S.sheet ? 'split' : ''; document.title = (S.job ? `${S.job.title}, ${S.job.company}` : 'Resumes') + ' · Job Hunter';
  if (!id) { const L = S.all; page.replaceChildren(link('Jobs', '/#jobs', 'back'), el('h1', '', 'Your resumes'), automatic(), L.length ? put(el('section', 'card'), ...L.map(r => { const a = link('', '/tailor?job=' + encodeURIComponent(r.id), 'row item'); return put(a, put(el('div'), el('b', '', r.title), el('span', 'mute', r.company)), el('span', 'mute', r.status === 'ready' ? (r.after != null ? `Match ${r.after}` : 'Ready') : { failed: 'Try again', waiting: 'Waiting' }[r.status] || 'Writing…')); })) : el('p', '', 'None yet. Choose “Tailor my resume” on a job.')); return; }
  if (S.status === 'gone') return page.replaceChildren(link('Jobs', '/#jobs', 'back'), el('h1', '', 'This job is no longer in your list'), el('p', '', 'It closed before a resume was made for it.'));
  put(h, el('h1', '', S.job.title), el('p', 'mute', [S.job.company, (S.job.places || []).slice(0, 2).join('; ')].filter(Boolean).join(' · '))); const a = el('div', 'acts'); if (S.sheet && !busy) a.append(btn('Rewrite resume', 'small plain', make(true))); if (S.job.url && /^https?:/.test(S.job.url)) { const o = link('View job', S.job.url, 'btn small'); o.target = '_blank'; o.rel = 'noopener noreferrer'; a.append(o); } put(top, h, a);
  const said = []; if (!S.open) said.push(el('p', 'note', 'This job is no longer listed. Your resume stays here.')); if (busy) said.push(progress()); else if (S.problem) said.push(trouble()); if (S.stale && !busy) said.push(put(el('div', 'note'), el('p', '', S.stale === 'posting' ? 'The posting changed since this resume was written.' : 'Your profile changed since this resume was written.'), btn('Update resume', 'small', make(false))));
  if (S.status === 'none') said.push(put(el('section', 'card'), el('p', '', S.given ? 'Your AI will rewrite your resume for this job, using only what’s true.' : 'You have no resume yet, so your AI will write one from your profile for this job, using only what’s true.'), btn('Tailor my resume', 'pri', make(false))));
  if (!S.sheet) return page.replaceChildren(link('Jobs', '/#jobs', 'back'), top, ...said);
  const tabs = el('div', 'tabs'); tabs.setAttribute('role', 'tablist'); for (const [t, x] of [['why', 'Explanation'], ['resume', 'Resume']]) { const b = el('button', '', x); b.type = 'button'; b.dataset.t = t; b.id = 't-' + t; b.setAttribute('role', 'tab'); b.setAttribute('aria-controls', 'p-' + t); b.onclick = () => show(t); b.onkeydown = e => { if (/^Arrow(Left|Right)$/.test(e.key)) { show(t === 'why' ? 'resume' : 'why'); document.getElementById('t-' + tab).focus(); } }; tabs.append(b); }
  const L = el('div', 'left'), R = el('div', 'right'), based = el('div', 'based'); for (const [e, t] of [[L, 'why'], [R, 'resume']]) { e.id = 'p-' + t; e.setAttribute('role', 'tabpanel'); e.setAttribute('aria-labelledby', 't-' + t); } based.id = 'based'; based.setAttribute('role', 'status');
  put(L, edits(), why(), added()); if (docs) { R.dataset.view = docs.view(); docs.refresh(); } put(R, docs?.bar, el('p', 'mute hint', 'Select a line to see what it’s based on, or to change it.'), sheet(), based, docs?.panel); const keep = page.querySelector('.left')?.scrollTop; page.replaceChildren(put(el('div', 'head'), link('Jobs', '/#jobs', 'back'), top, ...said, tabs), put(el('div', 'cols'), L, R)); show(tab); if (keep) L.scrollTop = keep;
}
async function poll(now) { clearTimeout(timer); try { S = await call(id ? 'state?job=' + encodeURIComponent(id) : 'state'); const m = JSON.stringify(S); if (m !== mark && (now === true || !open)) { mark = m; draw(); } } catch (e) { if (!S) page.replaceChildren(el('p', 'note', 'Job Hunter isn’t answering. Open START HERE to start it.')); } timer = setTimeout(poll, S && ['waiting', 'working'].includes(S.status) ? 1200 : 8000); }
if (id) import('/parts/documents/files.js').then(m => { docs = m.files(id); if (S?.sheet && !open) draw(); }).catch(() => {}); // without that part, the page works without downloads
poll(true);
