# Rebuilds the transparent molar from the reference sheet (blender/reference/sheet.webp).
# Stage 1: the outer shape, a rounded visual hull of three traced views (front, right side, top).
# Stage 2: the layers inside it (dentin, an amber band, the pulp with a canal down each root), the yellow
#          nerves and red/blue vessels grown inside the pulp, the glass and tissue materials, and
#          checkpoint renders beside the sheet.
# Run: /Applications/Blender.app/Contents/MacOS/Blender -b -P blender/tooth.py -- [--check] [--shape]
import bpy, math, os, random, sys
import numpy as np
import openvdb as vdb
from mathutils import Vector, Matrix

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(ROOT, 'blender', 'reference')
OUT = os.path.join(ROOT, 'blender', 'checks')
SCRATCH = os.environ.get('TOOTH_SCRATCH', OUT)
CHECK = '--check' in sys.argv
SHAPE_ONLY = '--shape' in sys.argv
H = 3.0          # tooth height in Blender units
VOX = 0.012      # voxel size of the fields
ARCH = 0.5       # the arch between the roots starts this far down the front view (measured: about half)


# --- Stage 1: tracing the views and building the outer shape -------------------------------------

def mask(name, thresh=0.24, opening=0):
    """Trace a view: background is the dark region connected to the border; the tooth is the
    connected shape that holds the upper-middle of the crown (so panel edges and halos drop out)."""
    img = bpy.data.images.load(os.path.join(REF, f'{name}.png'))
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1]   # row 0 = top
    dark = px[..., :3].max(axis=2) < thresh

    def flood(seed, allowed):
        reg = seed & allowed
        while True:
            g = reg.copy()
            g[1:] |= reg[:-1]; g[:-1] |= reg[1:]; g[:, 1:] |= reg[:, :-1]; g[:, :-1] |= reg[:, 1:]
            g &= allowed
            if (g == reg).all():
                return reg
            reg = g

    border = np.zeros_like(dark); border[0] = border[-1] = True; border[:, 0] = border[:, -1] = True
    fg = ~flood(border, dark)
    seed = np.zeros_like(fg)
    rows, cols = np.nonzero(fg)
    r0, r1 = rows.min(), rows.max()
    sr = int(r0 + (r1 - r0) * 0.3)
    sc = int(np.median(cols[rows == sr])) if (rows == sr).any() else w // 2
    seed[sr, sc] = True
    m = flood(seed, fg)
    bpy.data.images.remove(img)
    # Opening (erode, then dilate): removes small bumps of glow caught on the outline
    for op in ('erode',) * opening + ('dilate',) * opening:
        n = np.pad(m, 1, constant_values=(op == 'erode'))
        nb = [n[1:-1, 1:-1], n[:-2, 1:-1], n[2:, 1:-1], n[1:-1, :-2], n[1:-1, 2:]]
        m = np.logical_and.reduce(nb) if op == 'erode' else np.logical_or.reduce(nb)
    return m


