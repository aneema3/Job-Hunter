import { call as api, el } from '/web/api.js';
import { foot, load, strip } from '/web/steps.js';
const call = (p, b) => api('hunt/' + p, b), $ = i => document.getElementById(i), btn = (t, c, f) => { const b = el('button', 'btn ' + c, t); b.type = 'button'; b.onclick = f; return b; };
let S;
const set = async b => { S = await call('settings', b); };
const pick = (label, options, value, f) => { const l = el('label', 'f', label), s = el('select'); for (const [v, t] of options) { const o = el('option', '', t); o.value = v; s.append(o); } s.value = String(value); s.onchange = () => f(s.value); l.append(s); return l; };

// Where to look: the recommended places, a choice of them, and anything the person adds
function places() {
  const c = el('section', 'card'), opts = el('div', 'opts'), radio = (v, t, d) => { const l = el('label', 'choice'), i = el('input'), w = el('span'); i.type = 'radio'; i.name = 'pick'; i.checked = S.settings.pick === v; i.onchange = async () => { await set({ pick: v }); draw(); }; w.append(el('b', '', t), el('p', 'mute', d)); l.append(i, w); return l; }, draw = () => { opts.hidden = S.settings.pick !== 'choose'; };
  for (const [k, t, d] of [['boards', 'Company job boards', `${S.counts.boards} companies on Greenhouse, Lever, Ashby and SmartRecruiters`], ['workday', 'Large employers', `${S.counts.workday} companies on Workday. You apply to these yourself`], ['remote', 'Remote job sites', 'Himalayas, Remotive, Jobicy, Remote OK and We Work Remotely']]) { const r = el('label', 'row'), w = el('span'), i = el('input', 'switch'); i.type = 'checkbox'; i.setAttribute('role', 'switch'); i.checked = !!S.settings[k]; i.onchange = () => set({ [k]: i.checked }); w.append(el('b', '', t), el('p', 'mute', d)); r.append(w, i); r.style.border = 0; opts.append(r); }
  c.append(el('h2', '', 'Where to look'), radio('default', 'Recommended', 'Everything that works for your roles. Remote job sites are included if you picked Remote.'), radio('choose', 'Choose myself', 'Turn each kind of source on or off.'), opts); draw(); return c;
}
function making() { // one switch: every job, or the ones the person picks
  if (!S.tailor) return ''; const c = el('section', 'card'), r = el('label', 'row'), w = el('span'), i = el('input', 'switch'), d = el('p', 'mute'), say = () => { d.textContent = i.checked ? 'For every new job. Each takes about 6 requests of your AI plan.' : 'Off. You choose which jobs get one.'; };
  i.type = 'checkbox'; i.setAttribute('role', 'switch'); i.disabled = true; r.style.border = 0; api('tailor/state').then(x => { i.checked = x.auto.on; i.disabled = false; say(); }).catch(() => {}); i.onchange = async () => { say(); try { await api('tailor/auto', { on: i.checked }); } catch (e) { i.checked = !i.checked; say(); d.textContent = e.message; } };
  w.append(el('b', '', 'Write resumes and cover letters by themselves'), d); r.append(w, i); c.append(r); return c;
}
function saving() { // the folder on the person's own disk; it belongs to the documents part
  const c = el('section', 'card'); c.hidden = true; const get = (p, b) => api('documents/' + p, b);
  function draw(x, note, typed) {
    const m = el('p', note ? 'note' : 'mute', note || (x.path ? x.path : 'One folder for each job. They stay even if you uninstall Job Hunter.')), acts = el('div', 'acts'); m.setAttribute('role', 'status'); m.style.overflowWrap = 'anywhere';
    const go = (path, body) => async e => { const all = acts.querySelectorAll('button'); all.forEach(b => { b.disabled = true; }); if (path === 'choose') { m.className = 'mute'; m.textContent = 'Choose a folder in the window that opened. It may be behind this one.'; } try { draw(await get(path, body())); } catch (err) { draw(x, err.message, true); } };
    if (!x.path) acts.append(btn('Use “Job Hunter Resumes” in my home folder', 'small pri', go('folder', () => ({ path: x.suggested })))); acts.append(btn(x.path ? 'Change folder' : 'Choose another place', 'small', go('choose', () => ({}))));
    c.replaceChildren(el('h2', '', x.path ? 'Your resumes are saved in' : 'Where should your resumes be saved?'), m); if (x.path && x.problem && !note) c.append(el('p', 'note', x.problem));
    if (typed) { const l = el('label', 'f', 'Or type the folder'), i = el('input'); i.type = 'text'; i.spellcheck = false; i.value = x.path || x.suggested; l.append(i); c.append(l); acts.append(btn('Use this folder', 'small', go('folder', () => ({ path: i.value })))); } c.append(acts); c.hidden = false;
  }
  c.id = 'folder'; get('place').then(x => draw(x)).catch(() => {}); return c;
}
function adder() {
  const c = el('section', 'card'), row = el('div', 'path'), i = el('input'), out = el('div'), list = el('div'); out.setAttribute('role', 'status'); i.type = 'text'; i.placeholder = 'https://company.com/careers'; i.setAttribute('aria-label', 'Link to a careers page or a job'); i.spellcheck = false;
  const say = (t, bad, ...more) => { const r = el('div', 'result' + (bad ? ' bad' : '')); r.append(...(Array.isArray(t) ? t : [el('div', '', t)])); if (more.length) { const a = el('div', 'acts'); a.append(...more); r.append(a); } out.replaceChildren(r); }, clear = () => { i.value = ''; out.replaceChildren(); };
  const add = async (id, done) => { try { await call('add', { id }); } catch (e) { return say(e.message, true); } clear(); await refresh(); mine(); say(done); };
  const check = async () => {
    if (!i.value.trim()) return i.focus(); go.disabled = true; go.textContent = 'Checking…'; let r; try { r = await call('check', { link: i.value }); } catch { r = { problem: 'Something went wrong. Try again.' }; } go.disabled = false; go.textContent = 'Check';
    if (r.problem) return say(r.problem, true, ...(['signin', 'unreadable', 'blocked', 'missing'].includes(r.kind) ? [btn('Paste the description', 'small', () => paste(r.kind === 'missing' ? '' : i.value))] : []));
    if (r.job) { const t = [el('b', '', r.job.title), el('p', 'mute', [r.job.company, r.job.places[0]].filter(Boolean).join(' · '))]; if (r.unknown) t.push(el('p', '', `This is on ${r.unknown}, a site Job Hunter doesn’t know. Make sure it’s really the company’s website before you apply. Never pay to apply.`)); return r.have ? say([...t, el('p', '', 'This job is already in your list.')]) : say(t, false, btn('Add this job', 'small pri', () => add(r.job.id, 'Added. Your AI is comparing it with your profile.')), btn('Cancel', 'small plain', clear)); }
    const b = r.board, n = b.count + (b.more ? '+' : ''), t = [el('b', '', b.name), el('p', 'mute', b.count ? `${n} open ${b.count === 1 ? 'job' : 'jobs'} found` : 'This is a real job board, but it has no open jobs right now.')];
    if (r.have || r.default) return say([...t, el('p', '', r.have ? 'You already added this company.' : 'This company is already included.')]);
    say(t, false, btn(b.count ? 'Add this company' : 'Add it anyway', 'small pri', () => add(`${b.kind}:${b.board}`, `${b.name} will be checked every time.`)), btn('Cancel', 'small plain', clear));
  };
  function paste(link) {
    const f = {}, box = el('div', 'result'), field = (k, l, area) => { const w = el('label', 'f', l), x = f[k] = el(area ? 'textarea' : 'input'); if (!area) x.type = 'text'; w.append(x); return w; }, msg = el('p'), a = el('div', 'acts');
    a.append(btn('Add this job', 'small pri', async () => { try { await call('paste', Object.fromEntries(Object.entries(f).map(([k, x]) => [k, x.value]))); } catch (e) { msg.textContent = e.message; return; } clear(); await refresh(); say('Added. Your AI is comparing it with your profile.'); }), btn('Cancel', 'small plain', clear)); box.append(field('title', 'Job title'), field('company', 'Company'), field('text', 'Job description', true), field('link', 'Link to apply (optional)'), msg, a); f.link.value = /^https?:/.test(link || '') ? link : ''; out.replaceChildren(box); f.title.focus();
  }
  function mine() { list.replaceChildren(...S.added.map(x => { const r = el('div', 'row line'), w = el('div'); w.append(el('b', '', x.name), el('p', 'mute', x.bad ? `Not answering: ${x.why}` : x.count != null ? `${x.count} open jobs` : 'Checked at the next search')); r.append(w, btn('Remove', 'small plain', async () => { S = await call('remove', { kind: x.kind, board: x.board }); mine(); })); return r; })); }
  const go = btn('Check', '', check); i.onkeydown = e => { if (e.key === 'Enter') check(); }; row.append(i, go); const p = el('p', 'mute', 'Paste a company’s careers page and it’s checked every time, or paste one job you found. '), b = el('button', 'link', 'Paste a job description instead'); b.type = 'button'; b.onclick = () => paste(''); p.append(b); c.id = 'add'; c.append(el('h2', '', 'Add your own'), p, row, out, list); mine(); return c;
}
function more() {
  const c = el('div'), i = el('input'), l = el('label', 'f', 'Companies to skip'); i.type = 'text'; i.placeholder = 'Separate names with commas'; i.value = S.settings.skip.join(', '); i.onchange = () => set({ skip: i.value.split(',').map(x => x.trim()).filter(Boolean) }); l.append(i);
  c.append(pick('Look for new jobs', [[1, 'Every hour'], [3, 'Every 3 hours'], [6, 'Every 6 hours'], [12, 'Every 12 hours'], [24, 'Once a day']], S.settings.every, v => set({ every: +v })), pick('Posted within (the first check looks further back)', [3, 7, 10, 14, 30].map(n => [n, `${n} days`]), S.settings.days, v => set({ days: +v })), l); return c;
}

