import { gsap } from 'gsap';
import Lenis from 'lenis';
import { hours } from '../data/practice';
import { localNow, status } from '../data/status';

// Live open/closed status in Indian time; the static "Open 7 days" stays if this never runs.
const el = document.querySelector<HTMLElement>('[data-status]');
const tick = () => {
  if (!el) return;
  const { day, min } = localNow();
  const s = status(hours, day, min);
  el.textContent = s.text;
  el.dataset.state = s.state;
};
tick();
setInterval(tick, 60_000);

const still = matchMedia('(prefers-reduced-motion: reduce)').matches;

// The hero video: plays muted on loop unless motion is reduced (then the poster stays); pauses off-screen
// and from its visible toggle.
const video = document.querySelector<HTMLVideoElement>('[data-hero-video]');
const vToggle = document.querySelector<HTMLButtonElement>('[data-video-toggle]');
if (video && vToggle && !still) {
  let paused = false, visible = true;
  const sync = () => { if (visible && !paused) video.play().catch(() => {}); else video.pause(); };
  new IntersectionObserver(([e]) => { visible = e.isIntersecting; sync(); }).observe(video);
  vToggle.addEventListener('click', () => {
    paused = !paused;
    vToggle.setAttribute('aria-pressed', String(paused));
    vToggle.textContent = paused ? 'Play video' : 'Pause video';
    sync();
  });
  vToggle.hidden = false;
}
if (!still) {
  const lenis = new Lenis();
  const raf = (t: number) => { lenis.raf(t); requestAnimationFrame(raf); };
  requestAnimationFrame(raf);

  // One settle for the hero, from a visible default: the content is never hidden by CSS.
  gsap.from('[data-settle]', { opacity: 0, y: 8, duration: 0.6, ease: 'power3.out', stagger: 0.05 });
  playLineage();
}

// The hero panel counts from 1887 to today; each milestone lights as its year arrives and its picture wipes in.
// Plays once, with a replay button. The static markup (every row lit, today's picture on top) is the no-motion state.
function playLineage() {
  const panel = document.querySelector<HTMLElement>('[data-lineage]');
  if (!panel) return;
  const count = panel.querySelector<HTMLElement>('[data-count]')!;
  const rows = [...panel.querySelectorAll<HTMLElement>('[data-row]')];
  const frames = [...panel.querySelectorAll<HTMLImageElement>('[data-frame]')];
  const caps = [...panel.querySelectorAll<HTMLElement>('[data-cap]')];
  const replay = panel.querySelector<HTMLButtonElement>('[data-replay]')!;
  const now = new Date().getFullYear();
  const years = rows.map((r) => Number(r.querySelector('.lineage__year')!.textContent) || now);

  const show = (i: number) => {
    rows[i].classList.add('is-on');
    caps.forEach((c, j) => c.classList.toggle('is-current', j === i));
    frames.forEach((f, j) => { f.alt = j === i ? f.dataset.alt || '' : ''; });
  };

  const tl = gsap.timeline({
    paused: true,
    delay: 0.3,
    onStart: () => { panel.classList.add('is-playing'); replay.hidden = true; },
    onComplete: () => { panel.classList.remove('is-playing'); replay.hidden = false; },
  });
  const n = { y: years[0] };
  const reset = () => {
    n.y = years[0];
    count.textContent = String(years[0]);
    rows.forEach((r) => r.classList.remove('is-on'));
    gsap.set(frames.slice(1), { clipPath: 'inset(100% 0% 0% 0%)' });
    panel.classList.add('is-playing');
    show(0);
  };
  reset();
  years.forEach((y, i) => {
    if (i > 0) {
      const dur = Math.min(1.1, 0.4 + (y - years[i - 1]) / 90);
      tl.to(n, { y, duration: dur, ease: 'power2.inOut', onUpdate: () => { count.textContent = String(Math.round(n.y)); } })
        .to(frames[i], { clipPath: 'inset(0% 0% 0% 0%)', duration: 0.8, ease: 'power3.inOut', onStart: () => show(i) }, `-=${Math.min(dur, 0.6)}`);
    }
    tl.to({}, { duration: i === years.length - 1 ? 0 : 1.1 }); // hold each year so its picture can be read
  });

  // Start when the panel is in view (on phones it sits below the fold).
  const io = new IntersectionObserver(([e]) => { if (e.isIntersecting) { tl.play(); io.disconnect(); } }, { threshold: 0.4 });
  io.observe(panel);
  replay.addEventListener('click', () => { tl.pause(0); reset(); tl.restart(true); });
}