def carve_arch(m, top_frac):
    """The glow inside the arch between the roots reads as tooth when traced; carve the arch up to
    the height the reference shows: a round top, then sides that part toward the root tips."""
    r0, r1, c0, c1 = bbox(m)
    mid = m[:, (c0 + c1) // 2]
    rows = np.arange(m.shape[0])
    gap_rows = rows[(~mid) & (rows > r0 + (r1 - r0) * 0.25) & (rows <= r1)]
    if not len(gap_rows):
        return m
    rg = gap_rows.min()                              # where the traced gap starts
    probe = min(rg + 28, r1 - 2)
    run = np.nonzero(~m[probe, c0:c1 + 1])[0] + c0   # gap columns a little below its start
    run = run[np.abs(run - (c0 + c1) / 2) < (c1 - c0) * 0.25]
    if not len(run):
        return m
    gc, half = (run.min() + run.max()) / 2, (run.max() - run.min()) / 2
    rt = int(r0 + (r1 - r0) * top_frac)
    m = m.copy()
    for r in range(rt, r1 + 1):
        dy = r - rt
        w = np.sqrt(max(0.0, half * half - (half - dy) ** 2)) if dy < half else half * (1 + 0.9 * (dy - half) / max(1, r1 - rt))
        m[r, int(np.floor(gc - w)):int(np.ceil(gc + w)) + 1] = False
    return m


def sdist(m):
    """Approximate signed distance in pixels (positive outside), by counting erosions both ways."""
    def depth(a):
        d = np.zeros(a.shape, np.float32); cur = a.copy(); k = 0
        while cur.any() and k < 400:
            k += 1; d += cur
            n = np.pad(cur, 1, constant_values=False)
            cur = n[1:-1, 1:-1] & n[:-2, 1:-1] & n[2:, 1:-1] & n[1:-1, :-2] & n[1:-1, 2:] & n[:-2, :-2] & n[2:, 2:] & n[:-2, 2:] & n[2:, :-2]
        return d
    pad = np.pad(m, 40, constant_values=False)
    sd = depth(~pad) - depth(pad)
    return soft_f(sd, 2, 3), 40


def soft_f(v, r, passes):
    for _ in range(passes):
        for ax in (0, 1):
            c = np.cumsum(np.pad(v, [(r + 1, r) if a == ax else (0, 0) for a in range(2)], mode='edge'), axis=ax)
            v = (np.take(c, np.arange(2 * r + 1, c.shape[ax]), axis=ax) - np.take(c, np.arange(0, c.shape[ax] - 2 * r - 1), axis=ax)) / (2 * r + 1)
    return v


def bilinear(f, rows, cols, outside):
    rows, cols = np.broadcast_arrays(rows, cols)
    r0 = np.clip(np.floor(rows).astype(int), 0, f.shape[0] - 2); c0 = np.clip(np.floor(cols).astype(int), 0, f.shape[1] - 2)
    fr = np.clip(rows - r0, 0, 1); fc = np.clip(cols - c0, 0, 1)
    v = (f[r0, c0] * (1 - fr) * (1 - fc) + f[r0 + 1, c0] * fr * (1 - fc) + f[r0, c0 + 1] * (1 - fr) * fc + f[r0 + 1, c0 + 1] * fr * fc)
    oob = (rows < 0) | (rows > f.shape[0] - 1) | (cols < 0) | (cols > f.shape[1] - 1)
    return np.where(oob, outside, v).astype(np.float32)


def smax(a, b, k):
    """Smooth maximum of two signed distances: a rounded intersection with radius about k."""
    return 0.5 * (a + b + np.sqrt((a - b) ** 2 + k * k))


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def bbox(m):
    r, c = np.nonzero(m)
    return r.min(), r.max(), c.min(), c.max()


def hull():
    F, R, T = carve_arch(mask('front', 0.36, 3), ARCH), mask('right', 0.3, 2), mask('top', 0.3, 2)
    fr0, fr1, fc0, fc1 = bbox(F); fpx = H / (fr1 - fr0); W = (fc1 - fc0) * fpx
    rr0, rr1, rc0, rc1 = bbox(R); rpx = H / (rr1 - rr0); D = (rc1 - rc0) * rpx
    tr0, tr1, tc0, tc1 = bbox(T); tpx = W / (tc1 - tc0); Dt = (tr1 - tr0) * tpx
    pad = 4 * VOX
    xs = np.arange(-W / 2 - pad, W / 2 + pad, VOX)
    ys = np.arange(-D / 2 - pad, D / 2 + pad, VOX)
    zs = np.arange(-H / 2 - pad, H / 2 + pad, VOX)
    # Each outline as a signed distance in scene units (positive outside), sampled across the grid
    (dF, pF), (dR, pR), (dT, pT) = sdist(F), sdist(R), sdist(T)
    big = 10.0
    # Front view: camera at -y, image right = +x, up = +z
    front = bilinear(dF, (pF + fr0 + (H / 2 - zs) / fpx)[:, None], (pF + fc0 + (xs + W / 2) / fpx)[None, :], big) * fpx    # (Z, X)
    # Right view: camera at +x, image right = +y
    right = bilinear(dR, (pR + rr0 + (H / 2 - zs) / rpx)[:, None], (pR + rc0 + (ys + D / 2) / rpx)[None, :], big) * rpx    # (Z, Y)
    # Top view: camera at +z, image right = +x, image up = +y; its depth rescaled to the side view's
    yt = ys * (Dt / D)
    top = bilinear(dT, (pT + tr0 + (Dt / 2 - yt) / tpx)[:, None], (pT + tc0 + (xs + W / 2) / tpx)[None, :], big) * tpx      # (Y, X)
    K = 0.11                                 # rounding where the outlines meet: organic, not faceted
    sd = smax(smax(front[:, None, :], right[:, :, None], K), top[None, :, :], K)                   # (Z, Y, X)
    sd = occlusal(sd, xs, ys, zs, W, D)
    print('HULL', dict(W=round(float(W), 3), D=round(float(D), 3), Dtop=round(float(Dt), 3)))
    return dict(sd=sd, xs=xs, ys=ys, zs=zs, origin=Vector((xs[0], ys[0], zs[0])), masks=(F, R, T),
                z_arch=H / 2 - ARCH * H)


def occlusal(sd, xs, ys, zs, W, D):
    """The biting surface the outlines can't capture: four rounded cusps over the sheet's two front
    cusps, a central pit, and grooves running between the cusps (a long one, a cross one, and four
    short ones out to the corners), sculpted into the top of the crown only."""
    X, Y, Z = xs[None, None, :], ys[None, :, None], zs[:, None, None]
    top = zs[np.nonzero((sd < 0).any(axis=(1, 2)))[0].max()]
    w = smoothstep(top - 0.5, top - 0.08, Z)                  # 0 below the upper crown, 1 at the top
    g = lambda u, s: np.exp(-(u / s) ** 2)
    cx, cy = 0.23 * W, 0.2 * D
    cusps = sum(g(np.hypot(X - sx * cx, Y - sy * cy), 0.2) for sx in (-1, 1) for sy in (-1, 1))
    pit = g(np.hypot(X, Y), 0.16)
    long_groove = g(Y, 0.045) * (1 - smoothstep(0.32 * W, 0.46 * W, np.abs(X)))
    cross_groove = g(X, 0.045) * (1 - smoothstep(0.3 * D, 0.44 * D, np.abs(Y)))
    corners = sum(g((Y * sx * cx - X * sy * cy) / np.hypot(cx, cy), 0.035) * smoothstep(0.08, 0.2, np.hypot(X, Y)) *
                  (1 - smoothstep(0.42, 0.62, np.hypot(X, Y))) * (np.sign(X) == sx) * (np.sign(Y) == sy)
                  for sx in (-1, 1) for sy in (-1, 1))
    return sd - w * (0.065 * cusps) + w * (0.09 * pit + 0.055 * long_groove + 0.05 * cross_groove + 0.035 * corners)


def density(inside):
    """A distance-like field (positive inside, scene units) as 0..1 density, 0.5 on the surface."""
    return np.clip(0.5 + inside / (4 * VOX), 0.0, 1.0)


def surface(name, field, origin, smooth=12, ratio=0.5):
    """Smooth isosurface of a 0..1 field (Z, Y, X) through OpenVDB: write a grid, load it as a
    volume, mesh it with Volume to Mesh, then smooth and thin the mesh."""
    g = vdb.FloatGrid()
    g.copyFromArray(np.ascontiguousarray(field.transpose(2, 1, 0)))   # to (x, y, z)
    g.name = 'density'
    g.transform = vdb.createLinearTransform(voxelSize=VOX)
    path = os.path.join(SCRATCH, f'{name}.vdb')
    vdb.write(path, grids=[g])
    vol = bpy.data.volumes.new(name + 'Grid'); vol.filepath = path; vol.grids.load()
    vob = bpy.data.objects.new(name + 'Volume', vol); bpy.context.collection.objects.link(vob)
    vob.location = origin
    ob = bpy.data.objects.new(name, bpy.data.meshes.new(name)); bpy.context.collection.objects.link(ob)
    ob.location = origin
    m = ob.modifiers.new('VolumeToMesh', 'VOLUME_TO_MESH')
    m.object = vob; m.grid_name = 'density'; m.threshold = 0.5; m.adaptivity = 0.0; m.use_smooth_shade = True
    bake(ob)
    bpy.data.objects.remove(vob); bpy.data.volumes.remove(vol)
    s = ob.modifiers.new('Smooth', 'LAPLACIANSMOOTH'); s.iterations = smooth; s.lambda_factor = 0.5; s.use_volume_preserve = True
    d = ob.modifiers.new('Decimate', 'DECIMATE'); d.ratio = ratio
    bake(ob)
    for f in ob.data.polygons:
        f.use_smooth = True
    return ob


def bake(ob):
    """Apply the object's modifiers into its mesh."""
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    old = ob.data
    ob.modifiers.clear(); ob.data = me
    bpy.data.meshes.remove(old)


# --- Stage 2: the layers inside --------------------------------------------------------------------

def smin(a, b, k):
    """Smooth minimum of two signed distances: a rounded union."""
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b * (1 - h) + a * h - k * h * (1 - h)


def layers(G):
    """Enamel thick on the crown and thin on the roots; dentin inside it; the pulp as the sheet draws
    it: a rounded chamber with two horns rising under the cusps, joined to a canal down the centre of
    each root that narrows toward the tip; an amber band hugging the pulp."""
    neg = -G['sd']                                            # depth inside the tooth
    xs, ys, zs = G['xs'], G['ys'], G['zs']
    X, Y, Z = xs[None, None, :], ys[None, :, None], zs[:, None, None]
    za = G['z_arch']
    t_en = 0.05 + 0.11 * smoothstep(za - 0.25, za + 0.45, Z)
    dentin = neg - t_en

    # Chamber and horns, as rounded ellipsoids
    W = xs[-1] - xs[0]; D = ys[-1] - ys[0]
    zc = H / 2 - 0.34 * H                                     # measured from the sheet's front view

    def ellipsoid(cx, cz, rx, ry, rz):
        q = np.sqrt(((X - cx) / rx) ** 2 + (Y / ry) ** 2 + ((Z - cz) / rz) ** 2)
        return (q - 1.0) * min(rx, ry, rz)

    pulp_sd = ellipsoid(0.0, zc, 0.23 * W, 0.25 * D, 0.3)
    for sx in (-1, 1):
        pulp_sd = smin(pulp_sd, ellipsoid(sx * 0.17 * W, zc + 0.24, 0.1 * W, 0.16 * D, 0.2), 0.14)

    # Canals: per root, the centre line is the centroid of its deepest voxels, slice by slice
    left = xs < 0
    for side_mask in (left, ~left):
        cx = np.full(len(zs), np.nan); cy = np.full(len(zs), np.nan); rad = np.zeros(len(zs))
        for k, z in enumerate(zs):
            if z > za + 0.4:
                continue
            sl = neg[k][:, side_mask]
            md = sl.max()
            if md < 0.07:
                continue
            iy, ix = np.nonzero(sl > 0.75 * md)
            cx[k] = xs[side_mask][ix].mean(); cy[k] = ys[iy].mean()
            rad[k] = np.clip(0.36 * md, 0.025, 0.11)
        ok = ~np.isnan(cx)
        idx = np.arange(len(zs))
        for arr in (cx, cy):                                 # smooth the centre line along its length
            arr[ok] = np.convolve(np.pad(arr[ok], 6, mode='edge'), np.ones(13) / 13, mode='valid')
        canal = np.where(ok[:, None, None],
                         np.sqrt((X - np.nan_to_num(cx)[:, None, None]) ** 2 + (Y - np.nan_to_num(cy)[:, None, None]) ** 2) - rad[:, None, None],
                         10.0)
        pulp_sd = smin(pulp_sd, canal, 0.1)

    pulp = np.minimum(-pulp_sd, dentin - 0.08)
    amber = np.minimum(pulp + 0.13, dentin - 0.035)
    return dentin, amber, pulp


# --- Stage 2: nerves and vessels -------------------------------------------------------------------

class Pulp:
    """Lookups into the pulp field (positive inside, scene units)."""
    def __init__(self, field, origin):
        self.f, self.o = field, origin

    def val(self, p):
        i = np.round((np.array(p) - np.array(self.o)) / VOX).astype(int)       # (x, y, z)
        if (i < 0).any() or i[0] >= self.f.shape[2] or i[1] >= self.f.shape[1] or i[2] >= self.f.shape[0]:
            return -1.0
        return float(self.f[i[2], i[1], i[0]])

    def grad(self, p):
        e = 1.5 * VOX
        g = Vector((self.val(p + Vector((e, 0, 0))) - self.val(p - Vector((e, 0, 0))),
                    self.val(p + Vector((0, e, 0))) - self.val(p - Vector((0, e, 0))),
                    self.val(p + Vector((0, 0, e))) - self.val(p - Vector((0, 0, e)))))
        return g.normalized() if g.length > 1e-9 else g


def tubes(name, strands, res=1):
    """strands: [(points, start radius, end radius)] -> one mesh object of tapered tubes."""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = 1.0; cu.bevel_resolution = res; cu.use_fill_caps = True
    for pts, r0, r1 in strands:
        if len(pts) < 2:
            continue
        sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
        for i, q in enumerate(pts):
            t = i / max(1, len(pts) - 1)
            sp.points[i].co = (q.x, q.y, q.z, 1); sp.points[i].radius = r0 + (r1 - r0) * t
    tmp = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(tmp)
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp)
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    for f in me.polygons:
        f.use_smooth = True
    return ob


