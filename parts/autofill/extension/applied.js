// Notices that an application was really sent: the person pressed Submit, the form is gone, and the site says so. Never from the click alone.
const Applied = (() => {
  const YES = [/^(.{1,40}, |congratulations,? )?(thank you|thanks)( so much| very much)? for (applying|your application|submitting your application|your interest and application)( (to|for|at) .{1,120}|, .{1,40})?$/, /^(congratulations,? )?(your|the) application( (for|to) .{1,90}?)? (has been|was|is|has) (now )?(successfully )?(been )?(submitted|received|sent|complete)( successfully)?( to .{1,60})?$/, /^application (successfully )?(submitted|received|sent)( successfully)?$/, /^(we('ve| have)|.{2,60} has) (successfully )?received your application( (for|to) .{1,90})?( successfully)?$/, /^(congratulations,? )?you('ve| have) (successfully )?applied( (for|to) .{1,90})?$/],
    NO = /\b(once|when|if|before|after|until|unless|already|not|cannot|can't|couldn't|wasn't|hasn't|unable|error|failed|incomplete|draft|please)\b/, LOST = /\b(application|form)\b.{0,40}\b(not|n't|never)( yet)?( been| be)?( \w+)? (submitted|sent|received|saved)\b|something went wrong|\btry again\b|no longer (open|available|accepting)|\b(could not|couldn't|cannot|can't|unable to) (process|submit|send|save|upload|receive)\b/;
  const lines = t => t.toLowerCase().replace(/[’‘`]/g, "'").split(/\n+|(?<=[.!?…])\s+/).map(s => s.replace(/\s+/g, ' ').trim()).filter(s => s && !s.endsWith('?'));
  const told = t => { const L = lines(t); return L.some(s => { const x = s.replace(/[.!…]+$/, ''); return !NO.test(x) && YES.some(r => r.test(x)); }) && !L.some(s => LOST.test(s)); };
  const route = u => /(^|\.)greenhouse\.io$/.test(u.hostname) && /\/confirmation\/?$/.test(u.pathname) || /^jobs(\.eu)?\.lever\.co$/.test(u.hostname) && /\/thanks\/?$/.test(u.pathname);
  const number = u => { const m = /\/jobs\/(\d+)|\/([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})|\/j\/([0-9a-f]{8,})|\/o\/([^/]+)|\/job\/.*_([^/_]+)/i.exec(u.pathname); return (m?.slice(1).find(Boolean) || u.searchParams.get('token') || u.searchParams.get('gh_jid') || '').toLowerCase(); };
  const other = (a, b) => { const x = number(new URL(a)), y = number(new URL(b)); return !!x && !!y && x !== y; }; // the addresses name two different jobs
  if (globalThis.JH_TEST) return { told, route, other };
  // info: what Job Hunter knows about this job; mine: it was sent on this very page; via: this job is the one sent in this tab
  const S = { info: null, mine: false, waiting: false, undone: false, problem: '', job: null };
  const shadow = e => { try { return chrome.dom.openOrClosedShadowRoot(e); } catch { return null; } }, mine = () => typeof Panel !== 'undefined' && Panel.root;
  const parts = () => [document.body, ...[...document.querySelectorAll('*')].map(shadow).filter(r => r && r !== mine()).flatMap(r => [...r.children])].filter(e => e instanceof HTMLElement && !/^(STYLE|SCRIPT)$/.test(e.tagName)), words = P => P.map(e => (e.innerText || '').slice(0, 40000)).join('\n');
  const seen = e => { if (!told(e.innerText || '')) return false; const K = [...e.children].filter(k => told(k.innerText || '')); return K.length ? K.some(seen) : e.checkVisibility({ opacityProperty: true, visibilityProperty: true }); }; // it can really be read
  const more = P => P.some(p => [...p.querySelectorAll('button, input, [role=button]')].some(b => (b.tagName !== 'INPUT' || /^(submit|button)$/.test(b.type)) && b.checkVisibility() && /^(submit|send|finish)\b(?!.*\b(another|more|feedback|resume)\b)/i.test((b.innerText || b.value || '').trim()))); // a last step that still has to be sent
  const confirmed = () => { const P = parts(); return told(words(P)) && P.some(seen) && !more(P); };
 let tried = false, saved = false, before = false, via = false, busy = false, looked = null, again = 0, at = '', touched = 0;
  async function set(yes, how) {
    if (busy) return; busy = true; S.problem = '';
    try { const a = await Run.ask({ ask: 'applied', set: yes, how, via, known: S.job }); S.info = a.applied; S.waiting = !!a.waiting; S.undone = !yes; if (!yes) { S.mine = false; saved = true; } else if (S.info) S.mine = true; } catch (e) { S.problem = e.message; if (how === 'site') saved = false; } finally { busy = false; }
  }
  function trying(last = false) { // the person sends the form; whether it arrives is another question. last: a button that says so, on a step without questions, such as Workday's Review
    const v = Run.view(), job = v?.job && v.items.some(i => !i.gone) ? v.job : last && looked && S.job?.id === looked ? S.job : null; if (!job) return; before = confirmed(); tried = true; at = location.href; saved = false; Run.ask({ ask: 'sent', known: job }).then(() => { via = true; S.job = job; }, () => { tried = false; });
  }
  addEventListener('keydown', e => { if (e.isTrusted && e.key === 'Enter') touched = Date.now(); }, true);
  addEventListener('submit', e => { if (e.isTrusted && Date.now() - touched < 1000) trying(); }, true); // sent with Enter; a page can also send its form by itself
  addEventListener('click', e => { if (!e.isTrusted) return; const b = e.composedPath().find(x => x instanceof Element && x.matches('button, input, [role=button], a') && (x.tagName !== 'INPUT' || /^(submit|image|button)$/.test(x.type))); const t = b && (Fields.words(b) || b.value || ''); if (b && b.type !== 'reset' && (/^(submit|image)$/.test(b.type) || /\b(submit|apply|send|finish|complete)\b/i.test(t))) trying(/^(submit|send)\b/i.test(t.trim())); }, true);
  async function tick() {
    const v = Run.view(), there = !!v?.items.some(i => !i.gone);
    if (tried && !saved && !busy && via && !there && !other(at, location.href) && (route(new URL(location.href)) || !before && confirmed())) { saved = true; return set(true, 'site'); }
    if (S.waiting && Date.now() - again > 15000) { again = Date.now(); const a = await Run.ask({ ask: 'applied', via, known: S.job }).catch(() => null); if (a) { S.info = a.applied || S.info; S.waiting = !!a.waiting; } } // Job Hunter was closed
    if (there && v.job && v.stage !== 'problem' && looked !== v.job.id) { looked = v.job.id; if (!tried || S.job && S.job.id !== v.job.id) { tried = false; Object.assign(S, { info: null, mine: false, waiting: false, undone: false, problem: '', job: v.job }); via = false; } const a = await Run.ask({ ask: 'applied' }).catch(() => null); if (a && looked === v.job.id && !S.mine) S.info = a.applied; }
    else if (there && v.job && looked === v.job.id && S.job?.id !== v.job.id) { S.job = v.job; }
  }
  Run.ask({ ask: 'tried' }).then(a => { if (a.job) { tried = via = true; S.job = a.job; at = a.url; } }).catch(() => {}); // the site may have opened a new page for its confirmation
  const clock = setInterval(() => { if (!chrome.runtime?.id) return clearInterval(clock); tick().catch(() => {}); }, 600);
  return { state: () => ({ ...S }), set, told, route };
})();
