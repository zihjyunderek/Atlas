/* Atlas pages: small scripts that add to pages which already read without them.
   Small figures that play, band of studies, crosshair on line charts, map hover, contents marker. */
(() => {
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const still = matchMedia('(prefers-reduced-motion: reduce)');
  const make = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; };
  document.body.classList.add('is-live');

  /* ---- small figures play: once they are in view, again when they come back or the pointer enters ----
     The movements are in atlas.css (m-draw, m-move, m-stretch, m-late, m-fade). A line is drawn here, with a
     dot at the pen. Without script, or with reduced motion, every figure simply shows. */
  const moves = !still.matches && 'IntersectionObserver' in window;
  const TIME = 2200, runs = new WeakMap();
  const draw = (svg) => {
    const lines = $$('.m-draw', svg).map((p) => ({ p, dot: p.nextElementSibling, len: p.getTotalLength(), x0: p.getPointAtLength(0).x, x: 0, y: 0 }));
    if (!lines.length) return;
    lines.forEach((l) => { l.x = +l.dot.getAttribute('cx'); l.y = +l.dot.getAttribute('cy'); });
    const run = {}, from = performance.now();
    runs.set(svg, run);
    const step = (now) => {
      if (runs.get(svg) !== run) return;
      const u = Math.min(1, Math.max(0, (now - from) / TIME)), k = u < 0.5 ? 2 * u * u : 1 - 2 * (1 - u) * (1 - u);
      lines.forEach(({ p, dot, len, x, y, x0 }) => {
        let lo = 0, hi = len, at = null;                                   // the pen follows the dates, so every line is at the same one
        for (let i = 0; i < 14; i++) { const mid = (lo + hi) / 2; at = p.getPointAtLength(mid); if (at.x < x0 + k * (x - x0)) lo = mid; else hi = mid; }
        p.style.strokeDasharray = u < 1 ? '1' : ''; p.style.strokeDashoffset = u < 1 ? 1 - hi / len : '';
        dot.style.transform = u < 1 ? `translate(${at.x - x}px, ${at.y - y}px)` : '';
      });
      if (u < 1) requestAnimationFrame(step);
    };
    step(from);
  };
  const play = (svg) => { svg.classList.remove('is-in', 'is-out'); void svg.getBoundingClientRect(); svg.classList.add('is-in'); draw(svg); };
  if (moves) {
    document.documentElement.classList.add('can-play');
    let queue = 0;
    const seen = new IntersectionObserver((es) => {
      es.forEach((e) => {
        const svg = e.target;
        if (e.intersectionRatio >= 0.4 && svg.classList.contains('is-out')) { setTimeout(() => play(svg), 160 * queue++); setTimeout(() => { queue = 0; }, 600); }
        if (!e.isIntersecting) { runs.delete(svg); $$('.m-draw, .m-pen', svg).forEach((x) => x.removeAttribute('style')); svg.classList.remove('is-in'); svg.classList.add('is-out'); }
      });
    }, { threshold: [0, 0.4] });
    $$('[data-play]').forEach((svg) => { svg.classList.add('is-out'); seen.observe(svg); });
    $$('[data-replay]').forEach((row) => row.addEventListener('pointerenter', () => { const svg = $('[data-play]', row); if (svg && !svg.classList.contains('is-out')) play(svg); }));
    $$('[data-replay] [data-play]').forEach((svg) => svg.addEventListener('click', () => play(svg)));
    /* charts on the study pages draw once, then keep still */
    const once = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { const el = e.target; el.classList.add('is-in'); once.unobserve(el); setTimeout(() => el.removeAttribute('data-reveal'), 3600); } }), { rootMargin: '0px 0px -8% 0px' });
    $$('[data-reveal]').forEach((el) => once.observe(el));
  }

  /* ---- band: slow scrolling, arrows move three tiles, Pause ---- */
  $$('[data-band]').forEach((band) => {
    const view = $('[data-viewport]', band), track = $('[data-track]', band);
    const [prev, next, toggle] = ['prev', 'next', 'toggle'].map((k) => $(`[data-${k}]`, band));
    const tiles = $$('.tile', track), n = tiles.length;
    const tile = () => tiles[0].getBoundingClientRect().width, copy = () => tile() * n;
    const fill = () => {
      const need = 3 + Math.ceil(view.clientWidth / Math.max(copy(), 1));
      for (let c = $$('.tile', track).length / n; c < need; c++) {
        tiles.forEach((t) => { const k = t.cloneNode(true); k.setAttribute('aria-hidden', 'true'); $('a', k).tabIndex = -1; $$('[data-play]', k).forEach((f) => { f.removeAttribute('data-play'); f.classList.remove('is-out', 'is-in'); }); track.append(k); });
      }
    };
    fill();
    prev.hidden = next.hidden = false;
    toggle.hidden = still.matches;
    let paused = still.matches, over = false, target = null, last = 0, carry = 0, timer = 0;
    const wrap = () => { if (view.scrollLeft >= copy()) view.scrollLeft -= copy(); };
    const setPaused = (v) => { paused = v; toggle.textContent = v ? 'Play' : 'Pause'; toggle.setAttribute('aria-pressed', String(v)); };
    const step = (now) => {
      const dt = last ? Math.min(now - last, 100) / 1000 : 0;
      last = now;
      if (!paused && !over && target === null && !document.hidden) {
        carry += 26 * dt;
        const px = Math.floor(carry);
        if (px) { view.scrollLeft += px; carry -= px; wrap(); }
      }
      requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
    const page = (dir) => {
      setPaused(true);
      let from = target ?? Math.round(view.scrollLeft / tile());
      if (from + 3 * dir < 0) { from += n; view.scrollLeft += copy(); }
      if (from >= n) { from -= n; view.scrollLeft -= copy(); }
      target = from + 3 * dir;
      view.scrollTo({ left: target * tile(), behavior: still.matches ? 'auto' : 'smooth' });
      clearTimeout(timer);
      timer = setTimeout(() => { view.scrollLeft = (((target % n) + n) % n) * tile(); target = null; }, still.matches ? 0 : 700);
    };
    prev.addEventListener('click', () => page(-1));
    next.addEventListener('click', () => page(1));
    toggle.addEventListener('click', () => setPaused(!paused));
    view.addEventListener('keydown', (e) => { const d = { ArrowLeft: -1, ArrowRight: 1 }[e.key]; if (d) { e.preventDefault(); page(d); } });
    for (const [on, off] of [['pointerenter', 'pointerleave'], ['focusin', 'focusout']]) { view.addEventListener(on, () => { over = true; }); view.addEventListener(off, () => { over = false; }); }
    view.addEventListener('scroll', () => { if (target === null) wrap(); }, { passive: true });
    addEventListener('resize', fill);
  });

  /* ---- crosshair: every value at the date under the pointer ---- */
  const place = (tip, box, x, y) => {
    const w = tip.offsetWidth, h = tip.offsetHeight;
    tip.style.left = `${x + 14 + w > box.clientWidth ? Math.max(0, x - w - 14) : x + 14}px`;
    tip.style.top = `${Math.max(0, Math.min(y - h / 2, box.clientHeight - h))}px`;
  };
  $$('[data-lines]').forEach((box) => {
    const data = JSON.parse($('[data-values]', box).textContent);
    const layer = make('div', 'xh'), rule = make('div', 'xh-line'), tip = make('div', 'tip');
    layer.hidden = true;
    box.append(layer);
    const scope = box.closest('.pick-all');
    const picked = () => (scope ? $('.pick input:checked', scope)?.value ?? 'all' : 'all');
    box.addEventListener('pointermove', (e) => {
      const svg = $$('svg', box).find((s) => s.getClientRects().length);
      if (!svg) return;
      const r = svg.getBoundingClientRect(), b = box.getBoundingClientRect(), k = r.width / svg.viewBox.baseVal.width;
      const [l, rt, t, bt] = svg.dataset.box.split(',').map(Number), start = +svg.dataset.start, lo = +svg.dataset.lo, hi = +svg.dataset.hi;
      const n = data.x.length - start, ux = (e.clientX - r.left) / k;
      if (ux < l - 12 || ux > rt + 12) { layer.hidden = true; return; }
      const i = Math.max(0, Math.min(n - 1, Math.round(((ux - l) / (rt - l)) * (n - 1))));
      const x = (l + (i / Math.max(1, n - 1)) * (rt - l)) * k + r.left - b.left, oy = r.top - b.top, on = picked();
      rule.style.cssText = `left:${x}px;top:${t * k + oy}px;height:${(bt - t) * k}px`;
      const rows = data.s.map((s) => ({ ...s, y: s.v[start + i], text: s.t[start + i] })).filter((s) => s.y !== null).sort((a, c) => c.y - a.y);
      tip.replaceChildren(make('b', '', data.x[start + i]));
      layer.replaceChildren(rule, tip);
      rows.forEach((s) => {
        const line = make('span', s.k + (on !== 'all' && on !== s.k ? ' off' : ''));
        line.append(make('i'), document.createTextNode(s.n), make('em', '', s.text));
        tip.append(line);
        if (on === 'all' || on === s.k) { const dot = make('div', `xh-dot ${s.k}`); dot.style.cssText = `left:${x}px;top:${(bt - ((s.y - lo) / (hi - lo)) * (bt - t)) * k + oy}px`; layer.append(dot); }
      });
      layer.hidden = false;
      place(tip, box, x, e.clientY - b.top);
    });
    box.addEventListener('pointerleave', () => { layer.hidden = true; });
  });
  /* the line picked is drawn over the others */
  $$('.pick-all').forEach((scope) => scope.addEventListener('change', () => {
    const on = $('.pick input:checked', scope)?.value;
    $$(`svg path.s.${on}, svg circle.e.${on}`, scope).forEach((p) => { if (p.closest('[data-lines]')) p.parentNode.append(p); });
  }));

  /* ---- district maps drawn at build time: a hover label ---- */
  $$('[data-map]').forEach((box) => {
    const tip = make('div', 'tip');
    tip.hidden = true;
    box.append(tip);
    $$('.d', box).forEach((p) => { const t = $('title', p); if (t) { p.dataset.tip = t.textContent; p.setAttribute('aria-label', t.textContent); t.remove(); } });
    box.addEventListener('pointermove', (e) => {
      const text = e.target.closest?.('.d')?.dataset.tip;
      tip.hidden = !text;
      if (!text) return;
      const [name, rest] = text.split(/：|: /), b = box.getBoundingClientRect();
      tip.replaceChildren(make('b', '', name), ...(rest ? rest.split(/，|; /).map((s) => { const at = s.lastIndexOf(' '), l = make('span', '', s.slice(0, at)); l.append(make('em', '', s.slice(at + 1))); return l; }) : []));
      place(tip, box, e.clientX - b.left, e.clientY - b.top);
    });
    box.addEventListener('pointerleave', () => { tip.hidden = true; });
  });

  /* ---- contents: the section being read ---- */
  const toc = $('[data-toc]');
  if (toc) {
    const links = $$('a', toc), marks = links.map((a) => $(a.hash));
    const mark = () => {
      const end = innerHeight + scrollY >= document.documentElement.scrollHeight - 4;
      const at = end ? marks.length - 1 : Math.max(0, marks.findLastIndex((m) => m.getBoundingClientRect().top < innerHeight * 0.3));
      links.forEach((a, i) => (i === at ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current')));
    };
    addEventListener('scroll', mark, { passive: true });
    mark();
  }
})();
