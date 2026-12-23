/* NeuralSeek decks: locked behavior for templates/deck.html. Do not edit per deck.
   1. mAIstro keeps its spelling inside uppercase labels.
   2. s-diagram: places the nodes on a grid and draws exactly the wires that the slide declares.
   3. Notes and statement subtitles sit close to the content above them (no hole in the middle of the slide). */
(() => {
  const issues = [];
  const run = () => {
    const frames = [...document.querySelectorAll('.frame.fmt-slide')];
    frames.forEach((fr, i) => {
      // 1. mAIstro
      const w = document.createTreeWalker(fr, NodeFilter.SHOW_TEXT), hits = [];
      while (w.nextNode()) if (/mAIstro/.test(w.currentNode.data) && getComputedStyle(w.currentNode.parentElement).textTransform === 'uppercase') hits.push(w.currentNode);
      hits.forEach(t => {
        const f = document.createDocumentFragment();
        t.data.split(/(mAIstro)/).forEach(p => { if (p === 'mAIstro') { const s = document.createElement('span'); s.className = 'nc'; s.textContent = p; f.append(s); } else if (p) f.append(p); });
        t.replaceWith(f);
      });
      const F = fr.getBoundingClientRect(), box = e => { const r = e.getBoundingClientRect(); return { l: r.left - F.left, t: r.top - F.top, r: r.right - F.left, b: r.bottom - F.top }; };
      const notes = fr.querySelector('.notes');
      // 2. diagram
      const dg = fr.querySelector('.dg');
      if (dg) diagram(fr, dg, notes ? box(notes).t - 40 : 940, m => issues.push(`frame ${i + 1}: ${m}`));
      // 3. close the hole above the notes / the statement subtitle
      if (notes && !dg && !fr.classList.contains('s-canvas')) {
        const body = [...fr.querySelectorAll('.steps,.rows,.table,.bound')].map(e => box(e).b), n = box(notes);
        if (body.length) { const top = Math.max(...body) + 56; if (n.t > top) { notes.style.bottom = 'auto'; notes.style.top = top + 'px'; } }
      }
      const st = fr.classList.contains('s-statement') && fr.querySelector('.sub');
      if (st) st.style.top = Math.max(box(fr.querySelector('.headline')).b + 48, 460) + 'px';
    });
    window.__nsDeck = { issues };
  };

  const diagram = (fr, dg, bottom, bad) => {
    const W = 1680, cols = +dg.dataset.cols || 4, gapX = { 2: 200, 3: 140, 4: 116, 5: 84 }[cols];
    if (!gapX) { bad(`diagram has data-cols="${cols}" (use 2 to 5).`); return; }
    const top0 = 280, H = bottom - top0, cw = (W - gapX * (cols - 1)) / cols, N = {};
    const nodes = [...dg.querySelectorAll('.dn')], groups = [...dg.querySelectorAll('.dgrp')], wires = [...dg.querySelectorAll('.dw')];
    nodes.forEach(n => { n.style.width = cw + 'px'; const [c, r] = n.dataset.at.split(',').map(Number); N[n.dataset.id] = { el: n, c, r }; if (!(c >= 1 && c <= cols)) bad(`node "${n.dataset.id}" is in column ${c} of ${cols}.`); });
    // real UI nodes: same height, so that they keep the same scale
    const ui = nodes.filter(n => n.classList.contains('ui')).map(n => [n, n.querySelector('img')]).filter(([, m]) => m && m.naturalWidth);
    if (ui.length) { const hh = Math.min(120, ...ui.map(([, m]) => cw * m.naturalHeight / m.naturalWidth)); ui.forEach(([n, m]) => { n.style.width = hh * m.naturalWidth / m.naturalHeight + 'px'; if (!m.alt) bad(`real node "${n.dataset.id}" needs its name in alt.`); }); }
    const h = Math.max(...nodes.map(n => n.offsetHeight)), rows = Math.max(...Object.values(N).map(n => n.r));
    const back = wires.filter(w => w.classList.contains('back')).length ? 100 : 0;
    const lastInGroup = groups.some(g => g.dataset.has.split(/\s+/).some(k => N[k] && N[k].r === rows));
    const pad = lastInGroup ? 24 : 0, room = H - back - pad;
    const gapY = rows > 1 ? Math.min(120, (room - rows * h) / (rows - 1)) : 0;
    if (rows > 1 && gapY < 48) bad(`diagram is too tall: ${Math.round(gapY)} px between rows (min 48). Use fewer rows or more columns.`);
    const used = rows * h + (rows - 1) * gapY + back + pad, y0 = Math.max(0, Math.min((H - used) / 2, 90));
    dg.style.cssText = `position:absolute;left:120px;top:${top0}px;width:${W}px;height:${H}px`;
    const B = {};
    for (const [k, n] of Object.entries(N)) {
      const nw = n.el.classList.contains('ui') ? parseFloat(n.el.style.width) : cw, x = (n.c - 1) * (cw + gapX) + (cw - nw) / 2, y = y0 + (n.r - 1) * (h + gapY);
      Object.assign(n.el.style, { left: x + 'px', top: y + 'px', height: h + 'px' });
      B[k] = { l: x, t: y, r: x + nw, b: y + h, node: true };
      if (n.el.scrollWidth > n.el.clientWidth + 1) bad(`text does not fit in node "${k}". Use fewer columns.`);
    }
    groups.forEach(g => {
      const m = g.dataset.has.split(/\s+/).map(k => B[k]);
      if (m.some(x => !x)) { bad(`group "${g.dataset.id}" lists a node that does not exist.`); return; }
      const b = { l: Math.min(...m.map(x => x.l)) - 24, t: Math.min(...m.map(x => x.t)) - 52, r: Math.max(...m.map(x => x.r)) + 24, b: Math.max(...m.map(x => x.b)) + 24 };
      Object.assign(g.style, { left: b.l + 'px', top: b.t + 'px', width: b.r - b.l + 'px', height: b.b - b.t + 'px' });
      const cs = [...new Set(g.dataset.has.split(/\s+/).map(k => N[k].c))].sort();
      if (cs[cs.length - 1] - cs[0] > cs.length - 1) bad(`group "${g.dataset.id}" has an empty column inside. Put its nodes in neighboring columns.`);
      B[g.dataset.id] = b;
    });
    const NS = 'http://www.w3.org/2000/svg', svg = document.createElementNS(NS, 'svg');
    svg.setAttribute('width', W); svg.setAttribute('height', H); svg.setAttribute('class', 'dsvg');
    const labels = [];
    wires.forEach(w => {
      const a = B[w.dataset.from], b = B[w.dataset.to], id = `${w.dataset.from} to ${w.dataset.to}`;
      if (!a || !b) { bad(`wire ${id} points to a node that does not exist.`); return; }
      const ax = (a.l + a.r) / 2, ay = (a.t + a.b) / 2, bx = (b.l + b.r) / 2, by = (b.t + b.b) / 2;
      let p, lab;
      const over = Math.min(a.r, b.r) - Math.max(a.l, b.l) > 40;           // share a column
      const level = Math.min(a.b, b.b) - Math.max(a.t, b.t) > 40;          // share a row
      if (w.classList.contains('back')) { const y = Math.max(a.b, b.b) + 44, ax = a.l + (a.r - a.l) * .25; p = [[ax, a.b], [ax, y], [bx, y], [bx, b.b]]; lab = { x: (ax + bx) / 2, y: y + 12, m: 'bc' }; }
      else if (over) { const x = b.node ? (a.node ? Math.min(Math.max(ax, b.l + 40), b.r - 40) : bx) : ax, d = by > ay; p = [[x, d ? a.b : a.t], [x, d ? b.t : b.b]]; lab = { x: x + 16, y: (p[0][1] + p[1][1]) / 2, m: 'r' }; }
      else if (level) { const d = bx > ax, y = Math.min(Math.max(ay, b.t + 24), b.b - 24); p = [[d ? a.r : a.l, y], [d ? b.l : b.r, y]]; lab = { x: (p[0][0] + p[1][0]) / 2, y: y - 12, m: 'tc', w: Math.abs(p[1][0] - p[0][0]) }; }
      else { const d = bx > ax, x1 = d ? a.r : a.l, x2 = d ? b.l : b.r, m = d ? x2 - gapX / 2 : x2 + gapX / 2; p = [[x1, ay], [m, ay], [m, by], [x2, by]]; lab = { x: m, y: (ay + by) / 2, m: 'c' }; }
      const e = document.createElementNS(NS, 'path'), q = p[p.length - 1], s = p[p.length - 2], ux = Math.sign(q[0] - s[0]), uy = Math.sign(q[1] - s[1]);
      e.setAttribute('d', 'M' + p.map(c => c.join(' ')).join('L')); if (w.classList.contains('dash')) e.setAttribute('stroke-dasharray', '8 8');
      const hd = document.createElementNS(NS, 'path'); hd.setAttribute('class', 'hd');
      hd.setAttribute('d', `M${q[0]} ${q[1]}L${q[0] - ux * 14 - uy * 8} ${q[1] - uy * 14 - ux * 8}L${q[0] - ux * 14 + uy * 8} ${q[1] - uy * 14 + ux * 8}Z`);
      svg.append(e, hd);
      for (let k = 1; k < p.length; k++) {
        const g = { l: Math.min(p[k][0], p[k - 1][0]), r: Math.max(p[k][0], p[k - 1][0]), t: Math.min(p[k][1], p[k - 1][1]), b: Math.max(p[k][1], p[k - 1][1]) };
        for (const [n, x] of Object.entries(B)) if (x.node && x !== a && x !== b && g.l < x.r - 1 && g.r > x.l + 1 && g.t < x.b - 1 && g.b > x.t + 1) bad(`wire ${id} crosses node "${n}". Move the nodes to other cells.`);
      }
      if (!w.textContent.trim()) { w.style.display = 'none'; return; }
      w.style.left = lab.x + 'px'; w.style.top = lab.y + 'px';
      w.style.transform = { bc: 'translate(-50%,0)', tc: 'translate(-50%,-100%)', r: 'translate(0,-50%)', c: 'translate(-50%,-50%)' }[lab.m];
      if (lab.w && w.offsetWidth > lab.w - 4) bad(`label "${w.textContent.trim()}" is wider than its wire. Use fewer columns.`);
      labels.push(w);
    });
    dg.prepend(svg);
    const D = dg.getBoundingClientRect();
    labels.forEach(w => { const r = w.getBoundingClientRect(), g = { l: r.left - D.left, r: r.right - D.left, t: r.top - D.top, b: r.bottom - D.top };
      for (const [n, x] of Object.entries(B)) if (x.node && g.l < x.r - 1 && g.r > x.l + 1 && g.t < x.b - 1 && g.b > x.t + 1) bad(`label "${w.textContent.trim()}" overlaps node "${n}".`); });
  };
  const go = () => document.fonts.ready.then(() => requestAnimationFrame(run));
  document.readyState === 'complete' ? go() : addEventListener('load', go);
})();
