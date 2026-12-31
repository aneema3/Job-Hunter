// Pages the extension never works on. Job Hunter checks the same list (sites.py).
export function refused(url) { // -> why not, or null
  let u; try { u = new URL(typeof url === 'string' && url.length <= 8000 ? url : ''); } catch { return 'The extension can’t work on this page.'; }
  const h = u.hostname.replace(/\.$/, ''); if (/(^|\.)(linkedin\.com|lnkd\.in)$/.test(h)) return 'Job Hunter never works on LinkedIn.'; if (/(^|\.)indeed\.(com|jobs|[a-z]{2}|com?\.[a-z]{2})$/.test(h)) return 'Job Hunter never works on Indeed.';
  if (h === 'localhost' || h === '127.0.0.1' || !/^https?:$/.test(u.protocol)) return 'The extension can’t work on this page.'; return u.protocol === 'https:' ? null : 'This page isn’t secure, so your details stay here.';
}
