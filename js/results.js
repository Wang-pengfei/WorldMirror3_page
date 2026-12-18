(() => {
  const NS = 'http://www.w3.org/2000/svg';
  const el = (tag, attrs = {}, text = null) => {
    const n = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
    if (text !== null) n.textContent = text;
    return n;
  };

  // =========================================================================
  // 1. Visual Comparisons Switcher & Side-by-Side Modal (#visual-comparisons)
  // =========================================================================
  const CMP_MODES = [
    {
      name: 'Indoor Multi-Room',
      cols: [
        { key: 'input', label: 'Input Images' },
        { key: 'da3',   label: 'DA3-Giant' },
        { key: 'omega', label: 'VGGT-Ω' },
        { key: 'ours',  label: 'WorldMirror 3 (Ours)', ours: true },
      ],
      note: 'Uncalibrated multi-room walkthroughs without camera priors.',
      scenes: [
        { id: 'office_274',   title: 'Multi-Room Office Walkthrough',      short: 'Multi-Room Office' },
        { id: 'corridor_030', title: 'Longstream L-Shaped Corridor',       short: 'L-Corridor' },
        { id: 'museum_273',   title: 'Gibbes Art Museum Multi-Room',       short: 'Art Museum' },
        { id: 'villa_279',    title: 'Villa Cancelada Residence',          short: 'Villa Residence' },
      ],
    },
    {
      name: 'Outdoor & 360°',
      cols: [
        { key: 'input', label: 'Input Images' },
        { key: 'da3',   label: 'DA3-Giant' },
        { key: 'omega', label: 'VGGT-Ω' },
        { key: 'ours',  label: 'WorldMirror 3 (Ours)', ours: true },
      ],
      note: 'Uncalibrated outdoor scenes and zero-shot 360° cubemap panoramas.',
      scenes: [
        { id: 'bridge_049', title: 'Solkan Stone Arch Bridge & Gorge',     short: 'Stone Arch Bridge' },
        { id: 'pano_181',   title: 'Zero-Shot 360° Music Hall',            short: '360° Music Hall' },
        { id: 'waymo_254',  title: 'Residential Street',                   short: 'Street' },
      ],
    },
    {
      name: 'Long-Sequence (100f–900f)',
      cols: [
        { key: 'input', label: 'Input Views' },
        { key: 'omega', label: 'VGGT-Ω' },
        { key: 'ours',  label: 'WorldMirror 3 (Ours)', ours: true },
      ],
      note: 'Long-sequence comparisons without camera priors (100f street & 900f multi-room residence).',
      scenes: [
        { id: 'street_100f', title: 'Urban Street Corridor · 100 frames',   short: 'Street · 100f' },
        { id: 'indoor_900f', title: 'Multi-Room Walkthrough · 900 frames',  short: 'Indoor · 900f' },
      ],
    },
  ];

  let cmpMode = 0;
  const cmpIdx = [0, 0, 0];
  const modeBtns = [...document.querySelectorAll('#rmodes button')];
  const selScene = document.getElementById('rchoose');
  const countEl = document.getElementById('rcount');
  const labelsEl = document.getElementById('rlabels');
  const panelsEl = document.getElementById('rpanels');
  const previewsEl = document.getElementById('rpreviews');
  const noteEl = document.getElementById('rnote');

  const rviewer = document.getElementById('rviewer');
  const rheading = document.getElementById('rheading');
  const rpos = document.getElementById('rposition');
  const rbaseline = document.getElementById('rbaseline');
  const rleft = document.getElementById('rleft');
  const rright = document.getElementById('rright');

  const panelPath = (sceneId, key) => `assets/compare/${sceneId}/${key}.webp`;

  function renderComparison() {
    const m = CMP_MODES[cmpMode];
    const i = cmpIdx[cmpMode];
    const sc = m.scenes[i];
    selScene.selectedIndex = i;
    countEl.textContent = `${i + 1} / ${m.scenes.length}`;
    noteEl.textContent = m.note;

    const colsTemplate = `repeat(${m.cols.length}, minmax(0, 1fr))`;
    labelsEl.style.gridTemplateColumns = colsTemplate;
    panelsEl.style.gridTemplateColumns = colsTemplate;

    labelsEl.innerHTML = m.cols.map(c => `<span>${c.ours ? `<strong>${c.label}</strong>` : c.label}</span>`).join('');
    panelsEl.innerHTML = '';
    m.cols.forEach(c => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = `rpanel-btn${c.key === 'input' ? ' is-input' : ''}`;
      btn.title = `Compare WorldMirror 3 vs ${c.label}`;
      btn.innerHTML = `<img loading="lazy" decoding="async" src="${panelPath(sc.id, c.key)}" alt="${c.label} on ${sc.title}">`;
      btn.onclick = () => openPairModal(c.ours ? m.cols[m.cols.length - 2].key : c.key);
      panelsEl.appendChild(btn);
    });

    [...previewsEl.children].forEach((b, j) => b.setAttribute('aria-pressed', String(j === i)));
    if (rviewer.open) refreshPairModal();
  }

  function setCmpMode(mIdx) {
    cmpMode = mIdx;
    modeBtns.forEach((b, j) => b.setAttribute('aria-pressed', String(j === mIdx)));
    const m = CMP_MODES[mIdx];
    selScene.replaceChildren(...m.scenes.map(s => new Option(s.title)));
    previewsEl.innerHTML = '';
    m.scenes.forEach((s, j) => {
      const b = document.createElement('button');
      b.type = 'button';
      b.innerHTML = `<img loading="lazy" src="${panelPath(s.id, 'input')}" alt=""><span>${s.short}</span>`;
      b.onclick = () => { cmpIdx[cmpMode] = j; renderComparison(); };
      previewsEl.appendChild(b);
    });
    renderComparison();
  }

  function stepCmp(d) {
    const n = CMP_MODES[cmpMode].scenes.length;
    cmpIdx[cmpMode] = (cmpIdx[cmpMode] + d + n) % n;
    renderComparison();
  }

  function refreshPairModal() {
    const m = CMP_MODES[cmpMode];
    const i = cmpIdx[cmpMode];
    const sc = m.scenes[i];
    rheading.textContent = `${m.name} · ${sc.title}`;
    rpos.textContent = `${i + 1} / ${m.scenes.length}`;
    rleft.src = panelPath(sc.id, 'ours');
    rleft.alt = `WorldMirror 3 (Ours) on ${sc.title}`;
    rright.src = panelPath(sc.id, rbaseline.value);
    rright.alt = `${rbaseline.selectedOptions[0]?.textContent || ''} on ${sc.title}`;
  }

  function openPairModal(baseKey) {
    const m = CMP_MODES[cmpMode];
    const others = m.cols.filter(c => !c.ours);
    rbaseline.replaceChildren(...others.map(c => new Option(c.label, c.key)));
    rbaseline.value = others.some(c => c.key === baseKey) ? baseKey : others[others.length - 1].key;
    refreshPairModal();
    rviewer.showModal();
  }

  modeBtns.forEach((b, i) => { b.onclick = () => setCmpMode(i); });
  selScene.onchange = e => { cmpIdx[cmpMode] = e.target.selectedIndex; renderComparison(); };
  document.getElementById('rprev').onclick = () => stepCmp(-1);
  document.getElementById('rnext').onclick = () => stepCmp(1);
  document.getElementById('rpair').onclick = () => openPairModal('omega');
  document.getElementById('rback').onclick = () => stepCmp(-1);
  document.getElementById('rforward').onclick = () => stepCmp(1);
  document.getElementById('rclose').onclick = () => rviewer.close();
  rbaseline.onchange = refreshPairModal;
  rviewer.onclick = e => { if (e.target === rviewer) rviewer.close(); };
  rviewer.onkeydown = e => {
    if (e.target === rbaseline || e.altKey || e.metaKey || e.ctrlKey) return;
    if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') { e.preventDefault(); stepCmp(e.key === 'ArrowLeft' ? -1 : 1); }
  };
  setCmpMode(0);

  // =========================================================================
  // 2. Interactive 6-Axis Radar Map (Real SpatialBench & 360° Numbers)
  // =========================================================================
  const RADAR_MODES = {
    medium: {
      subtitle: 'SpatialBench Sparse, Medium & 600f throughput (outward = better: higher accuracy, lower error, faster speed).',
      axes: [
        { label: 'Med. AUC@30°',    sub: '↑ higher',         min: 0.64,  max: 0.83,  higher: true,  fmt: v => v.toFixed(3) },
        { label: 'Med. AbsRel',     sub: '↓ lower (outer)',  min: 0.055, max: 0.135, higher: false, fmt: v => v.toFixed(3) },
        { label: 'Med. ATE',        sub: '↓ lower (outer)',  min: 0.42,  max: 1.25,  higher: false, fmt: v => v.toFixed(3) },
        { label: 'Med. F-Score',    sub: '↑ higher',         min: 0.60,  max: 0.76,  higher: true,  fmt: v => v.toFixed(3) },
        { label: 'Sparse AUC@30°',  sub: '↑ higher',         min: 0.66,  max: 0.84,  higher: true,  fmt: v => v.toFixed(3) },
        { label: '600f Speed',      sub: '↑ faster (fps)',   min: 0.8,   max: 6.5,   higher: true,
          fmt: v => `${v.toFixed(2)} fps <small style="color:var(--secondary);font-weight:450">(${(600 / v).toFixed(0)}s)</small>` },
      ],
      series: [
        { name: 'WorldMirror 3', sub: 'Ours', color: '#1e4e82', dash: 'none',  vals: [0.810, 0.062, 0.517, 0.728, 0.820, 600 / 97.3] },
        { name: 'VGGT-Ω',        sub: '',     color: '#7d5ba6', dash: '6 3',   vals: [0.795, 0.067, 0.659, 0.706, 0.803, 600 / 215.6] },
        { name: 'DA3-Giant',     sub: '',     color: '#2c7a67', dash: '6 3',   vals: [0.776, 0.086, 1.161, 0.742, 0.785, 600 / 366.3] },
        { name: 'π³',            sub: '',     color: '#c97b36', dash: '6 3',   vals: [0.749, 0.082, 0.565, 0.649, 0.742, 600 / 328.2] },
      ],
    },
    dense: {
      subtitle: 'SpatialBench Dense (100–1,800 frames, without camera priors; outward = better).',
      axes: [
        { label: 'Dense AUC@30°',  sub: '↑ higher',        min: 0.48,  max: 0.78,  higher: true,  fmt: v => v.toFixed(3) },
        { label: 'Dense AbsRel',   sub: '↓ lower (outer)', min: 0.065, max: 0.165, higher: false, fmt: v => v.toFixed(3) },
        { label: 'Dense ATE',      sub: '↓ lower (outer)', min: 10.0,  max: 21.0,  higher: false, fmt: v => v.toFixed(2) },
        { label: 'Dense F-Score',  sub: '↑ higher',        min: 0.30,  max: 0.75,  higher: true,  fmt: v => v.toFixed(3) },
        { label: 'Dyn. AUC@30°',   sub: '↑ higher',        min: 0.45,  max: 0.72,  higher: true,  fmt: v => v.toFixed(3) },
        { label: 'Static F-Score', sub: '↑ higher',        min: 0.30,  max: 0.75,  higher: true,  fmt: v => v.toFixed(3) },
      ],
      series: [
        { name: 'WorldMirror 3', sub: '1-GPU', color: '#1e4e82', dash: 'none', vals: [0.757, 0.072, 11.62, 0.724, 0.696, 0.724] },
        { name: 'VGGT-Ω',        sub: '8-GPU', color: '#7d5ba6', dash: '6 3',  vals: [0.679, 0.084, 15.96, 0.561, 0.608, 0.561] },
        { name: 'FastVGGT',      sub: '1-GPU', color: '#2c7a67', dash: '6 3',  vals: [0.588, 0.120, 19.23, 0.479, 0.493, 0.479] },
        { name: 'π³',            sub: '1-GPU', color: '#c97b36', dash: '6 3',  vals: [0.524, 0.109, 16.39, 0.332, 0.518, 0.332] },
      ],
    },
    pano: {
      subtitle: 'Zero-shot 360° cubemap panoramas (Matterport3D, Stanford2D3D, PanoCity; outward = better).',
      axes: [
        { label: 'MP3D AUC@30°',  sub: '↑ higher',        min: 0.70,  max: 0.96,  higher: true,  fmt: v => v.toFixed(3) },
        { label: 'MP3D AbsRel',   sub: '↓ lower (outer)', min: 0.055, max: 0.088, higher: false, fmt: v => v.toFixed(4) },
        { label: 'S2D3D AUC@30°', sub: '↑ higher',        min: 0.70,  max: 1.00,  higher: true,  fmt: v => v.toFixed(3) },
        { label: 'S2D3D AbsRel',  sub: '↓ lower (outer)', min: 0.040, max: 0.110, higher: false, fmt: v => v.toFixed(4) },
        { label: 'City AUC@30°',  sub: '↑ higher',        min: 0.52,  max: 1.01,  higher: true,  fmt: v => v.toFixed(3) },
        { label: 'City Overall',  sub: '↓ lower (outer)', min: 0.35,  max: 2.95,  higher: false, fmt: v => v.toFixed(3) },
      ],
      series: [
        { name: 'WorldMirror 3',   sub: 'Ours', color: '#1e4e82', dash: 'none', vals: [0.937, 0.0591, 0.988, 0.0447, 0.993, 0.451] },
        { name: 'VGGT-Ω',          sub: '',     color: '#7d5ba6', dash: '6 3',  vals: [0.874, 0.0681, 0.911, 0.0893, 0.845, 1.515] },
        { name: 'WorldMirror 2.0', sub: '',     color: '#2c7a67', dash: '6 3',  vals: [0.821, 0.0648, 0.821, 0.0711, 0.851, 1.811] },
        { name: 'DA3-Giant',       sub: '',     color: '#c97b36', dash: '6 3',  vals: [0.758, 0.0823, 0.751, 0.1044, 0.580, 2.832] },
      ],
    },
  };

  const radarSvg = document.getElementById('radar-svg');
  const radarLegend = document.getElementById('radar-legend');
  const radarHeads = document.getElementById('radar-heads');
  const radarNumbers = document.getElementById('radar-numbers');
  const radarSub = document.getElementById('radar-sub');
  const radarModeBtns = [...document.querySelectorAll('#radar-modes button')];

  function bindLegend(buttons, onPaint) {
    let locked = null;
    const draw = k => {
      buttons.forEach((b, i) => b.setAttribute('aria-pressed', String(i === locked)));
      onPaint(k);
    };
    buttons.forEach((b, i) => {
      b.onpointerenter = e => { if (e.pointerType !== 'touch') draw(i); };
      b.onpointerleave = () => draw(locked);
      b.onfocus = () => draw(i);
      b.onblur = () => draw(locked);
      b.onclick = () => { locked = locked === i ? null : i; draw(locked); };
    });
  }

  function renderRadar(modeKey) {
    const cfg = RADAR_MODES[modeKey];
    radarModeBtns.forEach(b => b.setAttribute('aria-pressed', String(b.dataset.radar === modeKey)));
    radarSub.textContent = cfg.subtitle;

    const VW = 540, VH = 400, cx = 270, cy = 200, R = 122;
    const n = cfg.axes.length;
    const angle = i => -Math.PI / 2 + (i * 2 * Math.PI) / n;
    const norm = (ax, val) => {
      const u = ax.higher ? (val - ax.min) / (ax.max - ax.min) : (ax.max - val) / (ax.max - ax.min);
      return Math.max(0.10, Math.min(1.0, u));
    };

    radarSvg.innerHTML = '';
    radarSvg.setAttribute('viewBox', `0 0 ${VW} ${VH}`);

    // Concentric hexagon web
    [0.25, 0.5, 0.75, 1.0].forEach(rFrac => {
      const pts = Array.from({ length: n }, (_, i) => {
        const a = angle(i);
        return `${(cx + R * rFrac * Math.cos(a)).toFixed(1)},${(cy + R * rFrac * Math.sin(a)).toFixed(1)}`;
      }).join(' ');
      radarSvg.appendChild(el('polygon', {
        points: pts, fill: rFrac === 1 ? '#ffffff' : 'none',
        stroke: rFrac === 1 ? '#cfc9c6' : '#e6e2df', 'stroke-width': rFrac === 1 ? '1.2' : '0.9',
      }));
    });
    // Spokes + two-line unclipped axis labels
    cfg.axes.forEach((ax, i) => {
      const a = angle(i);
      const cosA = Math.cos(a), sinA = Math.sin(a);
      const x2 = cx + R * cosA, y2 = cy + R * sinA;
      radarSvg.appendChild(el('line', { x1: cx, y1: cy, x2: x2.toFixed(1), y2: y2.toFixed(1), stroke: '#e6e2df', 'stroke-width': '0.9' }));

      const isVert = Math.abs(cosA) < 0.2;
      const anchor = isVert ? 'middle' : cosA > 0 ? 'start' : 'end';
      const lx = isVert ? cx : cx + (R + 18) * cosA;
      const ly = isVert
        ? (sinA < 0 ? cy - R - 26 : cy + R + 18)
        : cy + (R + 16) * sinA - 3;

      const txt = el('text', {
        x: lx.toFixed(1), y: ly.toFixed(1),
        'text-anchor': anchor, fill: '#23252f', 'font-size': '12', 'font-weight': '640',
      });
      txt.appendChild(el('tspan', { x: lx.toFixed(1), dy: '0' }, ax.label));
      txt.appendChild(el('tspan', {
        x: lx.toFixed(1), dy: '14',
        fill: '#6c6e7a', 'font-size': '10.2', 'font-weight': '500',
      }, ax.sub));
      radarSvg.appendChild(txt);
    });

    // Plot series (draw baselines first so WorldMirror 3 sits cleanly on top)
    const order = [...cfg.series.keys()].reverse();
    order.forEach(sIdx => {
      const s = cfg.series[sIdx];
      const g = el('g', { 'data-series': String(sIdx) });
      const coords = s.vals.map((v, i) => {
        const rr = R * norm(cfg.axes[i], v);
        return [cx + rr * Math.cos(angle(i)), cy + rr * Math.sin(angle(i))];
      });
      const poly = coords.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(' ');
      g.appendChild(el('polygon', {
        points: poly, fill: s.color, 'fill-opacity': sIdx === 0 ? '0.16' : '0.05',
        stroke: s.color, 'stroke-width': sIdx === 0 ? '2.5' : '1.7',
        'stroke-dasharray': s.dash, 'stroke-linejoin': 'round',
      }));
      coords.forEach(([x, y]) => {
        g.appendChild(el('circle', { cx: x.toFixed(1), cy: y.toFixed(1), r: sIdx === 0 ? '4' : '3', fill: s.color, stroke: '#ffffff', 'stroke-width': '1.2' }));
      });
      radarSvg.appendChild(g);
    });

    // Legend buttons
    radarLegend.innerHTML = cfg.series.map((s, j) => `
      <button type="button" data-key="${j}" aria-pressed="false">
        <svg width="28" height="14" aria-hidden="true">
          <path d="M0 7H28" stroke="${s.color}" stroke-width="${j ? 2 : 2.6}" ${j ? 'stroke-dasharray="6 3"' : ''}/>
          <circle cx="14" cy="7" r="3.5" fill="${s.color}" stroke="#fff" stroke-width="1"/>
        </svg>
        <span>${s.name}${s.sub ? ` <small style="color:var(--secondary);font-weight:450">(${s.sub})</small>` : ''}</span>
      </button>
    `).join('');

    // Side comparison table
    radarHeads.innerHTML = `<tr><th>Metric</th>${cfg.series.map((s, j) =>
      `<th data-col="${j}">${s.name}${s.sub ? `<br><small style="color:var(--secondary);font-weight:450">${s.sub}</small>` : ''}</th>`).join('')}</tr>`;
    radarNumbers.innerHTML = cfg.axes.map((ax, i) => {
      const colVals = cfg.series.map(s => s.vals[i]);
      const best = ax.higher ? Math.max(...colVals) : Math.min(...colVals);
      const dir = ax.higher ? '↑' : '↓';
      return `<tr><th scope="row">${ax.label} <span style="color:var(--secondary);font-weight:500">${dir}</span></th>${colVals.map((v, j) =>
        `<td data-col="${j}">${v === best ? `<strong>${ax.fmt(v)}</strong>` : ax.fmt(v)}</td>`).join('')}</tr>`;
    }).join('');

    const legendBtns = [...radarLegend.querySelectorAll('button')];
    bindLegend(legendBtns, k => {
      radarSvg.querySelectorAll('[data-series]').forEach(el => {
        el.style.opacity = k === null || +el.dataset.series === k ? '1' : '0.18';
      });
      document.querySelectorAll('#radar-panel [data-col]').forEach(el => {
        el.style.background = +el.dataset.col === k ? `${cfg.series[k].color}18` : '';
      });
    });
  }
  radarModeBtns.forEach(b => { b.onclick = () => renderRadar(b.dataset.radar); });
  renderRadar('medium');

  // =========================================================================
  // 3. Sortable Full Benchmark Tables (SpatialBench, 360° Pano, Static/Dynamic)
  // =========================================================================
  const BENCH_TABLES = {
    sb: {
      note: 'Table 1 & Table 2: SpatialBench across Sparse (129 scenes), Medium (129 scenes), and Dense (109 scenes, 100–1,800 frames). Time is single-GPU forward latency at 384×512. Bold marks best single-GPU result; underline marks second-best. Italicized rows report 8-GPU CP/SP Dense baselines for accuracy reference.',
      groups: [
        { label: 'Method', span: 1, row2: true },
        { label: 'Params', span: 1, row2: true },
        { label: 'Time (s)', span: 3 },
        { label: 'Sparse', span: 2 },
        { label: 'Medium', span: 4 },
        { label: 'Dense', span: 4 },
      ],
      cols: [
        { label: '600f ↓',   higher: false, fmt: v => v.toFixed(1) },
        { label: '1000f ↓',  higher: false, fmt: v => v.toFixed(1) },
        { label: '2000f ↓',  higher: false, fmt: v => v.toFixed(1) },
        { label: 'AbsRel ↓', higher: false, fmt: v => v.toFixed(3) },
        { label: 'AUC@30° ↑',higher: true,  fmt: v => v.toFixed(3) },
        { label: 'AbsRel ↓', higher: false, fmt: v => v.toFixed(3) },
        { label: 'AUC@30° ↑',higher: true,  fmt: v => v.toFixed(3) },
        { label: 'ATE ↓',    higher: false, fmt: v => v.toFixed(3) },
        { label: 'F-Score ↑',higher: true,  fmt: v => v.toFixed(3) },
        { label: 'AbsRel ↓', higher: false, fmt: v => v.toFixed(3) },
        { label: 'AUC@30° ↑',higher: true,  fmt: v => v.toFixed(3) },
        { label: 'ATE ↓',    higher: false, fmt: v => v.toFixed(2) },
        { label: 'F-Score ↑',higher: true,  fmt: v => v.toFixed(3) },
      ],
      rows: [
        { name: 'Spann3R',           meta: '658.7M', vals: [null, null, null, 0.274, 0.329, 0.252, 0.361, 4.312, 0.254, 0.315, 0.246, 26.48, 0.159] },
        { name: 'CUT3R',             meta: '793.3M', vals: [null, null, null, 0.196, 0.519, 0.189, 0.469, 2.676, 0.286, 0.260, 0.165, 25.54, 0.109] },
        { name: 'Stream3R',          meta: '1190.6M',vals: [null, null, null, 0.117, 0.597, 0.240, 0.364, 6.756, 0.323, 'OOM', 'OOM', 'OOM', 'OOM'] },
        { name: 'StreamVGGT',        meta: '1256.5M',vals: [null, null, null, 0.154, 0.598, 0.171, 0.562, 4.940, 0.397, 0.198, 0.413, 26.90, 0.251] },
        { name: 'TTT3R',             meta: '793.3M', vals: [null, null, null, 0.202, 0.469, 0.179, 0.493, 2.343, 0.294, 0.222, 0.321, 21.07, 0.173] },
        { name: 'Fast3R',            meta: '647.6M', vals: [250.5, 684.7, 'OOM', 0.260, 0.392, 0.255, 0.386, 6.582, 0.300, 0.331, 0.232, 13.68, 0.224] },
        { name: 'FastVGGT',          meta: '1157.9M',vals: [137.5, 341.1, 'OOM', 0.113, 0.631, 0.105, 0.662, 0.738, 0.576, 0.120, 0.588, 19.23, 0.479] },
        { name: 'MapAnything',       meta: '1228.5M',vals: [225.2, 'OOM', 'OOM', 0.153, 0.579, 0.146, 0.579, 1.737, 0.420, 'OOM', 'OOM', 'OOM', 'OOM'] },
        { name: 'VGGT',              meta: '1256.5M',vals: [438.7, 'OOM', 'OOM', 0.105, 0.700, 0.125, 0.687, 0.727, 0.661, 'OOM', 'OOM', 'OOM', 'OOM'] },
        { name: 'WorldMirror',       meta: '1263.3M',vals: [284.3, 'OOM', 'OOM', 0.139, 0.660, 0.118, 0.674, 1.357, 0.575, 'OOM', 'OOM', 'OOM', 'OOM'] },
        { name: 'WorldMirror 2.0',   meta: '1263.3M',vals: [284.2, 'OOM', 'OOM', 0.124, 0.704, 0.102, 0.701, 1.241, 0.565, 'OOM', 'OOM', 'OOM', 'OOM'] },
        { name: 'π³',                meta: '958.7M', vals: [328.2, 893.2, 3520.0, 0.092, 0.742, 0.082, 0.749, 0.565, 0.649, 0.109, 0.524, 16.39, 0.332] },
        { name: 'DA3-Giant',         meta: '1355.7M',vals: [366.3, 'OOM', 'OOM', 0.095, 0.785, 0.086, 0.776, 1.161, 0.742, 'OOM', 'OOM', 'OOM', 'OOM'] },
        { name: 'VGGT-Ω',            meta: '1143.8M',vals: [215.6, 583.2, 'OOM', 0.077, 0.803, 0.067, 0.795, 0.659, 0.706, 'OOM', 'OOM', 'OOM', 'OOM'] },
        { name: 'WorldMirror 3 (Ours)', meta: '1152.6M', ours: true, vals: [97.3, 238.7, 883.1, 0.080, 0.820, 0.062, 0.810, 0.517, 0.728, 0.072, 0.757, 11.62, 0.724] },
        { name: 'VGGT (8-GPU CP/SP)',   meta: 'Multi-GPU', ref: true, vals: [null, null, null, null, null, null, null, null, null, 0.155, 0.576, 19.89, 0.522] },
        { name: 'VGGT-Ω (8-GPU CP/SP)', meta: 'Multi-GPU', ref: true, vals: [null, null, null, null, null, null, null, null, null, 0.084, 0.679, 15.96, 0.561] },
      ],
    },
    pano: {
      note: 'Table 3: Zero-shot 360° panoramic reconstruction without camera priors via cubemap decomposition. PanoVGGT (italicized) trains directly on panoramic datasets and is shown as an in-domain reference. Bold/underline highlight best and second-best zero-shot perspective-trained models.',
      groups: [
        { label: 'Method', span: 1, row2: true },
        { label: 'Regime', span: 1, row2: true },
        { label: 'Matterport3D (Indoor)', span: 5 },
        { label: 'Stanford2D3D (Indoor)', span: 5 },
        { label: 'PanoCity (Outdoor)', span: 5 },
      ],
      cols: [
        { label: 'AUC@30° ↑', higher: true,  fmt: v => v.toFixed(4) },
        { label: 'R_mean ↓',  higher: false, fmt: v => v.toFixed(3) },
        { label: 'T_mean ↓',  higher: false, fmt: v => v.toFixed(3) },
        { label: 'AbsRel ↓',  higher: false, fmt: v => v.toFixed(4) },
        { label: 'δ1.25 ↑',   higher: true,  fmt: v => v.toFixed(4) },
        { label: 'AUC@30° ↑', higher: true,  fmt: v => v.toFixed(4) },
        { label: 'R_mean ↓',  higher: false, fmt: v => v.toFixed(3) },
        { label: 'T_mean ↓',  higher: false, fmt: v => v.toFixed(3) },
        { label: 'AbsRel ↓',  higher: false, fmt: v => v.toFixed(4) },
        { label: 'δ1.25 ↑',   higher: true,  fmt: v => v.toFixed(4) },
        { label: 'AUC@30° ↑', higher: true,  fmt: v => v.toFixed(4) },
        { label: 'R_mean ↓',  higher: false, fmt: v => v.toFixed(3) },
        { label: 'T_mean ↓',  higher: false, fmt: v => v.toFixed(3) },
        { label: 'AbsRel ↓',  higher: false, fmt: v => v.toFixed(4) },
        { label: 'Overall ↓', higher: false, fmt: v => v.toFixed(4) },
      ],
      rows: [
        { name: 'PanoVGGT',        meta: 'In-Domain', ref: true, vals: [0.9090, 1.797, 2.527, 0.0657, 0.9639, 0.9586, 5.372, 1.024, 0.0379, 0.9725, 0.9998, 0.094, 0.138, 0.0194, 1.7212] },
        { name: 'VGGT',            meta: 'Zero-shot', vals: [0.2970, 29.353, 16.721, 0.2506, 0.6732, 0.6511, 12.004, 8.880, 0.0799, 0.9260, 0.8124, 3.737, 5.195, 0.1157, 1.6330] },
        { name: 'VGGT-Ω',          meta: 'Zero-shot', vals: [0.8736, 4.996, 4.168, 0.0681, 0.9665, 0.9108, 2.526, 2.422, 0.0893, 0.9277, 0.8450, 3.261, 4.439, 0.0508, 1.5149] },
        { name: 'DA3-Giant',       meta: 'Zero-shot', vals: [0.7581, 9.433, 7.066, 0.0823, 0.9493, 0.7511, 6.904, 6.072, 0.1044, 0.8883, 0.5796, 9.048, 11.496, 0.0689, 2.8318] },
        { name: 'WorldMirror 2.0', meta: 'Zero-shot', vals: [0.8205, 7.054, 5.556, 0.0648, 0.9671, 0.8213, 4.840, 4.186, 0.0711, 0.9398, 0.8508, 2.764, 4.212, 0.0617, 1.8105] },
        { name: 'WorldMirror 3 (Ours)', meta: 'Zero-shot', ours: true, vals: [0.9371, 3.942, 2.964, 0.0591, 0.9677, 0.9883, 0.578, 0.659, 0.0447, 0.9683, 0.9930, 0.349, 0.531, 0.0306, 0.4514] },
      ],
    },
    statdyn: {
      note: 'Tables S6 & S7: Official Static vs. Dynamic breakdown on SpatialBench Medium & Dense. On dynamic scenes, WorldMirror 3 widens its margin markedly (−36.4% Medium ATE over VGGT-Ω; 0.696 vs. 0.608 Dense dynamic AUC@30°).',
      groups: [
        { label: 'Method', span: 1, row2: true },
        { label: 'GPUs', span: 1, row2: true },
        { label: 'Static Medium', span: 3 },
        { label: 'Static Dense', span: 3 },
        { label: 'Dynamic Medium', span: 3 },
        { label: 'Dynamic Dense', span: 3 },
      ],
      cols: [
        { label: 'AbsRel ↓', higher: false, fmt: v => v.toFixed(3) },
        { label: 'AUC@30° ↑',higher: true,  fmt: v => v.toFixed(3) },
        { label: 'F-Score ↑',higher: true,  fmt: v => v.toFixed(3) },
        { label: 'AbsRel ↓', higher: false, fmt: v => v.toFixed(3) },
        { label: 'AUC@30° ↑',higher: true,  fmt: v => v.toFixed(3) },
        { label: 'F-Score ↑',higher: true,  fmt: v => v.toFixed(3) },
        { label: 'AbsRel ↓', higher: false, fmt: v => v.toFixed(3) },
        { label: 'AUC@30° ↑',higher: true,  fmt: v => v.toFixed(3) },
        { label: 'ATE ↓',    higher: false, fmt: v => v.toFixed(3) },
        { label: 'AbsRel ↓', higher: false, fmt: v => v.toFixed(3) },
        { label: 'AUC@30° ↑',higher: true,  fmt: v => v.toFixed(3) },
        { label: 'ATE ↓',    higher: false, fmt: v => v.toFixed(2) },
      ],
      rows: [
        { name: 'StreamVGGT',      meta: '1-GPU', vals: [0.067, 0.749, 0.397, 0.077, 0.675, 0.251, 0.252, 0.413, 7.962, 0.251, 0.314, 36.56] },
        { name: 'FastVGGT',        meta: '1-GPU', vals: [0.032, 0.840, 0.576, 0.039, 0.839, 0.479, 0.162, 0.520, 0.922, 0.156, 0.493, 26.32] },
        { name: 'VGGT',            meta: '1-GPU', vals: [0.029, 0.883, 0.661, 'OOM', 'OOM', 'OOM', 0.201, 0.533, 0.986, 'OOM', 'OOM', 'OOM'] },
        { name: 'WorldMirror 2.0', meta: '1-GPU', vals: [0.030, 0.875, 0.565, 'OOM', 'OOM', 'OOM', 0.158, 0.563, 1.768, 'OOM', 'OOM', 'OOM'] },
        { name: 'π³',              meta: '1-GPU', vals: [0.026, 0.890, 0.649, 0.052, 0.538, 0.332, 0.126, 0.638, 0.729, 0.134, 0.518, 22.06] },
        { name: 'DA3-Giant',       meta: '1-GPU', vals: [0.024, 0.929, 0.742, 'OOM', 'OOM', 'OOM', 0.135, 0.654, 1.662, 'OOM', 'OOM', 'OOM'] },
        { name: 'VGGT-Ω',          meta: '1-GPU', vals: [0.024, 0.923, 0.706, 'OOM', 'OOM', 'OOM', 0.101, 0.693, 0.585, 'OOM', 'OOM', 'OOM'] },
        { name: 'WorldMirror 3 (Ours)', meta: '1-GPU', ours: true, vals: [0.022, 0.918, 0.728, 0.029, 0.916, 0.724, 0.094, 0.724, 0.372, 0.092, 0.696, 15.66] },
        { name: 'VGGT (CP/SP)',    meta: '8-GPU', ref: true, vals: [null, null, null, 0.041, 0.823, 0.522, null, null, null, 0.205, 0.482, 27.20] },
        { name: 'VGGT-Ω (CP/SP)',  meta: '8-GPU', ref: true, vals: [null, null, null, 0.037, 0.866, 0.561, null, null, null, 0.105, 0.608, 21.44] },
      ],
    },
  };

  let curTable = 'sb', sortCol = -1, sortDir = 1;
  const benchTabBtns = [...document.querySelectorAll('#bench-tabs button')];
  const benchThead = document.getElementById('bench-thead');
  const benchTbody = document.getElementById('bench-tbody');
  const benchNote = document.getElementById('bench-note');
  const benchReset = document.getElementById('bench-reset');

  function renderBenchTable() {
    const tbl = BENCH_TABLES[curTable];
    benchTabBtns.forEach(b => b.setAttribute('aria-pressed', String(b.dataset.bench === curTable)));
    benchNote.textContent = tbl.note;
    benchReset.disabled = sortCol < 0;

    // Compute best and second-best among non-ref rows
    const validRows = tbl.rows.filter(r => !r.ref);
    const ranks = tbl.cols.map((c, j) => {
      const nums = [...new Set(validRows.map(r => r.vals[j]).filter(v => typeof v === 'number'))];
      nums.sort((a, b) => c.higher ? b - a : a - b);
      return { best: nums[0], second: nums[1] };
    });

    // Header
    const row1 = tbl.groups.map(g =>
      `<th ${g.row2 ? 'rowspan="2"' : `colspan="${g.span}"`}>${g.label}</th>`).join('');
    const row2 = tbl.cols.map((c, j) => {
      const aria = sortCol === j ? (sortDir > 0 ? 'ascending' : 'descending') : 'none';
      return `<th aria-sort="${aria}"><button type="button" data-scol="${j}">${c.label}</button></th>`;
    }).join('');
    benchThead.innerHTML = `<tr>${row1}</tr><tr>${row2}</tr>`;

    benchThead.querySelectorAll('[data-scol]').forEach(btn => {
      btn.onclick = () => {
        const j = +btn.dataset.scol;
        if (sortCol === j) sortDir = -sortDir;
        else { sortCol = j; sortDir = tbl.cols[j].higher ? -1 : 1; }
        renderBenchTable();
      };
    });

    // Sort rows (non-numeric values sink to bottom)
    let list = tbl.rows.slice();
    if (sortCol >= 0) {
      list.sort((a, b) => {
        const x = a.vals[sortCol], y = b.vals[sortCol];
        const xn = typeof x === 'number', yn = typeof y === 'number';
        if (!xn && !yn) return 0;
        if (!xn) return 1;
        if (!yn) return -1;
        return (x - y) * sortDir;
      });
    }

    benchTbody.innerHTML = list.map(r => {
      const cls = r.ours ? 'ours' : r.ref ? 'ref-row' : '';
      const cells = r.vals.map((v, j) => {
        if (v === 'OOM') return `<td><span class="oom-badge">OOM</span></td>`;
        if (v === null) return `<td>—</td>`;
        const txt = tbl.cols[j].fmt(v);
        if (!r.ref && v === ranks[j].best) return `<td class="best-cell">${txt}</td>`;
        if (!r.ref && v === ranks[j].second) return `<td class="second-cell">${txt}</td>`;
        return `<td>${txt}</td>`;
      }).join('');
      return `<tr class="${cls}"><td>${r.name}</td><td class="type-cell">${r.meta}</td>${cells}</tr>`;
    }).join('');
  }

  benchTabBtns.forEach(b => {
    b.onclick = () => { curTable = b.dataset.bench; sortCol = -1; renderBenchTable(); };
  });
  benchReset.onclick = () => { sortCol = -1; renderBenchTable(); };
  renderBenchTable();

  // =========================================================================
  // 4. Efficiency Scaling & Multi-Resolution Interactive Charts
  // =========================================================================
  // Single-layer measurements from figures/draw_scaling.py (H20, 384x512, bf16)
  const SL_N = [100, 200, 400, 600, 1000];
  const SL_SERIES = [
    { key: 'Global',      label: 'Global Attn',   color: '#94a3b8', dash: '5 3',  lat: [213.95, 794.07, 3054.60, 6781.46, 18429.61], mem: [2.24, 4.40, 8.71, 13.02, 21.64] },
    { key: 'Sparse-4096', label: '3D Sparse-4K',  color: '#1e4e82', dash: 'none', lat: [49.39, 108.42, 251.48, 437.49, 910.95],     mem: [1.36, 2.58, 5.03, 7.48, 12.37] },
    { key: 'Sparse-2048', label: '3D Sparse-2K',  color: '#2c7a67', dash: 'none', lat: [48.02, 110.40, 264.15, 465.49, 1011.52],    mem: [1.33, 2.55, 5.00, 7.45, 12.35] },
    { key: 'Register',    label: 'Register Attn', color: '#7d5ba6', dash: 'none', lat: [0.87, 1.76, 4.21, 7.62, 15.77],             mem: [0.13, 0.17, 0.27, 0.36, 0.55] },
  ];

  const slSvg = document.getElementById('eff-single-svg');
  const slLeg = document.getElementById('eff-single-legend');
  let slMode = 'lat';

  function renderSingleLayer() {
    const W = 480, H = 250, pad = { l: 50, t: 18, r: 20, b: 34 };
    const pw = W - pad.l - pad.r, ph = H - pad.t - pad.b;
    const isLat = slMode === 'lat';
    const ymax = isLat ? 19500 : 23;
    const yticks = isLat ? [0, 5000, 10000, 15000, 19000] : [0, 5, 10, 15, 20];
    const sx = n => pad.l + ((n - 80) / 960) * pw;
    const sy = v => pad.t + (1 - v / ymax) * ph;

    slSvg.innerHTML = '';
    slSvg.setAttribute('viewBox', `0 0 ${W} ${H}`);

    yticks.forEach(t => {
      const y = sy(t).toFixed(1);
      slSvg.appendChild(el('line', { x1: pad.l, y1: y, x2: W - pad.r, y2: y, stroke: '#e8e4e2', 'stroke-dasharray': t ? '3 3' : 'none' }));
      const lbl = isLat ? (t >= 1000 ? `${t / 1000}k` : `${t}`) : `${t}`;
      slSvg.appendChild(el('text', { x: pad.l - 8, y: (+y + 3.5).toFixed(1), 'text-anchor': 'end', fill: '#60616b', 'font-size': '10.5' }, lbl));
    });
    slSvg.appendChild(el('text', { x: 14, y: pad.t + ph / 2, 'text-anchor': 'middle', fill: '#60616b', 'font-size': '10.5', transform: `rotate(-90 14 ${pad.t + ph / 2})` }, isLat ? 'Latency (ms)' : 'Peak Memory (GB)'));
    SL_N.forEach(n => {
      slSvg.appendChild(el('text', { x: sx(n).toFixed(1), y: H - 10, 'text-anchor': 'middle', fill: '#60616b', 'font-size': '10.5' }, `${n}f`));
    });

    SL_SERIES.forEach((s, idx) => {
      const arr = isLat ? s.lat : s.mem;
      const g = el('g', { 'data-sl': String(idx) });
      const d = SL_N.map((n, i) => `${i ? 'L' : 'M'}${sx(n).toFixed(1)} ${sy(arr[i]).toFixed(1)}`).join(' ');
      g.appendChild(el('path', { d, fill: 'none', stroke: s.color, 'stroke-width': idx === 1 ? '2.6' : '2', 'stroke-dasharray': s.dash, 'stroke-linecap': 'round' }));
      SL_N.forEach((n, i) => {
        g.appendChild(el('circle', { cx: sx(n).toFixed(1), cy: sy(arr[i]).toFixed(1), r: idx === 1 ? '4' : '3.2', fill: s.color, stroke: '#fff', 'stroke-width': '1.2' }));
      });
      // End value badge
      const lastV = arr[arr.length - 1];
      const ly = sy(lastV) + (idx === 2 ? 12 : idx === 1 ? -7 : -6);
      const valStr = isLat ? (lastV >= 1000 ? `${(lastV / 1000).toFixed(1)}s` : `${lastV.toFixed(0)}ms`) : `${lastV.toFixed(1)} GB`;
      g.appendChild(el('text', { x: (sx(1000) - 4).toFixed(1), y: ly.toFixed(1), 'text-anchor': 'end', fill: s.color, 'font-size': '10', 'font-weight': '700' }, valStr));
      slSvg.appendChild(g);
    });

    slLeg.innerHTML = SL_SERIES.map((s, idx) => `
      <button type="button" aria-pressed="false"><svg width="24" height="12"><path d="M0 6H24" stroke="${s.color}" stroke-width="2.4" ${s.dash !== 'none' ? `stroke-dasharray="${s.dash}"` : ''}/><circle cx="12" cy="6" r="3" fill="${s.color}"/></svg>${s.label}</button>
    `).join('');
    bindLegend([...slLeg.querySelectorAll('button')], k => {
      slSvg.querySelectorAll('[data-sl]').forEach(g => { g.style.opacity = k === null || +g.dataset.sl === k ? '1' : '0.18'; });
    });
  }
  document.querySelectorAll('[data-sl-mode]').forEach(b => {
    b.onclick = () => {
      slMode = b.dataset.slMode;
      document.querySelectorAll('[data-sl-mode]').forEach(x => x.setAttribute('aria-pressed', String(x === b)));
      renderSingleLayer();
    };
  });
  renderSingleLayer();

  // Full-Model Latency Scaling (Table 1: 600f -> 1000f -> 2000f)
  const fmSvg = document.getElementById('eff-full-svg');
  const fmLeg = document.getElementById('eff-full-legend');
  const FM_SERIES = [
    { label: 'WorldMirror 3 (Ours)', color: '#1e4e82', dash: 'none', pts: [[600, 97.3], [1000, 238.7], [2000, 883.1]] },
    { label: 'π³',                   color: '#c97b36', dash: '6 3',  pts: [[600, 328.2], [1000, 893.2], [2000, 3520.0]] },
    { label: 'VGGT-Ω',               color: '#7d5ba6', dash: '6 3',  pts: [[600, 215.6], [1000, 583.2]], oom: 2000 },
    { label: 'VGGT',                 color: '#b12a2a', dash: '4 3',  pts: [[600, 438.7]], oom: 1000 },
  ];
  (function renderFullModel() {
    const W = 480, H = 250, pad = { l: 50, t: 18, r: 24, b: 34 };
    const pw = W - pad.l - pad.r, ph = H - pad.t - pad.b;
    // Log y scale across 75s .. 4800s starting cleanly at 600f
    const logY = v => Math.log10(Math.max(70, v));
    const y0 = logY(75), y1 = logY(4800);
    const sx = n => pad.l + ((n - 540) / 1520) * pw;
    const sy = v => pad.t + (1 - (logY(v) - y0) / (y1 - y0)) * ph;

    fmSvg.setAttribute('viewBox', `0 0 ${W} ${H}`);
    [100, 200, 500, 1000, 3500].forEach(t => {
      const y = sy(t).toFixed(1);
      fmSvg.appendChild(el('line', { x1: pad.l, y1: y, x2: W - pad.r, y2: y, stroke: '#e8e4e2', 'stroke-dasharray': '3 3' }));
      fmSvg.appendChild(el('text', { x: pad.l - 8, y: (+y + 3.5).toFixed(1), 'text-anchor': 'end', fill: '#60616b', 'font-size': '10' }, `${t}s`));
    });
    fmSvg.appendChild(el('text', { x: 14, y: pad.t + ph / 2, 'text-anchor': 'middle', fill: '#60616b', 'font-size': '10.5', transform: `rotate(-90 14 ${pad.t + ph / 2})` }, 'Full-Model Time (log s)'));
    [600, 1000, 1500, 2000].forEach(n => {
      fmSvg.appendChild(el('text', { x: sx(n).toFixed(1), y: H - 10, 'text-anchor': 'middle', fill: '#60616b', 'font-size': '10.5' }, `${n}f`));
    });

    FM_SERIES.forEach((s, idx) => {
      const g = el('g', { 'data-fm': String(idx) });
      if (s.pts.length > 1) {
        const d = s.pts.map(([n, v], i) => `${i ? 'L' : 'M'}${sx(n).toFixed(1)} ${sy(v).toFixed(1)}`).join(' ');
        g.appendChild(el('path', { d, fill: 'none', stroke: s.color, 'stroke-width': idx === 0 ? '2.7' : '1.9', 'stroke-dasharray': s.dash, 'stroke-linecap': 'round' }));
      }
      s.pts.forEach(([n, v]) => {
        g.appendChild(el('circle', { cx: sx(n).toFixed(1), cy: sy(v).toFixed(1), r: idx === 0 ? '4.2' : '3.4', fill: s.color, stroke: '#fff', 'stroke-width': '1.2' }));
      });
      if (s.oom) {
        const [ln, lv] = s.pts[s.pts.length - 1];
        const ox = sx(s.oom), oy = Math.max(pad.t + 14, sy(lv) - 20);
        g.appendChild(el('line', { x1: sx(ln).toFixed(1), y1: sy(lv).toFixed(1), x2: ox.toFixed(1), y2: oy.toFixed(1), stroke: s.color, 'stroke-width': '1.2', 'stroke-dasharray': '2 3', opacity: '0.6' }));
        g.appendChild(el('text', { x: ox.toFixed(1), y: (oy - 3).toFixed(1), 'text-anchor': 'middle', fill: '#b12a2a', 'font-size': '9', 'font-weight': '700' }, '× OOM'));
      } else if (idx === 0) {
        g.appendChild(el('text', { x: (sx(2000) - 4).toFixed(1), y: (sy(883.1) + 15).toFixed(1), 'text-anchor': 'end', fill: s.color, 'font-size': '10.5', 'font-weight': '750' }, '883s · 64.4 GiB'));
      } else if (idx === 1) {
        g.appendChild(el('text', { x: (sx(2000) - 4).toFixed(1), y: (sy(3520) - 6).toFixed(1), 'text-anchor': 'end', fill: s.color, 'font-size': '10', 'font-weight': '700' }, '3,520s (4.0× slower)'));
      }
      fmSvg.appendChild(g);
    });

    fmLeg.innerHTML = FM_SERIES.map(s => `
      <button type="button" aria-pressed="false"><svg width="24" height="12"><path d="M0 6H24" stroke="${s.color}" stroke-width="2.4" ${s.dash !== 'none' ? `stroke-dasharray="${s.dash}"` : ''}/><circle cx="12" cy="6" r="3" fill="${s.color}"/></svg>${s.label}</button>
    `).join('');
    bindLegend([...fmLeg.querySelectorAll('button')], k => {
      fmSvg.querySelectorAll('[data-fm]').forEach(g => { g.style.opacity = k === null || +g.dataset.fm === k ? '1' : '0.18'; });
    });
  })();

  // Multi-Resolution Generalization (from Figures/draw_multi_res.py)
  const MRES_METHODS = [
    { key: 'Ours',       label: 'WorldMirror 3 (Ours)', color: '#1e4e82', dash: 'none', w: 2.5 },
    { key: 'VGGT-Omega', label: 'VGGT-Ω',               color: '#7d5ba6', dash: '5 3',  w: 1.8 },
    { key: 'DA3-Giant',  label: 'DA3-Giant',            color: '#2c7a67', dash: '5 3',  w: 1.8 },
    { key: 'Pi3',        label: 'π³',                   color: '#c97b36', dash: '5 3',  w: 1.8 },
  ];
  const MRES_DATA = {
    AbsRel: { title: 'Depth AbsRel ↓',    ylim: [0.055, 0.122], ticks: [0.06, 0.08, 0.10, 0.12], vals: { Ours: [0.0622, 0.0621, 0.0632], 'VGGT-Omega': [0.0715, 0.0683, 0.0733], 'DA3-Giant': [0.0854, 0.0801, 0.0870], Pi3: [0.0820, 0.0890, 0.1146] } },
    AUC30:  { title: 'Pose AUC@30° ↑',    ylim: [0.58, 0.835],  ticks: [0.60, 0.70, 0.80],       vals: { Ours: [0.8095, 0.8133, 0.8098], 'VGGT-Omega': [0.7640, 0.7885, 0.7783], 'DA3-Giant': [0.7719, 0.7865, 0.7724], Pi3: [0.7502, 0.7251, 0.6000] } },
    ATE:    { title: 'Trajectory ATE ↓',  ylim: [0.38, 1.85],   ticks: [0.4, 0.8, 1.2, 1.6],     vals: { Ours: [0.5178, 0.5331, 0.5284], 'VGGT-Omega': [0.7353, 0.6475, 0.6627], 'DA3-Giant': [1.1453, 1.7134, 1.6347], Pi3: [0.6019, 0.6159, 0.8113] } },
    FScore: { title: '3D F-Score ↑',      ylim: [0.32, 0.79],   ticks: [0.4, 0.5, 0.6, 0.7],     vals: { Ours: [0.7285, 0.7285, 0.7103], 'VGGT-Omega': [0.6438, 0.6489, 0.5857], 'DA3-Giant': [0.7505, 0.7028, 0.5574], Pi3: [0.6496, 0.6138, 0.3615] } },
  };
  const mresGrid = document.getElementById('mres-grid');
  const mresLeg = document.getElementById('mres-legend');

  Object.entries(MRES_DATA).forEach(([mk, spec]) => {
    const card = document.createElement('div');
    card.className = 'mres-panel';
    card.innerHTML = `<h5>${spec.title}</h5>`;
    const svg = el('svg', { viewBox: '0 0 240 165' });
    const pad = { l: 38, t: 10, r: 14, b: 26 };
    const pw = 240 - pad.l - pad.r, ph = 165 - pad.t - pad.b;
    const xs = [pad.l + pw * 0.08, pad.l + pw * 0.5, pad.l + pw * 0.92];
    const sy = v => pad.t + (1 - (v - spec.ylim[0]) / (spec.ylim[1] - spec.ylim[0])) * ph;

    spec.ticks.forEach(t => {
      const y = sy(t).toFixed(1);
      svg.appendChild(el('line', { x1: pad.l, y1: y, x2: 240 - pad.r, y2: y, stroke: '#ebe7e5', 'stroke-dasharray': '2 2' }));
      svg.appendChild(el('text', { x: pad.l - 6, y: (+y + 3.5).toFixed(1), 'text-anchor': 'end', fill: '#60616b', 'font-size': '9.5' }, mk === 'AbsRel' ? t.toFixed(2) : t.toFixed(1)));
    });
    ['512', '768', '1024'].forEach((lbl, i) => {
      svg.appendChild(el('text', { x: xs[i].toFixed(1), y: 155, 'text-anchor': 'middle', fill: '#60616b', 'font-size': '10' }, lbl));
    });

    MRES_METHODS.slice().reverse().forEach(m => {
      const idx = MRES_METHODS.indexOf(m);
      const arr = spec.vals[m.key];
      const g = el('g', { 'data-mr': String(idx) });
      const d = arr.map((v, i) => `${i ? 'L' : 'M'}${xs[i].toFixed(1)} ${sy(v).toFixed(1)}`).join(' ');
      g.appendChild(el('path', { d, fill: 'none', stroke: m.color, 'stroke-width': m.w, 'stroke-dasharray': m.dash, 'stroke-linecap': 'round' }));
      arr.forEach((v, i) => {
        g.appendChild(el('circle', { cx: xs[i].toFixed(1), cy: sy(v).toFixed(1), r: idx === 0 ? '3.5' : '2.8', fill: idx === 0 ? m.color : '#fff', stroke: m.color, 'stroke-width': '1.5' }));
      });
      svg.appendChild(g);
    });
    card.appendChild(svg);
    mresGrid.appendChild(card);
  });

  mresLeg.innerHTML = MRES_METHODS.map(m => `
    <button type="button" aria-pressed="false"><svg width="24" height="12"><path d="M0 6H24" stroke="${m.color}" stroke-width="2.3" ${m.dash !== 'none' ? `stroke-dasharray="${m.dash}"` : ''}/><circle cx="12" cy="6" r="3" fill="${m.color}"/></svg>${m.label}</button>
  `).join('');
  bindLegend([...mresLeg.querySelectorAll('button')], k => {
    mresGrid.querySelectorAll('[data-mr]').forEach(g => { g.style.opacity = k === null || +g.dataset.mr === k ? '1' : '0.18'; });
  });
})();
