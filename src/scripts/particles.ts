// The hero's background: a drifting particle network, after the particles.js "grab" demo, drawn on a 2D canvas.
// Particles bounce off the edges and link with lines when close; the pointer pulls lines toward itself,
// a click adds four particles. Colours come from the CSS tokens (--particle-*).
// With reduced motion it draws one still frame; it pauses off-screen, on a hidden tab, and from the toggle.

type P = { x: number; y: number; vx: number; vy: number; r: number; a: number; da: number };

export function startParticles(still: boolean) {
  const canvas = document.querySelector<HTMLCanvasElement>('[data-particles]');
  const toggle = document.querySelector<HTMLButtonElement>('[data-particles-toggle]');
  const host = canvas?.parentElement;
  const ctx = canvas?.getContext('2d');
  if (!canvas || !ctx || !host) return;

  const css = getComputedStyle(document.documentElement);
  const dot = css.getPropertyValue('--particle').trim();
  const line = css.getPropertyValue('--particle-line').trim();
  const LINK = 160, GRAB = 220, SPEED = 0.6;   // link distance, pointer reach (CSS px), drift speed

  let w = 0, h = 0, dpr = 1;
  let ps: P[] = [];
  const make = (x = Math.random() * w, y = Math.random() * h): P => ({
    x, y, vx: (Math.random() - 0.5) * 2 * SPEED, vy: (Math.random() - 0.5) * 2 * SPEED,
    r: 1 + Math.random() * 2, a: 0.3 + Math.random() * 0.4, da: (Math.random() - 0.5) * 0.01,
  });
  const resize = () => {
    dpr = Math.min(devicePixelRatio, 2);
    w = host.clientWidth; h = host.clientHeight;
    canvas.width = w * dpr; canvas.height = h * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const n = Math.round((w * h) / 9000);                // about 140 on an 800 x 900 area, as in the original
    while (ps.length < n) ps.push(make());
    ps.length = Math.min(ps.length, n + 40);             // keep clicked-in particles, within reason
  };

  const pointer = { x: -1e4, y: -1e4 };
  host.addEventListener('pointermove', (e) => { const b = host.getBoundingClientRect(); pointer.x = e.clientX - b.left; pointer.y = e.clientY - b.top; });
  host.addEventListener('pointerleave', () => { pointer.x = pointer.y = -1e4; });
  host.addEventListener('click', (e) => {
    if ((e.target as Element).closest('a, button')) return;
    const b = host.getBoundingClientRect();
    for (let i = 0; i < 4; i++) ps.push(make(e.clientX - b.left, e.clientY - b.top));
  });

  const draw = () => {
    ctx.clearRect(0, 0, w, h);
    ctx.lineWidth = 1.2;
    ctx.strokeStyle = line;
    for (let i = 0; i < ps.length; i++) {
      const p = ps[i];
      for (let j = i + 1; j < ps.length; j++) {
        const q = ps[j], dx = p.x - q.x, dy = p.y - q.y, d = dx * dx + dy * dy;
        if (d < LINK * LINK) { ctx.globalAlpha = 0.4 * (1 - Math.sqrt(d) / LINK); ctx.beginPath(); ctx.moveTo(p.x, p.y); ctx.lineTo(q.x, q.y); ctx.stroke(); }
      }
      const gx = p.x - pointer.x, gy = p.y - pointer.y, g = Math.sqrt(gx * gx + gy * gy);
      if (g < GRAB) { ctx.globalAlpha = 0.8 * (1 - g / GRAB); ctx.beginPath(); ctx.moveTo(p.x, p.y); ctx.lineTo(pointer.x, pointer.y); ctx.stroke(); }
    }
    ctx.fillStyle = dot;
    for (const p of ps) { ctx.globalAlpha = p.a; ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2); ctx.fill(); }
    ctx.globalAlpha = 1;
  };
  const step = () => {
    for (const p of ps) {
      p.x += p.vx; p.y += p.vy;
      if (p.x < 0 || p.x > w) p.vx *= -1;                // bounce off the edges
      if (p.y < 0 || p.y > h) p.vy *= -1;
      p.a += p.da; if (p.a < 0.3 || p.a > 0.75) p.da *= -1;   // a slow twinkle
    }
  };

  new ResizeObserver(() => { resize(); draw(); }).observe(host);
  resize();
  draw();
  canvas.classList.add('is-live');
  if (still || !toggle) return;                          // reduced motion: one still frame

  let raf = 0, visible = true, paused = false;
  const frame = () => { step(); draw(); raf = requestAnimationFrame(frame); };
  const sync = () => { cancelAnimationFrame(raf); if (visible && !paused && !document.hidden) raf = requestAnimationFrame(frame); };
  new IntersectionObserver(([e]) => { visible = e.isIntersecting; sync(); }).observe(canvas);
  document.addEventListener('visibilitychange', sync);
  toggle.addEventListener('click', () => {
    paused = !paused;
    toggle.setAttribute('aria-pressed', String(paused));
    toggle.textContent = paused ? 'Play background' : 'Pause background';
    sync();
  });
  toggle.hidden = false;
  sync();
}
