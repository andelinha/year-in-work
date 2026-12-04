// year-in-work · Working Surfaces engine.
// Scenes alternate between a dark and a light surface. Light rises from below each one,
// cards are dealt in, and a cursor visits one element per scene.
// Every frame is a pure function of (scene, time): setFrame(i, t).
(() => {
const S = window.SCENES, TOTAL = S.reduce((a, s) => a + s.dur, 0);
const cl = x => Math.max(0, Math.min(1, x));
const E = {
  out: p => 1 - Math.pow(1 - p, 3),
  quint: p => 1 - Math.pow(1 - p, 5),
  back: p => { const c = 1.5; return 1 + (c + 1) * Math.pow(p - 1, 3) + c * Math.pow(p - 1, 2); },
  io: p => p < .5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2,
};
const hex = h => { h = h.replace('#', ''); if (h.length === 3) h = [...h].map(c => c + c).join(''); return [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16)); };
const mix = (a, b, k) => { const A = hex(a), B = hex(b); return `rgb(${A.map((v, i) => Math.round(v + (B[i] - v) * k)).join(',')})`; };
const fmt = (n, dec, g) => g ? n.toLocaleString('en-US', {minimumFractionDigits: dec, maximumFractionDigits: dec}) : n.toFixed(dec);

const sc = [...document.querySelectorAll('.scene')];
const starts = S.reduce((a, s, i) => (a.push(i ? a[i - 1] + S[i - 1].dur : 0), a), []);

window.loadFonts = () => Promise.all([...document.fonts].map(f => f.load().catch(() => null)));

// Shrink headlines, then the whole column, until each scene fits. Then measure cursor targets.
window.fit = () => {
  const bad = [];
  sc.forEach((el, i) => {
    el.style.display = 'block';
    const c = el.querySelector('.content'), jc = c.style.justifyContent; c.style.justifyContent = 'flex-start';
    const over = () => c.scrollHeight > c.clientHeight + 2 || c.scrollWidth > c.clientWidth + 2;
    // centre every line icon on its drawn shape, not on its 24px grid
    el.querySelectorAll('.ico svg, .okc svg').forEach(sv => { if (sv.dataset.c) return;
      try { const b = sv.getBBox(); if (b.width) { const cx = b.x + b.width / 2, cy = b.y + b.height / 2;
        sv.setAttribute('viewBox', `${cx - 12} ${cy - 12} 24 24`); sv.dataset.c = 1; } } catch (e) {} });
    const fits = [...el.querySelectorAll('.fit')]; let k = 1, z = 1;
    while (over() && k > .8) { k -= .03;
      fits.forEach(f => { if (!f.dataset.fs) f.dataset.fs = parseFloat(getComputedStyle(f).fontSize); f.style.fontSize = (f.dataset.fs * k) + 'px'; }); }
    while (over() && z > .7) { z -= .03; c.style.zoom = z; }
    if (over()) bad.push(i + 1);
    c.style.justifyContent = jc;
    const cu = el.querySelector('.cursor');
    if (cu) {
      const r = el.getBoundingClientRect();
      cu.dataset.pos = JSON.stringify(JSON.parse(cu.dataset.stops).map(st => {
        const tg = document.getElementById(st.id); if (!tg) return [.5, .5];
        const b = tg.getBoundingClientRect();
        return [(b.left + b.width * st.ax - r.left) / r.width, (b.top + b.height * st.ay - r.top) / r.height];
      }));
    }
    el.style.display = 'none';
  });
  return bad;
};

function animate(el, t) {
  el.querySelectorAll('[data-a]').forEach(n => {
    const dl = +n.dataset.d || 0, du = +n.dataset.u || .7, p = cl((t - dl) / du), k = n.dataset.a, e = E.out(p);
    switch (k) {
      case 'up': n.style.opacity = e; n.style.transform = `translateY(${(1 - e) * 2.4}cqw)`; break;
      case 'fade': n.style.opacity = e; break;
      case 'pop': n.style.opacity = cl(p * 3); n.style.transform = `scale(${p > 0 ? .86 + .14 * E.back(p) : .86})`; break;
      case 'deal': { const q = E.quint(p); n.style.opacity = cl(p * 2.2); n.style.transform = `translateY(${(1 - q) * 9}cqw) rotate(${(1 - q) * -2.5}deg) scale(${.965 + .035 * q})`; break; }
      case 'float': { const ph = +(n.dataset.ph || 0); n.style.opacity = cl(p * 3);
        n.style.transform = `translateY(${Math.sin(t * 1.5 + ph) * .7}cqw) scale(${p > 0 ? .8 + .2 * E.back(p) : .8})`; break; }
      case 'wm': n.style.opacity = e; n.style.transform = `translate(calc(-50% + ${(1 - e) * 6 - (t - 2.5) * .5}cqw), -50%)`; break;
      case 'halo': n.style.opacity = e * (.75 + .25 * Math.sin(t * 1.4)); n.style.transform = `scale(${.7 + .3 * e + .05 * Math.sin(t * 1.4)})`; break;
      case 'peek': n.style.opacity = cl(p * 1.6); n.style.transform = `translateY(${(1 - e) * 4}cqw)`; break;
      case 'grow': n.style.transform = `scaleY(${E.io(p)})`; break;
      case 'growx': n.style.transform = `scaleX(${E.io(p)})`; break;
      case 'growy': n.style.transform = `scaleY(${E.io(p)})`; break;
      case 'draw': n.style.strokeDashoffset = 1 - E.io(p); break;
      case 'on': n.classList.toggle('on', t >= dl); break;
      case 'arc': { const C = +n.dataset.c, len = +n.dataset.len * E.io(p);
        n.setAttribute('stroke-dasharray', `${C * len} ${C}`); n.setAttribute('stroke-dashoffset', -C * +n.dataset.off); break; }
      case 'sweep': n.style.left = (100 * p) + '%'; n.style.opacity = cl(p * 8) * (1 - cl((t - dl - du) / .4)); break;
      case 'cum': { const v = JSON.parse(n.dataset.vals), N = v.length, xx = p * N; let tot = 0;
        for (let j = 0; j < N; j++) tot += v[j] * cl(xx - j);
        n.textContent = fmt(Math.round(tot), 0, 1); break; }
      case 'flip': { const q = E.io(p); n.style.transform = `rotateY(${180 * (1 - q)}deg) scale(${1 + .06 * Math.sin(Math.PI * q)})`; break; }
      case 'burst': n.style.opacity = p > 0 && p < 1 ? (1 - p) * .8 : 0; n.style.transform = `scale(${.3 + 1.4 * E.out(p)})`; break;
      case 'count': n.style.opacity = cl(p * 4);
        n.textContent = n.dataset.pre + fmt(+n.dataset.n * E.out(p), +n.dataset.dec, +n.dataset.g) + n.dataset.suf; break;
    }
  });
  el.querySelectorAll('.words').forEach(w => { const b = +w.dataset.d;
    w.querySelectorAll('.w').forEach((s, j) => { const e = E.out(cl((t - b - j * .085) / .8));
      s.style.opacity = e; s.style.transform = `translateY(${(1 - e) * .32}em)`;
      const em = s.querySelector('em'); if (em) em.style.backgroundSize = `${100 * E.io(cl((t - b - j * .085 - .65) / .7))}% .065em`; }); });
}

function cursor(el, t, fade) {
  const cu = el.querySelector('.cursor'); if (!cu || !cu.dataset.pos) return;
  const stops = JSON.parse(cu.dataset.stops), pos = JSON.parse(cu.dataset.pos);
  const t0 = +cu.dataset.t0, from = cu.dataset.from.split(',').map(Number);
  let k = stops.findIndex(st => t < st.t1); if (k < 0) k = stops.length - 1;
  let A = k ? pos[k - 1] : from, B = pos[k], s0 = k ? stops[k - 1].tc + .12 : t0, s1 = stops[k].t1;
  const L = stops.length - 1, away = stops[L].tc + .6;   // after the last click the cursor glides out of the way
  if (t > away) { A = pos[L]; B = [1.1, pos[L][1] + .06]; s0 = away; s1 = away + 1; k = 1; }
  const p = E.io(cl((t - s0) / Math.max(.05, s1 - s0)));
  const cx = (A[0] + B[0]) / 2 + (k ? .04 : .1), cy = (A[1] + B[1]) / 2 + (k ? .05 : .06);
  const x = (1 - p) * (1 - p) * A[0] + 2 * (1 - p) * p * cx + p * p * B[0], y = (1 - p) * (1 - p) * A[1] + 2 * (1 - p) * p * cy + p * p * B[1];
  let press = 0, last = -1;
  stops.forEach((st, j) => { if (t >= st.tc) { last = j; press = Math.max(press, Math.sin(Math.PI * cl((t - st.tc) / .3))); }
    const tg = document.getElementById(st.id);
    if (tg) { tg.classList.toggle('clicked', t >= st.tc + .06); tg.style.scale = String(1 - .05 * (t >= st.tc ? Math.sin(Math.PI * cl((t - st.tc) / .3)) : 0)); } });
  cu.style.opacity = cl((t - t0) / .25) * fade * (1 - cl((t - away) / .7));
  cu.style.left = (x * 100) + '%'; cu.style.top = (y * 100) + '%';
  cu.style.transform = `translate(-17%,-12%) scale(${1 - .16 * press})`;
  const rp = el.querySelector('.ripple');
  if (rp) { if (last < 0) rp.style.opacity = 0; else { const q = cl((t - stops[last].tc) / .7);
    rp.style.left = (pos[last][0] * 100) + '%'; rp.style.top = (pos[last][1] * 100) + '%';
    rp.style.opacity = (1 - q) * .9 * fade; rp.style.transform = `scale(${1 + E.out(q) * 2.4})`; } }
}

window.setFrame = (i, t) => {
  sc.forEach((el, j) => el.style.display = j === i ? 'block' : 'none');
  const el = sc[i], d = S[i], last = i === S.length - 1;
  // surface: when it changes, the new one rises from below like a sheet, carrying its light
  const wipe = !!d.prevMode && d.prevMode !== d.mode, k = wipe ? E.io(cl(t / .9)) : 1;
  el.querySelector('.bg').style.background = wipe ? d.prevBg : d.bg;
  const sh = el.querySelector('.sheet');
  sh.style.transform = k < 1 ? `translateY(${(1 - k) * 100}%)` : 'none';
  sh.style.borderRadius = k < 1 ? `${(1 - k) * 9}cqw ${(1 - k) * 9}cqw 0 0` : '0';
  // light rises, breathes, and settles back down before the cut
  const ex = last ? 0 : E.io(cl((t - (d.dur - .8)) / .8));
  const rise = E.out(cl((t - .05) / 1.5)), br = Math.sin(t * .9) * .025;
  const g = el.querySelector('.glow');
  if (g) { g.style.opacity = (.2 + .8 * rise) * (1 - .7 * ex);
    g.style.transform = `translateY(${(1 - rise) * 12 + ex * 5}cqh) scale(${1 + br}, ${1 + br * 1.6})`; }
  el.querySelectorAll('.blobs i').forEach((b, j) => {
    const T = t + i * 1.7 + j * 2.1, amp = 6 + j * 2;
    b.style.transform = `translate(${amp * Math.sin(T * (.35 + j * .07))}cqw, ${(amp * .7) * Math.cos(T * (.29 + j * .05))}cqw) scale(${1 + .08 * Math.sin(T * .5 + j)})`;
    b.style.opacity = ''; });
  const blobs = el.querySelector('.blobs'); if (blobs) blobs.style.opacity = (.35 + .65 * rise) * (1 - .5 * ex);
  const tc = ((wipe ? t - .35 : t) - .15) * (d.speed || 1);   // content waits for the new surface; animations run at the scene's pace
  animate(el, tc);
  cursor(el, tc, 1 - ex);
  // content leaves upwards
  const c = el.querySelector('.content');
  c.style.opacity = 1 - ex; c.style.transform = ex > .001 ? `translateY(${-ex * 2.6}cqw)` : 'none';
  // chrome fades only when the surface changes between scenes
  const ch = el.querySelector('.chrome');
  const cin = d.prevMode && d.prevMode !== d.mode ? E.io(cl((t - .15) / .5)) : 1;
  const cout = !last && d.nextMode && d.nextMode !== d.mode ? 1 - E.io(cl((t - (d.dur - .7)) / .6)) : 1;
  if (ch) ch.style.opacity = Math.min(cin, cout);
};

// Preview mode: motion.html plays by itself in any browser window (tap to restart).
if (!window.__RENDER__) {
  let t0 = performance.now();
  const loop = now => { let T = ((now - t0) / 1000) % (TOTAL + 1.5), i = 0;
    while (i < S.length - 1 && T >= starts[i + 1]) i++;
    window.setFrame(i, Math.min(T - starts[i], S[i].dur)); requestAnimationFrame(loop); };
  document.addEventListener('click', () => { t0 = performance.now(); });
  window.addEventListener('load', () => window.loadFonts().then(() => { window.fit(); t0 = performance.now(); requestAnimationFrame(loop); }));
}
})();
