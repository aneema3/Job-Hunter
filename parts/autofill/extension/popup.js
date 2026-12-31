// The small window under the button in the toolbar. Clicking the button is what gives the extension this one page.
import { refused } from './refuse.js';
const $ = s => document.querySelector(s), FILES = chrome.runtime.getManifest().content_scripts[0].js, tell = t => { $('#say').textContent = t; }, flag = k => { document.body.dataset[k] = '1'; };
const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
const inPage = (func, args = [], frames) => chrome.scripting.executeScript({ target: { tabId: tab.id, ...(frames ? { frameIds: frames } : { allFrames: true }) }, func, args });
const saved = async () => (await chrome.storage.session.get('hand')).hand || {};
async function begin() {
  const no = refused(tab?.url); if (no) return tell(no); const a = await chrome.runtime.sendMessage({ ask: 'page', url: tab.url }); if (!a || a.error) return tell(a?.error?.message || 'Job Hunter isn’t answering. Try again.');
  if (a.refused) return tell(a.refused); if (!a.ready) return tell('Finish your profile in Job Hunter first.');
  known = Object.fromEntries(a.jobs.map(j => [j.id, j])); const last = (await chrome.storage.session.get('sent' + tab.id))['sent' + tab.id]?.known?.id, s = $('#job'), before = (await saved())[tab.id], own = before?.origin === new URL(tab.url).origin ? before.job : null; s.add(new Option('No job: my details, without a resume', '')); for (const j of a.jobs) s.add(new Option([j.title, j.company].filter(Boolean).join(', '), j.id));
  const it = a.pick || own || last; s.value = a.jobs.some(j => j.id === it) ? it : ''; s.onchange = () => mark(); mark(); if (a.auto) { s.disabled = true; tell('This form is filled by itself. You can also fill it again.'); } else tell('Fills what it knows on this page, and marks the rest.'); for (const x of ['#which', '#go', '#note']) $(x).hidden = false;
}
async function fill() {
  const job = $('#job').value || null, h = await saved(); h[tab.id] = { origin: new URL(tab.url).origin, job }; await chrome.storage.session.set({ hand: h });
  const has = await inPage(() => { try { return typeof Run === 'object'; } catch { return false; } }), without = has.filter(r => !r.result).map(r => r.frameId);
  if (without.length) { await inPage(() => { globalThis.JH_HAND = true; }, [], without); await chrome.scripting.executeScript({ target: { tabId: tab.id, frameIds: without }, files: FILES }); }
  let all; for (let i = 0; i < 8; i++) { all = await inPage(() => Run.about()); if (all.some(r => r.result?.no || r.result?.fields)) break; await new Promise(r => setTimeout(r, 400)); } // the form may still be coming
  const why = all.map(r => r.result?.no).find(Boolean); if (why) return tell(why); const F = all.filter(r => r.result?.fields).map(r => r.frameId); if (!F.length) return tell(all.some(r => r.result?.far) ? 'The form is inside another website’s frame, which can’t be reached. Open the form in its own tab, then try again.' : 'There is no form on this page.');
  const R = (await inPage(j => Run.hand(j), [job && { id: job, title: $('#job').selectedOptions[0].text }], F)).map(r => r.result).filter(Boolean), sum = k => R.reduce((n, r) => n + r[k], 0), trouble = R.map(r => r.problem).find(Boolean);
  tell([trouble && !sum('filled') ? trouble : `Filled ${sum('filled')}. ${sum('left') ? `${sum('left')} left for you, marked in orange.` : 'Nothing is left.'}`, R.some(r => r.resume) ? 'Resume attached.' : job ? 'The resume was not attached.' : 'No resume: no job was chosen.', trouble && sum('filled') ? trouble : ''].filter(Boolean).join(' '));
}
// Whether they applied to the chosen job, and a button to say so.
let known = {}; async function mark(set) {
  const box = $('#applied'), job = $('#job').value, a = set === undefined ? null : await chrome.runtime.sendMessage({ ask: 'applied', url: tab.url, job, set, known: known[job] }); if (a && !a.error) known[job].applied = a.applied; if ($('#job').value !== job) return;
  const k = known[job]?.applied, day = k && new Date(k.when * 1000).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }), p = document.createElement('p'), b = document.createElement('button'); b.type = 'button'; b.className = 'plain'; b.textContent = k && !k.other ? 'Undo' : 'I applied to this job'; b.onclick = () => { b.disabled = true; mark(!(k && !k.other)); };
  p.textContent = a?.error ? a.error.message : !k ? '' : k.other ? `You applied to a job with the same title at this company on ${day}.` : `You applied on ${day}.${a?.waiting ? ' It is saved in Job Hunter the next time it runs.' : ''}`; box.replaceChildren(...(p.textContent ? [p] : []), b); box.hidden = !job;
}
$('#go').onclick = async () => { const b = $('#go'); if (b.disabled) return; b.disabled = true; delete document.body.dataset.done; tell('Filling…'); try { await fill(); } catch { tell('This page can’t be filled. Refresh it, then try again.'); } b.textContent = 'Fill again'; b.disabled = false; flag('done'); };
try { await begin(); } catch { tell('Job Hunter isn’t answering. Try again.'); } flag('ready');
