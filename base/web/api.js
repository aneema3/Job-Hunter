// Shared by every page: asks this computer's Job Hunter, and makes page elements.
const token = document.querySelector('meta[name=token]').content;
export async function call(path, body) {
  const r = await fetch('/api/' + path, { method: body ? 'POST' : 'GET', headers: { 'X-Job-Hunter': token, 'Content-Type': 'application/json' }, body: body && JSON.stringify(body) });
  const j = await r.json(); if (r.status === 403) { location.reload(); throw new Error('Reloading'); } if (!r.ok) throw new Error(j.error); return j;
}
export const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
