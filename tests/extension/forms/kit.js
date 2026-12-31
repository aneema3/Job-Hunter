// Small imitations of how real application sites build their fields. Everything here is made up.
window.sentForm = 0; window.LOG = [];
document.addEventListener('submit', e => { e.preventDefault(); window.sentForm++; });
// like React: keeps its own value, notices a change only through an input event, and puts its own value back otherwise
function controlled(el, { format = v => v, accept = () => true, once = false } = {}) {
  let state = el.value, skip = once; const d = Object.getOwnPropertyDescriptor(Object.getPrototypeOf(el), 'value'); let tracked = state;
  Object.defineProperty(el, 'value', { configurable: true, get() { return d.get.call(this); }, set(v) { tracked = String(v); d.set.call(this, v); } });
  el.addEventListener('input', () => { const v = d.get.call(el); if (v === tracked) return; tracked = v; if (skip) { skip = false; setTimeout(() => { d.set.call(el, state); tracked = state; }, 20); return; } if (accept(v)) state = format(v); setTimeout(() => { d.set.call(el, state); tracked = state; }, 5); });
  el.addEventListener('change', () => setTimeout(() => d.set.call(el, state), 5)); el.state = () => state; return el;
}
// like react-select: opens on mousedown, options exist only while open, shows the choice as text beside an empty input
function menu(box, options, { search = null, toggle = true, multi = false, slow = 0 } = {}) {
  const id = 'rs' + Math.random().toString(36).slice(2); box.classList.add('select-shell');
  box.innerHTML = `<div class="select__control"><div class="select__value-container"><div class="select__placeholder">Select...</div><div class="select__input-container"><input id="${box.dataset.id}" role="combobox" aria-expanded="false" aria-autocomplete="list" aria-labelledby="${box.dataset.id}-label" ${box.dataset.req ? 'aria-required="true"' : ''}></div></div><div class="select__indicators">${toggle ? '<button type="button" aria-label="Toggle flyout" tabindex="-1">v</button>' : ''}</div></div><input tabindex="-1" aria-hidden="true" required style="position:absolute;opacity:0">`;
  const c = box.querySelector('.select__control'), i = box.querySelector('input'), v = box.querySelector('.select__value-container'); let m = null, chosen = [], n = 0;
  const close = () => { m?.remove(); m = null; i.setAttribute('aria-expanded', 'false'); i.removeAttribute('aria-controls'); };
  const draw = L => { m.innerHTML = ''; if (!L.length) { m.innerHTML = '<div class="select__menu-notice">No options</div>'; return; } L.forEach(t => { const o = document.createElement('div'); o.className = 'select__option'; o.setAttribute('role', 'option'); o.textContent = t; o.addEventListener('click', () => { chosen = multi ? [...chosen, t] : [t]; v.querySelectorAll('.select__placeholder,.select__single-value,.select__multi-value').forEach(x => x.remove()); [...chosen].reverse().forEach(t => { const s = document.createElement('div'); s.className = multi ? 'select__multi-value' : 'select__single-value'; s.textContent = t; v.prepend(s); }); i.value = ''; close(); }); m.append(o); }); };
  const load = async () => { const k = ++n, q = i.value.toLowerCase(); if (search) { m.innerHTML = '<div class="select__menu-notice--loading">Loading...</div>'; await new Promise(r => setTimeout(r, 300)); if (k !== n || !m) return; draw(q ? search(q) : []); } else draw(options.filter(o => o.toLowerCase().includes(q))); };
  const open = () => { if (m) return; m = document.createElement('div'); m.className = 'select__menu'; m.id = id; m.setAttribute('role', 'listbox'); box.append(m); i.setAttribute('aria-expanded', 'true'); i.setAttribute('aria-controls', id); if (slow) setTimeout(() => m && load(), slow); else load(); };
  c.addEventListener('mousedown', e => { if (!e.target.closest('button')) { m ? 0 : open(); } }); box.querySelector('button')?.addEventListener('mouseup', () => m ? close() : open()); i.addEventListener('input', () => { open(); load(); }); i.addEventListener('blur', () => setTimeout(close, 50)); i.addEventListener('keydown', e => { if (e.key === 'Escape') close(); if (e.key === 'ArrowDown') open(); });
  box.chosen = () => chosen;
}
