// Keeps the extension the same as the one in the Job Hunter folder. It reloads itself once for each new version, then opens the page again.
export class Update {
  constructor(o) { Object.assign(this, o); this.going = false; } // version, get, set, reload, tabs, busy, open
  async begin() { const back = await this.get('back'); if (back == null) return; await this.set({ back: null }); try { await this.open(back); } catch { /* it was closed */ } }
  async stuck() { return await this.get('stuck') === true; }
  async check(current, tab) {
    if (typeof current !== 'string' || !current) return 'fine';
    if (current === this.version) { if (await this.get('tried') || await this.stuck()) await this.set({ tried: null, stuck: null }); return 'fine'; }
    if (tab == null && await this.get('tried') !== current) return 'later'; // a page opened during the restart would get no extension; the one that asks is opened again
    if (this.going) return 'reloading';
    this.going = true; const r = await this.renew(current, tab); if (r !== 'reloading') this.going = false; return r;
  }
  async renew(current, tab) {
    if (await this.get('tried') === current) { await this.set({ stuck: true }); return 'stuck'; } // it was added from another folder
    const others = (await this.tabs()).filter(i => i !== tab), busy = await Promise.all(others.map(i => this.busy(i).catch(() => false)));
    if (busy.some(x => x === true)) return 'later';
    await this.set({ tried: current, back: tab ?? null, stuck: null }); this.reload(); return 'reloading';
  }
}
