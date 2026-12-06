# Builds the hero's molar: a glass tooth (subdivision cage), the pulp inside it, a red nerve tree (a junction in
# the crown, trunks down every root, branching crowns toward the cusps) and a fine blue vessel network.
# Seeded, so every run gives the same result.
# Run: /Applications/Blender.app/Contents/MacOS/Blender -b -P blender/molar.py -- [--previews]
# Writes blender/molar.blend, public/models/molar.glb and, with --previews, blender/previews/*.png
import bpy, bmesh, math, os, random, sys
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREVIEWS = '--previews' in sys.argv

# The cage seen from above: 7 columns (x) by 4 rows (y); -y is the front.
XS = [-1.0, -0.5, -0.12, 0.0, 0.12, 0.5, 1.0]
YS = [-0.8, -0.1, 0.1, 0.8]
NX, NY = len(XS), len(YS)
PERIM = ([(i, 0) for i in range(NX)] + [(NX - 1, j) for j in range(1, NY)] +
         [(i, NY - 1) for i in range(NX - 2, -1, -1)] + [(0, j) for j in range(NY - 2, 0, -1)])
SHOULDERS = {(0, 0), (NX - 1, 0), (NX - 1, NY - 1), (0, NY - 1)}
# Two broad roots, as on a lower molar, grow from these bottom regions (x cells, y cells, front?)
REGIONS = [((0, 2), (0, 3), True), ((4, 6), (0, 3), True)]
ROOT_PATHS = {}


def region_loop(i0, i1, j0, j1):
    return ([(i, j0) for i in range(i0, i1 + 1)] + [(i1, j) for j in range(j0 + 1, j1 + 1)] +
            [(i, j1) for i in range(i1 - 1, i0 - 1, -1)] + [(i0, j) for j in range(j1 - 1, j0, -1)])


def build(name, p):
    bm = bmesh.new()
    sx, sy = p['sx'], p['sy']

    def v(i, j, s, z):
        k = p.get('corner', 0.84) if (i, j) in SHOULDERS else 1.0   # pull the shoulders in: rounder
        return bm.verts.new((XS[i] * s * sx * k, YS[j] * s * sy * k, z))

    z0, s0 = p['rings'][0]
    bottom = {(i, j): v(i, j, s0, z0) for i in range(NX) for j in range(NY)}
    for j in range(NY):                     # arch the roof between the roots
        bottom[(3, j)].co.z += p.get('arch', 0.0)
    rings = [[bottom[k] for k in PERIM]]
    for z, s in p['rings'][1:]:
        rings.append([v(i, j, s, z) for i, j in PERIM])
    top = {(i, j): v(i, j, p['top_scale'], p['top'](i, j)) for i in range(NX) for j in range(NY)}
    rings.append([top[k] for k in PERIM])
    n = len(PERIM)
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    for i in range(NX - 1):
        for j in range(NY - 1):
            bm.faces.new((top[(i, j)], top[(i + 1, j)], top[(i + 1, j + 1)], top[(i, j + 1)]))

    root_cells = {(i, j) for (i0, i1), (j0, j1), _ in REGIONS for i in range(i0, i1) for j in range(j0, j1)}
    for i in range(NX - 1):
        for j in range(NY - 1):
            if (i, j) not in root_cells:
                bm.faces.new((bottom[(i, j + 1)], bottom[(i + 1, j + 1)], bottom[(i + 1, j)], bottom[(i, j)]))

    # Roots: rings below each region, tapering and curving in toward each other at the tips.
    # The tooth records each root's centre line; the pulp follows it.
    follow = p.get('follow')
    for r, ((i0, i1), (j0, j1), front) in enumerate(REGIONS):
        loop = [bottom[k] for k in region_loop(i0, i1, j0, j1)]
        c = sum((q.co for q in loop), Vector()) / len(loop)
        side = 1 if c.x > 0 else -1
        length = 1.0 if front else p['back_len']
        prev = loop
        if not follow:
            ROOT_PATHS[r] = []
        for m, (dz, s, out) in enumerate(p['roots']):
            if follow:
                cc = follow[r][m].copy(); cc.z = z0 + dz * length
            else:
                cc = Vector((c.x + side * out, c.y * (1.0 if front else 0.94), z0 + dz * length))
                ROOT_PATHS[r].append(cc.copy())
            sq = Vector((s, s * (p.get('depth', 0.98) - 0.11 * m), s))   # roots narrow front to back as they go down
            ring = [bm.verts.new(cc + (q.co - c) * sq) for q in loop]
            k_ = len(loop)
            for k in range(k_):
                bm.faces.new((prev[k], ring[k], ring[(k + 1) % k_], prev[(k + 1) % k_]))
            prev = ring
        bm.faces.new(list(reversed(prev)))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    for f in me.polygons:
        f.use_smooth = True
    mod = ob.modifiers.new('Subdivision', 'SUBSURF'); mod.levels = mod.render_levels = 3
    return ob


