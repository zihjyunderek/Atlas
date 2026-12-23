/* Home: the values of the month under the pointer on the skyline, and the period it shows. */
(() => {
  const A = window.ATLAS, tr = A.tr, sky = document.querySelector('[data-sky]');
  if (!sky) return;
  const tip = A.tip(sky), clear = () => sky.querySelectorAll('.hov').forEach((x) => x.classList.remove('hov'));
  sky.addEventListener('pointermove', (e) => {
    const c = e.target.closest('[data-m]');
    clear();
    if (!c) { tip.hide(); return; }
    c.classList.add('hov');
    const [m, s, p, u] = c.dataset.m.split('|'), b = sky.getBoundingClientRect(), n = (v) => (+v).toLocaleString('en-US');
    tip.show(tr(m.replace('-', '/'), `${m.replace('-', ' 年 ')} 月`), [
      [tr('Existing-home sales', '中古屋買賣'), tr(n(s), `${n(s)} 筆`)],
      ...(+p ? [[tr('Presale contracts', '預售屋契約'), tr(n(p), `${n(p)} 份`)]] : []),
      [tr('NT$ thousand per ping', '每坪單價'), tr(u, `${u} 千元`)]], e.clientX - b.left, e.clientY - b.top);
  });
  sky.addEventListener('pointerleave', () => { tip.hide(); clear(); });

  /* the period: months before it leave the row, and the years and policy dates move with the rest */
  const box = document.querySelector('[data-sky-box]'), span = box.querySelector('[data-sky-span]');
  const bars = [...sky.querySelectorAll('[data-m]')], dated = [...box.querySelectorAll('.sky-mark, .sky-years span')], n = bars.length;
  const marks = [...sky.querySelectorAll('.sky-mark')], own = marks.map((m) => m.classList.contains('r'));
  const show = (v) => {
    const from = v === 'all' ? 0 : Math.max(0, n - 12 * v), i = (x) => +x.style.getPropertyValue('--i');
    box.style.setProperty('--from', from);
    box.classList.toggle('is-close', n - from <= 60);
    bars.forEach((x, k) => { x.hidden = k < from; });
    dated.forEach((x) => { x.hidden = i(x) < from; });
    marks.forEach((x, k) => x.classList.toggle('r', own[k] || (i(x) - from) / (n - from) < 0.15));     // no label past the left edge
    tip.hide(); clear();
  };
  span.hidden = false;
  span.addEventListener('change', (e) => show(e.target.value));
  show(span.querySelector('input:checked').value);        // a browser may keep the choice over a reload
})();
