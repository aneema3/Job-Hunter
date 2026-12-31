// How an application page asks the extension's own worker. The worker may still be starting, or may just have been replaced by a newer version.
const say = async m => {
  const gone = () => { // this page still has the old version, which can't talk any more
    if (performance.now() < 20000 && !navigator.userActivation?.hasBeenActive) location.reload(); // new, and nobody has touched it
    throw Object.assign(new Error('The extension was updated. Refresh this page to use it here.'), { kind: 'gone' });
  };
  for (let i = 0; i < 30; i++) {
    if (!chrome.runtime?.id) gone();
    try { return await chrome.runtime.sendMessage(m); } catch { if (!chrome.runtime?.id) gone(); await new Promise(r => setTimeout(r, 300)); }
  }
  throw Object.assign(new Error('The extension isn’t answering. Refresh this page.'), { kind: 'gone' });
};
