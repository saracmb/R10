// R10 · lightbox: zoom (pinch, wheel, double tap, + / -), pan (drag), swipe / arrows to change image.
// Usage: R10Lightbox([{src, cap, sub}], startIndex)
(function () {
  let items = [], idx = 0, s = 1, s0 = 1, tx = 0, ty = 0, iw = 1, ih = 1;
  const lb = document.createElement('div'); lb.id = 'lb';
  lb.innerHTML = '<div class="stage"><img alt=""></div>' +
    '<button class="x" title="Cerrar (Esc)">✕</button><button class="zin" title="Acercar (+)">+</button><button class="zout" title="Alejar (−)">−</button>' +
    '<button class="prev" title="Anterior (←)">‹</button><button class="next" title="Siguiente (→)">›</button>' +
    '<div class="bar"><span class="cap"></span><span class="num"></span></div>';
  (document.body ? document.body.appendChild(lb) : document.addEventListener('DOMContentLoaded', () => document.body.appendChild(lb)));
  const stage = lb.querySelector('.stage'), img = lb.querySelector('img');
  const W = () => stage.clientWidth, H = () => stage.clientHeight;
  const apply = () => { img.style.transform = `translate(${tx}px,${ty}px) scale(${s})`; };
  function clamp() {
    const w = iw * s, h = ih * s;
    tx = w <= W() ? (W() - w) / 2 : Math.min(0, Math.max(W() - w, tx));
    ty = h <= H() ? (H() - h) / 2 : Math.min(0, Math.max(H() - h, ty));
  }
  function fit() { s0 = Math.min(W() / iw, H() / ih) * 0.96; s = s0; tx = (W() - iw * s) / 2; ty = (H() - ih * s) / 2; apply(); }
  function zoomAt(ns, px, py) {
    ns = Math.max(s0, Math.min(s0 * 12, ns));
    tx = px - (px - tx) * ns / s; ty = py - (py - ty) * ns / s; s = ns; clamp(); apply();
  }
  function show(i) {
    idx = (i + items.length) % items.length; const it = items[idx];
    img.onload = () => { iw = img.naturalWidth; ih = img.naturalHeight; fit(); };
    img.src = it.src;
    lb.querySelector('.cap').innerHTML = it.cap + (it.sub ? ' · <span style="opacity:.7">' + it.sub + '</span>' : '');
    lb.querySelector('.num').textContent = (idx + 1) + ' / ' + items.length;
    const multi = items.length > 1;
    lb.querySelector('.prev').style.display = lb.querySelector('.next').style.display = multi ? '' : 'none';
  }
  function close() { lb.classList.remove('on'); img.removeAttribute('src'); document.body.style.overflow = ''; }
  window.R10Lightbox = function (list, start) { items = list; lb.classList.add('on'); document.body.style.overflow = 'hidden'; show(start || 0); };

  lb.addEventListener('click', e => {
    const c = e.target.classList;
    if (c.contains('x')) close();
    else if (c.contains('prev')) show(idx - 1);
    else if (c.contains('next')) show(idx + 1);
    else if (c.contains('zin')) zoomAt(s * 1.6, W() / 2, H() / 2);
    else if (c.contains('zout')) zoomAt(s / 1.6, W() / 2, H() / 2);
  });
  addEventListener('keydown', e => {
    if (!lb.classList.contains('on')) return;
    if (e.key === 'Escape') close();
    else if (e.key === 'ArrowLeft') show(idx - 1);
    else if (e.key === 'ArrowRight') show(idx + 1);
    else if (e.key === '+' || e.key === '=') zoomAt(s * 1.4, W() / 2, H() / 2);
    else if (e.key === '-') zoomAt(s / 1.4, W() / 2, H() / 2);
  });
  addEventListener('resize', () => { if (lb.classList.contains('on')) fit(); });
  stage.addEventListener('wheel', e => {
    e.preventDefault(); const r = stage.getBoundingClientRect();
    const k = Math.exp(-e.deltaY * (e.ctrlKey ? 0.01 : 0.0025)); zoomAt(s * k, e.clientX - r.left, e.clientY - r.top);
  }, { passive: false });

  // pointers: drag = pan (or swipe when not zoomed), two fingers = pinch, double tap = zoom
  const pts = new Map(); let start = null, pinch = null, lastTap = 0;
  stage.addEventListener('pointerdown', e => {
    stage.setPointerCapture(e.pointerId); pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (pts.size === 1) start = { x: e.clientX, y: e.clientY, tx, ty, t: Date.now() };
    if (pts.size === 2) { const [a, b] = [...pts.values()]; pinch = { d: Math.hypot(a.x - b.x, a.y - b.y), s, mx: (a.x + b.x) / 2, my: (a.y + b.y) / 2, tx, ty }; }
  });
  stage.addEventListener('pointermove', e => {
    if (!pts.has(e.pointerId)) return; pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
    const r = stage.getBoundingClientRect();
    if (pts.size === 2 && pinch) {
      const [a, b] = [...pts.values()], d = Math.hypot(a.x - b.x, a.y - b.y), mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
      tx = pinch.tx + (mx - pinch.mx); ty = pinch.ty + (my - pinch.my); s = pinch.s;
      zoomAt(pinch.s * d / pinch.d, mx - r.left, my - r.top);
    } else if (pts.size === 1 && start) {
      tx = start.tx + (e.clientX - start.x); ty = start.ty + (e.clientY - start.y);
      if (s <= s0 * 1.01) { ty = start.ty; apply(); } else { clamp(); apply(); }
    }
  });
  function up(e) {
    if (!pts.has(e.pointerId)) return; pts.delete(e.pointerId);
    if (pts.size < 2) pinch = null;
    if (pts.size === 0 && start) {
      const dx = e.clientX - start.x, dy = e.clientY - start.y, r = stage.getBoundingClientRect();
      if (s <= s0 * 1.01 && Math.abs(dx) > 60 && Math.abs(dx) > Math.abs(dy)) { show(idx + (dx < 0 ? 1 : -1)); }
      else if (Math.abs(dx) < 6 && Math.abs(dy) < 6) {
        const now = Date.now();
        if (now - lastTap < 320) { if (s > s0 * 1.05) fit(); else zoomAt(s0 * 3, e.clientX - r.left, e.clientY - r.top); lastTap = 0; }
        else lastTap = now;
        if (s <= s0 * 1.01) { clamp(); apply(); }
      } else if (s <= s0 * 1.01) fit();
      start = null;
    }
  }
  stage.addEventListener('pointerup', up); stage.addEventListener('pointercancel', up);
})();