def tooth_top(i, j):
    """Two big rounded cusps each side (the left a touch higher), a soft wide dip between, a shallow central groove."""
    outer = [1.3, 1.56, 1.42, 1.33, 1.42, 1.52, 1.3]
    inner = [1.34, 1.5, 1.34, 1.24, 1.34, 1.47, 1.34]
    z = (outer if j in (0, NY - 1) else inner)[i]
    return z - (0.06 if (i, j) in SHOULDERS else 0.0)


TOOTH = dict(
    sx=1.0, sy=1.0,
    rings=[(-0.3, 0.84), (0.2, 0.95), (0.72, 1.04), (1.1, 1.0)],
    top_scale=0.86, top=tooth_top, arch=0.22,
    roots=[(-0.3, 0.97, 0.0), (-0.65, 0.88, -0.02), (-0.95, 0.7, -0.07), (-1.12, 0.47, -0.11), (-1.23, 0.2, -0.14)],
    back_len=0.94,
)
PULP = dict(
    sx=0.5, sy=0.45,
    rings=[(-0.2, 0.8), (0.15, 0.95), (0.45, 0.92)],
    top_scale=0.8, top=lambda i, j: 0.86 if i in (1, NX - 2) else 0.7,
    roots=[(-0.3, 0.72, 0), (-0.65, 0.62, 0), (-0.95, 0.48, 0), (-1.1, 0.32, 0), (-1.18, 0.12, 0)],
    back_len=0.94,
)


def tubes(name, strands, res):
    """strands: [(points, start radius, end radius)] -> one mesh object of tapered tubes."""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = 1.0; cu.bevel_resolution = res; cu.use_fill_caps = True
    for pts, r0, r1 in strands:
        sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
        for i, q in enumerate(pts):
            t = i / max(1, len(pts) - 1)
            sp.points[i].co = (q.x, q.y, q.z, 1); sp.points[i].radius = r0 + (r1 - r0) * t
    tmp = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(tmp)
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp)
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    return ob


