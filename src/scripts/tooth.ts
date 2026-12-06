// The hero's 3D tooth: a four-rooted glass molar raymarched in a fragment shader, its nerve (pulp chamber,
// root canals and branching filaments) pulsing with light that builds in the crown and drains down the roots. No model file, no 3D library.
// Colours come from the CSS tokens (--tooth-*). Turns slowly and leans toward the pointer.
// With reduced motion it draws one still frame at the glow's peak.

const VERT = `attribute vec2 p; void main(){ gl_Position = vec4(p, 0.0, 1.0); }`;
const FRAG = `
precision highp float;
uniform vec2 r; uniform float t; uniform vec2 m;
uniform vec3 cGlow, cHot, cRim, cGlass;

mat2 rot(float a){ float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }
float smin(float a, float b, float k){ float h = clamp(0.5 + 0.5*(b - a)/k, 0.0, 1.0); return mix(b, a, h) - k*h*(1.0 - h); }
float sdEll(vec3 p, vec3 s){ float k0 = length(p/s), k1 = length(p/(s*s)); return k0*(k0 - 1.0)/k1; }
float sdCone(vec3 p, vec3 a, vec3 b, float r1, float r2){ // round cone, iq
  vec3 ba = b - a; float l2 = dot(ba, ba), rr = r1 - r2, a2 = l2 - rr*rr, il2 = 1.0/l2;
  vec3 pa = p - a; float y = dot(pa, ba), z = y - l2;
  vec3 xv = pa*l2 - ba*y; float x2 = dot(xv, xv), y2 = y*y*l2, z2 = z*z*l2;
  float k = sign(rr)*rr*rr*x2;
  if (sign(z)*a2*z2 > k) return sqrt(x2 + z2)*il2 - r2;
  if (sign(y)*a2*y2 < k) return sqrt(x2 + y2)*il2 - r1;
  return (sqrt(x2*a2*il2) + y*rr)*il2 - r1;
}
float seg(vec3 p, vec3 a, vec3 b){ vec3 pa = p - a, ba = b - a; return length(pa - ba*clamp(dot(pa, ba)/dot(ba, ba), 0.0, 1.0)); }

// Four roots: the front pair splays outward and runs longest; the back pair sits inside it, seen through the gap
vec3 rootA(float sx, float sz){ return vec3((sz > 0.0 ? 0.26 : 0.17)*sx, 0.0, 0.14*sz); }
vec3 rootB(float sx, float sz){ return vec3((sz > 0.0 ? 0.32 : 0.2)*sx, -0.64, 0.15*sz); }
vec3 rootC(float sx, float sz){ return vec3((sz > 0.0 ? 0.22 : 0.13)*sx, sz > 0.0 ? -1.32 : -1.16, 0.12*sz); }
float root(vec3 p, float sx, float sz){
  float k = sz > 0.0 ? 1.0 : 0.88;
  return smin(sdCone(p, rootA(sx, sz), rootB(sx, sz), 0.23*k, 0.18*k), sdCone(p, rootB(sx, sz), rootC(sx, sz), 0.18*k, 0.08*k), 0.06);
}
float tooth(vec3 p){
  // Crown: a tall body with four big rounded cusps, a deep notch between the front two
  float d = sdEll(p - vec3(0.0, 0.46, 0.0), vec3(0.55, 0.52, 0.44));
  d = smin(d, length(p - vec3( 0.25, 0.79,  0.15)) - 0.28, 0.2);
  d = smin(d, length(p - vec3(-0.25, 0.80,  0.15)) - 0.28, 0.2);
  d = smin(d, length(p - vec3( 0.25, 0.77, -0.15)) - 0.27, 0.2);
  d = smin(d, length(p - vec3(-0.25, 0.78, -0.15)) - 0.27, 0.2);
  d = -smin(-d, sdEll(p - vec3(0.0, 1.07, 0.0), vec3(0.075, 0.17, 0.8)), 0.08);
  d = -smin(-d, sdEll(p - vec3(0.0, 1.08, 0.0), vec3(0.8, 0.12, 0.05)), 0.06);
  // Root trunk, then the four roots
  d = smin(d, sdEll(p - vec3(0.0, -0.06, 0.0), vec3(0.47, 0.4, 0.37)), 0.16);
  float rr = min(smin(root(p, 1.0, 1.0), root(p, 1.0, -1.0), 0.1), smin(root(p, -1.0, 1.0), root(p, -1.0, -1.0), 0.1));
  return smin(d, rr, 0.16);
}
// The nerve: the pulp chamber with horns toward the cusps, and a canal down the middle of every root
float canal(vec3 p, float sx, float sz){
  vec3 a = rootA(sx, sz)*vec3(0.8, 1.0, 0.8) + vec3(0.0, 0.18, 0.0);
  return min(seg(p, a, rootB(sx, sz)), seg(p, rootB(sx, sz), rootC(sx, sz) + vec3(0.0, 0.08, 0.0)));
}
float canals(vec3 p){ return min(min(canal(p, 1.0, 1.0), canal(p, -1.0, 1.0)), min(canal(p, 1.0, -1.0), canal(p, -1.0, -1.0))); }
float chamber(vec3 p){
  float d = sdEll(p - vec3(0.0, 0.42, 0.0), vec3(0.27, 0.2, 0.2));
  d = smin(d, seg(p, vec3( 0.12, 0.45,  0.08), vec3( 0.2, 0.72,  0.13)) - 0.03, 0.1);
  d = smin(d, seg(p, vec3(-0.12, 0.45,  0.08), vec3(-0.2, 0.73,  0.13)) - 0.03, 0.1);
  d = smin(d, seg(p, vec3( 0.12, 0.45, -0.08), vec3( 0.2, 0.7, -0.13)) - 0.03, 0.1);
  d = smin(d, seg(p, vec3(-0.12, 0.45, -0.08), vec3(-0.2, 0.71, -0.13)) - 0.03, 0.1);
  return d;
}
float h3(vec3 p){ p = fract(p*0.3183099 + 0.1); p *= 17.0; return fract(p.x*p.y*p.z*(p.x + p.y + p.z)); }
float n3(vec3 x){
  vec3 i = floor(x), f = fract(x); f = f*f*(3.0 - 2.0*f);
  return mix(mix(mix(h3(i), h3(i + vec3(1,0,0)), f.x), mix(h3(i + vec3(0,1,0)), h3(i + vec3(1,1,0)), f.x), f.y),
             mix(mix(h3(i + vec3(0,0,1)), h3(i + vec3(1,0,1)), f.x), mix(h3(i + vec3(0,1,1)), h3(i + vec3(1,1,1)), f.x), f.y), f.z);
}
// Nerve filaments: jagged threads running down the tooth, set around its vertical axis and bent by noise,
// broken into pieces so they read as branches, like lightning
float strand(vec3 p, float n, float seed){
  float ang = atan(p.z, p.x + (abs(p.x) + abs(p.z) < 1e-3 ? 1e-3 : 0.0)); // atan(0, 0) is undefined on some GPUs
  float jag = n3(p*vec3(2.4, 1.1, 2.4) + seed)*1.5 + n3(p*vec3(7.0, 3.5, 7.0) + seed*1.7)*0.45;
  return abs(fract(ang*n/6.2831853 + jag) - 0.5)*2.0;   // 0 on a thread
}
vec2 veins(vec3 p){ // x: the bright core of the threads, y: their soft glow
  float a = strand(p, 9.0, 1.3), b = strand(p, 19.0, 7.9);
  float ma = smoothstep(0.22, 0.48, n3(p*vec3(2.0, 0.9, 2.0) + 3.3));
  float mb = smoothstep(0.38, 0.6, n3(p*vec3(3.4, 1.6, 3.4) + 9.1));
  return vec2(((1.0 - smoothstep(0.0, 0.09, a))*ma + 0.8*(1.0 - smoothstep(0.0, 0.11, b))*mb),
              ((1.0 - smoothstep(0.0, 0.3, a))*ma + 0.5*(1.0 - smoothstep(0.0, 0.3, b))*mb));
}
// The heartbeat: light builds in the crown and drains down the roots; sometimes only one half lights
float energy(vec3 p){
  float ph = fract(t/5.5 - (0.55 - p.y)*0.08);
  float beat = smoothstep(0.0, 0.28, ph)*(1.0 - smoothstep(0.35, 0.95, ph));
  float side = sin(t*0.36 + 0.8);
  float half_ = mix(1.0, smoothstep(-0.22, 0.22, p.x*sign(side)), smoothstep(0.35, 0.9, abs(side)));
  return 0.1 + (1.15*beat + 0.15)*half_;
}
vec3 normal(vec3 p){
  vec2 e = vec2(0.0015, -0.0015);
  vec3 g = e.xyy*tooth(p + e.xyy) + e.yyx*tooth(p + e.yyx) + e.yxy*tooth(p + e.yxy) + e.xxx*tooth(p + e.xxx);
  return g/max(length(g), 1e-7);
}
// World to tooth space: bob, tilt, turn, then widen (x is squeezed, so the tooth reads wider)
vec3 toDir(vec3 p, mat2 ry, mat2 rx){ p.yz = rx*p.yz; p.xz = ry*p.xz; p.x *= 0.86; return p; }
vec3 toObj(vec3 p, mat2 ry, mat2 rx){ p.y -= 0.03*sin(t*0.6); return toDir(p, ry, rx); }

void main(){
  vec2 uv = (2.0*gl_FragCoord.xy - r)/r.y;
  vec3 ro = vec3(0.0, -0.14, 5.0), rd = normalize(vec3(uv, -3.1));
  mat2 ry = rot(0.5*sin(t*0.21) + 0.45*m.x), rx = rot(-0.12 + 0.04*sin(t*0.17) - 0.16*m.y);

  vec3 oc = ro - vec3(0.0, -0.14, 0.0);
  float edge = smoothstep(1.0, 0.82, abs(uv.y))*smoothstep(r.x/r.y, r.x/r.y - 0.18, abs(uv.x)); // the glow never meets the canvas edge
  float bb = dot(oc, rd), cc = dot(oc, oc) - 2.56, disc = bb*bb - cc;
  vec4 outc = vec4(0.0);
  if (disc > 0.0) {
    float s = sqrt(disc), tt = -bb - s, tEnd = -bb + s, minD = 9.0; bool hit = false; vec3 pos;
    float d = 9.0;
    for (int i = 0; i < 90; i++) {
      pos = toObj(ro + rd*tt, ry, rx);
      d = tooth(pos); minD = min(minD, d);
      if (d < 0.001) { hit = true; break; }
      tt += d*0.85; if (tt > tEnd) break;
    }
    if (!hit && d < 0.006) hit = true;           // grazing rays along the roots ran out of steps
    float glowNow = energy(vec3(0.0, 0.45, 0.0));
    if (hit) {
      vec3 n = normal(pos);
      vec3 ird = normalize(toDir(rd, ry, rx));
      float fres = pow(1.0 - max(dot(n, -ird), 0.0), 2.5);
      vec3 L = normalize(vec3(-0.45, 0.8, 0.5));
      float spec = pow(max(dot(reflect(ird, n), L), 0.0), 60.0);
      float spec2 = pow(max(dot(reflect(ird, n), normalize(vec3(0.7, 0.3, 0.6))), 0.0), 24.0);
      // Through the glass: a soft volume glow from the pulp chamber and root canals
      vec3 q = pos, dir = refract(ird, n, 0.7);
      if (dot(dir, dir) < 0.25) dir = ird;
      dir = normalize(dir - n*max(0.0, dot(dir, n) + 0.3)); // always head inward, even where creases blur the normal
      float glow = 0.0, hot = 0.0, trans = 1.0, thick = 0.0;
      for (int j = 0; j < 16; j++) {
        q += dir*0.08;
        if (tooth(q) > 0.0) continue;            // skip, not stop: a ray can leave through a crease and re-enter
        thick += 0.08;
        float e = energy(q);
        float ch = max(chamber(q), 0.0), cd = canals(q);
        glow += e*trans*(exp(-ch*6.0)*1.0 + exp(-cd*16.0)*0.8);
        hot  += e*e*trans*(exp(-ch*20.0)*1.3 + exp(-cd*55.0)*0.9);
        trans *= 0.937;
      }
      glow *= 0.16; hot *= 0.176;
      // ...and sharp filaments on three shells just inside the surface, densest near the nerve
      float vc = 0.0, vg = 0.0;
      for (int k = 0; k < 3; k++) {
        float depth = 0.05 + 0.1*float(k)*float(k + 1)*0.5;
        vec3 sp = pos + normalize(dir - n)*depth;   // lean inward, so shells stay inside at creases
        if (tooth(sp) > 0.0) continue;
        float reach = clamp(exp(-max(chamber(sp), 0.0)*1.6) + exp(-canals(sp)*2.6), 0.0, 1.0);
        float e = energy(sp)*reach*(1.0 - 0.25*float(k));
        vec2 v = veins(sp);
        vc += v.x*e; vg += v.y*e;
      }
      vec3 inner = cGlow*(glow*2.0 + vg*0.45 + vc*1.5) + cHot*(hot*hot*2.4 + hot*0.6 + vc*0.35);
      vec3 col = cGlass*(0.22*mix(1.0, 0.5, min(thick, 1.2)) + 0.8*fres) + cRim*(fres*fres*0.9 + spec*1.5 + spec2*0.35);
      col += 1.0 - exp(-inner*1.3);
      col += cGlow*fres*glowNow*0.25;            // the inner fire catches the glass edges
      float lum = dot(inner, vec3(0.3, 0.5, 0.2));
      float a = clamp(0.4 + 0.25*min(thick, 1.0) + fres*0.5 + lum*0.6 + spec, 0.0, 1.0);
      outc = vec4(col, a);
    } else {
      float halo = exp(-max(minD, 0.0)*9.0)*smoothstep(0.0, 0.7, s)*edge*0.3*glowNow;     // fades out before the bounds
      outc = vec4(cGlow*halo, 0.0);             // premultiplied, zero alpha: an additive halo
    }
  }
  outc.rgb += (fract(sin(dot(gl_FragCoord.xy + t, vec2(12.9898, 78.233)))*43758.5453) - 0.5)*0.012*outc.a;
  gl_FragColor = outc;
}`;

