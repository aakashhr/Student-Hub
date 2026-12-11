/* StudentHub front-end: trie autocomplete in the top bar and small SVG charts (no external libraries). */
const NS = 'http://www.w3.org/2000/svg';
const C = {ink: '#16243a', muted: '#7a8699', line: '#e3e8f0', bar: '#2d5a8e', accent: '#f2a541', bad: '#c0392b', ok: '#1e8a5a'};

function el(tag, attrs = {}, text) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (text !== undefined) e.textContent = text;
  return e;
}

function svgBox(container, height) {
  const w = Math.max(320, container.clientWidth || 600);
  const svg = el('svg', {viewBox: `0 0 ${w} ${height}`, width: '100%', height});
  container.innerHTML = '';
  container.appendChild(svg);
  return [svg, w];
}

function niceScale(v, maxTicks = 5) {
  if (v <= 0) return [1, 1];
  const raw = v / maxTicks, p = Math.pow(10, Math.floor(Math.log10(raw)));
  const step = [1, 2, 5, 10].map(m => m * p).find(s => s >= raw);
  return [Math.ceil(v / step) * step, Math.round(Math.ceil(v / step))];
}
function niceMax(v) { return niceScale(v)[0]; }

function axes(svg, x0, y0, w, h, max, ticks = 4, yLabel = '') {
  if (max % 1 === 0 && max <= 1000) { const t = niceScale(max)[1]; if (t >= 2 && t <= 10) ticks = t; }
  for (let i = 0; i <= ticks; i++) {
    const y = y0 + h - (h * i) / ticks;
    svg.appendChild(el('line', {x1: x0, x2: x0 + w, y1: y, y2: y, stroke: C.line}));
    const v = (max * i) / ticks;
    svg.appendChild(el('text', {x: x0 - 6, y: y + 4, 'text-anchor': 'end', 'font-size': 11, fill: C.muted}, Number.isInteger(v) ? v : v.toFixed(1)));
  }
  if (yLabel) svg.appendChild(el('text', {x: 12, y: y0 + h / 2, transform: `rotate(-90 12 ${y0 + h / 2})`, 'text-anchor': 'middle', 'font-size': 11, fill: C.muted}, yLabel));
}

/* x-axis label: wraps onto two lines when it does not fit the slot */
function xLabel(svg, text, x, y, slot) {
  const t = el('text', {x, y, 'text-anchor': 'middle', 'font-size': 10.5, fill: C.muted});
  const fits = text.length * 5.6 < slot - 4;
  let lines = [text];
  if (!fits && text.includes(' ')) {
    const words = text.split(' '), half = Math.ceil(words.length / 2);
    lines = [words.slice(0, half).join(' '), words.slice(half).join(' ')];
  }
  lines.forEach((ln, i) => {
    const maxCh = Math.max(4, Math.floor((slot - 4) / 5.6));
    const sp = el('tspan', {x, dy: i ? 12 : 0}, ln.length > maxCh ? ln.slice(0, maxCh - 1) + '…' : ln);
    t.appendChild(sp);
  });
  svg.appendChild(t);
}

function tip(node, text) { node.appendChild(el('title', {}, text)); }

/* Vertical bar chart. data: [{label, value, bad?}] */
function barChart(container, data, opt = {}) {
  if (!container) return;
  const H = opt.height || 240;
  const [svg, W] = svgBox(container, H);
  const left = 46, right = 10, top = 14, bottom = 46;
  const w = W - left - right, h = H - top - bottom;
  const max = opt.max || niceMax(Math.max(...data.map(d => d.value), 1));
  axes(svg, left, top, w, h, max, 4, opt.yLabel);
  const slot = w / data.length, bw = Math.min(46, slot * 0.66);
  data.forEach((d, i) => {
    const bh = (h * d.value) / max, x = left + slot * i + (slot - bw) / 2, y = top + h - bh;
    const r = el('rect', {x, y, width: bw, height: Math.max(0, bh), rx: 3, fill: d.bad ? C.bad : (opt.color || C.bar)});
    tip(r, `${d.label}: ${d.value}`);
    svg.appendChild(r);
    if (data.length <= 14) svg.appendChild(el('text', {x: x + bw / 2, y: y - 4, 'text-anchor': 'middle', 'font-size': 11, fill: C.ink}, d.value));
    xLabel(svg, String(d.label), left + slot * i + slot / 2, top + h + 16, slot);
  });
  if (opt.refLine !== undefined) {
    const y = top + h - (h * opt.refLine) / max;
    svg.appendChild(el('line', {x1: left, x2: left + w, y1: y, y2: y, stroke: C.bad, 'stroke-dasharray': '4 3'}));
    svg.appendChild(el('text', {x: left + 4, y: y - 4, 'text-anchor': 'start', 'font-size': 10.5, fill: C.bad}, opt.refLabel || ''));
  }
  if (opt.xLabel) svg.appendChild(el('text', {x: left + w / 2, y: H - 6, 'text-anchor': 'middle', 'font-size': 11, fill: C.muted}, opt.xLabel));
}