def vessels(tooth, seed=1887):
    rnd = random.Random(seed)
    bvh = BVHTree.FromObject(tooth, bpy.context.evaluated_depsgraph_get())

    def inside(p, margin):
        co, n, _, _ = bvh.find_nearest(p)
        if co is None:
            return False, Vector((0, 0, 1))
        return (p - co).dot(n) < 0 and (p - co).length > margin, n

    def rvec(a):
        return Vector((rnd.uniform(-a, a), rnd.uniform(-a, a), rnd.uniform(-a, a)))

    def walk(p, d, steps, step=0.03, wobble=0.05, pull=None, margin=0.07, stop_at_wall=False):
        """A smooth path: keeps its heading, drifts a little, steers in off the walls."""
        pts = [p.copy()]
        for _ in range(steps):
            d = (d + rvec(wobble) + (pull(p) if pull else Vector())).normalized()
            q = p + d * step
            ok, n = inside(q, margin)
            if not ok:
                if stop_at_wall:
                    break
                d = (d - n * (max(0.0, d.dot(n)) + 0.5)).normalized()
                q = p + d * step
                if not inside(q, margin * 0.6)[0]:
                    break
            p = q; pts.append(p.copy())
        return pts

    def toward(points, step=0.03, wobble=0.035):
        """A smooth path through waypoints."""
        pts = [points[0].copy()]
        for target in points[1:]:
            guard = 0
            while (target - pts[-1]).length > step and guard < 200:
                d = ((target - pts[-1]).normalized() + rvec(wobble)).normalized()
                pts.append(pts[-1] + d * step); guard += 1
        return pts

    red, blue = [], []
    G = Vector((0.0, 0.0, 0.3))      # the junction in the middle of the crown

    # Trunks down each root, then fine lines along each root's walls
    for r, path in ROOT_PATHS.items():
        front = True
        a = path[0]
        way = [G, Vector((a.x * 0.45, a.y * 0.45, 0.05)), Vector((a.x * 0.9, a.y * 0.9, -0.3))]
        way += [Vector((c.x * 0.97, c.y * 0.97, c.z)) for c in path[:-1]] + [Vector((path[-1].x, path[-1].y, path[-1].z + 0.1))]
        red.append((toward(way), 0.026 if front else 0.018, 0.006))
        for off in (-0.2, 0.17) if front else (0.15,):
            w = [Vector((c.x + off * (0.9 - 0.12 * k), c.y, c.z)) for k, c in enumerate(path[:-1])]
            red.append((toward(w, wobble=0.05), 0.008, 0.003))

    # The crown canopy: four trunks up toward the cusps, each splitting again and again
    def tree(p, d, r, length, depth):
        up = lambda q: Vector((0, 0, 0.025))
        pts = walk(p, d, max(3, int(length / 0.03)), wobble=0.04, pull=up, margin=0.1, stop_at_wall=depth >= 2)
        red.append((pts, r, r * 0.72))
        if depth >= 4 or len(pts) < 3:
            return
        end, head = pts[-1], (pts[-1] - pts[-2]).normalized()
        kids = 3 if depth == 0 else 2
        for k in range(kids):
            axis = head.cross(Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.3, 0.3)))).normalized()
            ang = math.radians(rnd.uniform(24, 42)) * (1 if k % 2 else -1)
            tree(end, (Matrix.Rotation(ang, 3, axis) @ head).normalized(), r * 0.68, length * rnd.uniform(0.8, 1.0), depth + 1)

    for cx, cy in ((-0.75, -0.25), (0.75, -0.25), (-0.6, 0.3), (0.6, 0.3)):
        target = Vector((cx, cy, 0.95))
        tree(G, (target - G).normalized(), 0.022, 0.26, 0)

    # Blue vessels: fine, mostly vertical lines through the crown, a few branching, and lines down the roots
    for _ in range(36):
        p = Vector((rnd.uniform(-0.9, 0.9), rnd.uniform(-0.7, 0.7), rnd.uniform(0.7, 1.35)))
        if not inside(p, 0.05)[0]:
            continue
        down = lambda q: Vector((0, 0, -0.06))
        pts = walk(p, Vector((rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3), -1)).normalized(), rnd.randint(14, 45),
                   step=0.035, wobble=0.07, pull=down, margin=0.04, stop_at_wall=True)
        if len(pts) > 3:
            blue.append((pts, 0.0035, 0.0012))
            if rnd.random() < 0.4:
                k = rnd.randint(1, len(pts) - 2)
                side = walk(pts[k], Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), -0.4)).normalized(), rnd.randint(6, 16),
                            step=0.03, wobble=0.1, margin=0.04)
                if len(side) > 2:
                    blue.append((side, 0.003, 0.0012))
    for r, path in ROOT_PATHS.items():
        for _ in range(3):
            off = Vector((rnd.uniform(-0.22, 0.22), rnd.uniform(-0.15, 0.15), 0))
            w = [Vector((path[0].x, path[0].y, 0.2)) + off] + [c + off * (1 - 0.18 * k) for k, c in enumerate(path[:-1])]
            blue.append((toward(w, wobble=0.06), 0.004, 0.0015))

    nerve = tubes('Nerves', red, 1)
    # The junction: a small rounded node where the trunks meet
    bm = bmesh.new(); bm.from_mesh(nerve.data)
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0,
                               matrix=Matrix.Translation(G) @ Matrix.Diagonal((0.075, 0.05, 0.05, 1.0)))
    bm.to_mesh(nerve.data); bm.free()
    for f in nerve.data.polygons:
        f.use_smooth = True
    vessel = tubes('Vessels', blue, 0)
    return nerve, vessel, len(red), len(blue)


