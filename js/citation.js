(() => {
  const root = document.getElementById('citation');
  const bib = document.getElementById('cite-bib');
  const copyBtn = root.querySelector('#cite-copy');
  const download = root.querySelector('#cite-save');
  const status = root.querySelector('[role=status]');
  let version = 0;

  const text = bib.textContent.trim();
  download.download = 'WorldMirror3.bib';
  download.href = 'data:text/plain;charset=utf-8,' + encodeURIComponent(text + '\n');

  copyBtn.onclick = async () => {
    const cur = ++version;
    try {
      await navigator.clipboard.writeText(text);
    } catch {
      if (cur !== version) return;
      const range = document.createRange();
      range.selectNodeContents(bib);
      const sel = window.getSelection();
      sel.removeAllRanges();
      sel.addRange(range);
      let ok = false;
      try { ok = document.execCommand('copy'); } catch {}
      if (!ok) { status.textContent = 'Text selected — press Ctrl+C / ⌘C to copy.'; return; }
      sel.removeAllRanges();
    }
    if (cur !== version) return;
    status.textContent = 'Copied to clipboard';
    setTimeout(() => { if (cur === version) status.textContent = 'BibTeX'; }, 2000);
  };
})();
