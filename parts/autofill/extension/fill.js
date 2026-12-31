// Puts answers into a form the way a person would, and checks that the website kept them. It never sends a form.
const Fill = (() => {
  const { part, search: finder, all, all$, read, live, never, clean, norm, words, shown, choices, up } = Fields, sleep = ms => new Promise(r => setTimeout(r, ms));
  const until = async (fn, ms, step = 50) => { for (let t = Date.now(); ;) { const v = fn(); if (v) return v; if (Date.now() - t > ms) return null; await sleep(step); } };
  let busy = false, clicked = 0, typed = 0, at = null, home = null, cut = false; const theirs = new WeakSet();
  addEventListener('pointerdown', e => { if (e.isTrusted) clicked = Date.now(); }, true);
  addEventListener('keydown', e => { if (e.isTrusted) { typed = Date.now(); if (busy && at && home?.isConnected && e.composedPath()[0] === at && home !== at) { cut = true; home.focus({ preventScroll: true }); } // they were typing elsewhere: give the keyboard back, this very key included
    if (e.key === 'Enter') clicked = typed; } }, true);
  addEventListener('input', e => { if (e.isTrusted) theirs.add(e.composedPath()[0]); }, true); // whatever the person types is theirs
  addEventListener('submit', e => { if (busy && Date.now() - clicked > 1500) { e.preventDefault(); e.stopImmediatePropagation(); } }, true); // only the person sends a form
  const fire = (e, type, C = Event, more = {}) => e.dispatchEvent(new C(type, { bubbles: true, composed: true, cancelable: true, ...more }));
  const mouse = (e, ...types) => types.forEach(t => fire(e, t, t.startsWith('pointer') ? PointerEvent : MouseEvent, { button: 0 }));
  function press(e) { // the only way anything is clicked
    const b = e.closest('button, input, a'), choice = e.matches('[role=option], input[type=radio], input[type=checkbox]') || !!e.closest('[role=option]');
    if (b && !choice && (/^(submit|image)$/.test(b.type) || b.tagName === 'A' || /\b(submit|apply|next|continue|send|save|sign|log ?in|create account|agree)\b/i.test(words(b)))) throw new Error('not ours to press');
    if (choice && b && /^(submit|image)$/.test(b.type)) throw new Error('not ours to press'); mouse(e, 'pointerdown', 'mousedown', 'pointerup', 'mouseup'); e.click();
  }
  /** Which choice is meant. Two that fit equally well count as none. */
  function pick(texts, any) {
    if (Array.isArray(any) && any.some(x => typeof x === 'function')) { const i = pick(texts, any.filter(x => typeof x !== 'function')); return i >= 0 ? i : any.filter(x => typeof x === 'function').map(x => pick(texts, x)).find(i => i >= 0) ?? -1; } // the words first, then what looks for itself
    if (typeof any === 'function') { const i = any(texts); return Number.isInteger(i) && i >= 0 && i < texts.length ? i : -1; } // the answer looks at the choices itself
    const plain = s => norm(s).replace(/[^\p{L}\p{N}+#]+/gu, ' ').trim(), T = texts.map(plain), W = [].concat(any).filter(x => typeof x === 'string' && x).map(plain).filter(Boolean);
    for (const w of W) { const i = T.indexOf(w); if (i >= 0) return i; }
    const one = test => { for (const w of W) { const hit = T.map((t, i) => test(t, w) ? i : -1).filter(i => i >= 0); if (hit.length === 1) return hit[0]; } return -1; };
    const start = one((t, w) => t.startsWith(w) && !/[a-z0-9]/.test(t[w.length] || '')); if (start >= 0) return start;
    return one((t, w) => { const i = t.indexOf(w); return w.length > 5 && i >= 0 && !/[a-z0-9]/.test(t[i - 1] || '') && !/[a-z0-9]/.test(t[i + w.length] || '') && !/\b(not|non|no|never)\b/.test(t.slice(0, i)); });
  }
  function dial(f, v, home) { // the form may have another country chosen, and then the same digits are another number
    const n = v.replace(/\D/g, '').replace(/^1(?=\d{10}$)/, ''); if (home !== '1' || /^\s*\+/.test(v) || n.length !== 10) return v; const e = f.els[0], near = e.closest('.iti') || f.box;
    const codes = [clean(e.value), ...[...near.querySelectorAll('button, [role=combobox]')].filter(b => !b.closest('[role=listbox]')).map(b => `${words(b)} ${b.getAttribute('aria-label') || ''}`)].map(t => /\+\s?(\d{1,4})\b/.exec(t)?.[1]).filter(Boolean); return codes.some(c => c !== '1') ? '+1 ' + (v.replace(/\D/g, '').length > 10 ? v.replace(/^\D*1[\s.-]*/, '') : v) : v;
  }
  const same = (f, want, got) => { if (f.kind === 'tel') { const d = s => s.replace(/\D/g, '').slice(-10); return !!d(got) && d(got) === d(want); } const n = s => norm(s).replace(/[^\p{L}\p{N}]/gu, ''); return n(got) === n(want) && (!!n(want) || got === want); };
  function type(e, v) { // pages keep their own copy of the value, and listen for these events
    fire(e, 'focusin', FocusEvent);
    if (e.isContentEditable) { e.focus({ preventScroll: true }); getSelection().selectAllChildren(e); document.execCommand('insertText', false, v); } else { e.value = v; fire(e, 'input', InputEvent, { inputType: 'insertText', data: v }); if (e.matches('.location-input')) fire(e, 'keydown', KeyboardEvent, { key: v.slice(-1) }); fire(e, 'change'); } // Lever searches only on a key
  }
  const leave = e => fire(e, 'focusout', FocusEvent);
  async function text(f, v) {
    const e = f.els[0]; if (e.maxLength > 0 && v.length > e.maxLength) return 'failed'; // never half an answer
    for (let i = 0; i < 2; i++) {
      const x = live(f); if (!x) return 'failed'; type(x.els[0], v); if (/date/i.test(x.els[0].placeholder)) fire(x.els[0], 'keydown', KeyboardEvent, { key: 'Enter' }); leave(x.els[0]);
      if (await until(() => same(f, v, read(f)), 300)) { await sleep(120); if (same(f, v, read(f))) return 'filled'; }
    }
    const x = live(f); if (x && !theirs.has(x.els[0])) { type(x.els[0], ''); leave(x.els[0]); } return 'failed';
  }
  function dated(e, iso, month) { // month: the day isn't known, so it is never made up
    const [y, m, d] = iso.split('-'); if (month && e.type !== 'month' && (e.type === 'date' || !/^[^d]*[my][^d]*$/i.test(e.placeholder || ''))) return null; if (e.type === 'date') return iso; if (e.type === 'month') return `${y}-${m}`;
    const p = /[mdy]{1,4}([/.\- ]+[mdy]{1,4}){1,2}/i.exec(e.placeholder || '')?.[0] || 'MM/DD/YYYY'; return p.replace(/y+/i, s => y.slice(-s.length)).replace(/m+/i, m).replace(/d+/i, d);
  }
  const optionsOf = (f, e) => { if (e.matches('.location-input')) return [...f.box.querySelectorAll('.dropdown-location')].filter(shown); const root = e.getRootNode(), ids = (e.getAttribute('aria-controls') || e.getAttribute('aria-owns') || '').split(/\s+/).filter(Boolean), lists = ids.map(i => root.getElementById?.(i) || document.getElementById(i)).filter(Boolean); const from = lists.length ? lists : [...f.box.querySelectorAll('[role=listbox]')]; const L = (from.length ? from : all$('[role=listbox]').filter(shown)).filter(l => !l.closest('[data-automation-id=multiSelectContainer]')); /* chips of what is chosen are no choices */ return L.flatMap(l => [...l.querySelectorAll('[role=option]')]).filter(o => shown(o) && o.getAttribute('aria-disabled') !== 'true'); };
  async function open(f, e) {
    const opened = () => e.getAttribute('aria-expanded') === 'true' || optionsOf(f, e).length; if (opened()) return true;
    const control = e.closest('[class*=control]') || e, toggle = f.box.querySelector('button[aria-label*=toggle i], button[tabindex="-1"]');
    for (const go of [() => { if (e.tagName === 'INPUT') e.focus({ preventScroll: true }); mouse(control, 'pointerdown', 'mousedown'); if (control !== e || e.tagName !== 'INPUT') { mouse(control, 'pointerup', 'mouseup'); if (e.tagName !== 'INPUT') e.click(); } }, () => toggle && press(toggle), () => fire(e, 'keydown', KeyboardEvent, { key: 'ArrowDown', code: 'ArrowDown' }), () => e.tagName === 'INPUT' && e.click()]) { go(); if (await until(opened, 400)) return true; }
    return false;
  }
  async function menu(f, any, search) { // on a slow page a list can open before it has its choices: tried once more
    let r = await choose(f, any, search); if (['failed', 'unseen'].includes(r) && !read(f)) { if (r === 'unseen') await sleep(600); r = await choose(live(f) || f, any, search); } return r === 'unseen' ? 'nochoice' : r;
  }
  async function choose(f, any, search) {
    const e = f.els[0], had = read(f), input = e.tagName === 'INPUT'; await open(f, e); let o = null, still = [], seen = false;
    const look = () => { const O = optionsOf(f, e), i = pick(O.map(words), any); seen ||= O.length > 0; return i >= 0 ? O[i] : null; };
    if (!search || !input) { const t = Date.now(); await until(() => optionsOf(f, e).length || input && Date.now() - t > 600 && !/loading|searching/i.test(f.box.innerText), 2500); still = optionsOf(f, e); o = look(); }
    if (!o && input && (search || typeof any !== 'function')) { type(e, search || [].concat(any)[0]); await sleep(150); if (e.getAttribute('aria-expanded') === 'false') await open(f, e); o = await until(look, still.length ? 800 : 5000, 80); }
    if (o) { await sleep(60); o = look() || o; press(o); if (await until(() => { const v = read(f); return v && v !== had; }, 1200)) { await sleep(60); shut(f, e); return 'filled'; } }
    if (input && read(f) === clean(e.value)) type(e, ''); else if (input && e.value) type(e, ''); shut(f, e); return o ? 'failed' : seen || search ? 'nochoice' : 'unseen';
  }
  async function pieces(f, a) { // a date typed month, day and year apart
    const [y, m, d] = (a.date || '').split('-'), V = f.els.map(e => /month/i.test(e.id) ? m : /day/i.test(e.id) ? !a.month && d : /year/i.test(e.id) ? a.year || y : ''); if (!V.every(Boolean)) return 'nochoice'; const good = x => x && x.els.length === V.length && x.els.every((e, i) => +e.value === +V[i]);
    for (let i = 0; i < 2; i++) { for (let k = 0; k < V.length; k++) { const e = live(f)?.els[k]; if (!e) return 'failed'; if (+e.value !== +V[k]) { type(e, String(+V[k])); leave(e); await sleep(30); } } if (await until(() => good(live(f)), 300)) { await sleep(120); if (good(live(f))) return 'filled'; } }
    return 'failed';
  }
  async function find(f, any, search) { // Workday's search boxes: they search on Enter, and draw only the part of the list that is in view
    const e = f.els[0], panel = () => all$('[data-automation-id=activeListContainer]').filter(shown).at(-1), rows = () => { const L = panel(); return L ? [...L.querySelectorAll('[role=option]')].filter(shown) : []; }, right = () => { const v = read(live(f) || f); return !!v && pick([v], any) === 0; };
    e.focus({ preventScroll: true }); mouse(e, 'pointerdown', 'mousedown', 'pointerup', 'mouseup'); e.click(); await sleep(60); const before = panel(), q = search || (typeof any === 'function' ? '' : [].concat(any)[0]);
    if (q) { type(e, q); fire(e, 'keydown', KeyboardEvent, { key: 'Enter', code: 'Enter' }); await until(() => read(live(f) || f) || panel() !== before && rows().length, 4000); } else await until(() => rows().length, 2000);
    let o = null; if (!read(live(f) || f)) { const L = panel(), T = L && [L, ...L.querySelectorAll('*')].find(x => x.scrollHeight > x.clientHeight + 4 && /auto|scroll/.test(getComputedStyle(x).overflowY)), seen = new Set(); for (let i = 0; L && i < 25; i++) { const R = rows(), k = pick(R.map(words), any); if (k >= 0) { o = R[k]; break; } const n = seen.size; R.forEach(x => seen.add(words(x))); if (!T || seen.size === n && i) break; T.scrollTop += Math.max(T.clientHeight - 40, 40); T.dispatchEvent(new Event('scroll')); /* in a tab that isn't in view, the browser itself doesn't say so */ await until(() => rows().some(x => !seen.has(words(x))), 800, 40); /* a slow computer draws the next ones late */ } }
    if (o) { press(o); await until(() => read(live(f) || f), 1500); } const got = right(); if (!got && read(live(f) || f)) { const x = finder((live(f) || f).els[0]).querySelector('[data-automation-id=DELETE_charm]'); if (x) press(x); await sleep(100); } // it chose the only result by itself, and that is another one
    const x = (live(f) || f).els[0]; fire(x, 'keydown', KeyboardEvent, { key: 'Escape', code: 'Escape' }); if (x.value) type(x, ''); x.blur(); leave(x); return got ? 'filled' : o ? 'failed' : 'nochoice';
  }
  function shut(f, e) { if (e.getAttribute('aria-expanded') === 'true') fire(e, 'keydown', KeyboardEvent, { key: 'Escape', code: 'Escape' }); if (e.tagName === 'INPUT') { e.blur(); leave(e); } }
  async function tick(f, i, want = true) { // a radio button or a box
    for (const go of [x => press(x), x => x.labels?.[0]?.click()]) { const x = live(f)?.els[i]; if (!x) return false; if (x.checked !== want) go(x); if (await until(() => live(f)?.els[i]?.checked === want, 200)) { await sleep(60); if (live(f)?.els[i]?.checked === want) return true; } } return false;
  }
  const fits = (e, file) => { const A = (e.accept || '').toLowerCase().split(',').map(x => x.trim()).filter(Boolean), t = file.type, x = '.' + file.name.split('.').pop().toLowerCase(); return !A.length || A.some(a => a === x || a === t || a === '*/*' || a.endsWith('/*') && t.startsWith(a.slice(0, -1))); };
  async function put(f, a) {
    const e = f.els[0], any = a.any || [], first = [].concat(any)[0];
    if (f.kind === 'file') {
      if (!a.file || !fits(e, a.file)) return 'nochoice'; const d = new DataTransfer(); d.items.add(new File([Uint8Array.from(atob(a.file.data), c => c.charCodeAt(0))], a.file.name, { type: a.file.type }));
      e.files = d.files; fire(e, 'input'); fire(e, 'change'); const loading = () => live(f)?.box.querySelector('progress, [role=progressbar]'); if (!(await until(() => read(f), 3000) || loading() && await until(() => read(f), 15000))) return 'failed';
      const refused = () => all$('[role=alert], [class*=toast i], [class*=error i]').some(x => shown(x) && words(x).includes(a.file.name) && /\b(fail\w*|error|could not|couldn't)\b/i.test(words(x))); return await until(() => refused() || !read(f), 2000, 100) ? 'failed' : 'filled'; // the site can still say the upload went wrong
    }
    if (a.file) return 'nochoice'; if (part(e)) return pieces(f, a);
    if (finder(e)) return a.many ? 'nochoice' : find(f, any, a.search);
    if (f.kind === 'date' || a.date && !first) { const v = a.date && dated(e, a.date, a.month); return v ? text(f, v) : 'nochoice'; }
    if (f.kind === 'select') { const O = choices(e), i = pick(O.map(o => o.text), any); if (i < 0) return 'nochoice'; for (let k = 0; k < 2; k++) { const x = live(f)?.els[0]; if (!x) break; x.value = O[i].value; fire(x, 'input'); fire(x, 'change'); leave(x); await sleep(120); if (read(f) === clean(O[i].text)) return 'filled'; } return 'failed'; }
    if (f.kind === 'menu') { if (!a.many) return menu(f, any, a.search); const R = []; for (const m of a.many) R.push(await menu(live(f) || f, m, null)); return R.includes('filled') ? 'filled' : R[0] || 'nochoice'; }
    if (f.kind === 'radio') { const i = pick(f.options, any); return i < 0 ? 'nochoice' : await tick(f, i) ? 'filled' : 'failed'; }
    if (f.kind === 'checks') { const I = [...new Set((a.many || [any]).map(m => pick(f.options, m)).filter(i => i >= 0))]; if (!I.length) return 'nochoice'; let good = true; for (const i of I) good = await tick(f, i) && good; return good ? 'filled' : 'failed'; }
    if (f.kind === 'check') return norm(first) !== 'yes' ? 'empty' : await tick(f, 0) ? 'filled' : 'failed';
    if (f.kind === 'yesno') { const i = pick(f.options, any); if (i < 0) return 'nochoice'; const old = e.parentElement.innerHTML; press(f.els[i]); return await until(() => { const x = live(f); return x && (read(x) === x.options[i] || !read(x) && x.els[0].parentElement.innerHTML !== old); }, 600) ? 'filled' : 'failed'; }
    return typeof first === 'string' && first.trim() ? text(f, a.dial ? dial(f, first, a.dial) : first) : 'empty';
  }
  /** Fills everything decide() has an answer for. -> [{key, kind, label, required, options, result}] */
  async function fillAll(decide, { limit = 90000, rounds = 6, step = () => {}, stop = () => false } = {}) {
    const R = new Map(), end = Date.now() + limit; home = document.activeElement; if (!home || home === document.body) home = null; busy = true; const mine = f => f.els.some(e => theirs.has(e)), focused = f => f.els.some(e => e.getRootNode().activeElement === e) && /^(text|long|tel|date)$/.test(f.kind);
    const back = () => { at = null; if (home && home.isConnected && document.activeElement !== home) home.focus({ preventScroll: true }); };
    const one = async f => {
      if (stop()) return;
      const note = result => { R.set(f.key, { key: f.key, kind: f.kind, label: f.label, required: f.required, options: f.options, result }); step(R.get(f.key)); }; if (never(f)) return note('never');
      await until(() => Date.now() - typed > 700, 10000); f = live(f); if (!f) return; if (mine(f) || read(f)) return note('kept'); // the person is typing, or it has an answer
      try { const same = () => { const x = all().find(x => x.els.some(e => f.els.includes(e))); return !x || x.label === f.label; }; if (!same()) return; const a = await decide(f); if (stop() || !same()) return; // the page turned it into another question: read it again next round
        if (!a) return note('empty'); if (a.fine) return note('kept'); if (mine(f)) return note('kept'); at = f.els[0]; cut = false; const r = await Promise.race([put(f, a), sleep(f.kind === 'file' ? 20000 : f.kind === 'menu' ? 14000 : 8000).then(() => 'failed')]); if (!cut || r === 'filled') note(r); } catch { note('failed'); } back();
    };
    try {
      for (let r = 0; r < rounds && Date.now() < end && !stop(); r++) { // answers can bring up new questions
        const last = f => f.kind === 'file', F = all().filter(f => !R.has(f.key)).slice(0, 300).sort((a, b) => last(a) - last(b)); // files last: some sites read the resume and write over what is empty
        if (!F.length) { if (r && await until(() => all().some(f => !R.has(f.key)), 500)) continue; break; }
        for (const f of [...F.filter(f => !focused(f)), ...F.filter(focused)]) { if (Date.now() > end) break; await one(f); }
      }
      for (const f of all()) if (R.get(f.key)?.result === 'filled' && !read(f) && Date.now() < end) { R.delete(f.key); await one(f); } // the page took it away again
    } finally { await sleep(150); busy = false; at = home = null; }
    return [...R.values()];
  }
  /** Waits until the form is there and has stopped growing. */
  async function ready(ms = 20000) { let n = -1, since = Date.now(); return !!await until(() => { const k = all().length; if (k !== n) { n = k; since = Date.now(); } return n > 0 && Date.now() - since > 600; }, ms, 150); }
  const old = new WeakMap();
  function mark(f, on) { // a coloured line around what is left
    f = live(f); if (!f) return; let e = f.box; while (e && !shown(e)) e = up(e); if (!e) return;
    if (on && !old.has(e)) { old.set(e, e.getAttribute('style')); e.style.setProperty('outline', '2px solid #e8890c', 'important'); e.style.setProperty('outline-offset', '3px', 'important'); e.style.setProperty('border-radius', '6px'); }
    else if (!on && old.has(e)) { const s = old.get(e); old.delete(e); s == null ? e.removeAttribute('style') : e.setAttribute('style', s); }
  }
  return { theirs: f => f.els.some(e => theirs.has(e)), all: fillAll, put, ready, mark, pick, press, dated };
})();