async function refresh() { S = await call('state'); }
function draw() {
  const p = $('page'); if (!S.profile) { const c = el('section', 'card'), a = el('a', 'btn pri', 'Finish your profile'); a.href = '/profile'; c.append(el('p', '', 'The job hunt needs your profile first.'), a); return p.replaceChildren(c); }
  if (!S.settings.on) { // only what matters now; the rest has good defaults
    $('sub').textContent = 'New jobs that fit you, found around the clock.'; const d = el('details', 'extra'), err = el('p'), go = btn('Start', 'pri big', async () => { go.disabled = true; try { await call('start', {}); } catch (e) { err.className = 'note'; err.textContent = e.message; go.disabled = false; return; } location.assign('/'); }); err.setAttribute('role', 'alert'); d.append(el('summary', '', 'More choices'), places(), adder(), timing()); p.replaceChildren(saving(), making(), d, err, go); return;
  }
  $('title').textContent = 'Job search'; p.replaceChildren(saving(), making(), adder(), places(), timing()); if (location.hash) setTimeout(() => $(location.hash.slice(1))?.scrollIntoView({ block: 'center' }), 250);
}
const timing = () => { const c = el('section', 'card'); c.append(el('h2', '', 'When and how far back'), more()); return c; };
async function steps() { const s = await load(); strip(s, 'hunt'); if (s.ready) foot(s); }
await refresh(); draw(); steps();
