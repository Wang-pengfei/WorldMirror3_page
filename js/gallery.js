(() => {
  const gallery = document.getElementById('gallery');
  const pairs = gallery ? [...gallery.querySelectorAll('.gpair')] : [];
  const scenes = gallery ? [...gallery.querySelectorAll('.gview')] : [];
  const viewer = document.getElementById('scene-viewer');
  const image = document.getElementById('scene-image');
  const counter = (i, n) => [i + 1, n].map(x => String(x).padStart(2, '0')).join(' / ');

  if (gallery && pairs.length && viewer && image) {
    let page = 0;
    let current = 0;
    let origin = null;

    function setPair(i) {
      page = (i + pairs.length) % pairs.length;
      pairs.forEach((pair, j) => { pair.hidden = page !== j; });
      gallery.querySelector('.gpager span').textContent = counter(page, pairs.length);
    }

    function show(i) {
      current = (i + scenes.length) % scenes.length;
      const scene = scenes[current];
      const caption = scene.nextElementSibling;
      image.src = scene.href;
      image.alt = scene.querySelector('img').alt;
      viewer.querySelector('#scene-title').textContent = caption.firstChild.textContent.trim();
      viewer.querySelector('#scene-count').textContent = caption.querySelector('small').textContent;
      viewer.querySelector('#scene-original').href = scene.href;
      viewer.querySelector('.gpager span').textContent = counter(current, scenes.length);
    }

    for (const [root, move] of [[gallery, d => setPair(page + d)], [viewer, d => show(current + d)]]) {
      root.querySelectorAll('.gpager button').forEach((btn, idx) => {
        btn.onclick = () => move(idx ? 1 : -1);
      });
      root.addEventListener('keydown', e => {
        if (e.altKey || e.metaKey || e.ctrlKey) return;
        if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
          e.preventDefault();
          move(e.key === 'ArrowRight' ? 1 : -1);
        }
      });
    }

    scenes.forEach((link, idx) => {
      link.onclick = e => {
        if (!viewer.showModal || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
        e.preventDefault();
        origin = link;
        show(idx);
        viewer.showModal();
      };
    });

    viewer.querySelector('.close-view').onclick = () => viewer.close();
    viewer.onclose = () => origin?.focus({ preventScroll: true });
    viewer.onclick = e => { if (e.target === viewer) viewer.close(); };

    // Touch swipe navigation on gallery pairs and viewer canvas
    function bindSwipe(node, move) {
      let start = null;
      node.addEventListener('touchstart', e => { start = e.touches.length === 1 ? e.touches[0] : null; }, { passive: true });
      node.addEventListener('touchcancel', () => { start = null; });
      node.addEventListener('touchend', e => {
        if (!start || e.touches.length) return;
        const dx = e.changedTouches[0].clientX - start.clientX;
        const dy = e.changedTouches[0].clientY - start.clientY;
        start = null;
        if (Math.abs(dx) > 50 && Math.abs(dx) > 2 * Math.abs(dy)) move(dx < 0 ? 1 : -1);
      }, { passive: true });
    }
    bindSwipe(viewer.querySelector('.scene-canvas'), d => show(current + d));
    pairs.forEach(pair => bindSwipe(pair, d => setPair(page + d)));
  }

  // Reusable Figure Lightbox for Architecture / Probing paper figures
  const figViewer = document.getElementById('fig-viewer');
  const figImage = document.getElementById('fig-image');
  const figTitle = document.getElementById('fig-title');
  const figSub = document.getElementById('fig-sub');
  const figOrig = document.getElementById('fig-original');
  document.querySelectorAll('[data-fig-src]').forEach(el => {
    el.addEventListener('click', e => {
      if (!figViewer.showModal || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      e.preventDefault();
      figImage.src = el.dataset.figSrc;
      figImage.alt = el.dataset.figTitle || 'Figure';
      figTitle.textContent = el.dataset.figTitle || '';
      figSub.textContent = el.dataset.figSub || '';
      figOrig.href = el.dataset.figSrc;
      figViewer.showModal();
    });
  });
  figViewer.querySelector('.close-view').onclick = () => figViewer.close();
  figViewer.onclick = e => { if (e.target === figViewer) figViewer.close(); };
})();
