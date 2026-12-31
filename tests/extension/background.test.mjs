import test from 'node:test'; import assert from 'node:assert/strict';
let listener, outside, added, started, asked = []; globalThis.chrome = { runtime: { id: 'me', getManifest: () => ({ version: '1' }), onMessage: { addListener: f => { listener = f; } }, onMessageExternal: { addListener: f => { outside = f; } }, onInstalled: { addListener: f => { added = f; } }, onStartup: { addListener: f => { started = f; } } }, storage: { local: { get: async () => ({}), set: async () => {}, remove: async () => {} }, session: { get: async () => ({}), set: async () => {} } }, action: { onClicked: { addListener() {} } }, tabs: { onRemoved: { addListener() {} }, query: async () => [], sendMessage: async () => { throw new Error('no page'); }, reload: async () => {} } };
globalThis.fetch = async (u, o) => { const p = u.split('/').pop(); asked.push([p, JSON.parse(o.body)]); if (!u.includes(':4747/')) throw new TypeError(); return { ok: true, status: 200, json: async () => p === 'hello' ? { app: 'job-hunter', current: '1' } : { p } }; };
await import('../../parts/autofill/extension/background.js');
const GH = 'https://job-boards.greenhouse.io/acme/jobs/123', from = more => ({ id: 'me', url: GH, tab: { id: 1 }, frameId: 0, ...more });
const say = (m, s) => new Promise(r => { asked = []; if (listener(m, s, r) !== true) r('ignored'); });
test('says hello by itself when it is added and when the browser starts', async () => { for (const f of [added, started]) { asked = []; f({ reason: 'install' }); await new Promise(r => setTimeout(r, 50)); assert.ok(asked.some(a => a[0] === 'hello')); } });
test('passes a question on with the real address', async () => { assert.deepEqual(await say({ ask: 'find', url: 'https://evil.example', body: { url: 'https://evil.example' } }, from()), { p: 'find' }); assert.deepEqual(asked.find(a => a[0] === 'find')[1], { url: GH }); });
test('a page that moved on without reloading: the new address counts, but never another website', async () => { // the browser keeps giving the old one
  const at = async (u, s) => { await say({ ask: 'find', at: u }, from(s)); return asked.find(a => a[0] === 'find')[1].url; }, N = GH.replace('123', '5');
  assert.equal(await at(N), N); for (const u of ['https://evil.example/acme/jobs/5', 'https://boards.greenhouse.io/acme/jobs/5', 'http://job-boards.greenhouse.io/acme/jobs/5', 'nonsense', '', null, 5, {}, ['https://job-boards.greenhouse.io/']]) assert.equal(await at(u), GH, String(u));
});
test('only questions it knows', async () => { for (const ask of ['hello', 'run', '../run', 'constructor', '__proto__', '', undefined, 5, null]) assert.equal(await say({ ask }, from()), 'ignored', String(ask)); for (const m of [null, undefined, 'fill', 5]) assert.equal(await say(m, from()), 'ignored'); });
test('only our own code on a real page', async () => { for (const s of [from({ id: 'other' }), from({ tab: undefined }), from({ url: undefined }), from({ url: 'http://job-boards.greenhouse.io/acme/jobs/1' }), from({ url: 'file:///x' }), {}]) assert.equal(await say({ ask: 'fill' }, s), 'ignored'); });
test('a problem is told in plain words', async () => { const f = globalThis.fetch; globalThis.fetch = async () => { throw new TypeError('Failed to fetch'); }; const r = await say({ ask: 'find' }, from()); globalThis.fetch = f; assert.equal(r.error.kind, 'closed'); assert.match(r.error.message, /Job Hunter/); });
test('only Job Hunter’s own page can ask whether it is here', async () => {
  const say = (m, s) => new Promise(r => { if (outside(m, s, r) !== true) r('ignored'); });
  assert.deepEqual(await say({ ask: 'here' }, { url: 'http://localhost:4747/autofill' }), { version: '1', stuck: false }); assert.deepEqual(await say({ ask: 'here' }, { url: 'http://127.0.0.1:4747/hunt' }), { version: '1', stuck: false });
  for (const s of [{ url: 'http://localhost:3000/' }, { url: 'http://localhost/' }, { url: 'https://evil.example/' }, { url: 'https://localhost:4747/' }, { url: 'http://localhost.evil.example:4747/' }, { id: 'other' }, {}]) assert.equal(await say({ ask: 'here' }, s), 'ignored', JSON.stringify(s));
  assert.equal(await say({ ask: 'here' }, { url: 'http://localhost:4748/' }), null); // the right numbers, but not Job Hunter
  for (const ask of ['find', 'fill', 'file', undefined]) assert.equal(await say({ ask }, { url: 'http://localhost:4747/' }), 'ignored');
});