def smooth_path(pts, passes=3):
    for _ in range(passes):
        pts = [pts[0]] + [(pts[i - 1] + pts[i] * 2 + pts[i + 1]) / 4 for i in range(1, len(pts) - 1)] + [pts[-1]]
    return pts


def network(G, pulp_field, seed=1887):
    """Yellow nerves, red arteries and blue veins: three strands down every canal, and branching
    trees in the chamber reaching toward each pulp horn. Everything stays inside the pulp."""
    rnd = random.Random(seed)
    P = Pulp(pulp_field, G['origin'])
    xs, ys, zs = G['xs'], G['ys'], G['zs']
    inside = pulp_field > 0
    zi_arch = int((G['z_arch'] - zs[0]) / VOX)

    # The chamber's centre, and its horns: the highest pulp point in each quarter of the crown
    crown = inside.copy(); crown[:zi_arch + 10] = False
    kz, ky, kx = np.nonzero(crown)
    C = Vector((xs[kx].mean(), ys[ky].mean(), zs[kz].mean() - 0.05))
    horns = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            sel = (np.sign(xs[kx]) == sx) & (np.sign(ys[ky]) == sy)
            if sel.any():
                j = np.argmax(zs[kz][sel])
                horns.append(Vector((xs[kx][sel][j] * 0.85, ys[ky][sel][j] * 0.85, zs[kz][sel][j] - 0.05)))

    # Canal centre lines: the centroid of each root's pulp, slice by slice, down to its end
    canals = []
    for side in (-1, 1):
        path, radii = [], []
        for k in range(zi_arch + 8, -1, -3):
            sl = inside[k] & (np.sign(xs)[None, :] == side)
            iy, ix = np.nonzero(sl)
            if len(ix) < 3:
                break
            path.append(Vector((xs[ix].mean(), ys[iy].mean(), zs[k])))
            radii.append(math.sqrt(len(ix) / math.pi) * VOX)
        canals.append((smooth_path(path, 4), radii))

    def rvec(a):
        return Vector((rnd.uniform(-a, a), rnd.uniform(-a, a), rnd.uniform(-a, a)))

    nerves, arteries, veins = [], [], []
    colour = {'nerve': nerves, 'artery': arteries, 'vein': veins}
    trunks = []

    # Three strands down each canal, twisting gently around its centre line
    for side, (path, radii) in zip((-1, 1), canals):
        for k, kind in enumerate(('nerve', 'artery', 'vein')):
            pts = [C + Vector((side * 0.08, (k - 1) * 0.07, 0.04))]
            for i, (c, r) in enumerate(zip(path, radii)):
                a = k * 2.094 + i * 0.12
                pts.append(c + Vector((math.cos(a), math.sin(a), 0)) * r * 0.42)
            r0 = {'nerve': 0.022, 'artery': 0.016, 'vein': 0.016}[kind]
            colour[kind].append((smooth_path(pts, 3), r0, r0 * 0.3))
            trunks.append((kind, smooth_path(pts, 3)))

    STEP = 0.022

    def walk(p, d, length, target=None):
        pts = [p.copy()]
        for _ in range(int(length / STEP)):
            pull = (target - pts[-1]).normalized() * 0.3 if target is not None else Vector()
            d = (d + rvec(0.09) + pull).normalized()      # smooth, clean branches, not a tangle
            q = pts[-1] + d * STEP
            if P.val(q) < 0.012:                      # nearing the pulp wall: turn back inside
                g = P.grad(q)
                d = (d + g * 1.1).normalized()
                q = pts[-1] + d * STEP
                if P.val(q) < 0.0:
                    break
            pts.append(q)
        return pts

    def tree(p, d, r, length, depth, maxdepth, kids, out, target=None):
        pts = walk(p, d, length, target)
        if len(pts) < 3:
            return
        out.append((pts, r, r * 0.6))
        if depth >= maxdepth:
            return
        for _ in range(kids):
            i = rnd.randint(len(pts) // 3, len(pts) - 1)
            head = (pts[i] - pts[i - 1]).normalized()
            axis = head.cross(Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)))).normalized()
            child = Matrix.Rotation(math.radians(rnd.uniform(25, 55)) * rnd.choice((-1, 1)), 3, axis) @ head
            tree(pts[i], child, r * 0.66, length * rnd.uniform(0.55, 0.8), depth + 1, maxdepth, kids, out)

    # As the sheet draws it: trunks rise from each canal's entrance and branch up toward the horns
    top_c = Vector((C.x, C.y, C.z + 0.25))
    for side, (path, radii) in zip((-1, 1), canals):
        entry = path[0] + Vector((0, 0, 0.02))
        mine = [h for h in horns if np.sign(h.x) == side]
        front_horn = min(mine, key=lambda h: h.y) if mine else top_c
        up_own = Vector((entry.x * 0.45, entry.y, C.z + 0.3))          # up its own side, not across
        for h, kind, r, depth in ((front_horn, 'nerve', 0.017, 4), (up_own, 'nerve', 0.014, 4),
                                  (front_horn + rvec(0.1), 'artery', 0.011, 2), (up_own + rvec(0.1), 'vein', 0.011, 2)):
            d0 = (h - entry).normalized()
            tree(entry + rvec(0.02), d0, r, (h - entry).length * 1.05, 0, depth, 2, colour[kind], target=h)
    # A few more trees through the chamber
    cz, cy_, cx_ = np.nonzero(crown)
    for _ in range(2):
        j = rnd.randrange(len(cx_))
        start = Vector((xs[cx_[j]], ys[cy_[j]], zs[cz[j]]))
        a = rnd.uniform(0, math.tau)
        d = Vector((math.cos(a), math.sin(a) * 0.6, rnd.uniform(-0.4, 0.7))).normalized()
        kind = rnd.choices(('nerve', 'artery', 'vein'), (0.7, 0.15, 0.15))[0]
        tree(start, d, 0.009, rnd.uniform(0.3, 0.45), 1, 4, 2, colour[kind])
    # Side twigs off the trunks in the canals, running along the canal walls
    for kind, pts in trunks:
        for i in range(8, len(pts) - 6, 7):
            head = (pts[i + 1] - pts[i]).normalized()
            side = head.cross(rvec(1.0)).normalized()
            twig = walk(pts[i], (head * 0.8 + side * 0.6).normalized(), rnd.uniform(0.1, 0.22))
            if len(twig) > 2:
                colour[kind].append((twig, 0.006, 0.002))

    objs = (tubes('Nerves', nerves, 1), tubes('Arteries', arteries, 1), tubes('Veins', veins, 1))
    print('NETWORK', {k: len(v) for k, v in colour.items()}, 'horns', len(horns))
    return objs


