/* The Data page: one item on the map, the controls for period, range and district, and the exports. */
(() => {
  const A = window.ATLAS, bench = document.querySelector('[data-bench]'), el = A.el, tr = A.tr;
  const q = (k) => bench.querySelector(`[data-${k}]`), all = (s) => [...bench.querySelectorAll(s)];
  const MARK = { window: ['2024Q4', tr('Seventh round', '第七波')], month: ['2024-09', tr('Seventh round', '第七波')] };
  const towns = Object.keys(A.places), isTown = A.isTown;

  /* what the page shows: the item, the period from a to b and the point i on the slider, the range lo to hi */
  const st = { it: null, vals: null, mode: 'val', a: 0, b: 0, i: 0, county: '', place: 'TW', lo: null, hi: null, dom: [0, 1], bend: false };

  const map = new A.Map(q('tmap'), { w: 640, h: 640, onpick: (c) => pick(c), oncounty: (c) => zoom(c) });
  const slide = A.slider(q('slider'), { onchange: (i) => { st.i = i; draw(); } });
  const first = () => (st.mode === 'chg' ? Math.min(st.b, Math.max(st.a, st.it.step)) : st.a);
  const at = (p, i = st.i) => A.at(st.it, st.vals, p, i, st.mode);
  const inside = (v) => (st.lo === null || v >= st.lo - 1e-9) && (st.hi === null || v <= st.hi + 1e-9);
  const shown = () => towns.filter((t) => !st.county || A.places[t][0] === st.county);

  /* ---- range: a histogram with two handles; a long upper tail gets a bent scale ---- */
  const K = 40, out = (x) => st.dom[0] + (st.dom[1] - st.dom[0]) * (st.bend ? (Math.exp(x * Math.log(1 + K)) - 1) / K : x);
  const back = (v) => { const u = Math.max(0, Math.min(1, (v - st.dom[0]) / (st.dom[1] - st.dom[0] || 1))); return st.bend ? Math.log(1 + K * u) / Math.log(1 + K) : u; };
  const places = () => (st.mode === 'val' ? st.it.dec : st.it.chg === 'pct' ? 1 : Math.max(st.it.dec, 1));
  const round = (v) => +v.toFixed(places());
  const BINS = 32, handles = ['lo', 'hi'].map((k) => { const r = el('input'); r.type = 'range'; r.min = 0; r.max = 1000; r.setAttribute('aria-label', k === 'lo' ? tr('Lowest value', '範圍下限') : tr('Highest value', '範圍上限')); q('rail').append(r); return r; });
  const bars = Array.from({ length: BINS }, () => { const b = el('i'); q('hist').append(b); return b; });
  const domain = () => {
    const v = shown().map((t) => at(t, st.b)).filter((x) => x !== null).sort((x, y) => x - y);
    st.dom = v.length ? [v[0], v[v.length - 1]] : [0, 1];
    st.bend = st.mode === 'val' && v.length > 0 && v[Math.floor(v.length / 2)] - v[0] < 0.18 * (st.dom[1] - st.dom[0]);
  };
  const clearRange = () => { st.lo = st.hi = null; };
  handles.forEach((r, k) => r.addEventListener('input', () => {
    if (k === 0) { r.value = Math.min(+r.value, +handles[1].value - 5); st.lo = +r.value <= 0 ? null : round(out(r.value / 1000)); } else { r.value = Math.max(+r.value, +handles[0].value + 5); st.hi = +r.value >= 1000 ? null : round(out(r.value / 1000)); }
    draw();
  }));
  [['lo', 'lo'], ['hi', 'hi']].forEach(([box, k]) => q(box).addEventListener('change', (e) => { st[k] = e.target.value === '' ? null : +e.target.value; if (st.lo !== null && st.hi !== null && st.lo > st.hi) [st.lo, st.hi] = [st.hi, st.lo]; draw(); }));
  q('reset').addEventListener('click', () => { clearRange(); draw(); });
  const range = () => {
    const v = shown().map((t) => at(t)).filter((x) => x !== null), n = Array(BINS).fill(0), lo = st.lo === null ? 0 : back(st.lo), hi = st.hi === null ? 1 : back(st.hi);
    v.forEach((x) => { n[Math.min(BINS - 1, Math.floor(back(x) * BINS))]++; });
    const top = Math.max(...n, 1);
    bars.forEach((b, k) => { b.style.height = `${(100 * n[k]) / top}%`; b.classList.toggle('in', (k + 1) / BINS > lo + 1e-9 && k / BINS < hi - 1e-9); });
    handles[0].value = Math.round(1000 * lo); handles[1].value = Math.round(1000 * hi);
    for (const [box, x, d] of [['lo', st.lo, st.dom[0]], ['hi', st.hi, st.dom[1]]]) { const f = q(box); f.value = x === null ? '' : x; f.placeholder = round(d); f.step = 10 ** -places(); }
    q('range-unit').textContent = st.mode === 'val' ? st.it.unit : { pct: '%', pp: 'pp' }[st.it.chg] || st.it.unit;
    const hit = v.filter(inside).length, set = st.lo !== null || st.hi !== null;
    q('count').textContent = set ? tr(`${hit} of ${v.length} districts in range`, `${v.length} 個行政區中有 ${hit} 個在範圍內`) : tr(`${v.length} districts with a value`, `${v.length} 個行政區有數值`);
    q('reset').hidden = !set;
  };

  /* ---- drawing ---- */
  const against = (i) => tr(`Against ${A.when(st.it.p[A.base(st.it, i)])}`, `較 ${A.when(st.it.p[A.base(st.it, i)])}`);
  const draw = () => {
    const { it, vals, mode, place } = st;
    st.i = Math.max(first(), Math.min(st.i, st.b));
    slide.set(it, st.i, first(), st.b);
    const line = (box, p, h) => A.lines(box, { it, mode, periods: it.p.slice(first(), st.b + 1), series: [{ k: 'd1', name: isTown(p) ? A.town(p) : A.name(p), v: it.p.map((_, i) => at(p, i)).slice(first(), st.b + 1) }], at: st.i - first(), h, mark: MARK[it.every], onperiod: (i) => { st.i = i + first(); draw(); } });
    if (!it.geo) { line(q('wide'), 'TW', 460); return; }
    const br = mode === 'val' && st.county ? A.local(it, vals, st.county) : null;
    map.paint(it, vals, st.i, mode, br, inside);
    map.mark(isTown(place) ? place : null);
    A.legend(q('legend'), it, mode, br, st.lo !== null || st.hi !== null);
    range();
    const box = q('place-box');
    box.hidden = place === 'TW';
    bench.classList.toggle('has-place', isTown(place));
    if (place === 'TW') return;
    const v = at(place);
    q('place').textContent = A.name(place);
    q('now').textContent = v === null ? A.few(it) : `${mode === 'val' ? A.when(it.p[st.i]) : against(st.i)}　${A.fmt(it, v, mode)}${mode === 'val' && it.unit !== '%' ? ` ${it.unit}` : ''}`;
    line(q('trend'), place, 190);
  };

  /* ---- the catalogue carries the values of the place picked ---- */
  const rows = all('[data-item]');
  const catalogue = async () => {
    const p = st.place;
    q('who').textContent = A.name(p);
    q('hint').hidden = p === 'TW';
    for (const r of rows) {
      const it = A.item(r.dataset.item), vals = await A.load(it.t);
      if (p !== st.place) return;
      const i = it.p.length - 1, v = A.at(it, vals, it.geo ? p : 'TW', i), bar = r.querySelector('.pos');
      r.querySelector('.val').textContent = v === null ? '–' : A.num(it, v);
      bar.replaceChildren();
      if (it.geo && isTown(p) && v !== null) { const list = A.ranked(it, vals, i), k = list.findIndex((x) => x[0] === p), d = el('i'); d.style.left = `${100 * (1 - k / Math.max(1, list.length - 1))}%`; bar.append(d); bar.title = tr(`No. ${k + 1} of ${list.length} in Taiwan`, `全台第 ${k + 1} / ${list.length}`); }
    }
  };

  /* ---- choices ---- */
  /* the list of districts: those of the county picked, or every one under its county, north to south */
  const districts = () => {
    const box = q('town'), of = (c) => towns.filter((t) => A.places[t][0] === c).map((t) => new Option(A.town(t), t));
    const lists = st.county ? of(st.county) : A.counties.map(([c]) => { const g = el('optgroup'); g.label = A.county(c); g.append(...of(c)); return g; });
    box.replaceChildren(new Option(st.county ? tr(`All of ${A.county(st.county)}`, `${A.county(st.county)}全部`) : tr('All districts', '全部行政區'), 'TW'), ...lists);
    box.value = isTown(st.place) ? st.place : 'TW';
  };
  const pick = (p) => { st.place = p; q('town').value = isTown(p) ? p : 'TW'; draw(); catalogue(); };
  const zoom = (c) => { st.county = c; q('county').value = c; map.county(c); domain(); const out = isTown(st.place) && c && A.places[st.place][0] !== c; if (out) st.place = 'TW'; districts(); if (out) pick('TW'); else draw(); };
  const setPeriod = (a, b) => { st.a = Math.max(0, Math.min(a, b - 1)); st.b = b; q('from').value = st.a; q('to').value = st.b; const n = st.it.p.length - 1, y = b === n && st.a === 0 ? 'all' : [1, 3, 5].find((k) => b - st.a === k * st.it.step); all('[data-span] input').forEach((r) => { r.checked = r.value === String(y); }); st.i = st.b; domain(); draw(); };
  const open = async (t) => {
    slide.stop();
    const it = A.item(t), vals = await A.load(t), n = it.p.length - 1;
    Object.assign(st, { it, vals });
    clearRange();
    q('saved').textContent = '';
    bench.classList.toggle('is-national', !it.geo);
    q('code').textContent = it.t; q('name').textContent = it.name; q('unit').textContent = it.unit; q('pick').value = t;
    q('note').textContent = `${it.note}${tr('.', '。')}`;
    q('src').replaceChildren(tr('Source: ', '資料：'), Object.assign(el('a', '', it.src), { href: it.url, target: '_blank', rel: 'noopener' }), tr(`; ${it.freq}, ${A.when(it.p[0])} to ${A.when(it.p[n])}.`, `，${it.freq}，${A.when(it.p[0])} 至 ${A.when(it.p[n])}。`));
    for (const k of ['from', 'to']) q(k).replaceChildren(...it.p.map((p, i) => new Option(A.when(p), i)));
    all('[data-span] input').forEach((r) => { r.parentNode.hidden = r.value !== 'all' && r.value * it.step >= n; });
    q('csv-all').href = A.csvOf(t); q('csv-all').setAttribute('download', `${t}.csv`);
    rows.forEach((r) => r.setAttribute('aria-current', String(r.dataset.item === t)));
    setPeriod(0, n);
  };
  const go = (t) => { open(t); history.replaceState(null, '', `#${t}`); };
  rows.forEach((r) => r.addEventListener('click', () => go(r.dataset.item)));
  q('pick').addEventListener('change', (e) => go(e.target.value));
  all('[data-mode] input').forEach((r) => r.addEventListener('change', () => { st.mode = r.value; clearRange(); domain(); draw(); }));
  q('from').addEventListener('change', (e) => { const a = +e.target.value; setPeriod(a, Math.max(st.b, Math.min(a + 1, st.it.p.length - 1))); });
  q('to').addEventListener('change', (e) => setPeriod(Math.min(st.a, Math.max(0, e.target.value - 1)), Math.max(1, +e.target.value)));
  all('[data-span] input').forEach((r) => r.addEventListener('change', () => { const n = st.it.p.length - 1; setPeriod(r.value === 'all' ? 0 : n - r.value * st.it.step, n); }));
  q('county').append(new Option(tr('Taiwan', '全台'), ''), ...A.counties.map(([c]) => new Option(A.county(c), c)));
  q('county').addEventListener('change', (e) => zoom(e.target.value));
  q('in').addEventListener('click', () => map.zoom(1.5));
  q('out').addEventListener('click', () => map.zoom(1 / 1.5));
  q('town').addEventListener('change', (e) => { const t = e.target.value; if (isTown(t) && st.county !== A.places[t][0]) { st.place = t; zoom(A.places[t][0]); } pick(t); });
  q('clear').addEventListener('click', () => pick('TW'));

  /* ---- exports: what is on screen (county, range, period), the whole file, the map ---- */
  const head = () => ['item', 'code', 'county', 'town', 'period', 'value', ...(st.mode === 'val' ? [] : ['compared_with', 'change_1y'])];
  const line = (t, i) => [st.it.t, t === 'TW' ? '' : t, ...(isTown(t) ? tr([A.short(A.places[t][0]), A.town(t)], A.places[t].slice(0, 2)) : [tr('Taiwan', '全台'), '']), st.it.p[i], A.at(st.it, st.vals, t, i), ...(st.mode === 'val' ? [] : [st.it.p[A.base(st.it, i)], +(at(t, i)).toFixed(4)])];
  const table = (from, to) => { const list = st.it.geo ? shown() : ['TW'], r = [head()]; for (const t of list) for (let i = from; i <= to; i++) { const v = at(t, i); if (v !== null && (!st.it.geo || inside(at(t) ?? NaN))) r.push(line(t, i)); } return r; };
  const tail = () => (st.county ? `_${A.county(st.county).replace(' ', '-')}` : '');
  const say = (text) => { q('saved').textContent = text; };
  const save = (name, rowsOut) => { A.save(name, A.csv(rowsOut)); const n = (rowsOut.length - 1).toLocaleString('en-US'); say(tr(`${name}, ${n} rows`, `${name}，${n} 列`)); };
  q('csv-now').addEventListener('click', () => save(`${st.it.t}_${st.it.p[st.i]}${tail()}.csv`, table(st.i, st.i)));
  q('csv-span').addEventListener('click', () => save(`${st.it.t}_${st.it.p[first()]}_${st.it.p[st.b]}${tail()}.csv`, table(first(), st.b)));
  q('copy').addEventListener('click', (e) => A.copy(e.target, table(st.i, st.i).map((r) => r.join('\t')).join('\n')));
  q('png').addEventListener('click', async () => {
    const { it, mode, i } = st, name = `${it.t}_${it.p[i]}${tail()}.png`, change = mode === 'val' ? '' : tr(`, change against ${A.when(it.p[A.base(it, i)])}`, `，較 ${A.when(it.p[A.base(it, i)])} 的變化`), sep = tr(', ', '，');
    A.save(name, await A.png(map, { title: `${it.name}${st.county ? `${sep}${A.county(st.county)}` : ''}`, sub: `${mode === 'val' ? it.unit : { pct: '%', pp: 'pp' }[it.chg] || it.unit}${sep}${A.span(it, i)}${change}`, source: tr(`Source: ${it.src}. Atlas, zihjyunderek.github.io/Atlas`, `資料：${it.src}。Atlas，zihjyunderek.github.io/Atlas`) }));
    say(name);
  });
  addEventListener('hashchange', () => { const t = location.hash.slice(1); if (A.item(t) && t !== st.it?.t) open(t); });
  districts();
  open(A.item(location.hash.slice(1)) ? location.hash.slice(1) : 'SALE.PRICE');
})();
