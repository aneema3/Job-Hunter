// Quick questions: what the jobs keep asking for that the person never told. One tap each.
import { call, el } from '/web/api.js';
import { icon } from '/web/look.js';
const CLASS = '*class', put = (e, ...k) => { e.append(...k.filter(Boolean)); return e; }, button = (c, t) => { const b = el('button', c, t); b.type = 'button'; return b; };
const where = a => a.about === CLASS ? 'In a class' : a.about;
function one(q, a, S, tell) { // one question; a: what was answered before, or nothing
  const r = el('li', 'quick'), t = el('b', '', q.term), g = el('div', 'yn'), more = el('div', 'how'), id = 'q' + Math.random().toString(36).slice(2); t.id = id; g.setAttribute('role', 'group'); g.setAttribute('aria-labelledby', id); let now = { yes: a ? a.yes : null, about: a?.about || '', words: a?.words || '' }, line = Promise.resolve();
  const save = next => { const old = now; now = { ...now, ...next }; draw(); const sent = now; line = line.then(async () => { try { const r = await call('tailor/answer', { key: q.key, yes: sent.yes, about: sent.yes ? sent.about : '', words: sent.yes ? sent.words : '' }); tell(q.key, sent.yes, '', r); } catch (e) { if (now === sent) { now = old; draw(); } tell(q.key, now.yes, e.message || 'That wasn’t saved. Try again.'); } }); return line; };
  const [yes, no] = [['Yes', true], ['No', false]].map(([n, v]) => { const b = button('btn small', n); b.onclick = () => save({ yes: now.yes === v ? null : v }); return b; }); g.append(yes, no);
  const pick = el('div', 'chips'), P = [...S.places.map(p => [p, p]), [CLASS, 'In a class'], ['', 'Somewhere else']].map(([v, n]) => { const b = button('chip', n); b.onclick = () => save({ about: v }); pick.append(b); return [v, b]; }), pid = id + 'w', l = el('span', 'mute', 'Where?'), i = el('input'); l.id = pid; pick.setAttribute('role', 'group'); pick.setAttribute('aria-labelledby', pid); i.type = 'text'; i.maxLength = 300; i.placeholder = 'What you did with it (optional)'; i.setAttribute('aria-label', 'What you did with it: ' + q.term); i.value = now.words; i.onchange = () => { if (i.value.trim() !== now.words) save({ words: i.value.trim() }); };
  const draw = () => { yes.setAttribute('aria-pressed', now.yes === true); no.setAttribute('aria-pressed', now.yes === false); more.hidden = now.yes !== true; for (const [v, b] of P) b.setAttribute('aria-pressed', v === now.about); };
  more.append(l, pick, i); draw(); r.finish = () => { if (now.yes && i.value.trim() !== now.words) save({ words: i.value.trim() }); return line; }; return put(r, put(el('div', 'line'), put(el('div'), t, q.jobs && el('span', 'mute', `${q.jobs} ${q.jobs === 1 ? 'job asks' : 'jobs ask'}`)), g), more);
}
/** S: what tailor/questions says. told: change earlier answers instead. done: runs after closing. */
export function quiz(S, told, done) {
  const d = el('dialog', 'small quiz'), h = el('h2', '', told ? 'What you told Job Hunter' : 'Do you have any of these?'), L = el('ul'), note = el('p', 'note'), count = el('span', 'mute'), ok = button('btn pri', 'Done'), A = new Map(S.answers.map(a => [a.key, a])), state = new Map(); h.id = 'quiz'; d.setAttribute('aria-labelledby', 'quiz'); note.hidden = true; note.setAttribute('role', 'alert'); count.setAttribute('role', 'status');
  let next = { resumes: 0, auto: true }; // how many resumes follow once this is closed
  const many = n => `${n} resume${n === 1 ? '' : 's'}`, say = () => { const n = [...state.values()].filter(v => v !== null).length; count.textContent = state.size && next.resumes ? next.auto ? `Done rewrites ${many(next.resumes)}` : `${many(next.resumes)} can use this` : told ? '' : n ? `${n} answered` : 'Skip what you’re not sure about'; }, tell = (k, v, wrong, r) => { note.hidden = !wrong; note.textContent = wrong || ''; if (!wrong) { state.set(k, v); next = r || next; } say(); }, R = (told ? S.answers : S.ask).map(q => one(q, A.get(q.key), S, tell)); L.append(...R); say();
  let closing = false; const close = async () => { if (closing) return; closing = true; await Promise.all(R.map(r => r.finish())); if (!note.hidden) { closing = false; return; } d.close(); }; ok.onclick = close; d.oncancel = e => { e.preventDefault(); close(); };
  d.onclose = async () => { d.remove(); if (!told || state.size) await call('tailor/answered', { old: !!told }).catch(() => {}); done(state.size, next); };
  put(d, h, el('p', 'mute', told ? 'Press an answer again to take it back.' : 'Your jobs ask for them, and your resumes don’t show them. Say yes only to what you could talk about in an interview.'), L, note, put(el('div', 'acts'), count, ok)); document.body.append(d); d.showModal(); h.tabIndex = -1; h.focus(); return d;
}
/** For Settings: what was answered, and more questions. */
export function told(S, open) {
  if (!S || !S.answers.length && !S.ask.length) return ''; const s = el('section', 'tile told'), h = el('h2', '', 'What jobs keep asking for'), yes = S.answers.filter(a => a.yes), acts = el('div', 'acts'); s.id = 'told'; put(s, h, el('p', 'mute', yes.length ? 'You said yes to these. Your resumes can use them.' : 'Say what you have, and your resumes can show it.'));
  if (yes.length) { const u = el('div', 'pills'); for (const a of yes) u.append(el('span', 'pill', a.term + (where(a) ? ' · ' + where(a) : ''))); s.append(u); }
  if (S.ask.length) { const b = button('btn small pri', yes.length || S.answers.length ? 'More questions' : 'Answer'); b.onclick = () => open(false); acts.append(b); } if (S.answers.length) { const b = button('btn small', 'Change answers'); b.onclick = () => open(true); acts.append(b); } return put(s, acts);
}