def emission_mat(name, col, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Emission Color'].default_value = (*col, 1)
    b.inputs['Emission Strength'].default_value = strength
    return m


def glass_mat():
    """Pale blue glass; its edges glow cyan (facing ratio drives an emission mix)."""
    m = bpy.data.materials.new('Glass'); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes
    b = N['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.72, 0.88, 1.0, 1)
    b.inputs['Roughness'].default_value = 0.05
    b.inputs['Transmission Weight'].default_value = 1.0
    b.inputs['IOR'].default_value = 1.35
    em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (0.35, 0.8, 1.0, 1); em.inputs['Strength'].default_value = 2.2
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.35
    pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 2.2
    mix = N.new('ShaderNodeMixShader')
    out = N['Material Output']
    nt.links.new(lw.outputs['Facing'], pw.inputs[0])
    nt.links.new(pw.outputs[0], mix.inputs['Fac'])
    nt.links.new(b.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    return m


def pulp_mat():
    m = bpy.data.materials.new('Pulp'); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.62, 0.58, 0.25, 1)
    b.inputs['Alpha'].default_value = 0.28
    b.inputs['Roughness'].default_value = 0.6
    return m


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tooth = build('Tooth', TOOTH)
    pulp = build('Pulp', dict(PULP, follow={k: list(v) for k, v in ROOT_PATHS.items()}))
    nerve, vessel, nr, nb = vessels(tooth)
    tooth.data.materials.append(glass_mat())
    pulp.data.materials.append(pulp_mat())
    nerve.data.materials.append(emission_mat('Nerve', (1.0, 0.22, 0.05), 3.0))
    vessel.data.materials.append(emission_mat('Vessel', (0.3, 0.75, 1.0), 1.1))

    os.makedirs(os.path.join(ROOT, 'public', 'models'), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, 'blender', 'molar.blend'))
    bpy.ops.export_scene.gltf(filepath=os.path.join(ROOT, 'public', 'models', 'molar.glb'), export_format='GLB',
                              export_apply=True, export_yup=True, export_normals=True, export_texcoords=False)
    print('BUILT nerves', nr, 'vessels', nb, 'faces', {o.name: len(o.data.polygons) for o in (nerve, vessel)})
    if PREVIEWS:
        previews()


def previews():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 64; sc.cycles.device = 'CPU'
    sc.cycles.transmission_bounces = 16; sc.cycles.max_bounces = 16; sc.cycles.transparent_max_bounces = 16
    sc.render.resolution_x, sc.render.resolution_y = 900, 1100
    sc.view_settings.look = 'AgX - Medium High Contrast'
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.01, 0.025, 0.045, 1)
    for loc, energy in (((-4, -5, 6), 400), ((5, -3, 2), 200), ((-6, 4, 1), 200)):
        L = bpy.data.lights.new('L', 'AREA'); L.energy = energy; L.size = 4; L.color = (0.7, 0.85, 1)
        o = bpy.data.objects.new('L', L); o.location = loc; sc.collection.objects.link(o)
        o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cam = bpy.data.cameras.new('C'); cam.lens = 85
    co = bpy.data.objects.new('C', cam); sc.collection.objects.link(co); sc.camera = co
    out = os.path.join(ROOT, 'blender', 'previews'); os.makedirs(out, exist_ok=True)
    target = Vector((0, 0, 0.0))
    for name, loc in {'front': (0, -10.5, 0.2), 'three-quarter': (-6.3, -8, 2.2), 'side': (10.5, 0, 0.2)}.items():
        co.location = loc
        co.rotation_euler = (target - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(out, f'{name}.png')
        bpy.ops.render.render(write_still=True)


main()
