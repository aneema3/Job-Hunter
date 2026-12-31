// The setup page for the extension. It notices by itself when the extension is there.
import { call, el } from '/web/api.js';
import { foot, load, strip } from '/web/steps.js';
const $ = i => document.getElementById(i), api = (p, b) => call('autofill/' + p, b), btn = (t, c, f) => { const b = el('button', 'btn ' + c, t); b.type = 'button'; b.onclick = f; return b; };
const mac = /Mac/.test(navigator.platform), brands = (navigator.userAgentData?.brands || []).map(b => b.brand), known = brands.some(b => /Google Chrome|Microsoft Edge|Brave/.test(b)) || brands.includes('Chromium');
const old = known && +(navigator.userAgentData.brands.find(b => b.brand === 'Chromium')?.version || 999) < 120;
let S, shown; const opened = Date.now() / 1000;
const copy = (text, name) => { const b = btn(name, 'small', async () => { try { await navigator.clipboard.writeText(text); b.textContent = 'Copied'; } catch { b.textContent = 'Select it and copy it by hand'; } setTimeout(() => { b.textContent = name; }, 2500); }); return b; };
const acts = (...x) => { const d = el('div', 'acts'); d.append(...x); return d; };
const one = id => new Promise(r => { if (!globalThis.chrome?.runtime?.sendMessage) return r(null); const t = setTimeout(r, 1500, null); chrome.runtime.sendMessage(id, { ask: 'here' }, a => { void chrome.runtime.lastError; clearTimeout(t); r(a || null); }); });
const here = async () => (await Promise.all(S.ids.map(one))).find(Boolean) || null;
const bar = on => { const d = el('div', 'peek ' + on); d.setAttribute('aria-hidden', 'true'); d.append(el('span', 'dev', 'Developer mode'), el('i')); const r = el('div'); r.append(el('span', 'load', 'Load unpacked'), el('span', '', 'Pack extension'), el('span', '', 'Update')); d.append(r); return d; }; // a small picture of the browser's own page
function how() { if (!S.store) return folder(); const w = el('div'), a = el('a', 'btn pri big', 'Add to Chrome'), d = el('details'); a.href = 'https://chromewebstore.google.com/detail/' + S.store; a.target = '_blank'; a.rel = 'noopener noreferrer'; d.append(el('summary', '', 'Or add it from your Job Hunter folder'), folder()); w.append(acts(a), el('p', 'wait mute', 'Works in Chrome, Edge and Brave. This page notices by itself when it’s added.'), d); return w; }
function folder() { // every step is on the page from the start: nothing to discover
  const o = el('ol', 'todo'), err = el('p', 'mute'), li = (t, p, ...x) => { const n = el('li'); n.append(el('b', '', t)); if (p) n.append(el('p', 'mute', p)); n.append(...x); o.append(n); }; err.setAttribute('role', 'alert');
  li('Open the extensions page', 'Paste this address in a new tab.', el('pre', '', 'chrome://extensions'), acts(copy('chrome://extensions', 'Copy address')));
  li('Turn on Developer mode', 'At the top right of that page. Leave it on: without it, the browser turns the extension off.', bar('one'));
  li('Copy the folder’s location', 'It’s inside your Job Hunter folder, so keep that folder.', el('pre', '', S.path), acts(copy(S.path, 'Copy location')));
  li('Click Load unpacked', 'It’s on the extensions page. ' + (mac ? 'A window opens. Press ⌘ Shift G, paste the location, press Return, then click Select.' : 'A window opens. Paste the location into the Folder box, then click Select Folder.'), bar('two'));
  const d = el('details'); d.append(el('summary', '', 'Or drag the folder instead'), el('p', 'mute', 'Drag the folder “extension” onto the extensions page.'), acts(btn('Show the folder', 'small', async () => { err.textContent = ''; try { await api('show', {}); } catch (e) { err.textContent = e.message; } })), err);
  const w = el('div'); w.append(o, d, el('p', 'wait mute', 'This page notices by itself when it’s added.')); return w;
}
function draw(kind) {
  if (kind === shown) return; shown = kind; const c = el('section', 'card'), p = $('page'); p.replaceChildren(c);
  const go = el('a', 'btn pri big', 'Continue'); go.href = '/'; const skip = btn(S.skip ? 'Back' : 'Skip for now', 'plain', async () => { await api('skip', {}); location.assign('/'); });
  $('sub').textContent = kind === 'on' ? '' : 'It fills in every form. You check it and press Submit.';
  if (kind === 'browser' || kind === 'old') { c.append(el('p', '', kind === 'old' ? 'Update your browser first. The extension needs Chrome, Edge or Brave version 120 or newer.' : 'The extension works in Chrome, Edge or Brave. Open this address in one of them:')); if (kind === 'browser') c.append(el('pre', '', location.origin + '/autofill'), acts(copy(location.origin + '/autofill', 'Copy address'))); p.append(skip); }
  else if (kind === 'on') { c.append(el('div', 'good', 'Connected'), el('p', 'mute', 'It keeps itself up to date.')); const d = el('details'); d.append(el('summary', '', 'Add it to another browser'), how()); c.append(d); p.append(go); }
  else if (kind === 'stuck') { c.append(el('p', 'note', 'The extension can’t update itself, because it was added from another folder. On chrome://extensions, remove “Job Hunter Autofill”. Then add it again:'), how()); p.append(skip); }
  else { c.append(how()); p.append(skip); }
}
async function look() {
  S = await api('state'); const h = await here(), seen = S.seen && (Date.now() / 1000 - S.seen.when < 20 || S.seen.when > opened) ? S.seen : null; // it says hello to Job Hunter as soon as it is added
  draw(h ? h.stuck ? 'stuck' : 'on' : seen ? seen.stuck ? 'stuck' : 'on' : old ? 'old' : known ? 'add' : 'browser');
}
// Answers the person gave on forms.
function saved({ answers: A }) {
  const s = $('answers'), u = el('ul'), err = el('p', 'mute'); s.hidden = !A.length; err.setAttribute('role', 'alert');
  const set = async (key, value) => { try { saved(await api('answer', { key, value })); } catch (e) { err.textContent = e.message; } };
  u.append(...A.map(a => { const li = el('li'), l = el('label', '', a.label), i = el('input'), save = btn('Save', 'small pri save', () => set(a.key, i.value)); i.value = a.value; i.maxLength = 200; l.append(i); save.disabled = true; i.oninput = () => { save.disabled = !i.value.trim() || i.value === a.value; }; const del = btn('Delete', 'small del', () => set(a.key, null)); del.setAttribute('aria-label', 'Delete the answer to: ' + a.label); li.append(l, acts(save, del)); return li; }));
  s.replaceChildren(el('h2', '', 'Saved answers'), el('p', 'mute', 'You gave these on application forms. They are used again when exactly the same question comes up.'), err, u);
}
await look(); try { saved(await api('answers')); if (location.hash === '#answers') $('answers').scrollIntoView(); } catch { /* the list is only extra */ } load().then(s => { strip(s, 'autofill'); foot(s); }).catch(() => {});
(async () => { for (;;) { await new Promise(r => setTimeout(r, document.hidden ? 4000 : 1500)); try { await look(); } catch { /* Job Hunter is restarting */ } } })();
