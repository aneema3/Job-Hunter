// Light, dark, or the same as the computer. Runs before the page is drawn, so it never flashes.
(() => { let t; try { t = localStorage.getItem('theme'); } catch { /* storage is off */ } if (t === 'light' || t === 'dark') document.documentElement.style.colorScheme = t; })();
// A page that could not load a piece of itself, or shows nothing after a while, opens again by itself. At most five times in a row.
(() => {
  const KEY = 'again', count = n => { try { if (n != null) sessionStorage.setItem(KEY, n); return +sessionStorage.getItem(KEY) || 0; } catch { return 5; } }; let going = false;
  const empty = () => !!document.querySelector('script[type=module]') && !document.querySelector('.strip,.foot,#page>*');
  const again = async () => {
    if (going || count() >= 5) return; going = true; count(count() + 1);
    for (;;) { await new Promise(r => setTimeout(r, 700)); try { if ((await fetch('/ping')).ok) return location.reload(); } catch { /* Job Hunter is restarting */ } }
  };
  addEventListener('error', e => { if (e.target instanceof HTMLScriptElement || e.target instanceof HTMLLinkElement || empty()) again(); }, true);
  addEventListener('unhandledrejection', () => { if (empty()) again(); });
  setTimeout(() => { if (empty()) again(); else count(0); }, 15000);
})();
