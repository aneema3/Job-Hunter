// Finds Job Hunter on this computer and talks to it. It is usually at 4747, and moves up to 29 further when another program is there.
const FIRST = 4747, COUNT = 30;
export const valid = p => Number.isInteger(p) && p >= FIRST && p < FIRST + COUNT;
export class Trouble extends Error { constructor(message, kind) { super(message); this.kind = kind; } }
export class Link {
  constructor({ fetch, version, get, set, more = async () => ({}), wait = 1500, slow = 25000 }) { Object.assign(this, { fetch, version, get, set, more, wait, slow, port: null, hello: null, looking: null }); }
  send(port, path, body, ms) { return this.fetch(`http://127.0.0.1:${port}/api/autofill/${path}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body), credentials: 'omit', redirect: 'error', cache: 'no-store', signal: AbortSignal.timeout(ms) }); }
  async greet(port) { // only the version goes out until it has proved to be Job Hunter
    try { const r = await this.send(port, 'hello', { version: this.version, ...await this.more() }, this.wait), a = r.ok && await r.json(); return a && a.app === 'job-hunter' ? { port, a } : null; } catch { return null; }
  }
  async look() {
    const saved = await this.get(); let hit = valid(saved) ? await this.greet(saved) : null;
    if (!hit) hit = (await Promise.all([...Array(COUNT)].map((_, i) => this.greet(FIRST + i)))).find(Boolean);
    if (!hit) throw new Trouble('Job Hunter isn’t running on this computer. Start it, then try again.', 'closed');
    this.port = hit.port; this.hello = hit.a; if (saved !== hit.port) await this.set(hit.port);
  }
  async meet(port) { const hit = await this.greet(port); if (hit) { this.port = port; this.hello = hit.a; await this.set(port); } return !!hit; } // the address is already known
  find() { return this.looking ||= this.look().finally(() => { this.looking = null; }); }
  async ask(path, body, again = true) {
    if (!this.port) await this.find();
    let r, timer; const stuck = new Promise((_, no) => { timer = setTimeout(() => no(new DOMException('', 'TimeoutError')), this.slow); }); stuck.catch(() => {});
    try { r = await Promise.race([this.send(this.port, path, body, this.slow), stuck]); }
    catch (e) {
      if (e?.name === 'TimeoutError') throw new Trouble('Job Hunter took too long to answer. Try again.', 'slow');
      this.port = null; if (again) return this.ask(path, body, false); throw new Trouble('Job Hunter stopped answering. Try again.', 'closed');
    } finally { clearTimeout(timer); }
    if (r.status === 404 && again) { this.port = null; return this.ask(path, body, false); } // another program is there now
    let a = null; try { a = await r.json(); } catch { /* handled below */ }
    if (r.ok && a && typeof a === 'object') return a;
    throw new Trouble(!r.ok && a?.kind && a.error || 'Job Hunter gave an answer that can’t be used. Try again.', !r.ok && a?.kind || 'failed');
  }
}