/* Grouped bars: labels[], series [{name, color, values[]}] */
function groupedBars(container, labels, series, opt = {}) {
  if (!container) return;
  const H = opt.height || 240;
  const [svg, W] = svgBox(container, H);
  const left = 40, right = 10, top = 12, bottom = 40;
  const w = W - left - right, h = H - top - bottom;
  const max = opt.max || niceMax(Math.max(...series.flatMap(s => s.values)));
  axes(svg, left, top, w, h, max, 4);
  const slot = w / labels.length, gap = 2, bw = Math.min(26, (slot * 0.75) / series.length - gap);
  labels.forEach((lab, i) => {
    const gx = left + slot * i + (slot - (bw + gap) * series.length) / 2;
    series.forEach((s, j) => {
      const v = s.values[i], bh = (h * v) / max;
      const r = el('rect', {x: gx + j * (bw + gap), y: top + h - bh, width: bw, height: bh, rx: 2, fill: s.color});
      tip(r, `${lab} – ${s.name}: ${v}`);
      svg.appendChild(r);
    });
    xLabel(svg, lab, left + slot * i + slot / 2, top + h + 16, slot);
  });
}

/* Scatter: points [{x, y, name, roll_no}] */
function scatterChart(container, pts, opt = {}) {
  if (!container) return;
  const H = opt.height || 240;
  const [svg, W] = svgBox(container, H);
  const left = 40, right = 12, top = 10, bottom = 34;
  const w = W - left - right, h = H - top - bottom;
  const xmin = 50, xmax = 100, ymax = 10;
  axes(svg, left, top, w, h, ymax, 5, opt.yLabel);
  for (let x = xmin; x <= xmax; x += 10) {
    const px = left + ((x - xmin) / (xmax - xmin)) * w;
    svg.appendChild(el('text', {x: px, y: top + h + 15, 'text-anchor': 'middle', 'font-size': 10.5, fill: C.muted}, x));
  }
  const px75 = left + ((75 - xmin) / (xmax - xmin)) * w;
  svg.appendChild(el('line', {x1: px75, x2: px75, y1: top, y2: top + h, stroke: C.bad, 'stroke-dasharray': '4 3'}));
  pts.forEach(p => {
    const cx = left + ((p.x - xmin) / (xmax - xmin)) * w, cy = top + h - (p.y / ymax) * h;
    const c = el('circle', {cx, cy, r: 4.5, fill: p.x < 75 ? C.bad : C.bar, 'fill-opacity': 0.7, stroke: '#fff', 'stroke-width': 1});
    tip(c, `${p.name} (${p.roll_no}) – attendance ${p.x}%, CGPA ${p.y}`);
    c.style.cursor = 'pointer';
    c.addEventListener('click', () => location.href = '/students/' + p.roll_no);
    svg.appendChild(c);
  });
  if (opt.xLabel) svg.appendChild(el('text', {x: left + w / 2, y: H - 3, 'text-anchor': 'middle', 'font-size': 11, fill: C.muted}, opt.xLabel));
}

/* Binary tree from nested {label, balance, left, right} */
function treeChart(container, root) {
  if (!container || !root) return;
  const depth = n => n ? 1 + Math.max(depth(n.left), depth(n.right)) : 0;
  const D = depth(root), H = 60 + D * 58;
  const [svg, W] = svgBox(container, H);
  function draw(n, x, y, spread, lvl) {
    if (!n) return;
    for (const [child, dx] of [[n.left, -spread], [n.right, spread]]) {
      if (child) {
        svg.appendChild(el('line', {x1: x, y1: y, x2: x + dx, y2: y + 58, stroke: '#b9c5d6', 'stroke-width': 1.5}));
        draw(child, x + dx, y + 58, spread / 2, lvl + 1);
      }
    }
    const r = lvl === 0 ? 22 : 19;
    svg.appendChild(el('circle', {cx: x, cy: y, r, fill: lvl === 0 ? C.accent : '#fff', stroke: '#2d5a8e', 'stroke-width': 1.6}));
    svg.appendChild(el('text', {x, y: y + 4, 'text-anchor': 'middle', 'font-size': 11, 'font-weight': 700, fill: C.ink}, n.label));
    svg.appendChild(el('text', {x: x + r - 2, y: y - r + 4, 'font-size': 9.5, fill: C.muted}, n.balance));
  }
  draw(root, W / 2, 30, W / 4.4, 0);
}

/* ---------------- top-bar search with trie autocomplete ---------------- */
(function () {
  const input = document.getElementById('global-search'), list = document.getElementById('ac-list');
  if (!input) return;
  let timer, items = [], sel = -1;
  const render = () => {
    if (!items.length) { list.classList.remove('show'); return; }
    list.innerHTML = items.map((s, i) => `<a href="/students/${s.roll_no}" class="${i === sel ? 'sel' : ''}"><span><b>${s.name}</b></span><span class="meta">${s.roll_no} · ${s.department}</span></a>`).join('') +
      '<div class="note">Found with the trie: cost depends on the prefix length, not on the number of students.</div>';
    list.classList.add('show');
  };
  input.addEventListener('input', () => {
    clearTimeout(timer);
    const q = input.value.trim();
    if (!q) { items = []; render(); return; }
    timer = setTimeout(() => fetch('/api/autocomplete?q=' + encodeURIComponent(q)).then(r => r.json()).then(d => { items = d.results; sel = -1; render(); }), 110);
  });
  input.addEventListener('keydown', e => {
    if (!items.length) return;
    if (e.key === 'ArrowDown') { sel = Math.min(items.length - 1, sel + 1); render(); e.preventDefault(); }
    if (e.key === 'ArrowUp') { sel = Math.max(-1, sel - 1); render(); e.preventDefault(); }
    if (e.key === 'Enter' && sel >= 0) { location.href = '/students/' + items[sel].roll_no; e.preventDefault(); }
    if (e.key === 'Escape') { items = []; render(); }
  });
  document.addEventListener('click', e => { if (!e.target.closest('.search-wrap')) list.classList.remove('show'); });
})();