# --- Materials -------------------------------------------------------------------------------------

def principled(name, base, rough=0.3, trans=0.0, ior=1.45, emit=None, strength=0.0, alpha=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*base, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Transmission Weight'].default_value = trans
    b.inputs['IOR'].default_value = ior
    b.inputs['Alpha'].default_value = alpha
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = strength
    return m


def xray(name, colour, strength, power, floor=0.0):
    """The reference's illustrated look: see-through face-on, glowing toward the outline, so each
    layer reads as a coloured band following its shape (as in the sheet's cross-section)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; N.clear()
    out = N.new('ShaderNodeOutputMaterial')
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
    inv = N.new('ShaderNodeMath'); inv.operation = 'ADD'; inv.inputs[0].default_value = 0.0   # Facing: 0 face-on, 1 at the edge
    pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = power
    fl = N.new('ShaderNodeMapRange'); fl.inputs['To Min'].default_value = floor; fl.inputs['To Max'].default_value = 1.0
    tr = N.new('ShaderNodeBsdfTransparent')
    em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*colour, 1); em.inputs['Strength'].default_value = strength
    mix = N.new('ShaderNodeMixShader')
    nt.links.new(lw.outputs['Facing'], inv.inputs[1])
    nt.links.new(inv.outputs[0], pw.inputs[0])
    nt.links.new(pw.outputs[0], fl.inputs['Value'])
    nt.links.new(fl.outputs['Result'], mix.inputs['Fac'])
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    return m


def enamel_mat():
    """Clear, faintly blue glass that doesn't bend the light (so the layers inside stay crisp):
    glossy reflections by Fresnel, glowing cyan-white edges, and fine crack lines that catch the light."""
    m = bpy.data.materials.new('Enamel'); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; N.clear(); L = nt.links.new
    out = N.new('ShaderNodeOutputMaterial')
    tr = N.new('ShaderNodeBsdfTransparent'); tr.inputs['Color'].default_value = (0.9, 0.95, 1.0, 1)
    gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.14
    fr = N.new('ShaderNodeFresnel'); fr.inputs['IOR'].default_value = 2.0   # stronger reflections than real enamel: the sheet's sparkle
    mix = N.new('ShaderNodeMixShader')
    # cracks: Voronoi edges as a bump on the reflections, and as faint glints
    vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 5.5
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Max'].default_value = 0.02; mr.inputs['To Min'].default_value = 1.0; mr.inputs['To Max'].default_value = 0.0
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.15
    L(vo.outputs['Distance'], mr.inputs['Value']); L(mr.outputs['Result'], bump.inputs['Height'])
    L(bump.outputs['Normal'], gl.inputs['Normal']); L(bump.outputs['Normal'], fr.inputs['Normal'])
    geo = N.new('ShaderNodeNewGeometry')                      # reflect on the outside only: seen through the
    front = N.new('ShaderNodeMath'); front.operation = 'SUBTRACT'; front.inputs[0].default_value = 1.0   # tooth, the back wall's reflections read as glitches
    L(geo.outputs['Backfacing'], front.inputs[1])
    refl = N.new('ShaderNodeMath'); refl.operation = 'MULTIPLY'
    L(fr.outputs[0], refl.inputs[0]); L(front.outputs[0], refl.inputs[1])
    L(refl.outputs[0], mix.inputs['Fac']); L(tr.outputs[0], mix.inputs[1]); L(gl.outputs[0], mix.inputs[2])
    # rim glow
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
    inv = N.new('ShaderNodeMath'); inv.operation = 'ADD'; inv.inputs[0].default_value = 0.0   # Facing: 0 face-on, 1 at the edge
    pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 3.5
    L(lw.outputs['Facing'], inv.inputs[1]); L(inv.outputs[0], pw.inputs[0])
    crack = N.new('ShaderNodeMath'); crack.operation = 'MULTIPLY'; crack.inputs[1].default_value = 0.45
    L(mr.outputs['Result'], crack.inputs[0])
    glow = N.new('ShaderNodeMath'); glow.operation = 'ADD'
    L(pw.outputs[0], glow.inputs[0]); L(crack.outputs[0], glow.inputs[1])
    em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (0.55, 0.82, 1.0, 1)
    gain = N.new('ShaderNodeMath'); gain.operation = 'MULTIPLY'; gain.inputs[1].default_value = 0.85
    L(glow.outputs[0], gain.inputs[0]); L(gain.outputs[0], em.inputs['Strength'])
    add = N.new('ShaderNodeAddShader'); L(mix.outputs[0], add.inputs[0]); L(em.outputs[0], add.inputs[1])
    L(add.outputs[0], out.inputs['Surface'])
    return m


def assign(ob, m):
    ob.data.materials.clear(); ob.data.materials.append(m)


# --- Renders ---------------------------------------------------------------------------------------

def gpu(sc):
    prefs = bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type = 'METAL'; prefs.get_devices()
        for d in prefs.devices:
            d.use = True
        sc.cycles.device = 'GPU'
    except Exception:
        sc.cycles.device = 'CPU'


def lights(sc, rig):
    for loc, energy, size, col in rig:
        L = bpy.data.lights.new('L', 'AREA'); L.energy = energy; L.size = size; L.color = col; L.shape = 'DISK'
        o = bpy.data.objects.new('L', L); o.location = loc; sc.collection.objects.link(o)
        o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()


def shape_renders(ob, masks):
    """Stage 1 check: plain white, orthographic front, right and top views."""
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; gpu(sc)
    sc.render.resolution_x = sc.render.resolution_y = 600
    w = bpy.data.worlds.new('W'); sc.world = w; w.color = (0.02, 0.03, 0.05)
    assign(ob, principled('Clay', (0.85, 0.85, 0.85), rough=0.45))
    lights(sc, [((-5, -6, 6), 600, 5, (1, 1, 1)), ((6, -4, 3), 600, 5, (1, 1, 1)), ((0, 6, 5), 600, 5, (1, 1, 1))])
    cam = bpy.data.cameras.new('C'); cam.type = 'ORTHO'; cam.ortho_scale = H * 1.12
    co = bpy.data.objects.new('C', cam); sc.collection.objects.link(co); sc.camera = co
    for name, loc in (('front', (0, -10, 0)), ('right', (10, 0, 0)), ('top', (0, 0, 10))):
        co.location = loc
        co.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(OUT, f'shape-{name}.png')
        bpy.ops.render.render(write_still=True)


def studio(world, bg):
    """Dark to the camera; to reflections, a soft studio: a bright sky overhead and a horizon band
    of light, so the glass shell picks up long blue-white highlights like the sheet's."""
    nt = world.node_tree; N = nt.nodes; L = nt.links.new
    out = N['World Output']; N.remove(N['Background'])
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L(tc.outputs['Generated'], sep.inputs[0])
    sky = N.new('ShaderNodeMapRange'); sky.inputs['From Min'].default_value = 0.25; sky.inputs['From Max'].default_value = 0.9
    sky.inputs['To Max'].default_value = 5.0; L(sep.outputs['Z'], sky.inputs['Value'])
    band = N.new('ShaderNodeMath'); band.operation = 'ABSOLUTE'
    off = N.new('ShaderNodeMath'); off.operation = 'ADD'; off.inputs[1].default_value = 0.05
    L(sep.outputs['Z'], off.inputs[0]); L(off.outputs[0], band.inputs[0])
    bandr = N.new('ShaderNodeMapRange'); bandr.inputs['From Min'].default_value = 0.0; bandr.inputs['From Max'].default_value = 0.12
    bandr.inputs['To Min'].default_value = 4.0; bandr.inputs['To Max'].default_value = 0.0; L(band.outputs[0], bandr.inputs['Value'])
    tot = N.new('ShaderNodeMath'); tot.operation = 'ADD'; L(sky.outputs['Result'], tot.inputs[0]); L(bandr.outputs['Result'], tot.inputs[1])
    env = N.new('ShaderNodeBackground'); env.inputs['Color'].default_value = (0.72, 0.86, 1.0, 1); L(tot.outputs[0], env.inputs['Strength'])
    dark = N.new('ShaderNodeBackground'); dark.inputs['Color'].default_value = (*bg, 1); dark.inputs['Strength'].default_value = 1.0
    lp = N.new('ShaderNodeLightPath'); mix = N.new('ShaderNodeMixShader')
    L(lp.outputs['Is Glossy Ray'], mix.inputs['Fac']); L(dark.outputs[0], mix.inputs[1]); L(env.outputs[0], mix.inputs[2])
    L(mix.outputs[0], out.inputs['Surface'])


def look_renders():
    """Stage 2 check: the finished look from 0, 90 and 180 degrees and from the top, on the sheet's navy."""
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; gpu(sc)
    sc.cycles.samples = 128; sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 32; sc.cycles.transmission_bounces = 32; sc.cycles.transparent_max_bounces = 32
    sc.cycles.glossy_bounces = 8; sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
    sc.render.resolution_x, sc.render.resolution_y = 720, 900
    sc.view_settings.view_transform = 'Standard'          # keeps the reds and yellows saturated
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
    studio(w, (0.0025, 0.006, 0.012))
    cool = (0.75, 0.88, 1.0)
    lights(sc, [((-4, -6, 5), 200, 2.5, (1, 0.97, 0.94)),    # key, front left: soft highlights
                ((5.5, 3.5, 2), 700, 0.8, cool),              # rim, behind right
                ((-5.5, 3.5, 1), 700, 0.8, cool),             # rim, behind left
                ((0, -2, 7), 70, 3.0, (1, 1, 1))])           # top
    for loc, rot in (((-3.2, -5, 1.0), 0.35), ((3.4, -5, 0.6), -0.3)):   # long strips: streak highlights on the glass
        L = bpy.data.lights.new('Strip', 'AREA'); L.shape = 'RECTANGLE'; L.size = 1.2; L.size_y = 5.0; L.energy = 160
        o = bpy.data.objects.new('Strip', L); o.location = loc; sc.collection.objects.link(o)
        o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        o.rotation_euler.z += rot

    cam = bpy.data.cameras.new('C'); cam.lens = 100
    co = bpy.data.objects.new('C', cam); sc.collection.objects.link(co); sc.camera = co
    for name, loc in (('0', (0, -14, 0.1)), ('90', (14, 0, 0.1)), ('180', (0, 14, 0.1)), ('top', (0, -0.01, 14))):
        co.location = loc
        co.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(OUT, f'look-{name}.png')
        bpy.ops.render.render(write_still=True)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(OUT, exist_ok=True)
    G = hull()
    origin = G['origin']
    enamel = surface('Enamel', density(-G['sd']), origin)
    if SHAPE_ONLY:
        if CHECK:
            shape_renders(enamel, G['masks'])
        return
    dentin_f, amber_f, pulp_f = layers(G)
    dentin = surface('Dentin', density(dentin_f), origin, smooth=10)
    amber = surface('DentinAmber', density(amber_f), origin, smooth=10)
    pulp = surface('Pulp', density(pulp_f), origin, smooth=8, ratio=0.6)
    nerves, arteries, veins = network(G, pulp_f)

    assign(enamel, enamel_mat())
    assign(dentin, xray('Dentin', (1.0, 0.7, 0.38), 0.7, 2.0, floor=0.04))
    assign(amber, xray('DentinAmber', (1.0, 0.46, 0.08), 1.25, 1.5, floor=0.08))
    pm = xray('Pulp', (1.0, 0.05, 0.015), 1.4, 0.9, floor=0.3)
    ve = pm.node_tree.nodes.new('ShaderNodeEmission'); ve.inputs['Color'].default_value = (1.0, 0.04, 0.012, 1); ve.inputs['Strength'].default_value = 9.0
    pm.node_tree.links.new(ve.outputs[0], pm.node_tree.nodes['Material Output'].inputs['Volume'])   # the chamber glows red throughout
    assign(pulp, pm)
    assign(nerves, principled('Nerve', (1.0, 0.78, 0.12), rough=0.4, emit=(1.0, 0.72, 0.08), strength=2.2))
    assign(arteries, principled('Artery', (0.9, 0.08, 0.04), rough=0.4, emit=(1.0, 0.1, 0.04), strength=1.4))
    assign(veins, principled('Vein', (0.15, 0.35, 0.95), rough=0.4, emit=(0.15, 0.45, 1.0), strength=3.0))
    print('FACES', {o.name: len(o.data.polygons) for o in (enamel, dentin, amber, pulp, nerves, arteries, veins)})
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, 'blender', 'tooth.blend'))
    if CHECK:
        look_renders()


main()
