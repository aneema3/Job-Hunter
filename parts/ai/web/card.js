// Shows each AI app with the one button it needs next. The rest happens by itself.
import { icon } from '/web/look.js';
const LOOK = { claude: ['spark', '#d97745', '#a8452c'], codex: ['code', '#48484c', '#1d1d1f'] };
export default async function (box, { el, commands, call, run, ran, done }) {
  const list = el('div'), foot = el('label', 'row'), say = el('p'); say.setAttribute('role', 'status');
  box.append(list, say, foot);
  const button = (t, c, f) => { const b = el('button', 'btn' + (c ? ' pri' : ''), t); b.type = 'button'; b.onclick = f; return b; };
  let open = null, busy = null;
  const LABEL = { missing: 'Not installed', signin: 'Not signed in', untested: 'Signed in', problem: 'Not answering', ready: 'Ready' };
  async function use(t) { busy = t.name; say.className = 'mute'; say.textContent = `Checking ${t.title}…`; await draw(); let r; try { r = await call('use', { name: t.name }); } catch { r = { message: 'Something went wrong. Try again.' }; } busy = null; if (r.ok) return done(); say.className = ''; say.textContent = r.message; await draw(); }
  const SAY = { install: ['Install', 'Terminal is downloading it. This can take a few minutes.'], signin: ['Sign in', 'A page opens in your browser. Sign in there, then come back.'], connect: ['Connect', 'Checking that it answers.'] };
  function step(t, kind, row) { // says what will happen, runs it in the terminal, and shows how far it got
    const id = `${t.name}-${kind}`, all = kind === 'install' ? ['install', 'signin', 'connect'] : ['signin', 'connect'], more = el('div', 'more'), way = el('ol', 'way'), cmd = el('details'), acts = el('div', 'acts'), mine = {}; open = mine;
    const at = k => { row.querySelector('.what p').textContent = k === 'install' ? 'Installing' : k === 'signin' ? 'Waiting for you to sign in' : 'Signed in'; way.replaceChildren(...all.map((x, i) => { const n = all.indexOf(k), li = el('li', i < n ? 'done' : i === n ? 'now' : ''), w = el('div'); if (i < n) li.append(icon('check')); if (i === n) li.setAttribute('aria-current', 'step'); w.append(el('b', '', SAY[x][0])); if (i === n) w.append(el('p', 'mute', SAY[x][1])); li.append(w); return li; })); };
    const go = button('Open Terminal and start', true, async () => {
      go.hidden = true; cancel.textContent = 'Start over'; busy = t.name; at(all[0]); say.textContent = '';
      try { await call('signing-in', { name: t.name }); await run(id); } catch { if (open !== mine) return; end(); say.className = ''; say.textContent = 'Terminal could not be opened. Run the command yourself, then reload this page.'; cmd.open = true; go.hidden = false; return; }
      let out = false; // an expired sign-in can still look signed in, so that only counts after it was seen signed out, or when the command is done
      for (let i = 0; i < 1200 && open === mine; i++) {
        await new Promise(r => setTimeout(r, 1500)); let r, now; try { r = await ran(id); now = (await call('status')).tools.find(x => x.name === t.name).state; } catch { continue; } if (open !== mine) return;
        const off = ['missing', 'signin'].includes(now); out ||= off; if (!off && (out || r.code === 0)) { at('connect'); open = null; return use(t); } // signed in, also when the window was closed before it could say so
        at(now === 'missing' && kind === 'install' ? 'install' : 'signin'); if (r.code === null) continue; if (!off) now = 'signin';
        open = null; end(); say.className = ''; say.textContent = now === 'missing' ? `${t.title} couldn’t be installed. The Terminal window says why.` : `${t.title} is installed, but you aren’t signed in yet. Click Sign in.`; return draw();
      }
      if (open === mine) { open = null; end(); draw(); }
    }), end = () => { busy = null; }, cancel = button('Cancel', false, () => { open = null; end(); say.textContent = ''; draw(); });
    way.replaceChildren(...all.map(x => { const li = el('li'), w = el('div'); w.append(el('b', '', SAY[x][0])); li.append(w); return li; })); cmd.append(el('summary', '', 'See the command'), el('pre', '', commands['ai-' + id].command)); acts.append(go, cancel); more.append(way, acts, cmd); row.append(more); go.focus();
  }
  async function draw() {
    let s; try { s = await call('status'); } catch { return; } list.replaceChildren(); foot.replaceChildren();
    for (const t of s.tools) {
      const kind = { missing: 'install', signin: 'signin' }[t.state];
      const on = t.used && t.state === 'ready', row = el('div', 'tool' + (on ? ' used' : '')), left = el('div', 'what'), [pic, c1, c2] = LOOK[t.name] || LOOK.codex, b0 = el('span', 'badge'), st = t.state === 'limit' ? 'Usage limit reached. Trying again ' + new Date(t.until * 1000).toLocaleString([], { weekday: 'short', hour: 'numeric', minute: '2-digit' }) : LABEL[t.state];
      left.append(el('b', '', t.title), el('p', t.used && t.state === 'ready' ? 'ok' : 'mute', t.used && t.state === 'ready' ? 'Connected' : kind && t.needs ? `${st} · ${t.needs}` : st)); b0.append(icon(on ? 'check' : pic)); b0.style.background = on ? 'var(--offer)' : `linear-gradient(145deg,${c1},${c2})`; row.append(b0, left);
      if (busy !== t.name && t.state !== 'limit' && !(t.used && t.state === 'ready')) { const b = kind ? button(kind === 'install' ? 'Install' : 'Sign in', !s.use, async () => { if (open) { open = null; busy = null; await draw(); return step(t, kind, list.children[s.tools.indexOf(t)]); } b.remove(); step(t, kind, row); }) : button(t.state === 'problem' ? 'Try again' : t.used ? 'Reconnect' : 'Use this', !s.use, () => use(t)); b.disabled = !!busy; row.append(b); }
      list.append(row);
    }
    foot.hidden = !s.use || s.tools.some(t => ['missing', 'signin'].includes(t.state));
    if (!foot.hidden) { const i = el('input', 'switch'), other = s.tools.find(t => !t.used), w = el('div'); i.type = 'checkbox'; i.setAttribute('role', 'switch'); i.checked = s.backup; i.onchange = () => call('backup', { on: i.checked }).catch(() => { i.checked = !i.checked; }); foot.className = 'tool'; w.className = 'what'; w.append(el('b', '', `Switch to ${other.title} at a usage limit`), el('p', 'mute', 'Your details would then go to that company too.')); foot.append(w, i); }
  }
  await draw(); addEventListener('focus', () => { if (!open && !busy) draw(); });
}
