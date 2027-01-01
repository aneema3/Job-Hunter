// Draft with AI. Every question that takes a person's own words gets this button; see docs/PARTS.md.
import { call, el } from '/web/api.js';
import { icon } from '/web/look.js';
export const GAP = /\[[^[\]]{2,90}\?\]/; // a part only the person can fill, such as [about how many people?]
const SAY = 'Fill in the [brackets]. Pick only what’s true.';
/** box: where the answer is typed. about(): which question it is, for tailor/draft. -> { bar: the button and what it says, reset(): for the next question } */
export function drafter(box, about) {
  const bar = el('div', 'drafter'), b = el('button', 'btn small'), name = el('span', '', 'Draft with AI'), say = el('span', 'mute'), pick = el('div', 'chips'); let mine = null, turn = 0, likely = []; b.type = 'button'; b.append(icon('spark'), name); say.setAttribute('role', 'status'); bar.append(b, say, pick); pick.setAttribute('role', 'group'); pick.hidden = true;
  const idle = () => { b.disabled = false; b.removeAttribute('aria-busy'); name.textContent = mine === null ? 'Draft with AI' : 'Draft again'; }, tell = (t, bad) => { say.className = bad ? 'bad' : 'mute'; say.textContent = t; };
  const mark = () => { const g = box.value.match(GAP); if (g) { box.focus(); box.setSelectionRange(g.index, g.index + g[0].length); } return g; }, type = t => { box.focus(); if (!document.execCommand('insertText', false, t)) box.setRangeText(t, box.selectionStart, box.selectionEnd, 'end'); }; // typed in like this, undo works
  const next = () => { // likely answers for the first gap that is left
    const g = box.value.match(GAP)?.[0], o = likely.find(x => x.gap === g); pick.hidden = !o; pick.replaceChildren(); if (!o) return; pick.setAttribute('aria-label', g.slice(1, -1));
    for (const t of o.list) { const c = el('button', 'chip', t); c.type = 'button'; c.onclick = () => { if (!mark()) return; type(t); next(); mark(); tell(GAP.test(box.value) ? SAY : 'Check it before you save.'); }; pick.append(c); }
  }; box.addEventListener('input', next);
  b.onclick = async () => {
    const was = box.value, now = ++turn; b.disabled = true; b.setAttribute('aria-busy', 'true'); name.textContent = 'Writing…'; tell('');
    try {
      const d = await call('tailor/draft', { ...about(), text: was === mine ? '' : was.trim() }); if (now !== turn || !box.isConnected) return; // another question is open by now
      if (box.value !== was) return tell('You kept typing, so the draft wasn’t used.');
      likely = d.options; box.focus(); box.select(); type(d.text); mine = box.value; next(); mark(); tell(d.gaps ? SAY : 'Check it before you save.');
    } catch (x) { if (now === turn) tell(x.message || 'That didn’t work. Try again.', true); } finally { if (now === turn) idle(); }
  };
  return { bar, reset() { turn++; mine = null; likely = []; next(); tell(''); idle(); } };
}
