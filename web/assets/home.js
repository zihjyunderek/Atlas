/* Home: the values of the month under the pointer on the skyline. */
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
})();
