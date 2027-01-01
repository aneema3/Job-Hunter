// The download buttons and the cover letter, for the resume page. files(job) -> { bar, panel, refresh }
import { call as api, el } from '/web/api.js';
import { drafter } from '/web/draft.js';
const call = (p, b) => api('documents/' + p, b), put = (e, ...k) => { e.append(...k.filter(Boolean)); return e; }, btn = (t, c, f) => { const b = el('button', 'btn small ' + c, t); b.type = 'button'; b.onclick = f; return b; };
const at = t => new Date(t * 1000).toLocaleString([], { weekday: 'short', hour: 'numeric', minute: '2-digit' });
export function files(job) {
  if (!document.querySelector('link[href="/parts/documents/files.css"]')) { const l = el('link'); l.rel = 'stylesheet'; l.href = '/parts/documents/files.css'; document.head.append(l); }
  const bar = el('div', 'files'), panel = el('div', 'letter'); let S, view = 'resume', timer, mark = '', typing = false, note = ''; panel.id = 'letter'; panel.hidden = true;
  const get = kind => async e => {
    const b = e.currentTarget; b.disabled = true; note = '';
    try { const f = await call(`file?job=${encodeURIComponent(job)}&what=${view}&kind=${kind}`), a = el('a'), u = URL.createObjectURL(new Blob([Uint8Array.from(atob(f.data), c => c.charCodeAt(0))], { type: kind === 'pdf' ? 'application/pdf' : 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' })); a.href = u; a.download = f.name; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(u), 9000); } catch (x) { note = x.message; }
    mark = ''; await poll();
  };
  const act = (path, b) => async e => { e.currentTarget.disabled = true; note = ''; try { S = await call(path, { job, ...b() }); typing = false; } catch (x) { note = x.message; e.target.disabled = false; } mark = ''; typing ? say() : draw(); poll(); };
  const say = () => { const m = panel.querySelector('[role=alert]'); if (m) { m.className = 'note'; m.textContent = note; } };
  function show(v) { view = v; document.querySelector('.right')?.setAttribute('data-view', v); panel.hidden = v !== 'letter'; draw(); }
  function draw() {
    const tabs = el('div', 'seg'), F = view === 'resume' ? S?.resume : S?.letter?.files; tabs.setAttribute('role', 'group'); tabs.setAttribute('aria-label', 'What to show'); for (const [v, t] of [['resume', 'Resume'], ['letter', 'Cover letter']]) { const b = el('button', '', t); b.type = 'button'; b.setAttribute('aria-pressed', v === view); b.onclick = () => show(v); tabs.append(b); }
    const acts = el('div', 'acts'), has = view === 'resume' ? S?.resume : S?.letter?.text; if (has) acts.append(btn('Download PDF', 'pri', get('pdf')), btn('Word', '', get('docx')));
    const said = [], p = F?.problem; if (note && !typing) said.push(el('p', 'note', note)); else if (has && p) said.push(el('p', 'note', p.message));
    if (has && F?.ready && view === 'resume') { if (F.left.length) said.push(put(el('details', 'note'), el('summary', '', `To fit ${F.pages === 1 ? 'one page' : F.pages + ' pages'}, the files leave out ${F.left.length} ${F.left.length === 1 ? 'line' : 'lines'}`), put(el('ul'), ...F.left.map(t => el('li', '', t))))); }
    if (has && view === 'letter' && F?.pages > 1) said.push(el('p', 'note', `This letter is ${F.pages} pages long. One page is better.`));
    const on = bar.contains(document.activeElement) && document.activeElement.textContent; bar.replaceChildren(put(el('div', 'line'), tabs, acts), ...said); if (on) [...bar.querySelectorAll('button')].find(b => b.textContent === on && !b.disabled)?.focus(); if (!typing) letter();
  }
  function ask(again) { // the only thing a letter can't know by itself
    const l = el('label', 'f', 'Why do you want this job? (optional)'), t = el('textarea'); t.maxLength = 400; t.placeholder = 'In your own words. Your AI won’t make up a reason for you.'; t.value = S.letter.why; t.oninput = () => { typing = true; }; l.append(t); const m = el('p'); m.setAttribute('role', 'alert');
    return put(el('section', 'sec'), !again && el('p', '', 'Your AI writes a one-page letter for this job from what’s true about you and what the posting says. It uses about 2 requests.'), again && S.letter.own && el('p', '', 'This replaces the letter, including your own changes.'), l, drafter(t, () => { typing = true; return { what: 'why', job }; }).bar, m, put(el('div', 'acts'), btn(again ? 'Write a new letter' : 'Write cover letter', 'pri', act('letter', () => ({ why: t.value }))), again && btn('Cancel', 'plain', () => { typing = false; letter(); })));
  }
  function edit() {
    typing = true; const f = el('section', 'sec'), l = el('label', 'f', 'Your cover letter'), t = el('textarea', 'tall'), m = el('p'); m.setAttribute('role', 'alert'); t.maxLength = 6000; t.value = S.letter.text; l.append(t);
    panel.replaceChildren(put(f, l, m, put(el('div', 'acts'), btn('Save', 'pri', act('letteredit', () => ({ text: t.value }))), btn('Cancel', 'plain', () => { typing = false; letter(); })))); t.focus();
  }
  function letter() {
    const x = S?.letter; if (!x) return; const p = x.problem, out = [], busy = x.status === 'writing';
    if (busy) { const c = el('section', 'card'); c.setAttribute('role', 'status'); out.push(put(c, el('b', '', 'Writing and checking your letter…'), el('p', 'mute', 'This usually takes about half a minute. You can leave this page.'))); }
    else if (p) { const c = el('div', 'note'); c.setAttribute('role', 'alert'); out.push(put(c, el('p', '', p.message + (p.until ? ` You can try again after ${at(p.until)}.` : '')), ['setup', 'signin', 'missing'].includes(p.kind) && Object.assign(el('a', 'btn small', 'Connect your AI'), { href: '/?step=ai' }))); }
    if (!x.text) { if (!busy) out.push(ask(false)); return panel.replaceChildren(...out); }
    if (x.old && !busy) out.push(el('p', 'note', 'Your profile or the posting changed since this letter was written.'));
    const s = el('article', 'sheet'), base = el('div', 'based'); s.setAttribute('aria-label', 'Cover letter'); base.setAttribute('role', 'status'); const known = new Map(x.paragraphs.flat().map(q => [q.text, q.from]));
    for (const t of x.text.split(/\n\s*\n/)) { // each sentence the AI wrote says what it is based on
      const e = el('p'); let rest = t; while (rest) { const hit = [...known.keys()].map(k => [rest.indexOf(k), k]).filter(h => h[0] >= 0).sort((a, b) => a[0] - b[0] || b[1].length - a[1].length)[0]; if (!hit) { e.append(rest); break; } e.append(rest.slice(0, hit[0]));
        const q = el('span', 'q', hit[1]), f = () => { const on = !q.classList.contains('lit'); s.querySelectorAll('.lit').forEach(z => z.classList.remove('lit')); base.replaceChildren(); if (on) { q.classList.add('lit'); put(base, el('b', '', 'Based on'), ...known.get(hit[1]).map(z => el('p', '', z))); } }; q.tabIndex = 0; q.setAttribute('role', 'button'); q.onclick = f; q.onkeydown = k => { if (k.key === 'Enter' || k.key === ' ') { k.preventDefault(); f(); } }; e.append(q); rest = rest.slice(hit[0] + hit[1].length); }
      s.append(e); }
    if (!busy) out.push(put(el('div', 'acts'), btn('Edit', '', edit), x.own && btn('Put back the original', 'plain', act('letteredit', () => ({ text: null }))), btn('Rewrite letter', 'plain', () => { typing = true; panel.replaceChildren(ask(true)); panel.querySelector('textarea').focus(); })), el('p', 'mute hint', x.own ? 'You changed this letter. The fact check doesn’t cover your own words.' : 'Read it before you send it. Select a sentence to see what it’s based on.'));
    panel.replaceChildren(...out, s, base);
  }
  async function poll() { clearTimeout(timer); try { const n = await call('state?job=' + encodeURIComponent(job)), m = JSON.stringify(n); S = n; if (m !== mark) { mark = m; draw(); } } catch { /* the resume page says when Job Hunter isn't answering */ } timer = setTimeout(poll, S && (S.busy || S.letter.status === 'writing') ? 900 : 8000); }
  draw(); poll(); return { bar, panel, refresh: poll, view: () => view };
}
