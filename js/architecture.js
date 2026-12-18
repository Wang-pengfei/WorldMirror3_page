(() => {
  // 24-Block Interactive Stage Schedule (7R + 10G + 7S)
  const SCHEDULE = Array.from({ length: 24 }, (_, l) => {
    if (l <= 9) {
      return [1, 4, 7].includes(l)
        ? { l, type: 'G', stage: 'Early (ℓ=0–9)', label: 'Interleaved Global', desc: 'Periodically synchronizes patch features with view-level special tokens.' }
        : { l, type: 'R', stage: 'Early (ℓ=0–9)', label: 'Register Attention', desc: 'Cross-frame attention over M=19 special tokens (O(N²M²)); patches bypass.' };
    }
    if (l <= 16) {
      return {
        l, type: 'G', stage: 'Intermediate (ℓ=10–16)',
        label: l === 16 ? 'Global + L16 Geometry Probe' : 'Dense Global Attention',
        desc: l === 16
          ? 'Establishes global 3D layout; shared camera head & MLP depth probe lift patches to 3D for Hilbert routing.'
          : 'All-to-all cross-view attention (O(N²P²)) where patch correspondences emerge sharply.',
        route: l === 16,
      };
    }
    const axis = (l % 2 === 1) ? '(x, y, z)' : '(y, x, z)';
    const win = l <= 20 ? 4096 : 2048;
    return {
      l, type: 'S', stage: 'Deep (ℓ=17–23)',
      label: l === 20 ? `3D Sparse (W=${win}) + L20 Refresh` : `3D Sparse Attention (W=${win})`,
      desc: l === 20
        ? `Coupled 3D window attention (${axis} Hilbert). Refreshes 3D geometry before annealing to W=2048.`
        : `Coupled 3D window attention along ${axis} Hilbert curve with global special-token bridging (linear in N).`,
      route: l === 20,
    };
  });

  const grid = document.getElementById('ar-block-grid');
  const statusEl = document.getElementById('ar-block-status');
  const descEl = document.getElementById('ar-block-desc');

  function selectBlock(l) {
    const b = SCHEDULE[l];
    [...grid.children].forEach((btn, idx) => btn.classList.toggle('selected', idx === l));
    statusEl.textContent = `Layer ℓ=${l} · ${b.label}`;
    descEl.textContent = `${b.stage}: ${b.desc}`;
  }

  SCHEDULE.forEach(b => {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = `bcell ${b.type}${b.route ? ' route' : ''}`;
    btn.textContent = b.type;
    btn.title = `Layer ${b.l}: ${b.label}`;
    btn.setAttribute('aria-label', `Layer ${b.l}: ${b.label}`);
    btn.onpointerenter = () => selectBlock(b.l);
    btn.onclick = () => selectBlock(b.l);
    grid.appendChild(btn);
  });
  selectBlock(16);

  // Optional Camera Prior Configurator (Table 4 — SpatialBench Medium)
  const PRIORS = {
    none: { intr: false, extr: false, absrel: '0.062', dAbs: '',       d125: '0.947', dD125: '',       overall: '0.067', dOv: '',       fscore: '0.728', dF1: '',       note: 'Uncalibrated inference: absent prior slots receive learned null tokens yet still outperform all calibrated baselines.' },
    intr: { intr: true,  extr: false, absrel: '0.059', dAbs: '−0.003', d125: '0.949', dD125: '+0.002', overall: '0.067', dOv: '0.000',  fscore: '0.740', dF1: '+0.012', note: 'Known intrinsics resolve focal-length ambiguity and sharpen metric depth across views.' },
    extr: { intr: false, extr: true,  absrel: '0.061', dAbs: '−0.001', d125: '0.949', dD125: '+0.002', overall: '0.063', dOv: '−0.004', fscore: '0.744', dF1: '+0.016', note: 'Known extrinsics anchor multi-view alignment and improve 3D surface accuracy (Acc. 0.059).' },
    both: { intr: true,  extr: true,  absrel: '0.057', dAbs: '−0.005', d125: '0.952', dD125: '+0.005', overall: '0.062', dOv: '−0.005', fscore: '0.760', dF1: '+0.032', note: 'Combining intrinsics & extrinsics priors achieves the strongest accuracy across every metric.' },
  };

  const priorBtns = [...document.querySelectorAll('#ar-prior-pills button')];
  const tokIntr = document.getElementById('tok-intr');
  const tokExtr = document.getElementById('tok-extr');
  const pmAbs = document.getElementById('pm-absrel');
  const pmD125 = document.getElementById('pm-d125');
  const pmOv = document.getElementById('pm-overall');
  const pmF1 = document.getElementById('pm-fscore');
  const pmAbsD = document.getElementById('pm-absrel-d');
  const pmD125D = document.getElementById('pm-d125-d');
  const pmOvD = document.getElementById('pm-overall-d');
  const pmF1D = document.getElementById('pm-fscore-d');
  const priorNote = document.getElementById('ar-prior-note');

  function setPrior(key) {
    const p = PRIORS[key];
    priorBtns.forEach(b => b.setAttribute('aria-pressed', String(b.dataset.prior === key)));
    tokIntr.className = 'tok-chip' + (p.intr ? '' : ' null');
    tokIntr.textContent = p.intr ? 'Intr. ✓' : 'Intr. (null)';
    tokExtr.className = 'tok-chip' + (p.extr ? '' : ' null');
    tokExtr.textContent = p.extr ? 'Extr. ✓' : 'Extr. (null)';
    pmAbs.textContent = p.absrel;
    pmD125.textContent = p.d125;
    pmOv.textContent = p.overall;
    pmF1.textContent = p.fscore;
    pmAbsD.textContent = p.dAbs || 'baseline';
    pmAbsD.style.color = p.dAbs ? 'var(--sparse)' : 'var(--secondary)';
    pmD125D.textContent = p.dD125 || 'baseline';
    pmD125D.style.color = p.dD125 ? 'var(--sparse)' : 'var(--secondary)';
    pmOvD.textContent = p.dOv || 'baseline';
    pmOvD.style.color = p.dOv && p.dOv !== '0.000' ? 'var(--sparse)' : 'var(--secondary)';
    pmF1D.textContent = p.dF1 || 'baseline';
    pmF1D.style.color = p.dF1 ? 'var(--sparse)' : 'var(--secondary)';
    priorNote.textContent = p.note;
  }
  priorBtns.forEach(b => { b.onclick = () => setPrior(b.dataset.prior); });
  setPrior('none');

  // Wire clickable pipeline SVG nodes to open matching Dark Lab tabs smoothly
  document.querySelectorAll('[data-jump-tab]').forEach(link => {
    link.addEventListener('click', () => {
      const tabBtn = document.getElementById(link.dataset.jumpTab);
      if (tabBtn) tabBtn.click();
    });
  });
})();
