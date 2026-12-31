// Passes questions from an application page on to Job Hunter. It keeps no answers.
import { Link, valid } from './link.js';
import { Update } from './update.js';
const ASK = new Set(['find', 'fill', 'file', 'recall', 'remember', 'draft']), MORE = ['what', 'key', 'label', 'value', 'question', 'limit', 'note', 'go'], version = chrome.runtime.getManifest().version, store = 'update_url' in chrome.runtime.getManifest(), get = async k => (await chrome.storage.local.get(k))[k];
const set = async o => { const gone = Object.keys(o).filter(k => o[k] == null); if (gone.length) await chrome.storage.local.remove(gone); await chrome.storage.local.set(Object.fromEntries(Object.entries(o).filter(([, v]) => v != null))); };
const update = new Update({ version, get, set, reload: () => chrome.runtime.reload(), tabs: async () => (await chrome.tabs.query({})).map(t => t.id), open: id => chrome.tabs.reload(id),
  busy: id => Promise.race([chrome.tabs.sendMessage(id, { ask: 'busy' }), new Promise(r => setTimeout(r, 500, false))]) });
const link = new Link({ fetch: (...a) => fetch(...a), version, get: () => get('port'), set: port => set({ port }), more: async () => await update.stuck() ? { stuck: true } : {} });
async function check(current, tab) { if (store) return 'fine'; /* the Web Store keeps that copy up to date */ const r = await update.check(current, tab); if (r === 'stuck' && !link.told) { link.told = true; await link.meet(link.port); } return r; } // so Job Hunter's page can say it
const where = (at, url) => { try { return typeof at === 'string' && new URL(at).origin === new URL(url).origin ? at : url; } catch { return url; } }; // a site can move to another job without reloading, and then the browser still gives the old address
const leave = () => { if (link.hello?.leave !== true) return false; setTimeout(() => chrome.management.uninstallSelf(), 300); return true; }; // Job Hunter was uninstalled; only it can say so, not a page
const wake = () => link.find().then(() => { if (leave()) return; flush(); return check(link.hello.current); }).catch(() => {}); // Job Hunter may be closed
chrome.runtime.onInstalled.addListener(wake); chrome.runtime.onStartup.addListener(wake); update.begin();
const hand = async (tab, url) => { const h = (await chrome.storage.session.get('hand')).hand?.[tab]; return h && h.origin === new URL(url).origin ? { hand: true, job: h.job } : null; }; // where the person clicked Fill this page, and for which job
chrome.tabs.onRemoved.addListener(async id => { await note(id, null); const { hand: h } = await chrome.storage.session.get('hand'); if (h?.[id]) { delete h[id]; await chrome.storage.session.set({ hand: h }); } });
// Applications the person sent. Kept here until Job Hunter has them, because it may be closed right then.
const SENT = 30 * 60, now = () => Date.now() / 1000, sent = async tab => { const k = 'sent' + tab, s = (await chrome.storage.session.get(k))[k]; return s && now() - s.when < SENT ? s : null; }, same = (a, b) => { try { return new URL(a).origin === new URL(b).origin; } catch { return false; } };
const note = (tab, x) => x ? chrome.storage.session.set({ ['sent' + tab]: x }) : chrome.storage.session.remove('sent' + tab); // each tab its own, so two at once can't overwrite each other
let line = Promise.resolve(); const inLine = f => { const p = line.then(f); line = p.catch(() => {}); return p; }; // one at a time, so none is lost
const flush = () => inLine(async () => { for (const e of await get('waiting') || []) { try { await link.ask('applied', e); } catch (x) { if (['closed', 'slow'].includes(x.kind)) return; if (x.kind !== 'job') continue; } const id = JSON.stringify(e); await set({ waiting: (await get('waiting') || []).filter(y => JSON.stringify(y) !== id) }); } });
async function applied(m, tab, base) { // -> what Job Hunter knows, or that it is still waiting here
  const s = tab == null ? null : await sent(tab); if (m.via) { if (!s) throw Object.assign(new Error('Mark it in Job Hunter’s window under the toolbar button.'), { kind: 'again' }); base = s.body; }
  const known = m.known || s?.known, me = JSON.stringify([base.url, base.job]), mine = e => JSON.stringify([e.url, e.job]) === me, held = async () => (await get('waiting') || []).find(mine);
  if (m.set === true) {
    if (m.how === 'site') { if (!s || s.used) return { applied: null }; await note(tab, { ...s, used: true }); }
    await inLine(async () => { const W = await get('waiting') || []; if (!W.some(mine)) await set({ waiting: [...W, { ...base, set: true, how: m.how === 'site' ? 'site' : 'hand', when: now(), known }].slice(-1000) }); });
  } else if (m.set === false) { const had = await held(); await inLine(async () => set({ waiting: (await get('waiting') || []).filter(e => !mine(e)) })); if (had) { link.ask('applied', { ...base, set: false, known }).catch(() => {}); return { applied: null }; } return link.ask('applied', { ...base, set: false, known }); }
  await flush(); const w = await held(); return w ? { applied: { when: w.when, how: w.how, other: false }, waiting: true } : link.ask('applied', { ...base, known });
}
const answer = (p, reply) => p.then(reply, e => reply({ error: { message: e.message, kind: e.kind || 'failed' } }));
chrome.runtime.onMessage.addListener((m, from, reply) => {
  if (from?.id !== chrome.runtime.id) return; const popup = !from.tab && from.url === chrome.runtime.getURL('popup.html');
  if (popup && m?.ask === 'applied') { answer(applied({ ...m, via: false, how: 'hand' }, null, { url: m.url, hand: true, job: m.job }), reply); return true; }
  if (!from.tab || !/^https:/.test(from.url || '') || !['sent', 'tried', 'applied'].includes(m?.ask)) return; const tab = from.tab.id, url = where(m.at, from.url);
  answer((async () => {
    if (m.ask === 'tried') { const s = await sent(tab); return { job: s && !s.used && same(s.body.url, from.url) ? s.known : null, url: s?.body.url }; }
    const h = m.hand ? await hand(tab, from.tab.url || from.url) : {}; if (!h && !m.via) throw Object.assign(new Error('Click the Job Hunter button again.'), { kind: 'again' }); const body = { url, ...h };
    if (m.ask === 'sent') { await note(tab, { body, known: m.known, when: now() }); return {}; } if (m.via && !same((await sent(tab))?.body.url, from.url)) throw Object.assign(new Error('This is another website now.'), { kind: 'again' });
    return applied(m, tab, body);
  })(), reply); return true;
});
chrome.runtime.onMessage.addListener((m, from) => { if (from?.id === chrome.runtime.id && from.tab && m?.ask === 'saved' && valid(link.port)) chrome.tabs.create({ url: `http://localhost:${link.port}/autofill#answers` }); }); // the panel's link to the remembered answers
chrome.runtime.onMessage.addListener((m, from) => { if (from?.id === chrome.runtime.id && from.tab && m?.ask === 'once' && valid(link.port)) chrome.tabs.create({ url: `http://localhost:${link.port}/profile#answers.${/^[a-z]{1,20}$/.test(m.at) ? m.at : 'status'}` }); }); // and to the questions answered once
chrome.runtime.onMessage.addListener((m, from, reply) => { // the small window under the button
  if (from?.id !== chrome.runtime.id || from.tab || m?.ask !== 'page' || from.url !== chrome.runtime.getURL('popup.html')) return;
  link.ask('page', { url: m.url }).then(reply, e => reply({ error: { message: e.message, kind: e.kind || 'failed' } })); return true;
});
chrome.runtime.onMessage.addListener((m, from, reply) => {
  if (from?.id !== chrome.runtime.id || !from.tab || !/^https:/.test(from.url || '') || !ASK.has(m?.ask)) return;
  (m.hand ? hand(from.tab.id, from.tab.url || from.url) : Promise.resolve({})).then(h => { if (!h) throw Object.assign(new Error('Click the Job Hunter button again to fill this page.'), { kind: 'again' }); return link.ask(m.ask, { url: where(m.at, from.url), ...Object.fromEntries(MORE.filter(k => k in m).map(k => [k, m[k]])), ...h }); }).then(a => { reply(a); flush(); if (m.ask === 'find') check(a.current, from.tab.id); }, e => reply({ error: { message: e.message, kind: e.kind || 'failed' } })); // our own code's address, and only on the website the browser says it is
  return true;
});
chrome.runtime.onMessageExternal.addListener((m, from, reply) => { // Job Hunter's own page asks whether the extension is here
  let u; try { u = new URL(from?.url); } catch { return; }
  if (m?.ask !== 'here' || u.protocol !== 'http:' || !['localhost', '127.0.0.1'].includes(u.hostname) || !valid(+u.port)) return;
  link.meet(+u.port).then(async yes => { if (!yes) return reply(null); if (leave()) return reply({ version, leaving: true }); flush(); await check(link.hello.current, from.tab?.id); reply({ version, stuck: await update.stuck() }); }).catch(() => reply(null));
  return true;
});
