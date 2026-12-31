// What is special about Workday: pages that follow each other on one address, repeated entries for work and education, and a few questions of its own.
const Workday = (() => {
  const { read, norm, words, shown, clean } = Fields, own = Object.hasOwn, str = v => typeof v === 'string' ? v.trim() : '', plain = s => norm(s).replace(/[^\p{L}\p{N}]+/gu, ' ').trim(), sleep = ms => new Promise(r => setTimeout(r, ms));
  const on = /(^|\.)myworkdayjobs\.com$/.test(location.hostname), NOW = /^(present|current|now|today)$/i, TITLES = { workExperience: /^(work|professional|employment) (experience|history)$/, education: /^education( history)?$/, webAddress: /^websites?$/ };
  const box = f => f.els[0].closest('[data-automation-id^="formField-"]'), name = f => box(f)?.dataset.automationId.slice(10) || '', entry = f => /^((workExperience|education|webAddress)-[^-]+)--/.exec(f.els[0].id || box(f)?.dataset.fkitId || ''); // which entry a field belongs to; the number in it never changes
  let mine = new Map(); // entry -> what it is filled from
  const isForm = F => F.some(f => box(f) || f.kind === 'file');
  const group = kind => [...document.querySelectorAll('[role=group][aria-labelledby$="-section"]')].find(g => shown(g) && TITLES[kind].test(norm(words(document.getElementById(g.getAttribute('aria-labelledby'))))));
  function entries(kind) { const M = new Map(); for (const f of Fields.all()) { const e = entry(f); if (e?.[2] === kind) M.set(e[1], [...M.get(e[1]) || [], f]); } return M; }
  const list = x => (Array.isArray(x) ? x : []).filter(i => i && typeof i === 'object');
  function items(kind, data) {
    if (kind === 'workExperience') return list(data.work).filter(x => str(x.title) && str(x.org)); if (kind === 'education') return list(data.education).filter(x => str(x.school));
    const linkedin = Fields.all().some(f => name(f) === 'linkedInAccount'); return ['website', 'github', ...(linkedin ? [] : ['linkedin'])].map(k => ({ url: Answers.link(data.contact?.[k]) })).filter((x, i, L) => x.url && L.findIndex(y => y.url === x.url) === i);
  }
  const value = (F, ...names) => { const f = F.find(f => names.includes(name(f))); return f ? plain(read(f)) : ''; };
  const same = (kind, F, x) => kind === 'workExperience' ? value(F, 'jobTitle') === plain(x.title) && value(F, 'companyName') === plain(x.org) : kind === 'education' ? value(F, 'school', 'schoolName') === plain(x.school) : value(F, 'url') === plain(x.url);
  /** Decides which entry gets which job, school or link, and adds entries only to a section that has none filled in. */
  async function prepare(data, stop) {
    for (const kind of Object.keys(TITLES)) {
      const E = entries(kind), used = new Set(mine.values()), rest = items(kind, data).filter(x => ![...used].some(u => JSON.stringify(u) === JSON.stringify(x))); let theirs = [...E.keys()].some(k => mine.has(k)); const blank = [];
      for (const [k, F] of E) { if (mine.has(k)) continue; if (!F.some(f => read(f))) { blank.push(k); continue; } theirs = true; const hit = rest.filter(x => same(kind, F, x)); if (hit.length === 1) { mine.set(k, hit[0]); rest.splice(rest.indexOf(hit[0]), 1); } }
      if (theirs) continue; for (const k of blank) if (rest.length) mine.set(k, rest.shift());
      for (let i = 0; rest.length && i < 10 && !stop(); i++) {
        const g = group(kind), add = g?.querySelector('[data-automation-id=add-button]'), had = entries(kind); if (!add || add.disabled || !shown(add)) break; try { Fill.press(add); } catch { break; }
        let k = null; for (let t = 0; t < 30 && !k; t++) { await sleep(100); k = [...entries(kind).keys()].find(x => !had.has(x)); } if (!k) break; mine.set(k, rest.shift());
      }
    }
  }
  const month = s => { const d = Answers.when(s); return d ? { date: `${d.y}-${String(d.m).padStart(2, '0')}-01`, month: true } : null; }, year = s => { const y = /\b(19|20)\d\d\b/.exec(str(s))?.[0]; return y ? { year: y } : null; }, give = v => str(v) ? { any: [str(v)] } : null;
  function one(f, x, data) { // a field of one entry
    const n = name(f), as = label => Answers.make({ ...data, education: [x] })({ ...f, as: '', label }); switch (n) {
      case 'jobTitle': return give(x.title); case 'companyName': return give(x.org); case 'location': return give(x.place); case 'currentlyWorkHere': return NOW.test(str(x.end)) ? { any: ['Yes'] } : str(x.end) ? { fine: true } : null; // a job that ended: the empty box is the answer
      case 'startDate': return month(x.start); case 'endDate': return NOW.test(str(x.end)) ? null : month(x.end); case 'roleDescription': return give((Array.isArray(x.points) ? x.points : []).filter(p => str(p)).map(p => '• ' + p.trim()).join('\n'));
      case 'school': case 'schoolName': return as('School'); case 'degree': return as('Degree'); case 'fieldOfStudy': return as('Major'); case 'gradeAverage': return as('GPA');
      case 'firstYearAttended': return year(x.start); case 'lastYearAttended': return year(x.end); case 'url': return give(x.url);
    } return null;
  }
  /** -> an answer, null for "leave it", or undefined when it is an ordinary question */
  function answer(f, data) {
    const e = entry(f), n = name(f); if (e) return mine.has(e[1]) ? one(f, mine.get(e[1]), data) : null; if (!data.contact) return undefined; const usa = Answers.usa(data);
    if (n === 'countryPhoneCode') return usa ? { any: ['United States of America (+1)', 'United States (+1)'], search: 'United States' } : null; if (n === 'phoneType' || n === 'extension') return null;
    if (n === 'phoneNumber') { const c = Fields.all().find(x => name(x) === 'countryPhoneCode'), code = c && /\+\s?(\d+)/.exec(read(c))?.[1]; if (usa && code && code !== '1') return null; } // the same digits would be another number
    return undefined;
  }
  return { on, isForm, prepare, answer, reset: () => { mine = new Map(); } };
})();
