// Finds the questions on a form and reads what is in them. It changes nothing.
const Fields = (() => {
  const clean = s => (s || '').replace(/[✱*]|\((?:required)\)/gi, ' ').replace(/\s+/g, ' ').replace(/ ([?.!,:])/g, '$1').trim(), norm = s => clean(s).toLowerCase().replace(/[’‘`]/g, "'").replace(/[“”]/g, '"').replace(/[–—]/g, '-');
  const CONTROL = 'input:not([type=hidden]):not([type=submit]):not([type=button]):not([type=image]):not([type=reset]):not([type=search]):not([type=range]):not([type=color]), textarea, select, [contenteditable=true], button[aria-haspopup=listbox], [role=combobox]:not(input), [data-automation-id=searchBox]';
  const SITES = [['[data-field-path]', '.ashby-application-form-question-title'], ['.application-question', '.application-label .text, .application-label'], ['[data-automation-id^="formField-"]', 'label, legend']]; // where these sites keep the question
  const KNOWN = { 'candidate.name': 'Full name', 'candidate.email': 'Email address', 'candidate.phone': 'Phone number', 'candidate.cv': 'CV', 'candidate.coverLetterFile': 'Cover letter', firstname: 'First name', lastname: 'Last name', disabilityStatus: 'Disability status' }; // Recruitee and Workable: the same in every language
  const PLACEHOLDER = /^($|-|(select|choose|please (select|choose)|pick)\b[^?]{0,40}$)/i, FILE = /^[^,:(.][^,:(]{0,120}\.(pdf|docx?|rtf|txt|odt|pages)$/i;
  const all$ = (sel, root = document) => { const out = [...root.querySelectorAll(sel)]; for (const e of root.querySelectorAll('*')) if (e.shadowRoot) out.push(...all$(sel, e.shadowRoot)); return out; };
  const part = e => e.getAttribute('role') === 'spinbutton' && e.closest('[data-automation-id=dateInputWrapper]'), search = e => e.matches('[data-automation-id=searchBox]') && (e.closest('[data-automation-id=multiSelectContainer]') || e.parentElement), wd = e => e.closest('[data-automation-id^="formField-"]')?.dataset.automationId.slice(10) || '', field = e => e.closest('[data-automation-id^="formField-"]'); // Workday: dates in pieces, and a search box beside what was chosen
  const up = e => e.parentElement || e.getRootNode().host || null, words = e => clean(e?.innerText ?? e?.textContent);
  const yes = b => /^(yes|no)$/i.test(words(b)) && b.type === 'button';
  const cut = e => { for (let p = e.parentElement; p && p !== document.body; p = p.parentElement) { const r = p.getBoundingClientRect(); if ((r.width < 2 || r.height < 2) && getComputedStyle(p).overflow !== 'visible') return true; } for (let p = e; p && p !== document.body; p = p.parentElement) if (/inset\((100|[5-9]\d)(\.\d+)?%/.test(getComputedStyle(p).clipPath)) return true; return false; }; // inside something folded or clipped to nothing
  const shown = e => { if (!e.checkVisibility({ visibilityProperty: true })) return false; const r = e.getBoundingClientRect(); return r.right + scrollX > 0 && r.bottom + scrollY > 0; };
  function usable(e) {
    const drawn = /^(radio|checkbox)$/.test(e.type) && e.closest('[role=radio], [role=checkbox]'); // the site draws its own around the real one
    if (e.disabled || e.readOnly || e.getAttribute('aria-hidden') === 'true' && !drawn || /captcha/i.test(e.name + e.id)) return false;
    if (e.closest('[class*=autofill-input], [role=search], .iti__dropdown-content, .iti__country-container, [id*=onetrust i], [class*=cookie i], [id*=cookie i]')) return false;
    if (/country (calling )?code|dial(l?ing)? code/i.test(e.getAttribute('aria-label') || '') && e.tagName === 'BUTTON' || /^country-select-.*phone/.test(e.id)) return false; // goes with the phone number
    if (e.type === 'file') for (let p = e.parentElement; p; p = p.parentElement) if (/^BA-/.test(p.tagName)) { if (p.querySelector('input[type=file]') !== e) return false; } // a video recorder has several, for one question
    if (e.type === 'checkbox' && [...(e.parentElement?.querySelectorAll(':scope > button') || [])].some(yes)) return false; // the hidden half of a Yes/No pair
    if (part(e) || search(e)) return shown(part(e) || search(e)) && !cut(part(e) || search(e));
    if (/^(file|radio|checkbox)$/.test(e.type) || isMenu(e)) return shown(e) || !!e.parentElement && shown(e.parentElement) && e.type !== 'text';
    const r = e.getBoundingClientRect(); return shown(e) && r.width > 8 && r.height > 8 && e.checkVisibility({ opacityProperty: true }) && !cut(e); // people can't see it: a trap for robots
  }
  const isMenu = e => e.matches('.location-input') || e.getAttribute('role') === 'combobox' || e.getAttribute('aria-haspopup') === 'listbox' || e.getAttribute('aria-autocomplete') === 'list';
  function kindOf(e) {
    if (part(e)) return 'date'; if (search(e)) return 'menu';
    if (e.tagName === 'SELECT') return 'select'; if (isMenu(e)) return 'menu'; if (e.tagName === 'TEXTAREA' || e.isContentEditable) return 'long';
    if (e.type === 'date' || e.type === 'month' || /^(mm|dd|yyyy)\s*[/.\- ]/i.test(e.placeholder) || /^(pick|select) (a )?date/i.test(e.placeholder)) return 'date'; return { file: 'file', radio: 'radio', checkbox: 'checks', tel: 'tel' }[e.type] || 'text';
  }
  const byId = (e, ids) => clean((ids || '').split(/\s+/).map(i => i && e.getRootNode().getElementById?.(i)).filter(x => x && !x.contains(e)).map(words).join(' '));
  const own = e => words(e.labels?.[0]) || byId(e, e.getAttribute('aria-labelledby')) || clean(e.getAttribute('aria-label')) || (/^(radio|checkbox)$/.test(e.type) ? words(e.nextElementSibling) || clean(e.nextSibling?.textContent) || (e.value === 'on' ? '' : clean(e.value)) : '');
  function boxOf(els, controls) { // the largest part of the page that holds only this question
    let b = els[0]; for (let i = 0; i < 7; i++) { const p = up(b); if (!p || /^(FORM|BODY|MAIN|SECTION)$/.test(p.tagName) || controls.some(c => !els.includes(c) && p.contains(c))) break; b = p; if (els.every(e => b.contains(e)) && b.matches('fieldset,[data-field-path],.application-question,[role=group][aria-labelledby],[data-automation-id^="formField-"]')) break; } return b;
  }
  function before(els, box) { // the nearest text in front of it
    for (let n = els[0]; n; n = up(n)) {
      let t = ''; for (let s = n.previousSibling; s && !t; s = s.previousSibling) if (s.nodeType === 3 || s.nodeType === 1 && !/^(SCRIPT|STYLE)$/.test(s.tagName) && !s.querySelector?.(CONTROL) && !s.matches?.(CONTROL)) t = s.nodeType === 3 ? clean(s.textContent) : words(s); else if (s.nodeType === 1) return '';
      if (/\{\{/.test(t)) t = ''; // a template that was never filled in
      if (t) return t.slice(-300); if (n === box || n.contains(box)) return '';
    } return '';
  }
  function question(kind, els, box, first, opts) {
    const e = els[0], group = els.length > 1 || kind === 'yesno', site = SITES.map(([b, t]) => { const x = e.closest(b); return x && [x, x.querySelector(t)]; }).find(x => x?.[1]);
    if (site) { const t = words(site[1]); if (t && first(site[0])) return [t, site[1]]; if (group) { const g = byId(e, e.closest('[role=radiogroup],[role=group]')?.getAttribute('aria-labelledby')); return [`${t}: ${g || opts[0]}`, site[1]]; } }
    const g = e.closest('[role=radiogroup],[role=group],fieldset'), named = g && els.every(x => g.contains(x)) && (g === box || box.contains(g) || g.contains(box) && kind !== 'text') ? byId(e, g.getAttribute('aria-labelledby')) || clean(g.getAttribute('aria-label')) || words(g.querySelector(':scope > legend')) : '';
    if (group) { const t = named || byId(e, e.closest('[aria-labelledby]')?.getAttribute('aria-labelledby')) || before([box === els[0] ? e.parentElement : common(els)], box); return [t || opts[0] || '', g || box]; }
    const bare = s => s.replace(/\s*\b(choose|replace|upload|select|browse|attach) (a |your )?files?$/i, ''), act = /^(attach|upload|choose|browse|select|drop|add|replace)\b/i; let t = own(e); if (kind === 'file' && /\b(cv|resume|résumé|cover letter)\b/i.test(e.getAttribute('aria-label'))) return [clean(e.getAttribute('aria-label')), e.labels?.[0]]; if (kind === 'file') { t = bare(t); if (!t || act.test(t)) t = bare(byId(e, e.getAttribute('aria-labelledby'))) || t; } if (kind === 'file' && (!t || act.test(t))) t = (g && (g === box || box.contains(g)) ? named : '') || before([e], box) || named || t; // a group around several questions says less
    return [t || named || before([e], box) || clean(e.placeholder) || clean((e.name || '').replace(/[_[\]-]+/g, ' ')), e.labels?.[0]];
  }
  const common = els => { let b = els[0]; while (b && !els.every(e => b.contains(e))) b = up(b); return b; };
  const choices = e => [...e.options].filter((o, i) => !o.disabled && o.value !== '' && !(i === 0 && (PLACEHOLDER.test(clean(o.text)) || !clean(o.text))));
  function all() {
    const C = [...new Set(all$(CONTROL))].filter(usable), taken = new Set(), out = [], seen = {}, firsts = new Map();
    const pairs = new Map(); for (const b of all$('button')) if (yes(b) && !b.disabled && shown(b)) pairs.set(b.parentElement, [...(pairs.get(b.parentElement) || []), b]);
    const items = [...C.map(e => [e]), ...[...pairs.values()].filter(p => p.length === 2)]; const every = items.flat();
    const top = e => { while (e.getRootNode().host) e = e.getRootNode().host; return e; }, place = (a, b) => { let x = top(a[0]), y = top(b[0]); if (x === y) { x = a[0]; y = b[0]; } return x === y ? 0 : x.compareDocumentPosition(y) & 4 ? -1 : 1; }; items.sort(place);
    for (const it of items) {
      const e = it[0]; if (taken.has(e)) continue; let kind = it.length === 2 ? 'yesno' : kindOf(e), els = it;
      if (part(e)) els = C.filter(x => part(x) === part(e)); if (kind === 'radio') { const g = e.name ? null : e.closest('[role=radiogroup],fieldset,ul'); els = C.filter(x => x.type === 'radio' && (e.name ? x.name === e.name && x.form === e.form && (!wd(e) || field(x) === field(e)) : x === e || g?.contains(x))); }
      if (kind === 'checks') {
        const g = e.closest('fieldset,[data-automation-id^="formField-"],[role=group],[data-field-path],.application-question'), inside = g ? C.filter(x => g.contains(x)) : []; const same = e.name && !wd(e) ? C.filter(x => x.type === 'checkbox' && x.name === e.name && x.form === e.form) : []; // Workday gives the box of every job the same name
        els = inside.length > 1 && inside.every(x => x.type === 'checkbox') ? inside : same.length > 1 ? same : [e]; if (els.length === 1) kind = 'check';
      }
      els.forEach(x => taken.add(x)); const box = boxOf(els, every), opts = kind === 'select' ? choices(e).map(o => clean(o.text)) : kind === 'yesno' ? els.map(words) : /^(radio|checks)$/.test(kind) ? els.map(own) : null;
      const [said, from] = question(kind, els, box, b => { if (!firsts.has(b)) firsts.set(b, e); return firsts.get(b) === e; }, opts || []);
      const label = said.replace(/^Required\.\s+|\s+Required$/, ''), half = /^(first|last)$/i.exec(label)?.[0].toLowerCase(), whole = half && new RegExp(half + '.?name', 'i').test(e.name + ' ' + e.id) ? half + ' name' : ''; // "First" and "Last" under one "Name"
      const raw = (from?.innerText || '') + (kind === 'check' ? '' : e.labels?.[0]?.innerText || ''), required = label !== said || els.some(x => x.required || x.getAttribute('aria-required') === 'true') || /[*✱]|\(required\)/i.test(raw) || /required/i.test(String(from?.className)) && !/not.?required/i.test(from.className);
      const k = [kind, e.name || (kind === 'file' ? '' : e.id), label].join('|'), n = seen[k] = (seen[k] || 0) + 1; out.push({ key: k + '|' + n, kind, label, as: whole || KNOWN[e.name] || KNOWN[wd(e)] || (kind === 'file' && wd(e) && words(document.getElementById(e.closest('[role=group][aria-labelledby$="-section"]')?.getAttribute('aria-labelledby')))) || '', options: opts, required, els, box });
    }
    return out;
  }
  const live = f => f.els[0].isConnected ? f : all().find(x => x.key === f.key) || null; // the page may have drawn it again
  const pressed = b => /^(true|on|checked)$/.test(b.getAttribute('aria-pressed') || b.getAttribute('aria-checked') || b.dataset.state || '') || /(^|[\s_-])(active|selected)([\s_-]|$)/i.test(b.className);
  const named = box => [...box.querySelectorAll('*')].filter(x => !x.children.length && !/^(SCRIPT|STYLE)$/.test(x.tagName)).map(words).find(t => FILE.test(t)) || '';
  function read(f) {
    const was = f; f = live(f); if (!f) return was.kind === 'file' && was.box.isConnected ? named(was.box) : ''; const e = f.els[0];
    if (part(e)) return f.els.map(x => clean(x.value)).filter(Boolean).join('/'); if (search(e)) return [...search(e).querySelectorAll('[data-automation-id=selectedItem]')].map(x => words(x.querySelector('[data-automation-id=promptOption]') || x)).filter(Boolean).join(', ');
    if (f.kind === 'radio' || f.kind === 'checks') return f.els.map((x, i) => x.checked && f.options[i]).filter(Boolean).join(', ');
    if (f.kind === 'check') return e.checked ? 'Yes' : ''; if (f.kind === 'yesno') return f.els.filter(pressed).map(words).join(', ');
    if (f.kind === 'select') { const o = e.selectedOptions[0]; return o && choices(e).includes(o) ? clean(o.text) : ''; }
    if (f.kind === 'file') return e.files?.[0]?.name || named(f.box);
    if (f.kind === 'menu' && e.matches('.location-input')) return f.box.querySelector('#selected-location')?.value ? clean(e.value) : ''; // Lever: only a chosen place counts
    if (f.kind === 'menu') { const v = [...f.box.querySelectorAll('[class*=single-value i],[class*=singleValue i],[class*=multi-value i],[class*=multiValue i]')].filter((x, _, L) => !L.some(y => y !== x && y.contains(x))).map(words).filter(Boolean); if (v.length) return v.join(', '); if (e.tagName !== 'INPUT') { const t = words(e); return PLACEHOLDER.test(t) ? '' : t; } }
    if (e.type === 'tel' && /^\+\d{0,4}$/.test(clean(e.value))) return ''; // only a country code
    return clean(e.isContentEditable ? e.innerText : e.value);
  }
  const SECRET = /social security|\bssn\b|\bsin\b number|national (id|insurance)|tax(payer)? id|passport|driver'?s? licen[sc]e (number|no|#)|\bbank (account|details|name)|routing n|account number|\biban\b|credit card|debit card|card number|\bcvv\b|password|passcode|(verification|security|one.time) code|captcha/;
  const LEGAL = /signature|\bsign (here|your|below)|\be-?sign|\bconsent|arbitrat|\bi (agree|accept|certify|acknowledge|attest|understand|confirm|have read)|do you (agree|accept|acknowledge|certify|consent)|(agree|agreement) to|terms (and|of|&)|privacy (policy|notice|statement)|\backnowledg|\battest|\bcertify/;
  function never(f) { // left to the person, always
    const e = f.els[0], t = norm(f.label); if (e.type === 'password' || /^selfIdentified/.test(e.id) && /^(text|date)$/.test(f.kind) || /^cc-|one-time-code|password/.test(e.getAttribute('autocomplete') || '')) return true;
    return LEGAL.test(t) || f.kind !== 'radio' && f.kind !== 'yesno' && f.kind !== 'file' && SECRET.test(t);
  }
  return { isText: e => /^(text|email|tel|url|search|password|number)$/.test(e.type), part, search, all, all$, read, live, never, clean, norm, words, shown, choices, pressed, up };
})();
