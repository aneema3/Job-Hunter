// Does the steps on an application page: which job is it, wait for the form, fill it in, mark what is left. It never presses Submit.
const Run = (() => {
  const S = { stage: 'quiet', job: null, problem: null, letter: null, results: new Map(), learned: new Map() }, sleep = ms => new Promise(r => setTimeout(r, ms)); // stage: quiet, waiting, filling, done, problem
  let running = null, turn = 0, decide = null, data = null, files = {}, filling = false, dirty = true, gone = false, byHand = null, address = location.href, soon = null; const good = r => r.result === 'filled' || r.result === 'kept';
  const seen = async () => { while (document.visibilityState !== 'visible') await sleep(300); }; // a page in the background waits until it is looked at
  const locked = () => Fields.all$('input[type=password]').some(Fields.shown), isForm = F => !locked() && (Workday.on ? Workday.isForm(F) : F.some(f => f.kind === 'file') || F.length > 3 && F.some(f => /e-?mail/i.test(f.label))); // never where an account is made or a password is asked
  const ask = async m => { const a = await say({ ...m, at: address, ...(byHand ? { hand: true } : {}) }); if (!a || a.error) throw Object.assign(new Error(a?.error?.message || 'Something went wrong. Refresh this page.'), { kind: a?.error?.kind || 'failed' }); return a; };
  let got = 0; const latest = async () => { // the answers as they are in Job Hunter now, so a change there counts from the next filling. -> changed?
    if (decide && Date.now() - got < 1500) return false; const mine = turn, d = await ask({ ask: 'fill' }); if (mine !== turn) return false; const before = data && JSON.stringify(data); got = Date.now(); if (decide && before === JSON.stringify(d)) return false; data = d; decide = Answers.make(d); return true;
  };
  const file = what => files[what] ||= (async mine => {
    try {
      for (let i = 0; ; i++) { const a = await ask({ ask: 'file', what }); if (mine !== files) return null; if (!a.none) { if (what === 'letter') S.letter = 'ready'; return a; } S.letter = a.writing ? 'writing' : 'none'; if (!a.writing || i >= 20) return null; await sleep(2000); }
    } catch (e) { if (mine !== files) return null; if (what === 'letter') S.letter = 'none'; if (what === 'resume' || e.kind !== 'letter') S.problem = { kind: e.kind, message: e.message }; return null; }
  })(files);
  // Answers the person gave before, and new ones.
  const names = () => [S.job?.company || '', location.hostname.split('.').at(-2)], english = () => /^(en|$)/i.test(document.documentElement.lang), mayKeep = f => english() && Answers.keep(f, names()) && once(f);
  let counted = 0, count = new Map(); const once = f => { if (Date.now() - counted > 1000) { count = new Map(); for (const x of Fields.all()) { const k = Answers.key(x.label); count.set(k, (count.get(k) || 0) + 1); } counted = Date.now(); } return (count.get(Answers.key(f.label)) || 1) === 1; }; // reading the whole form each time would be slow
  const gave = new Map(), used = new WeakSet(), told = new Map(); let silent = false; for (const t of ['pointerdown', 'keydown', 'input', 'change']) addEventListener(t, e => { if (e.isTrusted) for (const x of e.composedPath().slice(0, 9)) if (x instanceof Element) used.add(x); }, true);
  async function recall(f) {
    if (silent || !mayKeep(f)) return null; let v; try { v = (await ask({ ask: 'recall', key: Answers.key(f.label) })).value; } catch { silent = true; return null; } // Job Hunter was closed meanwhile
    if (!v) return null; told.set(f.key, v); return { any: /^(text|tel)$/.test(f.kind) ? [v] : L => L.findIndex(o => Fields.norm(o) === Fields.norm(v)) };
  }
  function learn(now) { // only what the person's own hands put in, once they have left the box
    for (const f of Fields.all()) {
      const r = S.results.get(f.key); if (!r || r.result === 'never' || !(r.open || told.has(f.key)) || !f.els.some(e => used.has(e)) && !used.has(f.box)) continue; const v = Fields.read(f);
      if (!v || v === told.get(f.key) || v.length > 200 || !now && f.els.some(e => e.getRootNode().activeElement === e) && /^(text|tel)$/.test(f.kind) || !mayKeep(f)) continue;
      told.set(f.key, v); ask({ ask: 'remember', key: Answers.key(f.label), label: f.label, value: v }).then(() => S.learned.set(f.key, { label: f.label, value: v }), () => {});
    }
  }
  const forget = async key => { const x = S.learned.get(key); if (!x) return; await ask({ ask: 'remember', key: Answers.key(x.label), label: x.label, value: null }); S.learned.delete(key); };
  const at = key => Fields.all().find(f => f.key === key);
  function jump(key) { const f = at(key); if (!f) return false; f.box.scrollIntoView({ block: 'center', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); f.els[0].focus({ preventScroll: true }); return true; }
  /** Puts a draft in, as the person asked. -> '' or why not */
  async function put(key, text, job) {
    while (filling) await sleep(200); if (S.job?.id !== job) return 'This page is for another job now.'; const f = at(key), r = S.results.get(key); if (!f || !r) return 'That question isn’t on the page any more.'; const had = Fields.read(f); if (had && had !== r.put) return 'There is already text in that box. Empty it first.';
    if (await Fill.put(f, { any: [text] }) !== 'filled') return 'The website didn’t take the text. Copy it into the box yourself.'; r.put = Fields.read(at(key) || f); r.result = 'filled'; look(); return '';
  }
  async function answer(f) { return await given(f) || (/^(file|long)$/.test(f.kind) ? null : recall(f)); }
  async function given(f) {
    if (byHand && !S.job && f.kind === 'file') return null; // no job was chosen, so there is no resume to give
    const own = Workday.on ? Workday.answer(f, data) : undefined; if (own !== undefined) return own;
    const what = /^(file|long)$/.test(f.kind) && Answers.file(f.as || f.label); if (!what) return decide(f);
    if (f.kind === 'file') { const a = await file(what); if (a) gave.set(f.key, { what, value: a.name }); return a && { file: { name: a.name, type: 'application/pdf', data: a.data } }; }
    if (what !== 'letter' || Fields.all().some(x => x.kind === 'file' && Answers.file(x.as || x.label) === 'letter')) return null; const a = await file('letter'); return a?.text ? { any: [a.text] } : null;
  }
  const fill = async () => { const mine = turn; while (running) await running.catch(() => {}); if (mine !== turn) return; running = work(); try { await running; } finally { running = null; } }; // one at a time
  async function work() {
    const mine = turn; filling = true; S.stage = 'filling';
    try {
      await seen(); try { await latest(); } catch (e) { if (!decide) throw e; } /* Job Hunter was closed meanwhile: go on with what is known */ if (mine !== turn) return; const halt = () => mine !== turn || location.href !== address || locked(); if (Workday.on) await Workday.prepare(data, halt); const R = await Fill.all(f => S.results.has(f.key) ? null : answer(f), { stop: halt }); if (mine !== turn) return;
      for (const r of R) if (!S.results.has(r.key)) S.results.set(r.key, r); look();
    } finally { filling = false; if (mine === turn) S.stage = 'done'; }
  }
  function look() { // what is answered by now, and what isn't
    for (const f of Fields.all()) { const r = S.results.get(f.key); if (!r) continue; r.open ??= !good(r); const v = Fields.read(f); if (r.kind === 'file' && r.result === 'failed') r.had ??= v; if (!v && Fill.theirs(f)) r.emptied = true; else if (v) r.emptied = false; if (v && !good(r) && v !== r.had) r.result = 'kept'; Fill.mark(f, !good(r)); } learn(); // a file name that stays after a refused upload is no answer
  }
  const fresh = () => { for (const [k, r] of S.results) if (!r.emptied) S.results.delete(k); Workday.reset(); gone = false; }; // another page, or the same one again: only what the person emptied is remembered
  async function start() {
    const mine = ++turn; if (S.stage === 'filling') S.stage = 'waiting'; try {
      const { job } = await ask({ ask: 'find' }); if (mine !== turn) return;
      if (job?.id !== S.job?.id) { for (const f of Fields.all()) Fill.mark(f, false); S.results.clear(); S.learned.clear(); told.clear(); silent = false; files = {}; decide = data = null; Workday.reset(); } Object.assign(S, { job, problem: null, stage: job ? 'waiting' : 'quiet' }); if (!job) return;
      while (!isForm(Fields.all())) { await sleep(500); if (mine !== turn) return; } await Fill.ready(); if (mine !== turn) return;
      if (!decide) await latest(); if (mine !== turn) return; if (gone) fresh(); await fill();
    } catch (e) { if (mine === turn) Object.assign(S, { stage: 'problem', problem: { kind: e.kind || 'failed', message: e.message } }); }
  }
  /** Back from Job Hunter: if an answer changed there, fill the blanks, and replace what was filled in with the old one. Never what the person changed. */
  let renewing = null; const renew = () => renewing ||= (async () => {
    if (S.stage !== 'done' || filling || byHand) return; const mine = turn, was = decide; got = 0; if (!await latest() || !was || mine !== turn || filling) return;
    filling = true; try {
      for (const f of Fields.all()) {
        if (mine !== turn || locked()) return; const r = S.results.get(f.key); if (r?.result !== 'filled' || Fill.theirs(f) || !/^(text|tel)$/.test(f.kind) && (used.has(f.box) || f.els.some(e => used.has(e))) || !/^(text|tel|radio|yesno|select)$/.test(f.kind)) continue; let a, b; try { a = was(f); b = decide(f); } catch { continue; } if (!a || !b) continue;
        const now = Fields.read(f), n = s => String(s).toLowerCase().replace(/[^\p{L}\p{N}]/gu, ''), of = x => f.options?.length ? f.options[Fill.pick(f.options, x.any)] : [].concat(x.any).find(t => typeof t === 'string'), x = of(a), y = of(b); if (!x || !y || n(x) === n(y) || n(now) !== n(x)) continue;
        await Fill.put(f, b);
      }
    } finally { filling = false; } if (mine !== turn) return; for (const [k, r] of S.results) if (!good(r) && !r.emptied && r.result !== 'failed') S.results.delete(k); await fill();
  })().catch(() => {}).finally(() => { renewing = null; });
  /** What is on this page, before anything is filled. -> {no: why it isn't filled, fields, far: the form may be in a frame of another website} */
  function about() {
    const F = Fields.all(), V = Fields.all$('input, select').filter(e => Fields.shown(e)), I = Fields.all$('iframe').filter(e => Fields.shown(e) && e.getBoundingClientRect().height > 20), text = e => [e.name, e.id, e.placeholder, e.getAttribute('aria-label'), e.labels?.[0]?.textContent].join(' ');
    if (locked()) return { no: 'This page asks for a password. Do that part yourself.' }; if (V.some(e => e.autocomplete === 'one-time-code' || /verification code|one.?time (code|password)|enter (the|your) code/i.test(text(e)))) return { no: 'This page asks for a code. Do that part yourself.' };
    if (V.some(e => /^cc-/.test(e.autocomplete) || /card.?(number|no\b)|\bcvv\b|\bcvc\b/i.test(text(e))) || I.some(e => /card|payment/i.test(e.title + e.name))) return { no: 'This page asks for a card or a payment, so it isn’t filled.' };
    if (F.length && F.length < 3 && F.some(f => /e-?mail|user ?name/i.test(f.label)) && Fields.all$('button, input, a[role=button]').some(b => Fields.shown(b) && /^(sign|log) ?in\b/i.test(Fields.words(b) || (b.tagName === 'INPUT' && !Fields.isText(b) ? b.value : '')))) return { no: 'This is a sign-in page. Do that part yourself.' };
    return { fields: F.length, far: I.some(e => { try { return !e.contentDocument; } catch { return true; } }) };
  }
  /** One click on Fill this page: fills it once, for the chosen job or for none. */
  async function hand(job) {
    const mine = ++turn; for (const f of Fields.all()) Fill.mark(f, false); S.results.clear(); S.learned.clear(); told.clear(); silent = false; files = {}; decide = data = null; Workday.reset(); byHand = true; gone = false; address = location.href; Object.assign(S, { job, problem: null, letter: null, stage: 'waiting' });
    try { await latest(); if (mine !== turn) return null; await fill(); } catch (e) { if (mine === turn) Object.assign(S, { stage: 'problem', problem: { kind: e.kind || 'failed', message: e.message } }); }
    const R = [...S.results.values()]; return { filled: R.filter(r => r.result === 'filled').length, left: R.filter(r => !good(r)).length, resume: R.some(r => r.kind === 'file' && r.result === 'filled'), problem: S.problem?.message || null };
  }
  async function tick() {
    if (byHand) { if (dirty && !filling && S.stage === 'done') { dirty = false; look(); } return; } // only what the person clicks for
    if (location.href !== address) { address = location.href; if (S.results.size) gone = true; return start(); }
    if (!dirty || filling || S.stage !== 'done' || document.visibilityState !== 'visible') return; dirty = false; const F = Fields.all(), known = F.filter(f => S.results.has(f.key));
    if (!known.length) { if (!isForm(F)) { gone = true; return; } fresh(); decide = Answers.make(data); await Fill.ready(); return fill(); } if (gone) { fresh(); return fill(); } // the form went away and came back
    if (known.length < F.length) return fill(); look();
  }
  chrome.runtime.onMessage.addListener((m, from, reply) => { if (m?.ask === 'busy' && filling) reply(true); }); // an update waits until this is finished
  document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') renew(); });
  document.addEventListener('visibilitychange', () => { if (!byHand && document.visibilityState === 'visible' && S.stage === 'problem' && S.problem.kind !== 'gone') start(); }); // Job Hunter may have been started meanwhile
  addEventListener('focusout', e => { if (e.isTrusted) learn(); }, true); for (const t of ['submit', 'pagehide']) addEventListener(t, () => learn(true), true); // Submit may follow at once
  for (const t of ['input', 'change', 'click', 'focusout']) addEventListener(t, () => { dirty = true; }, true);
  addEventListener('input', e => { const x = e.composedPath()[0]; if (!e.isTrusted || x.value !== '') return; const f = Fields.all().find(f => f.els.includes(x)), r = f && S.results.get(f.key); if (r) r.emptied = true; }, true); // at once: Next may follow
  new MutationObserver(() => { dirty = true; }).observe(document, { childList: true, subtree: true }); setInterval(() => { tick().catch(() => {}); }, 700); if (!globalThis.JH_HAND) start();
  /** For the panel: what is on the page now. Nothing when there is no form that Job Hunter fills. */
  function view() {
    const F = Fields.all(), on = F.filter(f => S.results.has(f.key)); if (S.stage === 'quiet' || S.stage === 'waiting' || S.stage === 'problem' && !byHand && !isForm(F) || S.stage !== 'problem' && !on.length && !filling) return null;
    const items = on.map(f => { const r = S.results.get(f.key); return { key: f.key, kind: f.kind, label: f.label, required: f.required, result: r.result, value: Fields.read(f), wordy: !good(r) && !!S.job && Answers.wordy(f), once: !good(r) && data ? Answers.once(f, data) : '', limit: f.els[0].maxLength > 0 ? f.els[0].maxLength : null, what: f.kind === 'file' ? Answers.file(f.as || f.label) : null }; });
    for (const r of S.results.values()) if (/^(filled|failed)$/.test(r.result) && gave.has(r.key) && !on.some(f => f.key === r.key)) items.push({ key: r.key, kind: 'file', label: r.label, required: r.required, result: r.result, wordy: false, limit: null, gone: true, unsure: r.result === 'failed', ...gave.get(r.key) }); // the site took the file and its box away
    return { stage: filling ? 'filling' : S.stage, job: S.job, problem: S.problem, letter: S.letter, items, learned: [...S.learned].map(([key, x]) => ({ key, ...x })) };
  }
  return { state: () => ({ ...S, results: [...S.results.values()] }), start, about, hand, view, jump, put, forget, ask, back: () => byHand ? hand(S.job) : renew(), again: () => { if (byHand) return hand(S.job); files = {}; for (const [k, r] of S.results) if (!good(r) && !r.emptied && r.result !== 'failed') S.results.delete(k); decide = null; return start(); } }; // a resume that wasn't ready may be there now
})();
