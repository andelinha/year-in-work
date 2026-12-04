// year-in-work · Terminal engine: an animated ASCII look.
// A living character field fills the background; text types itself; big numbers decode out of noise;
// charts are drawn with block characters. Every frame is a pure function of (scene, time): setFrame(i, t).
(() => {
const S = window.SCENES, TOTAL = S.reduce((a, s) => a + s.dur, 0);
const starts = S.reduce((a, s, i) => (a.push(i ? a[i - 1] + S[i - 1].dur : 0), a), []);
const cl = x => Math.max(0, Math.min(1, x));
const E = { out: p => 1 - Math.pow(1 - p, 3), io: p => p < .5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2 };
const hash = (a, b = 0) => { let h = (Math.imul(a | 0, 374761393) + Math.imul(b | 0, 668265263)) >>> 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177) >>> 0; return ((h ^ (h >>> 16)) >>> 0) / 4294967295; };
const NOISE = '▖▗▘▙▚▛▜▝▞▟░▒▓#%&@$*+=:';
const RAMP = ' .·:-=+*#';
const BLOCKS = ' ▁▂▃▄▅▆▇█', EIGHTHS = ['', '▏', '▎', '▍', '▌', '▋', '▊', '▉'];
const escH = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const fmt = (n, dec, g) => g ? n.toLocaleString('en-US', {minimumFractionDigits: dec, maximumFractionDigits: dec}) : n.toFixed(dec);
const sc = [...document.querySelectorAll('.scene')];

window.loadFonts = () => Promise.all([...document.fonts].map(f => f.load().catch(() => null)));

// ---------- background field
let FC = 0, FR = 0;
function measureField() {
  const f = sc[0].querySelector('.field'); if (!f) return;
  const was = sc[0].style.display; sc[0].style.display = 'block';
  const probe = document.createElement('span'); probe.textContent = 'M'.repeat(50); f.appendChild(probe);
  const st = f.closest('.stage').getBoundingClientRect(), r = probe.getBoundingClientRect();
  const cw = r.width / 50, lh = parseFloat(getComputedStyle(f).lineHeight);
  probe.remove(); sc[0].style.display = was;
  if (!(cw > 0 && lh > 0)) return;
  FC = Math.min(400, Math.ceil(st.width / cw) + 1); FR = Math.min(300, Math.ceil(st.height / lh) + 1);
}
const B4 = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
const dith = (c, r) => (B4[(r & 3) * 4 + (c & 3)] + .5) / 16 - .5;
function field(el, T) {
  const f = el.querySelector('.field'); if (!f || !FC) return;
  const N = RAMP.length - 1;
  let out = '';
  for (let r = 0; r < FR; r++) {
    const y = r / FR; let line = '';
    for (let c = 0; c < FC; c++) {
      const x = c / FC;
      // slow clouds that drift sideways, brighter towards the lower right, like weather in a terminal
      const cloud = (Math.sin(x * 5.2 + T * .32 + Math.sin(y * 3.1 + T * .2) * 1.4) + Math.sin(y * 7.3 - T * .22 + Math.sin(x * 2.3) * 1.2)
        + Math.sin((x * .7 + y) * 9.1 + T * .45) * .6) / 5.2 + .5;
      const glow = cl(1 - Math.hypot((x - .78) * 1.1, (y - .9) * 1.5)), glow2 = cl(1 - Math.hypot((x - .12) * 1.3, (y - .08) * 1.8));
      const v = cl((cloud - .38) * 1.25 * (.35 + glow * .9 + glow2 * .5));
      const k = Math.max(0, Math.min(N, Math.floor(v * N + dith(c, r) + .5)));
      line += k >= N - 1 ? `<b>${RAMP[k]}</b>` : RAMP[k];
    }
    out += line + '\n';
  }
  f.innerHTML = out;
}

// ---------- dithered character "images": a turning globe, a watching eye, a sunrise over water
const ART = ' .·:-=+*#%@';
function shade(v, c, r) {
  const N = ART.length - 1, k = Math.max(0, Math.min(N, Math.floor(Math.pow(cl(v), .78) * N + dith(c, r) + .5)));
  return k >= N - 2 ? `<b>${ART[k]}</b>` : k >= 4 ? `<i>${ART[k]}</i>` : ART[k];
}
const ARTS = {
  globe(c, r, W, H, t) {
    const R = H * 1.02 * .46, x = (c + .5 - W / 2) * .6 / R, y = (r + .5 - H / 2) * 1.02 / R, d2 = x * x + y * y;
    if (d2 > 1) { const halo = d2 < 1.16 ? .3 * (1.16 - d2) / .16 : 0; return halo > .02 ? halo : (hash(c, r) > .986 ? .3 : 0); }
    const z = Math.sqrt(1 - d2), lon = Math.atan2(x, z) + t * .3, lat = Math.asin(-y);
    const X = Math.cos(lat) * Math.cos(lon), Y = Math.sin(lat), Z = Math.cos(lat) * Math.sin(lon);
    const land = Math.sin(1.7 * X * 2.4 + .3) + Math.sin(2.3 * Y * 2.4 + 1.1) + Math.sin(1.9 * Z * 2.4 + 2) + Math.sin(1.3 * (X + Y) * 2.4 + .7) + Math.sin(1.1 * (Y - Z) * 2.4 + 1.9);
    const light = Math.max(0, -.45 * x - .4 * y + .8 * z);
    const grid = Math.abs(Math.sin(lat * 6)) < .07 || Math.abs(Math.sin(lon * 6)) < .06 ? .12 : 0;
    return .2 + .55 * light + (land > 1.05 ? .36 * (.5 + light) : 0) + grid;
  },
  eye(c, r, W, H, t) {
    const Rw = W * .6 * .32, x = (c + .5 - W / 2) * .6 / Rw, y = (r + .5 - H / 2 - H * .04) * 1.02 / Rw;
    const ph = t % 5.2, open = ph > 4.75 ? Math.abs(Math.cos((ph - 4.75) / .45 * Math.PI)) * .92 + .08 : 1;
    const lid = .5 * open * Math.max(0, 1 - x * x) * (y < 0 ? 1.08 : .9);
    const brow = Math.abs(y + .7 - x * x * .3) < .05 && Math.abs(x) < .95;
    if (Math.abs(y) > lid) {
      const edge = Math.abs(Math.abs(y) - lid) < .05 && Math.abs(x) < 1;
      const crease = Math.abs(y + lid + .17) < .03 && Math.abs(x) < .78 && y < 0;
      const lash = y < 0 && Math.abs(y) - lid < .11 && Math.abs(x) < .92 && Math.sin(x * 46 + (Math.abs(y) - lid) * 30) > .55;
      return edge ? .95 : lash ? .7 : crease ? .5 : brow ? .5 : .16 + .1 * Math.sin(x * 3 + y * 5) + .08 * Math.sin(x * 23 - y * 11) + (hash(c, r) - .5) * .08;
    }
    const gx = .1 * Math.sin(t * .55), gy = .03 * Math.sin(t * .8), ir = .38, dx = x - gx, dy = y - gy, dist = Math.hypot(dx, dy);
    if (Math.hypot(dx + .11, dy + .12) < .075) return 1;
    if (dist < ir * .4) return .02;
    if (dist < ir) { const a = Math.atan2(dy, dx); return dist > ir * .9 ? .22 : .42 + .24 * Math.sin(a * 34 + Math.sin(a * 7) * 2) + .2 * (1 - dist / ir); }
    return .72 - .4 * Math.pow(Math.abs(y) / Math.max(lid, .01), 2) - .12 * Math.abs(x);
  },
  horizon(c, r, W, H, t) {
    const x = (c + .5 - W / 2) * .6, y = (r + .5) * 1.02, Hh = H * 1.02, hy = Hh * .6, sr = Hh * .52;
    if (y < hy) {
      const d = Math.hypot(x, y - hy);
      if (d < sr) {   // a sun on the horizon, with stripes that widen towards the water and drift down
        const band = (hy - y) / sr, lit = Math.sin(y * 1.5 - t * 1.1) > -1 + (1 - band) * 1.5;
        return lit ? .62 + .3 * band + .1 * (1 - d / sr) : .1;
      }
      const g = Math.max(0, 1 - d / (sr * 2.3));
      return .05 + .4 * g * g + (hash(c, r) > .992 ? .45 : 0);
    }
    const depth = (y - hy) / (Hh - hy), wave = Math.sin(x * (1.3 - depth * .5) + t * 1.5 + r * 2.1) * .5 + .5;
    const span = sr * (.55 + depth * .55), refl = Math.abs(x) < span ? (1 - Math.abs(x) / span) * (wave > .42 ? 1 : .15) : 0;
    return .05 + .16 * wave + .7 * refl * (1 - depth * .4);
  },
};
function art(n, t) {
  const W = +n.dataset.w, H = +n.dataset.h, fn = ARTS[n.dataset.kind] || ARTS.globe; let out = '';
  for (let r = 0; r < H; r++) { let line = ''; for (let c = 0; c < W; c++) line += shade(fn(c, r, W, H, t), c, r); out += line + '\n'; }
  n.innerHTML = out;
}

// ---------- typing, with *accent* markers
function typed(txt, n) {
  let out = '', vis = 0, em = false;
  for (const ch of txt) {
    if (ch === '*') { out += em ? '</em>' : '<em>'; em = !em; continue; }
    if (vis >= n) break;
    out += escH(ch); vis++;
  }
  return out + (em ? '</em>' : '');
}
const plain = s => s.replace(/\*/g, '');

// ---------- charts
// bars are filled with characters: # and = across, X and : up, with a dotted track for the scale
function vbars(n, t) {
  const v = JSON.parse(n.dataset.vals), lab = JSON.parse(n.dataset.labels), hi = +n.dataset.hi, H = +n.dataset.rows;
  const nums = JSON.parse(n.dataset.shown), dl = +n.dataset.d, du = +n.dataset.u, mx = Math.max(...v) || 1, N = v.length;
  const head = (t - dl) / du * N;   // the playhead, in columns
  const g = j => E.out(cl((head - j) / 1.4)), h = v.map((x, j) => H * x / mx * g(j));
  const rows = [];
  for (let r = H + 1; r >= 1; r--) {
    let line = '';
    for (let j = 0; j < N; j++) {
      const top = Math.max(1, Math.round(h[j])), on = h[j] - (r - 1) >= .5;
      let cell;
      if (r === top + 1 && g(j) >= .999) { const s = String(nums[j]).slice(0, 3); cell = `<span class="${j === hi ? 'a' : 'd'}">${escH(s.padStart(Math.ceil((3 + s.length) / 2)).padEnd(3))}</span>`; }
      else cell = on ? `<span class="${j === hi ? 'a' : 'a2'}">${j === hi ? 'XXX' : ':::'}</span>` : '<span class="dd"> . </span>';
      line += cell + ' ';
    }
    rows.push(line);
  }
  rows.push('<span class="d">' + '-'.repeat(N * 4 - 1) + '</span>');
  rows.push(lab.map((l, j) => `<span class="${j === hi ? 'a' : 'd'}"> ${escH(String(l).slice(0, 1))}  </span>`).join(''));
  const p = Math.floor(head);
  rows.push(p >= 0 && p < N ? ' '.repeat(p * 4 + 1) + '<span class="a2">^</span>' : ' ');
  n.innerHTML = rows.join('\n');
}
function hbars(n, t) {
  const items = JSON.parse(n.dataset.items), W = +n.dataset.w, dl = +n.dataset.d, st = +n.dataset.st, mx = Math.max(...items.map(x => x[1])) || 1;
  n.innerHTML = items.map(([label, val, shown, hl], j) => {
    const p = E.out(cl((t - dl - j * st) / .9)), k = Math.max(0, Math.min(W, Math.round(W * val / mx * p)));
    const lab = label ? `<span class="${hl ? 'a' : 'd'}">${escH(label)}</span>\n` : '';
    return lab + `<span class="d">[</span><span class="${hl ? 'a' : 'a2'}">${(hl ? '#' : '=').repeat(k)}</span><span class="dd">${'.'.repeat(W - k)}</span><span class="d">]</span>`
      + (p > .02 ? ' ' + escH(String(shown)) : '');
  }).join('\n');
}
// a boxed header: the frame draws left to right, then the words type in, line by line
function boxed(n, t) {
  const lines = JSON.parse(n.dataset.lines), W = +n.dataset.w, dl = +n.dataset.d, du = +n.dataset.u;
  if (t < dl) { n.innerHTML = ''; return; }
  const edge = '+' + '='.repeat(W + 2) + '+', bp = cl((t - dl) / .35), shown = edge.slice(0, Math.round(bp * edge.length));
  const total = lines.reduce((a, l) => a + plain(l).length, 0), tt = cl((t - dl - .35) / Math.max(.01, du - .35)) * total;
  let left = Math.floor(tt + 1e-6), cur = -1;
  const out = [`<span class="bx">${shown}</span>`];
  lines.forEach((l, j) => {
    const len = plain(l).length, k = Math.min(len, left); left -= k;
    if (cur < 0 && k < len) cur = j;
    if (bp < 1) { out.push(''); return; }
    const blink = Math.floor(t * 2.2) % 2 === 0, caret = j === cur && tt > 0 && blink;
    out.push(`<span class="bx">|</span> ${typed(l, k)}${caret ? '<span class="caret">_</span>' : ' '}${' '.repeat(Math.max(0, W - k - 1))} <span class="bx">|</span>`);
  });
  out.push(bp >= 1 ? `<span class="bx">${edge}</span>` : '');
  n.innerHTML = out.join('\n');
}
function donut(n, t) {
  // A = 0 faces the viewer: keep it near that so it reads as a ring, spinning in its own plane; scaled for 0.6em-wide cells
  const W = +n.dataset.w, H = +n.dataset.h, A = .42 + .22 * Math.sin(t * .8), B = t * .7, chars = '.,-~:;=!*#$@', sy = H * .7, sx = sy / .6;
  const out = new Array(W * H).fill(' '), z = new Array(W * H).fill(0);
  const cA = Math.cos(A), sA = Math.sin(A), cB = Math.cos(B), sB = Math.sin(B);
  for (let j = 0; j < 6.28; j += .07) { const ct = Math.cos(j), st = Math.sin(j);
    for (let i = 0; i < 6.28; i += .02) { const sp = Math.sin(i), cp = Math.cos(i), h = ct + 2, D = 1 / (sp * h * sA + st * cA + 5), tt = sp * h * cA - st * sA;
      const x = Math.floor(W / 2 + sx * D * (cp * h * cB - tt * sB)), y = Math.floor(H / 2 + sy * D * (cp * h * sB + tt * cB)), o = x + W * y;
      const L = Math.floor(8 * ((st * sA - sp * ct * cA) * cB - sp * ct * sA - st * cA - cp * ct * sB));
      if (y >= 0 && y < H && x >= 0 && x < W && D > z[o]) { z[o] = D; out[o] = chars[Math.max(0, L)]; } } }
  let s = ''; for (let r = 0; r < H; r++) s += out.slice(r * W, r * W + W).join('') + '\n';
  n.textContent = s;
}

// ---------- fit: shrink the column until each scene fits
window.fit = () => {
  measureField();
  const bad = [];
  sc.forEach((el, i) => {
    el.style.display = 'block';
    const c = el.querySelector('.content'), jc = c.style.justifyContent; c.style.justifyContent = 'flex-start';
    const over = () => c.scrollHeight > c.clientHeight + 2 || c.scrollWidth > c.clientWidth + 2;
    let z = 1; while (over() && z > .66) { z -= .03; c.style.zoom = z; }
    if (over()) bad.push(i + 1);
    c.style.justifyContent = jc; el.style.display = 'none';
  });
  return bad;
};

function animate(el, t) {
  el.querySelectorAll('[data-a]').forEach(n => {
    const dl = +n.dataset.d || 0, du = +n.dataset.u || .7, p = cl((t - dl) / du), k = n.dataset.a, e = E.out(p);
    switch (k) {
      case 'up': n.style.opacity = e; n.style.transform = `translateY(${(1 - e) * 1.6}cqw)`; break;
      case 'fade': n.style.opacity = e; break;
      case 'type': { const txt = n.dataset.txt, len = plain(txt).length, shown = Math.floor(p * len + 1e-6);
        const typing = t >= dl && p < 1, blink = Math.floor(t * 2.2) % 2 === 0;
        const caret = (typing || (n.dataset.caret === 'keep' && t >= dl)) && (typing || blink) ? '<span class="caret">_</span>' : '';
        n.innerHTML = t < dl ? '' : typed(txt, shown) + caret; break; }
      case 'decode': { const txt = n.dataset.txt, nz = n.dataset.noise || NOISE; let out = '', idx = 0;
        for (const ch of txt) { if (ch === '\n' || ch === ' ') { out += ch; idx++; continue; }
          const r = dl + du * hash(idx, 7), q = t - r;
          out += q >= 0 ? ch : q > -.35 ? nz[Math.floor(hash(idx, Math.floor(t * 24)) * nz.length)] : ' ';
          idx++; }
        n.textContent = out; break; }
      case 'count': n.style.opacity = cl(p * 4);
        n.textContent = n.dataset.pre + fmt(+n.dataset.n * E.out(p), +n.dataset.dec, +n.dataset.g) + n.dataset.suf; break;
      case 'vbars': vbars(n, t); break;
      case 'hbars': hbars(n, t); break;
      case 'donut': n.style.opacity = e; donut(n, t); break;
      case 'art': n.style.opacity = e; art(n, Math.max(0, t - dl) + 2); break;
      case 'box': boxed(n, t); break;
      case 'print': n.style.clipPath = `inset(0 0 ${(100 * (1 - E.io(p))).toFixed(2)}% 0)`; break;
      case 'twinkle': n.querySelectorAll('span').forEach((s, j) => { s.style.opacity = t < dl ? 0 : (.25 + .75 * Math.abs(Math.sin(t * 2.2 + j * 1.7))); }); break;
      case 'on': n.classList.toggle('on', t >= dl); break;
    }
  });
}

window.setFrame = (i, t) => {
  sc.forEach((el, j) => el.style.display = j === i ? 'block' : 'none');
  const el = sc[i], d = S[i], last = i === S.length - 1;
  field(el, starts[i] + t);
  const ex = last ? 0 : E.io(cl((t - (d.dur - .7)) / .7));
  const ta = (t - .25) * (d.speed || 1);
  animate(el, ta);
  const c = el.querySelector('.content');
  const jitter = ex > .02 ? (hash(Math.floor(t * 30), i) - .5) * 2.4 * ex : 0;
  c.style.opacity = 1 - ex; c.style.transform = ex > .001 ? `translateX(${jitter}cqw)` : 'none';
  const fin = cl(t / .35); c.style.filter = fin < 1 ? `brightness(${1 + (1 - fin) * .8})` : 'none';
};

if (!window.__RENDER__) {
  let t0 = performance.now();
  const loop = now => { let T = ((now - t0) / 1000) % (TOTAL + 1.5), i = 0;
    while (i < S.length - 1 && T >= starts[i + 1]) i++;
    window.setFrame(i, Math.min(T - starts[i], S[i].dur)); requestAnimationFrame(loop); };
  document.addEventListener('click', () => { t0 = performance.now(); });
  window.addEventListener('load', () => window.loadFonts().then(() => { window.fit(); t0 = performance.now(); requestAnimationFrame(loop); }));
}
})();
