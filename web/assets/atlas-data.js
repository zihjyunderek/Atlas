/* Atlas data items on a page: loading, number formats, the district map, the line chart with its crosshair,
   the time slider and the exports. Values come from web/data/js/<ticker>.js, the same
   numbers as web/data/<ticker>.csv; shapes come from data/js/geo.js. Words follow the page's language. */
(() => {
  const A = (window.ATLAS = window.ATLAS || {});
  const NS = 'http://www.w3.org/2000/svg';
  const root = new URL('../', document.currentScript.src).href;          // the site's root, from this file's own address
  const en = document.documentElement.lang === 'en';
  const tr = (A.tr = (english, chinese) => (en ? english : chinese));
  const store = {}, waiting = {};
  if (en && A.cat) A.cat.forEach((c) => Object.assign(c, c.en));         // names, units and notes in English
  A.csvOf = (ticker) => `${root}data/${ticker}.csv`;
  const still = matchMedia('(prefers-reduced-motion: reduce)');
  A.item = (t) => A.cat.find((c) => c.t === t);
  A.put = (t, v) => { store[t] = v; (waiting[t] || []).forEach((f) => f(v)); delete waiting[t]; };
  A.load = (t) => (store[t] ? Promise.resolve(store[t]) : new Promise((ok, no) => {
    if (!waiting[t]) {
      waiting[t] = [];
      const s = document.createElement('script');
      s.src = `${root}data/js/${t}.js`;
      s.onerror = () => no(new Error(`${t} did not load`));
      document.head.append(s);
    }
    waiting[t].push(ok);
  }));
  const el = (A.el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; });
  const sv = (tag, attrs, text) => { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); if (text !== undefined) e.textContent = text; return e; };

  /* ---- names, periods, numbers ---- */
  A.tidy = (s) => s.replace(/臺/g, '台');
  const english = Object.fromEntries(A.counties || []);
  A.isTown = (p) => !!(A.places && A.places[p]);
  A.county = (c) => tr(english[c], A.tidy(c));                             // Taipei, or 台北市
  A.short = (c) => tr(english[c], A.tidy(c).replace(/[縣市]$/, (m) => (/新竹|嘉義/.test(c) ? m : '')));
  A.town = (p) => tr(A.places[p][2], A.tidy(A.places[p][1]));              // Da'an, or 大安區
  const whole = (p) => A.places[p][0] === A.places[p][1];                 // a city that is one unit
  A.name = (p) => (p === 'TW' ? tr('Taiwan', '全台') : !A.isTown(p) ? A.county(p) : whole(p) ? A.county(A.places[p][0]) : tr(`${A.town(p)}, ${A.short(A.places[p][0])}`, `${A.short(A.places[p][0])} ${A.town(p)}`));
  A.when = (p) => p.replace('Q', ' Q').replace('-', '/');
  A.num = (it, v) => (v === null || v === undefined ? '' : v.toLocaleString('en-US', { minimumFractionDigits: it.dec, maximumFractionDigits: it.dec }) + (it.unit === '%' ? '%' : ''));
  const sign = (v, d, tail) => `${v > 0 ? '+' : ''}${v.toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d })}${tail}`;
  A.diff = (it, v) => (v === null || v === undefined ? '' : it.chg === 'pct' ? sign(v, 1, '%') : sign(v, Math.max(it.dec, 1), it.chg === 'pp' ? ' pp' : ''));
  A.fmt = (it, v, mode) => (mode && mode !== 'val' ? A.diff(it, v) : A.num(it, v));

  /* the value of a place at period i ('val'), or its change over a year ('chg') */
  A.base = (it, i) => i - it.step;
  A.at = (it, vals, place, i, mode) => {
    const row = vals[place];
    if (!row) return null;
    const v = row[i];
    if (!mode || mode === 'val') return v ?? null;
    const b = row[A.base(it, i)];
    if (v === null || v === undefined || b === null || b === undefined || (it.min && Math.min(b, v) < it.min)) return null;
    return it.chg === 'pct' ? 100 * (v / b - 1) : v - b;
  };
  const SEQ = ['--seq-1', '--seq-2', '--seq-3', '--seq-4', '--seq-5'], DIV = ['--neg-3', '--neg-2', '--neg-1', '--pos-1', '--pos-2', '--pos-3'];
  A.breaks = (it, mode) => (mode === 'chg' ? [-2 * it.cb, -it.cb, 0, it.cb, 2 * it.cb] : it.br);
  /* inside one county: round breaks near the quintiles of its own districts, latest period, so near-equal districts still separate */
  A.local = (it, vals, county) => {
    const v = Object.keys(A.places).filter((t) => A.places[t][0] === county).map((t) => A.at(it, vals, t, it.p.length - 1)).filter((x) => x !== null).sort((a, b) => a - b);
    if (v.length < 8) return it.br;
    const step = 10 ** Math.floor(Math.log10((v[v.length - 1] - v[0]) / 6 || 1)), b = [0.2, 0.4, 0.6, 0.8].map((k) => +(Math.round(v[Math.floor(k * v.length)] / step) * step).toFixed(4));
    return new Set(b).size === 4 ? b : it.br;
  };
  A.few = (it) => (it.min || it.every === 'window' || it.t === 'AFF.PIR' ? tr('Too few records', '筆數不足') : tr('No data', '無資料'));
  A.colour = (it, v, mode, br) => (v === null || v === undefined ? '--data-none' : (mode && mode !== 'val' ? DIV : SEQ)[(br || A.breaks(it, mode)).filter((b) => v >= b).length]);
  A.legend = (box, it, mode, br, cut) => {
    const ch = mode && mode !== 'val', b = br || A.breaks(it, mode), f = (v) => `${ch && v > 0 ? '+' : ''}${(+v.toFixed(4)).toLocaleString('en-US')}${ch ? (it.chg === 'pct' ? '%' : it.chg === 'pp' ? ' pp' : '') : it.unit === '%' ? '%' : ''}`, cols = ch ? DIV : SEQ;
    const names = [tr(`Under ${f(b[0])}`, `低於 ${f(b[0])}`), ...b.slice(1).map((v, i) => tr(`${f(b[i])} to ${f(v)}`, `${f(b[i])} 至 ${f(v)}`)), tr(`${f(b[b.length - 1])} and over`, `${f(b[b.length - 1])} 以上`)];
    A.key = [...cols.map((c, i) => [c, names[i]]), ['--data-none', A.few(it)], ...(cut ? [['--data-out', tr('Out of range', '範圍外')]] : [])];
    box.replaceChildren(...A.key.map(([c, n]) => { const li = el('li'), i = el('i'); i.style.background = `var(${c})`; li.append(i, n); return li; }));
  };

  /* ---- a hover label kept inside its box ---- */
  A.tip = (box) => {
    const t = el('div', 'tip');
    t.hidden = true;
    box.append(t);
    return { hide: () => { t.hidden = true; }, show: (title, rows, x, y) => {
      t.replaceChildren(el('b', '', title), ...rows.map(([n, v, k]) => { const s = el('span', k || ''); if (k) s.append(el('i')); s.append(n, el('em', '', v)); return s; }));
      t.hidden = false;
      const w = t.offsetWidth, h = t.offsetHeight;
      t.style.left = `${x + 14 + w > box.clientWidth ? Math.max(0, x - w - 14) : x + 14}px`;
      t.style.top = `${Math.max(0, Math.min(y - h / 2, box.clientHeight - h))}px`;
    } };
  };

  /* ---- the map ---- */
  A.Map = class {
    constructor(box, o = {}) {
      const g = A.geo;
      this.box = box; this.o = o; this.W = o.w || 640; this.H = o.h || 640; this.pad = o.pad ?? 12;
      this.svg = sv('svg', { viewBox: `0 0 ${this.W} ${this.H}`, role: 'img', 'aria-label': tr('Map of Taiwan by district', '台灣行政區地圖') });
      this.world = sv('g', { class: 'world' });
      this.paths = {};
      for (const [code, d] of Object.entries(g.d)) { if (!d[0]) continue; const p = sv('path', { d: d[0], class: 'd', 'data-t': code }); this.paths[code] = p; this.world.append(p); }
      this.borders = sv('path', { class: 'cb', d: Object.values(g.counties).map((c) => c.d).join('') });
      this.world.append(this.borders);
      for (const s of g.insets) { const [a, b, c, d] = s.box; this.world.append(sv('rect', { class: 'inset', x: a, y: b, width: c - a, height: d - b })); this.world.append(sv('text', { class: 'inset-name', x: a + 24, y: b - 28 }, A.short(s.county))); }
      this.labels = sv('g', { class: 'names' });
      this.svg.append(this.world, this.labels);
      box.append(this.svg);
      this.tip = A.tip(box);
      this.svg.addEventListener('pointermove', (e) => this.hover(e));
      this.svg.addEventListener('pointerleave', () => { this.tip.hide(); this.mark(null, 'hov'); o.onhover?.(null); });
      this.svg.addEventListener('click', (e) => { if (this.moved) return; const c = e.target.dataset?.t; if (c) o.onpick?.(c); });
      this.svg.addEventListener('dblclick', (e) => { const c = e.target.dataset?.t; if (c) o.oncounty?.(A.places[c][0]); });
      this.drag();
      this.view(o.box || this.whole(), true);
    }
    whole() { return [120, 0, this.W > 0 ? A.geo.width : 0, A.geo.height]; }
    view(b, now) {
      const k = Math.min((this.W - 2 * this.pad) / (b[2] - b[0]), (this.H - 2 * this.pad) / (b[3] - b[1]));
      this.set(k, this.W / 2 - k * (b[0] + b[2]) / 2, this.H / 2 - k * (b[1] + b[3]) / 2, now);
    }
    set(k, x, y, now) {
      this.k = k; this.x = x; this.y = y;
      this.world.style.transition = now || still.matches ? 'none' : '';
      this.world.style.transform = `translate(${x}px, ${y}px) scale(${k})`;
      this.svg.classList.toggle('is-near', k > 0.3);
      clearTimeout(this.lt);
      this.labels.replaceChildren();
      this.lt = setTimeout(() => this.name(), now ? 0 : 560);
    }
    zoom(f) { const cx = this.W / 2, cy = this.H / 2, k = Math.max(0.1, Math.min(3, this.k * f)), r = k / this.k; this.set(k, cx - (cx - this.x) * r, cy - (cy - this.y) * r); }
    county(c) { this.focus = c; this.view(c ? A.fitCounty(c) : this.whole()); for (const [t, p] of Object.entries(this.paths)) p.classList.toggle('far', !!c && A.places[t][0] !== c); }
    drag() {
      let s = null;
      this.svg.addEventListener('pointerdown', (e) => { this.moved = false; if (e.pointerType === 'mouse') s = [e.clientX, e.clientY, this.x, this.y]; });
      addEventListener('pointermove', (e) => { if (!s) return; const r = this.W / this.svg.clientWidth, dx = (e.clientX - s[0]) * r, dy = (e.clientY - s[1]) * r; if (Math.abs(dx) + Math.abs(dy) > 5) { this.moved = true; this.set(this.k, s[2] + dx, s[3] + dy, true); } });
      addEventListener('pointerup', () => { s = null; });
    }
    /* names of the districts large enough at this zoom, none over another */
    name() {
      this.labels.replaceChildren();
      if (this.o.names === false || this.k < 0.3 || this.svg.clientWidth < 420) return;
      const s = Math.max(1, this.H / Math.min(this.svg.clientWidth, this.svg.clientHeight));       // the names keep their size on a small map
      this.labels.style.fontSize = `${12.5 * s}px`;
      const used = [], list = Object.entries(A.geo.d).filter(([t, d]) => d[0] && (!this.focus || A.places[t][0] === this.focus)).map(([t, d]) => [t, d, (d[5] - d[3]) * (d[6] - d[4])]).sort((a, b) => b[2] - a[2]);
      for (const [t, d] of list) {
        const text = A.town(t), w = (en ? 7.8 : 12.4) * text.length * s, x = this.x + this.k * d[1], y = this.y + this.k * d[2];
        if ((d[5] - d[3]) * this.k < w + 3 || (d[6] - d[4]) * this.k < 17 * s || x < w / 2 || x > this.W - w / 2 || y < 12 * s || y > this.H - 8 * s) continue;
        if (used.some((u) => Math.abs(u[0] - x) < (u[2] + w) / 2 + 2 && Math.abs(u[1] - y) < 15 * s)) continue;
        used.push([x, y, w]);
        this.labels.append(sv('text', { x, y: y + 4 * s, 'text-anchor': 'middle' }, text));
      }
    }
    paint(it, vals, i, mode, br, inside) {
      this.now = { it, vals, i, mode };
      for (const [t, p] of Object.entries(this.paths)) {
        const v = A.at(it, vals, t, i, mode);
        p.style.fill = `var(${v !== null && inside && !inside(v) ? '--data-out' : A.colour(it, v, mode, br)})`;
      }
    }
    mark(code, cls = 'on') { this.svg.querySelectorAll(`.d.${cls}`).forEach((p) => p.classList.remove(cls)); const p = this.paths[code]; if (p) { p.classList.add(cls); this.world.insertBefore(p, this.borders); } }
    hover(e) {
      const c = e.target.dataset?.t, n = this.now;
      if (!c || !n) { this.tip.hide(); return; }
      const b = this.box.getBoundingClientRect(), rows = [[n.it.name, A.num(n.it, A.at(n.it, n.vals, c, n.i)) || A.few(n.it)]], d = A.at(n.it, n.vals, c, n.i, 'chg');
      if (d !== null) rows.push([tr(`Against ${A.when(n.it.p[A.base(n.it, n.i)])}`, `較 ${A.when(n.it.p[A.base(n.it, n.i)])}`), A.diff(n.it, d)]);
      this.tip.show(A.name(c), rows, e.clientX - b.left, e.clientY - b.top);
      this.o.onhover?.(c);
    }
  };
  /* a county's view: the districts where people live, so empty mountains do not shrink the towns */
  A.fitCounty = (c) => {
    const inset = A.geo.insets.find((s) => s.county === c);
    if (inset) return inset.box;
    const ts = Object.keys(A.places).filter((t) => A.places[t][0] === c && A.geo.d[t][0]);
    const areas = ts.map((t) => { const d = A.geo.d[t]; return (d[5] - d[3]) * (d[6] - d[4]); }).sort((a, b) => a - b), mid = areas[Math.floor(areas.length / 2)];
    const keep = ts.filter((t) => { const d = A.geo.d[t]; return ts.length < 14 || (d[5] - d[3]) * (d[6] - d[4]) < 9 * mid; }), b = [1e9, 1e9, -1e9, -1e9];
    keep.forEach((t) => { const d = A.geo.d[t]; b[0] = Math.min(b[0], d[3]); b[1] = Math.min(b[1], d[4]); b[2] = Math.max(b[2], d[5]); b[3] = Math.max(b[3], d[6]); });
    return b;
  };

  /* ---- lines over time, drawn at the width of their box ---- */
  const ticks = (lo, hi, n) => { const m = 10 ** Math.floor(Math.log10((hi - lo) / n)), c = (s) => Math.floor(hi / s + 1e-9) - Math.ceil(lo / s - 1e-9) + 1, st = [0.5, 1, 2, 2.5, 5, 10].map((x) => x * m).sort((a, b) => Math.abs(c(a) - n) - Math.abs(c(b) - n) || a - b)[0], out = []; for (let v = Math.ceil(lo / st - 1e-9) * st; v <= hi + 1e-9; v += st) out.push(+v.toFixed(6)); return out; };
  A.lines = (box, o) => {
    box._o = o;
    if (!box._ro) {
      box._ro = new ResizeObserver(() => box._draw());
      box._tip = null;
      box._draw = () => {
        const { it, periods, series, mode, at, mark } = box._o, w = Math.round(box.clientWidth), h = box._o.h || 220;
        if (!w) return;
        const f = (v) => A.fmt(it, v, mode), all = series.flatMap((s) => s.v).filter((v) => v !== null && v !== undefined);
        box.replaceChildren();
        if (!all.length) { box.append(el('p', 'none', tr('Too few records here to draw a line.', '這個行政區的筆數不足，沒有可畫的數值。'))); return; }
        let lo = Math.min(...all), hi = Math.max(...all);
        const pad = (hi - lo || Math.abs(hi) || 1) * 0.08; lo -= pad; hi += pad;
        if (mode && mode !== 'val') { lo = Math.min(lo, 0); hi = Math.max(hi, 0); } else if (lo < 0) lo = 0;
        const tk = ticks(lo, hi, 4), tw = (t) => [...t].reduce((a, c) => a + (c.charCodeAt(0) > 0x2e7f ? 12.5 : 6.7), 0), n = periods.length;
        const ends = series.map((s) => { const i = s.v.findLastIndex((v) => v !== null && v !== undefined); return i < 0 ? null : { s, i, v: s.v[i], t: s.name }; }).filter(Boolean);
        const L = Math.ceil(Math.max(...tk.map((t) => tw(f(t))))) + 8, R = w - Math.ceil(Math.max(...ends.map((e) => tw(e.t)))) - 16, T = 14, B = h - 24, X = (i) => L + (i / Math.max(1, n - 1)) * (R - L), Y = (v) => B - ((v - lo) / (hi - lo)) * (B - T);
        const g = sv('svg', { viewBox: `0 0 ${w} ${h}`, width: w, height: h, role: 'img', 'aria-label': tr(`${it.name} over time`, `${it.name}走勢`) });
        tk.forEach((t) => g.append(sv('line', { class: mode && mode !== 'val' && t === 0 ? 'rf0' : 'gl', x1: L, x2: R, y1: Y(t), y2: Y(t) }), sv('text', { class: 'ax', x: L - 6, y: Y(t) + 4, 'text-anchor': 'end' }, f(t))));
        const every = Math.max(1, Math.ceil((n * 58) / (R - L)));
        for (let i = n - 1; i >= 0; i -= every) { g.append(sv('text', { class: 'ax', x: Math.min(Math.max(X(i), 24), w - 26), y: h - 6, 'text-anchor': 'middle' }, A.when(periods[i]))); }
        if (mark && periods.includes(mark[0])) { const x = X(periods.indexOf(mark[0])); g.append(sv('line', { class: 'mk', x1: x, x2: x, y1: 4, y2: B }), sv('text', { class: 'mt', x: x - 5, y: 12, 'text-anchor': 'end' }, mark[1])); }
        if (at !== undefined && at !== null) g.append(sv('line', { class: 'nowline', x1: X(at), x2: X(at), y1: T, y2: B }));
        series.forEach((s) => { let d = '', pen = false; s.v.forEach((v, i) => { if (v === null || v === undefined) { pen = false; return; } d += `${pen ? 'L' : 'M'}${X(i).toFixed(1)} ${Y(v).toFixed(1)}`; pen = true; }); g.append(sv('path', { class: `s ${s.k}`, d })); if (at >= 0 && s.v[at] !== null && s.v[at] !== undefined) g.append(sv('circle', { class: `e ${s.k}`, cx: X(at), cy: Y(s.v[at]), r: 3.4 })); });
        const ys = ends.map((e) => Y(e.v)), order = ys.map((_, i) => i).sort((a, b) => ys[a] - ys[b]), ly = order.map((i) => ys[i]);
        for (let r = 0; r < 60; r++) for (let i = 0; i + 1 < ly.length; i++) { const s = 15 - (ly[i + 1] - ly[i]); if (s > 0) { ly[i] -= s / 2; ly[i + 1] += s / 2; } }
        order.forEach((i, j) => g.append(sv('text', { class: `lb ${ends[i].s.k}`, x: X(ends[i].i) + 9, y: Math.min(ly[j], B) + 4 }, ends[i].t)));
        const wrap = el('div', 'lines'); wrap.append(g); box.append(wrap);
        const tip = A.tip(wrap), rule = el('div', 'xh-line'); rule.hidden = true; wrap.append(rule);
        g.addEventListener('pointermove', (e) => {
          const r = g.getBoundingClientRect(), i = Math.max(0, Math.min(n - 1, Math.round(((e.clientX - r.left - L) / (R - L)) * (n - 1))));
          rule.hidden = false; rule.style.cssText = `left:${X(i)}px;top:${T}px;height:${B - T}px`;
          tip.show(A.when(periods[i]), series.map((s) => [s.name, f(s.v[i]) || A.few(it), s.k]), X(i), e.clientY - r.top);
        });
        g.addEventListener('pointerleave', () => { tip.hide(); rule.hidden = true; });
        if (box._o.onperiod) g.addEventListener('click', (e) => { const r = g.getBoundingClientRect(); box._o.onperiod(Math.max(0, Math.min(n - 1, Math.round(((e.clientX - r.left - L) / (R - L)) * (n - 1))))); });
      };
      box._ro.observe(box);
    }
    box._draw();
  };

  /* ---- places from the highest value to the lowest ---- */
  A.ranked = (it, vals, i, mode, county) => Object.keys(A.places).filter((t) => !county || A.places[t][0] === county).map((t) => [t, A.at(it, vals, t, i, mode)]).filter((r) => r[1] !== null).sort((a, b) => b[1] - a[1]);

  /* a period in words: the four quarters to a date, or the date */
  A.span = (it, i) => (it.every === 'window' ? tr(`Four quarters to ${A.when(it.p[i])}`, `截至 ${A.when(it.p[i])} 的四季`) : A.when(it.p[i]));

  /* ---- time slider with Play ---- */
  A.slider = (box, o) => {
    const play = el('button', 'btn ghost play', 'Play'), r = el('input'), out = el('output');
    let timer = 0;
    play.type = 'button'; r.type = 'range'; r.min = 0; r.step = 1; r.setAttribute('aria-label', tr('Period', '期間'));
    box.append(play, r, out);
    const stop = () => { clearInterval(timer); timer = 0; play.textContent = 'Play'; };
    r.addEventListener('input', () => { stop(); o.onchange(+r.value); });
    play.addEventListener('click', () => {
      if (timer) { stop(); return; }
      if (+r.value >= +r.max) o.onchange(+r.min);
      play.textContent = 'Pause';
      timer = setInterval(() => { const v = +r.value + 1; if (v > +r.max) { stop(); return; } o.onchange(v); }, 750);
    });
    return { stop, set: (it, i, lo, hi) => { r.min = lo; r.max = hi; r.value = i; out.textContent = A.span(it, i); } };
  };

  /* ---- exports: the CSV beside the page, and a copy to the clipboard ---- */
  A.csv = (rows) => rows.map((r) => r.map((c) => (c === null || c === undefined ? '' : /[",\n]/.test(c) ? `"${String(c).replace(/"/g, '""')}"` : c)).join(',')).join('\n');
  A.copy = (button, text) => { const was = button.textContent; navigator.clipboard.writeText(text).then(() => { button.textContent = 'Copied'; }, () => { button.textContent = 'Copy failed'; }).finally(() => setTimeout(() => { button.textContent = was; }, 1400)); };
  /* a file for the reader */
  A.save = (name, data) => {
    const blob = data instanceof Blob ? data : new Blob([`\ufeff${data}`], { type: 'text/csv' });
    const a = el('a'); a.href = URL.createObjectURL(blob); a.download = name; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 4000);
  };

  /* the map as a picture: the view on screen with its title, legend and source, at three times the size */
  A.png = (map, o) => {
    const css = getComputedStyle(document.documentElement), col = (v) => css.getPropertyValue(v).trim(), R = 3, W = map.W, top = 62, foot = 78, c = el('canvas'), g = c.getContext('2d'), font = (px, w = 450) => `${w} ${px}px ${css.getPropertyValue('--serif')}`;
    const resolve = (v) => { const d = el('i'); d.style.color = v; document.body.append(d); const x = getComputedStyle(d).color; d.remove(); return x; };
    c.width = W * R; c.height = (top + map.H + foot) * R; g.scale(R, R);
    g.fillStyle = col('--bg'); g.fillRect(0, 0, W, top + map.H + foot);
    g.fillStyle = col('--ink'); g.font = font(19, 700); g.fillText(o.title, 16, 30);
    g.fillStyle = col('--ink-3'); g.font = font(12.5); g.fillText(o.sub, 16, 50);
    g.save(); g.beginPath(); g.rect(0, top, W, map.H); g.clip(); g.translate(map.x, top + map.y); g.scale(map.k, map.k); g.lineJoin = 'round';
    const line = (path, colour, w) => { g.strokeStyle = colour; g.lineWidth = w / map.k; g.stroke(path); };
    for (const [t, p] of Object.entries(map.paths)) { const d = new Path2D(A.geo.d[t][0]); g.globalAlpha = p.classList.contains('far') ? 0.28 : 1; g.fillStyle = resolve(p.style.fill); g.fill(d); line(d, col('--bg'), 0.5); }
    g.globalAlpha = 1;
    line(new Path2D(Object.values(A.geo.counties).map((x) => x.d).join('')), col('--bg'), 1.1);
    const on = map.world.querySelector('.d.on');
    if (on) line(new Path2D(A.geo.d[on.dataset.t][0]), col('--neg-2'), 2.6);
    g.strokeStyle = col('--rule-2'); g.lineWidth = 1 / map.k; g.fillStyle = col('--ink-3'); g.font = font(92);
    A.geo.insets.forEach((s) => { const [a, b, x, y] = s.box; g.strokeRect(a, b, x - a, y - b); g.fillText(A.short(s.county), a + 24, b - 28); });
    g.restore();
    g.textAlign = 'center'; g.font = font(12.5, 600); g.lineJoin = 'round';
    map.labels.querySelectorAll('text').forEach((t) => { const x = +t.getAttribute('x'), y = top + +t.getAttribute('y'); g.strokeStyle = col('--bg'); g.lineWidth = 3; g.strokeText(t.textContent, x, y); g.fillStyle = col('--ink'); g.fillText(t.textContent, x, y); });
    g.textAlign = 'left'; g.font = font(12.5);
    let x = 16, y = top + map.H + 24;
    A.key.forEach(([k, n]) => { const w = 20 + g.measureText(n).width + 14; if (x + w > W - 8) { x = 16; y += 20; } g.fillStyle = col(k); g.fillRect(x, y - 10, 12, 12); g.fillStyle = col('--ink-2'); g.fillText(n, x + 18, y); x += w; });
    g.fillStyle = col('--ink-3'); g.font = font(11.5); g.fillText(o.source, 16, top + map.H + foot - 10);
    return new Promise((ok) => { c.toBlob(ok, 'image/png'); });
  };
})();
