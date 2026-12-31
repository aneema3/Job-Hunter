// Reads a PDF's words and links inside this page. Nothing is uploaded anywhere.
export async function readPdf(b64) {
  const lib = await import('/parts/profile/pdf/pdf.min.mjs'); lib.GlobalWorkerOptions.workerSrc = '/parts/profile/pdf/pdf.worker.min.mjs';
  const doc = await lib.getDocument({ data: Uint8Array.from(atob(b64), c => c.charCodeAt(0)), verbosity: 0 }).promise, links = []; let text = '';
  for (let n = 1; n <= Math.min(doc.numPages, 8); n++) {
    const page = await doc.getPage(n), items = (await page.getTextContent()).items.filter(i => i.str); let last = null;
    for (const i of items) {
      const x = i.transform[4], y = i.transform[5], h = Math.abs(i.height) || 10;
      if (last) { const gap = x - last.end; if (Math.abs(y - last.y) > h * .5 || gap < -h * 2) text += '\n'; else if (gap > h * 1.8) text += '\t'; else if (gap > h * .15 && !/\s$/.test(text) && !/^\s/.test(i.str)) text += ' '; }
      if (i.str.trim() || last) { text += i.str; last = { y, end: x + i.width }; }
    }
    text += '\n';
    for (const a of await page.getAnnotations()) if (a.url || a.unsafeUrl) { // the words a link sits on say what it is
      const [x1, y1, x2, y2] = a.rect, t = items.filter(i => i.transform[4] + i.width > x1 + 1 && i.transform[4] < x2 - 1 && i.transform[5] > y1 - 3 && i.transform[5] < y2).map(i => i.str).join('').trim(); links.push({ url: a.url || a.unsafeUrl, text: t.slice(0, 80) });
    }
  }
  return { text: text.replace(/[ \t]+\n/g, '\n').replace(/\n{3,}/g, '\n\n').trim(), links };
}
