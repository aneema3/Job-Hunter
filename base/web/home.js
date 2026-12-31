import { call, el } from '/web/api.js';
import { address, foot, load, strip } from '/web/steps.js';
const $ = i => document.getElementById(i), ask = new URLSearchParams(location.search), btn = (t, c, f) => { const b = el('button', 'btn ' + c, t); b.type = 'button'; b.onclick = f; return b; };
let gone = false; const say = (t, p) => { $('title').textContent = t; $('sub').textContent = p; document.title = t + ' · Job Hunter'; };
function uninstall(s) {
  const c = s.commands.uninstall, msg = el('p', 'mute'); let going = false; const acts = el('div', 'acts'), no = btn('Cancel', '', () => location.assign('/')); msg.setAttribute('role', 'status'); say(c.title, c.explain); let ids = []; call('autofill/state').then(r => { ids = r.ids; }).catch(() => {});
  const run = btn('Open terminal and run', 'pri', async () => {
    run.disabled = true; msg.textContent = 'Continue in the terminal window.'; const t0 = Date.now();
    try { await call('run', { name: 'uninstall' }); } catch { msg.textContent = 'The terminal could not be opened. You can copy the command above and run it yourself.'; run.disabled = false; return; }
    const watch = async () => {
      let r; try { r = await call('ran?name=uninstall'); } catch { if (going) { gone = true; $('down').hidden = true; $('box').hidden = true; say('Job Hunter was removed', 'Your resumes stay in their own folder. You can close this page.'); } return; }
      if (r.leaving && !going) { going = true; msg.textContent = 'Removing…'; run.hidden = no.hidden = true; try { for (const id of ids) globalThis.chrome?.runtime?.sendMessage(id, { ask: 'here' }, () => void chrome.runtime.lastError); } catch { /* not in this browser */ } } // the extension asks Job Hunter itself, and then goes
      if (r.code === null) { if (Date.now() - t0 < 9e5) setTimeout(watch, 1000); return; } run.disabled = false; no.textContent = 'Back'; msg.textContent = r.code ? 'That did not finish. The terminal window says why.' : 'Cancelled. Nothing was removed.'; }; watch(); // if it still answers, it was not removed
  });
  acts.append(run, no); $('box').append(el('pre', '', c.command), acts, msg); $('box').hidden = false;
}
async function show() {
  const s = await load(), bad = Object.keys(s.parts).filter(n => s.parts[n] !== 'ok'), want = s.all.find(x => x.part && x.part === ask.get('step')), x = want || (s.ready ? null : s.now); // setup until it was finished once, then the dashboard
  $('broken').hidden = !bad.length; $('broken').textContent = `Something is wrong with: ${bad.join(', ')}. Run the START HERE command again to repair it.`;
  if (ask.has('uninstall')) { document.body.classList.add('free'); uninstall(s); return foot(s); }
  if (x?.link) return location.replace(x.link); // this step has its own page
  if (x) {
    strip(s, x.part); say(x.title, x.done ? '' : x.note); $('box').hidden = !x.card;
    if (x.card) import(`/parts/${x.part}/card.js`).then(m => m.default($('box'), { el, commands: s.commands, done: () => location.assign('/'), call: (p, b) => call(x.part + '/' + p, b), run: c => call('run', { name: `${x.part}-${c}` }), ran: c => call(`ran?name=${x.part}-${c}`) })).catch(e => { console.error(e); $('box').textContent = 'This step could not be shown. Reload the page.'; });
  } else if (s.parts.dashboard === 'ok') return (await import('/parts/dashboard/board.js')).default(document.querySelector('main'), s);
  else { // without the dashboard, everything can still be reached
    document.body.classList.add('free'); say('You’re all set', 'Job Hunter runs in the background.'); $('steps').hidden = false;
    $('steps').replaceChildren(...s.steps.map(x => { const li = el('li', 'done'), row = el('div', 'row'), left = el('div'), a = el('a', 'btn', x.action); a.href = address(x); left.append(el('h2', '', x.title), el('p', 'mute', x.note)); row.append(left, a); li.append(row); return li; }));
  }
  foot(s);
}
show(); addEventListener('pageshow', e => { if (e.persisted) location.reload(); }); let down = false;
setInterval(async () => { let ok = false; try { ok = (await fetch('/ping')).ok; } catch {} if (ok && down) return location.reload(); down = !ok; $('down').hidden = ok || gone; }, 4000);
