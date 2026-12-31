// Light, dark, or the same as the computer. Runs before the page is drawn, so it never flashes.
(() => { let t; try { t = localStorage.getItem('theme'); } catch { /* storage is off */ } if (t === 'light' || t === 'dark') document.documentElement.style.colorScheme = t; })();