// Resolve a CSS colour token (oklch included) to RGB 0..1 via a 1px canvas.
function rgb(token: string): [number, number, number] {
  const c = document.createElement('canvas'); c.width = c.height = 1;
  const x = c.getContext('2d')!;
  x.fillStyle = getComputedStyle(document.documentElement).getPropertyValue(token).trim();
  x.fillRect(0, 0, 1, 1);
  const d = x.getImageData(0, 0, 1, 1).data;
  return [d[0] / 255, d[1] / 255, d[2] / 255];
}

export function startTooth(still: boolean) {
  const canvas = document.querySelector<HTMLCanvasElement>('[data-tooth]');
  const toggle = document.querySelector<HTMLButtonElement>('[data-tooth-toggle]');
  const gl = canvas?.getContext('webgl', { antialias: false, alpha: true, premultipliedAlpha: true });
  if (!canvas || !gl || !toggle) return; // the CSS glow stays

  const sh = (type: number, src: string) => { const s = gl.createShader(type)!; gl.shaderSource(s, src); gl.compileShader(s); return s; };
  const prog = gl.createProgram()!;
  gl.attachShader(prog, sh(gl.VERTEX_SHADER, VERT));
  gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, FRAG));
  gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) { console.warn('tooth shader:', gl.getProgramInfoLog(prog)); return; }
  gl.useProgram(prog);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  const loc = gl.getAttribLocation(prog, 'p');
  gl.enableVertexAttribArray(loc);
  gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
  const u = (k: string) => gl.getUniformLocation(prog, k);
  ([['cGlow', '--tooth-glow'], ['cHot', '--tooth-hot'], ['cRim', '--tooth-rim'], ['cGlass', '--tooth-glass']] as const)
    .forEach(([k, tok]) => gl.uniform3fv(u(k), rgb(tok)));

  // Render scale: full detail on desktop, lighter on narrow screens; drops once if frames run slow
  let scale = Math.min(devicePixelRatio, 1, innerWidth < 960 ? 0.8 : 1);
  const resize = () => {
    canvas.width = Math.max(1, Math.round(canvas.clientWidth * scale));
    canvas.height = Math.max(1, Math.round(canvas.clientHeight * scale));
    gl.viewport(0, 0, canvas.width, canvas.height);
    gl.uniform2f(u('r'), canvas.width, canvas.height);
    gl.drawArrays(gl.TRIANGLES, 0, 3); // resizing clears the canvas; redraw so a still frame survives
  };
  gl.uniform1f(u('t'), still ? 1.5 : 0); gl.uniform2f(u('m'), 0, 0);
  new ResizeObserver(resize).observe(canvas);
  resize();

  const draw = (time: number, mx: number, my: number) => {
    gl.uniform1f(u('t'), time); gl.uniform2f(u('m'), mx, my);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  };
  canvas.classList.add('is-live');
  if (still) { draw(1.5, 0, 0); return; } // one frame at the glow's peak

  // Pointer lean, eased in the frame loop
  const target = { x: 0, y: 0 }, lean = { x: 0, y: 0 };
  addEventListener('pointermove', (e) => {
    if (e.pointerType !== 'mouse') return;
    target.x = (e.clientX / innerWidth) * 2 - 1; target.y = (e.clientY / innerHeight) * 2 - 1;
  }, { passive: true });

  let raf = 0, last = performance.now(), time = 0, visible = true, paused = false, slow = 0, frames = 0;
  const frame = (now: number) => {
    const dt = now - last; last = now;
    time += Math.min(dt, 50) / 1000;
    if (scale > 0.75 && ++frames > 20) { slow = slow * 0.9 + (dt > 28 ? 1 : 0) * 0.1; if (slow > 0.6) { scale *= 0.7; resize(); slow = 0; } }
    lean.x += (target.x - lean.x) * 0.05; lean.y += (target.y - lean.y) * 0.05;
    draw(time, lean.x, lean.y);
    raf = requestAnimationFrame(frame);
  };
  const sync = () => {
    cancelAnimationFrame(raf);
    if (visible && !paused && !document.hidden) { last = performance.now(); raf = requestAnimationFrame(frame); }
  };
  new IntersectionObserver(([e]) => { visible = e.isIntersecting; sync(); }).observe(canvas);
  document.addEventListener('visibilitychange', sync);
  toggle.addEventListener('click', () => {
    paused = !paused;
    toggle.setAttribute('aria-pressed', String(paused));
    toggle.textContent = paused ? 'Play animation' : 'Pause animation';
    sync();
  });

  draw(0, 0, 0);
  toggle.hidden = false;
  sync();
}
