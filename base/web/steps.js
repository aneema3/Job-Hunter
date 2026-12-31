// The frame around every setup page: a moving picture and the steps on one side, the step itself on the other. Once setup is finished, the same pages open from the dashboard with a way back instead.
import { call, el } from '/web/api.js';
import { LOGO, art, html, icon } from '/web/look.js';
export const address = x => x.link || '/?step=' + x.part;
const ICON = { ai: 'spark', profile: 'user', hunt: 'search', autofill: 'puzzle' };
export async function load() { const s = await call('status'); s.all = [{ title: 'Install Job Hunter', done: true }, ...s.steps]; s.now = s.all.find(x => !x.done); return s; }
export function strip(s, part) {
  document.querySelectorAll('.strip').forEach(x => x.remove()); const b = document.body, i = s.all.findIndex(x => x.part === part); b.classList.add('framed');
  if (s.ready) { b.classList.add('alone'); const n = el('nav', 'strip up'), a = el('a', 'btn small'); a.href = '/#settings'; a.append(icon('back'), 'Dashboard'); n.append(a); document.querySelector('main').prepend(n); return i; }
  b.classList.add('setup'); const side = el('aside', 'strip stage ' + (part || 'none')), n = el('nav', 'dots'), name = el('div', 'name'); name.append(html(LOGO), 'Job Hunter'); n.setAttribute('aria-label', 'Setup steps');
  s.all.forEach((x, k) => { const here = x.part === part, a = el(!here && x.part && (x.done || x === s.now) ? 'a' : 'span', x.done ? 'done' : ''); a.append(icon(x.done && !here ? 'check' : ICON[x.part] || 'dot'), el('b', here ? '' : 'sr', x.title)); if (x.done) a.append(el('span', 'sr', ' (done)')); if (a.tagName === 'A') { a.href = address(x); a.title = x.title; } if (here) { a.classList.add('here'); a.setAttribute('aria-current', 'step'); } n.append(a); });
  side.append(name, art(part) || el('div', 'art'), n); b.prepend(side); return i;
}
export function foot(s) { document.querySelectorAll('.foot').forEach(x => x.remove()); const n = el('nav', 'foot'); n.setAttribute('aria-label', 'About'); for (const [t, h] of [['Setup directions', '/setup'], ['Privacy', '/privacy'], ['Uninstall', '/?uninstall']]) { const a = el('a', '', t); a.href = h; n.append(a); } n.append(el('span', '', 'Version ' + s.version)); document.querySelector('main').append(n); }
