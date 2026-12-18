(() => {
  const DATA = window.WM3_DATA;
  const NS = 'http://www.w3.org/2000/svg';
  const el = (tag, attrs = {}, text = null) => {
    const n = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
    if (text !== null) n.textContent = text;
    return n;
  };

  // =========================================================================
  // MODULE 1: Three-Stage Geometry Emergence & Layer Inspector (REAL Paper Data)
  // =========================================================================
  const sim = DATA.probingSim; // 24 x 16
  const pm = DATA.probingMetrics; // layers, auc30, racc5, chamfer
  const heatSvg = document.getElementById('sim-heatmap');
  const curveSvg = document.getElementById('pose-curve');
  const layerSlider = document.getElementById('layer-slider');
  const layerOut = document.getElementById('layer-output');
  const stageBands = [...document.querySelectorAll('.stage-band')];
  const ticksWrap = document.getElementById('layer-ticks');

  // Color ramp for token similarity [50..96] -> warm alabaster to soft powder blue & steel cerulean
  function simColor(val) {
    const t = Math.max(0, Math.min(1, (val - 50) / 46));
    const stops = [
      [0.00, [242, 239, 235]],
      [0.32, [214, 229, 245]],
      [0.62, [136, 181, 224]],
      [0.85, [62, 122, 181]],
      [1.00, [30, 78, 130]],
    ];
    for (let i = 0; i < stops.length - 1; i++) {
      const [t0, c0] = stops[i], [t1, c1] = stops[i + 1];
      if (t >= t0 && t <= t1) {
        const u = (t - t0) / (t1 - t0);
        const r = Math.round(c0[0] + u * (c1[0] - c0[0]));
        const g = Math.round(c0[1] + u * (c1[1] - c0[1]));
        const b = Math.round(c0[2] + u * (c1[2] - c0[2]));
        return `rgb(${r},${g},${b})`;
      }
    }
    return 'rgb(30,78,130)';
  }

  // Build static heatmap grid + cursor overlay
  const hmPad = { l: 34, t: 16, r: 12, b: 28 };
  const hmW = 480, hmH = 236;
  const cw = (hmW - hmPad.l - hmPad.r) / 24;
  const ch = (hmH - hmPad.t - hmPad.b) / 16;

  heatSvg.setAttribute('viewBox', `0 0 ${hmW} ${hmH}`);
  for (let l = 0; l < 24; l++) {
    for (let h = 0; h < 16; h++) {
      const rect = el('rect', {
        x: (hmPad.l + l * cw).toFixed(2),
        y: (hmPad.t + h * ch).toFixed(2),
        width: (cw - 0.8).toFixed(2),
        height: (ch - 0.8).toFixed(2),
        rx: '1.2',
        fill: simColor(sim[l][h]),
        style: 'cursor:pointer',
      });
      rect.onclick = () => setLayer(l);
      heatSvg.appendChild(rect);
    }
  }
  [10, 17].forEach(divL => {
    const x = (hmPad.l + divL * cw - 0.4).toFixed(2);
    heatSvg.appendChild(el('line', { x1: x, y1: hmPad.t - 3, x2: x, y2: hmPad.t + 16 * ch + 3, stroke: '#202126', 'stroke-width': '1.2', 'stroke-dasharray': '4 3', opacity: '0.55' }));
  });
  [0, 5, 10, 16, 23].forEach(l => {
    heatSvg.appendChild(el('text', { x: (hmPad.l + (l + 0.5) * cw).toFixed(1), y: hmH - 9, 'text-anchor': 'middle', fill: '#60616b', 'font-size': '10.5' }, `ℓ${l}`));
  });
  [0, 4, 8, 12, 15].forEach(h => {
    heatSvg.appendChild(el('text', { x: hmPad.l - 6, y: (hmPad.t + (h + 0.72) * ch).toFixed(1), 'text-anchor': 'end', fill: '#60616b', 'font-size': '10' }, `H${h}`));
  });
  const heatCursor = el('rect', {
    x: hmPad.l, y: hmPad.t - 2, width: cw, height: 16 * ch + 4,
    fill: 'none', stroke: '#202126', 'stroke-width': '1.9', rx: '2', 'pointer-events': 'none',
  });
  heatSvg.appendChild(heatCursor);

  // Build Probed Pose Curve SVG
  const cpPad = { l: 38, t: 22, r: 16, b: 28 };
  const cpW = 480, cpH = 236;
  const plotW = cpW - cpPad.l - cpPad.r;
  const plotH = cpH - cpPad.t - cpPad.b;
  const lx = l => cpPad.l + (l / 23) * plotW;
  const py = v => cpPad.t + (1 - v / 105) * plotH;

  curveSvg.setAttribute('viewBox', `0 0 ${cpW} ${cpH}`);
  const stageRects = [
    { x0: 0, x1: 9.5, fill: '#f3edf9', label: 'Early (7R+3G)', col: '#7d5ba6', mid: 4.75 },
    { x0: 9.5, x1: 16.5, fill: '#edf4fb', label: 'Mid (7G)', col: '#1e4e82', mid: 13 },
    { x0: 16.5, x1: 23, fill: '#eaf6f2', label: 'Deep (7S)', col: '#2c7a67', mid: 19.75 },
  ];
  stageRects.forEach(s => {
    curveSvg.appendChild(el('rect', {
      x: lx(s.x0).toFixed(1), y: cpPad.t,
      width: (lx(s.x1) - lx(s.x0)).toFixed(1), height: plotH,
      fill: s.fill, opacity: '0.85',
    }));
    curveSvg.appendChild(el('text', {
      x: lx(s.mid).toFixed(1), y: cpPad.t - 6,
      'text-anchor': 'middle', fill: s.col, 'font-size': '10.5', 'font-weight': '650',
    }, s.label));
  });
  [0, 20, 40, 60, 80, 100].forEach(g => {
    const y = py(g).toFixed(1);
    curveSvg.appendChild(el('line', { x1: cpPad.l, y1: y, x2: cpW - cpPad.r, y2: y, stroke: '#e5e1dc', 'stroke-dasharray': g ? '3 3' : 'none' }));
    curveSvg.appendChild(el('text', { x: cpPad.l - 7, y: (+y + 3.5).toFixed(1), 'text-anchor': 'end', fill: '#60616b', 'font-size': '10' }, `${g}%`));
  });
  [9.5, 16.5].forEach(d => {
    curveSvg.appendChild(el('line', { x1: lx(d).toFixed(1), y1: cpPad.t, x2: lx(d).toFixed(1), y2: cpPad.t + plotH, stroke: '#a8a9b3', 'stroke-dasharray': '4 3', 'stroke-width': '1' }));
  });
  [0, 5, 10, 16, 23].forEach(l => {
    curveSvg.appendChild(el('text', { x: lx(l).toFixed(1), y: cpH - 9, 'text-anchor': 'middle', fill: '#60616b', 'font-size': '10.5' }, `ℓ${l}`));
  });
  const pathFrom = arr => arr.map((v, i) => `${i ? 'L' : 'M'}${lx(i).toFixed(1)} ${py(v).toFixed(1)}`).join(' ');
  curveSvg.appendChild(el('path', { d: pathFrom(pm.racc5), fill: 'none', stroke: '#7d5ba6', 'stroke-width': '2', 'stroke-dasharray': '5 3' }));
  curveSvg.appendChild(el('path', { d: pathFrom(pm.auc30), fill: 'none', stroke: '#1e4e82', 'stroke-width': '2.4' }));

  const curveCursor = el('line', { x1: lx(16), y1: cpPad.t, x2: lx(16), y2: cpPad.t + plotH, stroke: '#202126', 'stroke-width': '1.2', opacity: '0.55' });
  const dotRacc = el('circle', { r: '4.5', fill: '#7d5ba6', stroke: '#ffffff', 'stroke-width': '1.6' });
  const dotAuc = el('circle', { r: '5', fill: '#1e4e82', stroke: '#ffffff', 'stroke-width': '1.8' });
  curveSvg.appendChild(curveCursor);
  curveSvg.appendChild(dotRacc);
  curveSvg.appendChild(dotAuc);

  for (let l = 0; l < 24; l++) {
    const hit = el('rect', {
      x: (lx(l) - plotW / 46).toFixed(1), y: cpPad.t,
      width: (plotW / 23).toFixed(1), height: plotH,
      fill: 'transparent', style: 'cursor:pointer',
    });
    hit.onclick = () => setLayer(l);
    curveSvg.appendChild(hit);
  }

  for (let l = 0; l < 24; l++) {
    const sp = document.createElement('span');
    sp.textContent = l;
    if (l === 16 || l === 20) sp.classList.add('route');
    sp.style.cursor = 'pointer';
    sp.onclick = () => setLayer(l);
    ticksWrap.appendChild(sp);
  }

  const headMeanEl = document.getElementById('head-sim-readout');
  const poseReadoutEl = document.getElementById('pose-readout');

  function setLayer(l) {
    layerSlider.value = String(l);
    layerSlider.style.setProperty('--pct', `${(l / 23) * 100}%`);
    heatCursor.setAttribute('x', (hmPad.l + l * cw - 0.5).toFixed(2));
    const cx = lx(l).toFixed(1);
    curveCursor.setAttribute('x1', cx);
    curveCursor.setAttribute('x2', cx);
    dotAuc.setAttribute('cx', cx);
    dotAuc.setAttribute('cy', py(pm.auc30[l]).toFixed(1));
    dotRacc.setAttribute('cx', cx);
    dotRacc.setAttribute('cy', py(pm.racc5[l]).toFixed(1));

    const meanSim = (sim[l].reduce((a, b) => a + b, 0) / 16).toFixed(1);
    headMeanEl.innerHTML = `ℓ = ${l} · mean <strong>${meanSim}%</strong>`;
    poseReadoutEl.innerHTML = `AUC@30° <strong>${pm.auc30[l].toFixed(1)}%</strong> · RAcc@5° <strong>${pm.racc5[l].toFixed(1)}%</strong>`;

    let stageIdx = l <= 9 ? 0 : l <= 16 ? 1 : 2;
    stageBands.forEach((b, i) => b.classList.toggle('active', i === stageIdx));
    [...ticksWrap.children].forEach((sp, i) => sp.classList.toggle('active', i === l));

    let kind;
    if (l <= 9) {
      kind = [1, 4, 7].includes(l) ? 'Interleaved Global' : 'Register Attention';
    } else if (l <= 16) {
      kind = l === 16 ? 'Dense Global (L16 Probe)' : 'Dense Global';
    } else {
      const win = l <= 20 ? 4096 : 2048;
      kind = `3D Sparse · W=${win}`;
    }

    layerOut.textContent = `ℓ = ${l} / 23 · ${kind}`;
  }

  layerSlider.oninput = e => setLayer(+e.target.value);
  stageBands.forEach(b => { b.onclick = () => setLayer(+b.dataset.jump); });
  setLayer(16);

  // =========================================================================
  // TAB 2: Interactive Multi-View 3D Hilbert Window Explorer (Real ScanNet++)
  // =========================================================================
  const HW = window.WM3_HILBERT_DEMO;
  const hwGrid = document.getElementById('hw-grid');
  const hwInfo = document.getElementById('hw-info');
  const hwSpread = document.getElementById('hw-spread');

  if (HW && hwGrid) {
    const Fn = HW.num_frames;
    const GW = HW.grid_w;
    const GH = HW.grid_h;
    const NP = GW * GH;
    const M = HW.M;

    const decodeB64 = (b64, TypedArr) => {
      const bin = atob(b64);
      const bytes = new Uint8Array(bin.length);
      for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
      return new TypedArr(bytes.buffer);
    };
    const XYZ = decodeB64(HW.xyz_cm_b64, Int16Array);
    const INVALID_XYZ = -32768;
    const ORDERS = {};
    const POS = {};
    for (const axis of Object.keys(HW.orders_b64)) {
      const ord = decodeB64(HW.orders_b64[axis], Uint16Array);
      ORDERS[axis] = ord;
      const pos = new Int32Array(M);
      for (let r = 0; r < ord.length; r++) pos[ord[r]] = r;
      POS[axis] = pos;
    }

    // Harmonious editorial RGB palette for "All Windows" mode
    const WIN_PAL = [
      [30, 78, 130],   [44, 122, 103],  [125, 91, 166],  [201, 123, 54],
      [75, 134, 197],  [52, 145, 123],  [153, 108, 196], [199, 136, 78],
      [56, 106, 162],  [86, 152, 134],  [138, 104, 178], [186, 114, 72],
    ];

    let hwMode = 'single'; // 'single' | 'all'
    let hwAxis = 'xyz';    // 'xyz' | 'yxz'
    let hwWin = 2048;      // 4096 | 2048
    let hwAnchor = HW.default_anchor;
    let dragging = false;

    const cells = [];
    for (let fi = 0; fi < Fn; fi++) {
      const cell = document.createElement('div');
      cell.className = 'hw-cell';
      const img = document.createElement('img');
      img.src = `assets/hilbert/f${fi}.webp`;
      img.alt = `Multi-view frame ${fi} for 3D Hilbert windowing`;
      img.loading = 'lazy';
      img.decoding = 'async';
      const cv = document.createElement('canvas');
      const tag = document.createElement('span');
      tag.className = 'hw-tag';
      tag.textContent = `V${fi}`;
      cell.appendChild(img);
      cell.appendChild(cv);
      cell.appendChild(tag);
      hwGrid.appendChild(cell);

      const pickAt = e => {
        const rect = cv.getBoundingClientRect();
        if (!rect.width || !rect.height) return;
        const c = Math.max(0, Math.min(GW - 1, Math.floor(((e.clientX - rect.left) / rect.width) * GW)));
        const r = Math.max(0, Math.min(GH - 1, Math.floor(((e.clientY - rect.top) / rect.height) * GH)));
        const gi = fi * NP + r * GW + c;
        if (gi !== hwAnchor) {
          hwAnchor = gi;
          renderHilbertDemo();
        }
      };
      cv.addEventListener('pointerdown', e => {
        dragging = true;
        pickAt(e);
      });
      cv.addEventListener('pointermove', e => {
        if (dragging) pickAt(e);
      });

      const entry = { fi, cell, img, cv, w: 0, h: 0 };
      img.onload = () => { sizeCell(entry); drawCell(entry, currentState()); };
      cells.push(entry);
    }
    window.addEventListener('pointerup', () => { dragging = false; });
    window.addEventListener('pointercancel', () => { dragging = false; });

    function sizeCell(entry) {
      const rect = entry.cell.getBoundingClientRect();
      if (!rect.width || !rect.height) return false;
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const nw = Math.round(rect.width * dpr);
      const nh = Math.round(rect.height * dpr);
      if (entry.cv.width !== nw || entry.cv.height !== nh) {
        entry.cv.width = nw;
        entry.cv.height = nh;
      }
      entry.w = rect.width;
      entry.h = rect.height;
      entry.dpr = dpr;
      return true;
    }

    function currentState() {
      const ord = ORDERS[hwAxis];
      const posArr = POS[hwAxis];
      const aPos = posArr[hwAnchor];
      const wIdx = Math.floor(aPos / hwWin);
      const wStart = wIdx * hwWin;
      const wEnd = Math.min(M, wStart + hwWin);
      const winSet = new Set();
      const perFrame = new Int32Array(Fn);
      for (let s = wStart; s < wEnd; s++) {
        const gi = ord[s];
        winSet.add(gi);
        perFrame[Math.floor(gi / NP)]++;
      }
      return { posArr, aPos, wIdx, wStart, wEnd, winSet, perFrame };
    }

    function drawCell(entry, st) {
      if (!entry.w || !entry.h) return;
      const ctx = entry.cv.getContext('2d');
      ctx.setTransform(entry.dpr, 0, 0, entry.dpr, 0, 0);
      ctx.clearRect(0, 0, entry.w, entry.h);

      const pw = entry.w / GW;
      const ph = entry.h / GH;
      const base = entry.fi * NP;
      const isAll = hwMode === 'all';

      for (let r = 0; r < GH; r++) {
        const y = r * ph;
        for (let c = 0; c < GW; c++) {
          const gi = base + r * GW + c;
          const x = c * pw;
          if (XYZ[gi * 3] === INVALID_XYZ) continue;

          if (isAll) {
            const wi = Math.floor(st.posArr[gi] / hwWin);
            const col = WIN_PAL[wi % WIN_PAL.length];
            const alpha = wi === st.wIdx ? 0.56 : 0.34;
            ctx.fillStyle = `rgba(${col[0]},${col[1]},${col[2]},${alpha})`;
            ctx.fillRect(x, y, pw + 0.4, ph + 0.4);
          } else if (st.winSet.has(gi)) {
            ctx.fillStyle = 'rgba(30, 100, 178, 0.48)';
            ctx.fillRect(x, y, pw + 0.4, ph + 0.4);
          }

          if (gi === hwAnchor) {
            ctx.fillStyle = 'rgba(228, 128, 34, 0.94)';
            ctx.fillRect(x, y, pw, ph);
            ctx.strokeStyle = '#ffffff';
            ctx.lineWidth = 1.8;
            ctx.strokeRect(x + 0.9, y + 0.9, Math.max(1, pw - 1.8), Math.max(1, ph - 1.8));
          }
        }
      }
    }

    const presetBtns = [...document.querySelectorAll('#hw-presets button')];

    function renderHilbertDemo() {
      const st = currentState();
      const aFrame = Math.floor(hwAnchor / NP);
      const local = hwAnchor - aFrame * NP;
      const aRow = Math.floor(local / GW);
      const aCol = local % GW;
      const valid = XYZ[hwAnchor * 3] !== INVALID_XYZ;
      const xyzStr = valid
        ? `(${(XYZ[hwAnchor * 3] / 100).toFixed(2)}, ${(XYZ[hwAnchor * 3 + 1] / 100).toFixed(2)}, ${(XYZ[hwAnchor * 3 + 2] / 100).toFixed(2)}) m`
        : 'no depth (tail)';

      for (const entry of cells) {
        entry.cell.classList.toggle('anchorframe', entry.fi === aFrame);
        if (!entry.w) sizeCell(entry);
        drawCell(entry, st);
      }

      const activeViews = Array.from(st.perFrame).filter(v => v > 0).length;
      const nWins = Math.ceil(HW.valid_count / hwWin);
      const axisLbl = hwAxis === 'xyz' ? '(x, y, z)' : '(y, x, z)';
      hwInfo.innerHTML =
        `Query <code>V${aFrame} (${aRow}, ${aCol})</code> · 3D <code>${xyzStr}</code> · ` +
        `Window <code>#${st.wIdx + 1} / ${nWins}</code> · rank <code>[${st.wStart}, ${st.wEnd})</code> along <strong>${axisLbl}</strong> — spans <strong>${activeViews}/${Fn} views</strong>.`;

      const maxCnt = Math.max(1, ...st.perFrame);
      hwSpread.innerHTML = Array.from(st.perFrame, (cnt, fi) => {
        const pct = cnt ? Math.max(10, Math.round((cnt / maxCnt) * 100)) : 0;
        return `<div class="hw-bar${fi === aFrame ? ' is-anchor' : ''}">` +
          `<b>${cnt}</b>` +
          `<div class="hw-bar-track"><div class="hw-bar-fill" style="height:${pct}%"></div></div>` +
          `<small>V${fi}</small></div>`;
      }).join('');

      presetBtns.forEach(b => b.classList.toggle('active', +b.dataset.hwGi === hwAnchor));
    }

    document.querySelectorAll('[data-hw-mode]').forEach(btn => {
      btn.onclick = () => {
        hwMode = btn.dataset.hwMode;
        document.querySelectorAll('[data-hw-mode]').forEach(b => b.setAttribute('aria-pressed', String(b === btn)));
        renderHilbertDemo();
      };
    });
    document.querySelectorAll('[data-hw-axis]').forEach(btn => {
      btn.onclick = () => {
        hwAxis = btn.dataset.hwAxis;
        document.querySelectorAll('[data-hw-axis]').forEach(b => b.setAttribute('aria-pressed', String(b === btn)));
        renderHilbertDemo();
      };
    });
    document.querySelectorAll('[data-hw-win]').forEach(btn => {
      btn.onclick = () => {
        hwWin = +btn.dataset.hwWin;
        document.querySelectorAll('[data-hw-win]').forEach(b => b.setAttribute('aria-pressed', String(b === btn)));
        renderHilbertDemo();
      };
    });
    presetBtns.forEach(btn => {
      btn.onclick = () => {
        hwAnchor = +btn.dataset.hwGi;
        renderHilbertDemo();
      };
    });

    const syncAll = () => {
      cells.forEach(sizeCell);
      renderHilbertDemo();
    };
    window.addEventListener('resize', syncAll);
    requestAnimationFrame(syncAll);
    renderHilbertDemo();
  }
})();
