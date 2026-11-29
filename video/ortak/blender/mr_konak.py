# Mr. Konak 3B karakter modeli (Blender 5.x, bpy).
# Kaynak: karakterler/mr-konak/kart.md + referans/mr_konak_arkaplansiz.png
# Degismez kurallar: kisa dalgali koyu kahve sac, kahve gozler, kalin kaslar, ciller,
# kisa sakal + biyik, bordo orgu kazak, yesil sivili erlen.
#
# Calistirma:  python3 video/ortak/blender/mr_konak.py <cikti.glb> [onizleme_klasoru]
# Koordinat: Blender Z yukari, karakter -Y yonune bakar. glTF'te Y yukari, +Z on olur.
import bpy, bmesh, sys, math, random
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree

OUT = sys.argv[1] if len(sys.argv) > 1 else "mr_konak.glb"
PREVIEW = sys.argv[2] if len(sys.argv) > 2 else None
K = 1 / 0.575  # metaball yaricapi -> yuzey yaricapi orani (olculdu)
random.seed(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def srgb(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return (*lin, 1.0)


def mat(name, hexc, rough=0.6, sheen=0.0, spec=0.5, coat=0.0):
    m = bpy.data.materials.new(name)
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = srgb(hexc)
    bsdf.inputs["Roughness"].default_value = rough
    if sheen:
        bsdf.inputs["Sheen Weight"].default_value = sheen
    if coat:
        bsdf.inputs["Coat Weight"].default_value = coat
    return m


M = {
    'ten': mat('ten', '#E28460', 0.55),
    'sac': mat('sac', '#391F17', 0.5),
    'sakal': mat('sakal', '#5E3322', 0.65),
    'kas': mat('kas', '#2E1912', 0.7),
    'kazak': mat('kazak', '#62181C', 0.9, sheen=0.6),
    'pantolon': mat('pantolon', '#2F3442', 0.8),
    'ayakkabi': mat('ayakkabi', '#4A2E1C', 0.45),
    'goz_beyaz': mat('goz_beyaz', '#F4F0E8', 0.15, coat=1.0),
    'iris': mat('iris', '#6B3A17', 0.3),
    'gozbebek': mat('gozbebek', '#0B0705', 0.2),
    'agiz': mat('agiz_ic', '#4A1414', 0.7),
    'dis': mat('dis', '#F3EFE6', 0.3),
    'cil': mat('cil', '#C46A4C', 0.6),
    'kemer': mat('kemer', '#3A2417', 0.5),
}

# ---------------------------------------------------------------- iskelet
BONES = {
    # ad: (bas, kuyruk, ebeveyn)
    'root': ((0, 0, 0), (0, 0, 0.25), None),
    'hips': ((0, 0, 0.90), (0, 0, 1.05), 'root'),
    'spine': ((0, 0, 1.05), (0, 0, 1.24), 'hips'),
    'chest': ((0, 0, 1.24), (0, 0, 1.44), 'spine'),
    'neck': ((0, 0, 1.44), (0, -0.01, 1.55), 'chest'),
    'head': ((0, -0.01, 1.55), (0, -0.01, 1.95), 'neck'),
}
for s, x in (('L', 1), ('R', -1)):
    BONES.update({
        f'eye.{s}': ((0.072 * x, -0.150, 1.735), (0.072 * x, -0.20, 1.735), 'head'),
        f'lid.{s}': ((0.072 * x, -0.150, 1.735), (0.072 * x, -0.15, 1.785), 'head'),
        f'brow.{s}': ((0.040 * x, -0.17, 1.80), (0.110 * x, -0.16, 1.805), 'head'),
        f'shoulder.{s}': ((0.05 * x, 0, 1.40), (0.20 * x, 0, 1.41), 'chest'),
        f'upperarm.{s}': ((0.22 * x, 0, 1.40), (0.31 * x, 0.01, 1.14), f'shoulder.{s}'),
        f'forearm.{s}': ((0.31 * x, 0.01, 1.14), (0.37 * x, -0.02, 0.91), f'upperarm.{s}'),
        f'hand.{s}': ((0.37 * x, -0.02, 0.91), (0.385 * x, -0.03, 0.85), f'forearm.{s}'),
        f'index.{s}': ((0.385 * x, -0.055, 0.85), (0.39 * x, -0.06, 0.78), f'hand.{s}'),
        f'fingers.{s}': ((0.385 * x, -0.015, 0.85), (0.39 * x, -0.015, 0.785), f'hand.{s}'),
        f'thumb.{s}': ((0.37 * x, -0.055, 0.89), (0.36 * x, -0.09, 0.85), f'hand.{s}'),
        f'thigh.{s}': ((0.105 * x, 0, 0.90), (0.11 * x, 0, 0.50), 'hips'),
        f'shin.{s}': ((0.11 * x, 0, 0.50), (0.11 * x, 0.015, 0.09), f'thigh.{s}'),
        f'foot.{s}': ((0.11 * x, 0.015, 0.09), (0.11 * x, -0.11, 0.03), f'shin.{s}'),
    })

arm_data = bpy.data.armatures.new('MrKonakRig')
rig = bpy.data.objects.new('MrKonak', arm_data)
scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='EDIT')
for name, (h, t, p) in BONES.items():
    eb = arm_data.edit_bones.new(name)
    eb.head, eb.tail = Vector(h), Vector(t)
for name, (h, t, p) in BONES.items():
    if p:
        eb = arm_data.edit_bones[name]
        eb.parent = arm_data.edit_bones[p]
        eb.use_connect = False
bpy.ops.object.mode_set(mode='OBJECT')
SEG = {n: (Vector(h), Vector(t)) for n, (h, t, p) in BONES.items()}


def seg_dist(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
    return (a + ab * t - p).length


# ---------------------------------------------------------------- yardimcilar
PARTS = []


def metaball(name, elements, res=0.01, thresh=0.6):
    mb = bpy.data.metaballs.new(name)
    mb.resolution = res
    mb.render_resolution = res
    mb.threshold = thresh
    o = bpy.data.objects.new(name, mb)
    scene.collection.objects.link(o)
    for e in elements:
        typ = e.get('t', 'BALL')
        el = mb.elements.new(type=typ)
        el.co = e['co']
        s = e['s']
        if typ == 'BALL':
            el.radius = s * K
        elif typ == 'ELLIPSOID':
            mx = max(s)
            el.radius = mx * K
            el.size_x, el.size_y, el.size_z = s[0] / mx, s[1] / mx, s[2] / mx
        elif typ == 'CAPSULE':
            el.radius = e['r'] * K
            el.size_x = s
        if 'q' in e:
            el.rotation = e['q']
        if e.get('neg'):
            el.use_negative = True
        el.stiffness = e.get('k', 2.0)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    bpy.data.objects.remove(o)
    me.name = name
    mo = bpy.data.objects.new(name, me)
    scene.collection.objects.link(mo)
    return mo


def capsule(a, b, r, k=2.0):
    a, b = Vector(a), Vector(b)
    d = b - a
    q = Vector((1, 0, 0)).rotation_difference(d.normalized())
    return {'t': 'CAPSULE', 'co': (a + b) / 2, 's': d.length / 2, 'r': r, 'q': q, 'k': k}


def ball(co, s, k=2.0):
    return {'t': 'BALL', 'co': co, 's': s, 'k': k}


def ell(co, s, q=None, k=2.0):
    e = {'t': 'ELLIPSOID', 'co': co, 's': s, 'k': k}
    if q is not None:
        e['q'] = q
    return e


def finish(o, material, bones, power=8, smooth=True):
    """Malzeme ata, verilen kemiklere uzakliga gore agirlik ver, iskelete bagla."""
    o.data.materials.clear()
    o.data.materials.append(material)
    for p in o.data.polygons:
        p.use_smooth = smooth
    groups = {b: o.vertex_groups.new(name=b) for b in bones}
    for v in o.data.vertices:
        if len(bones) == 1:
            groups[bones[0]].add([v.index], 1.0, 'REPLACE')
            continue
        ws = [(b, 1.0 / (seg_dist(v.co, *SEG[b]) ** power + 1e-12)) for b in bones]
        tot = sum(w for _, w in ws)
        for b, w in ws:
            w /= tot
            if w > 0.01:
                groups[b].add([v.index], w, 'REPLACE')
    mod = o.modifiers.new('Armature', 'ARMATURE')
    mod.object = rig
    o.parent = rig
    PARTS.append(o)
    return o


def uv_sphere(name, r, center, scale=(1, 1, 1), seg=32, ring=16, keep=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=ring, radius=r)
    if keep:
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not keep(v.co)], context='VERTS')
    for v in bm.verts:
        v.co = Vector((v.co.x * scale[0], v.co.y * scale[1], v.co.z * scale[2])) + Vector(center)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    scene.collection.objects.link(o)
    return o


def torus(name, center, R, r, z_scale=1.0, ribs=0, segs=64):
    bm = bmesh.new()
    for i in range(segs):
        a = 2 * math.pi * i / segs
        for j in range(16):
            b = 2 * math.pi * j / 16
            rr = r * (1 + (0.12 * math.cos(a * ribs) if ribs else 0))
            x = (R + rr * math.cos(b)) * math.cos(a)
            y = (R + rr * math.cos(b)) * math.sin(a) * 0.82
            z = rr * math.sin(b) * z_scale
            bm.verts.new(Vector(center) + Vector((x, y, z)))
    bm.verts.ensure_lookup_table()
    for i in range(segs):
        for j in range(16):
            a = i * 16 + j
            b = ((i + 1) % segs) * 16 + j
            c = ((i + 1) % segs) * 16 + (j + 1) % 16
            d = i * 16 + (j + 1) % 16
            bm.faces.new([bm.verts[a], bm.verts[b], bm.verts[c], bm.verts[d]])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    scene.collection.objects.link(o)
    return o


# ---------------------------------------------------------------- bas
HZ = 1.735  # goz yuksekligi
head = metaball('bas', [
    ell((0, 0.012, 1.745), (0.182, 0.19, 0.205)),            # kafatasi
    ell((0, -0.035, 1.625), (0.142, 0.14, 0.11)),            # cene
    ell((0, -0.085, 1.545), (0.075, 0.07, 0.055)),           # cene ucu
    ball((0.088, -0.11, 1.655), 0.07), ball((-0.088, -0.11, 1.655), 0.07),  # yanaklar
    ell((0, -0.192, 1.672), (0.034, 0.042, 0.04)),           # burun ucu
    ell((0, -0.172, 1.71), (0.02, 0.03, 0.04)),              # burun sirti
    ell((0.026, -0.178, 1.662), (0.02, 0.022, 0.018)),       # burun kanatlari
    ell((-0.026, -0.178, 1.662), (0.02, 0.022, 0.018)),
    ell((0.178, 0.0, 1.70), (0.022, 0.04, 0.058)),           # kulaklar
    ell((-0.178, 0.0, 1.70), (0.022, 0.04, 0.058)),
    ell((0, -0.155, 1.795), (0.12, 0.04, 0.05)),             # kas kemeri
], res=0.006)

# yuz ozellikleri icin isin izleme (ray cast)
bvh = BVHTree.FromObject(head, bpy.context.evaluated_depsgraph_get())


def on_face(x, z, lift=0.0):
    hit = bvh.ray_cast(Vector((x, -0.6, z)), Vector((0, 1, 0)))
    loc, nrm = hit[0], hit[1]
    return loc + nrm * lift, nrm


finish(head, M['ten'], ['head'])

neck = metaball('boyun', [capsule((0, 0.005, 1.40), (0, 0.0, 1.58), 0.068)], res=0.01)
finish(neck, M['ten'], ['neck', 'chest'], power=4)

# ciller
for side in (1, -1):
    for i in range(10):
        x = side * (0.055 + random.random() * 0.06)
        z = 1.665 + random.random() * 0.04
        p, n = on_face(x, z, 0.0)
        f = uv_sphere('cil', 0.0026 + random.random() * 0.0016, (0, 0, 0), (1, 1, 0.12), seg=8, ring=4)
        f.matrix_world = Matrix.Translation(p) @ Vector((0, 0, 1)).rotation_difference(n).to_matrix().to_4x4()
        bpy.context.view_layer.update()
        f.data.transform(f.matrix_world)
        f.matrix_world = Matrix()
        finish(f, M['cil'], ['head'])

# ---------------------------------------------------------------- gozler
for s, x in (('L', 1), ('R', -1)):
    c = Vector((0.072 * x, -0.150, HZ))
    R = 0.042
    eye = uv_sphere(f'goz.{s}', R, c, seg=32, ring=16)
    finish(eye, M['goz_beyaz'], [f'eye.{s}'])
    iris = uv_sphere(f'iris.{s}', 0.0235, c + Vector((0, -(R - 0.0075), 0)), (1, 0.35, 1), seg=24, ring=12)
    finish(iris, M['iris'], [f'eye.{s}'])
    pup = uv_sphere(f'gozbebek.{s}', 0.0115, c + Vector((0, -(R - 0.0015), 0)), (1, 0.3, 1), seg=16, ring=8)
    finish(pup, M['gozbebek'], [f'eye.{s}'])
    # isik parlamasi (beyaz kucuk nokta)
    hl = uv_sphere(f'parlama.{s}', 0.0045, c + Vector((0.008, -(R + 0.0035), 0.009)), (1, 0.3, 1), seg=8, ring=4)
    finish(hl, M['goz_beyaz'], [f'eye.{s}'])
    # ust goz kapagi: yarim kure kabuk; dinlenmede geriye yatik
    lid = uv_sphere(f'kapak.{s}', R * 1.09, (0, 0, 0), seg=32, ring=16, keep=lambda v: v.z > -0.002)
    rot = Matrix.Rotation(math.radians(-48), 4, 'X')  # rest: kapak ust-arka
    lid.data.transform(rot)
    lid.data.transform(Matrix.Translation(c))
    finish(lid, M['ten'], [f'lid.{s}'])
    # alt goz kapagi cizgisi
    low = uv_sphere(f'altkapak.{s}', R * 1.07, (0, 0, 0), seg=32, ring=16,
                    keep=lambda v: v.z < -0.030 and v.y < 0.01)
    low.data.transform(Matrix.Translation(c))
    finish(low, M['ten'], ['head'])

# kaslar
for s, x in (('L', 1), ('R', -1)):
    pts = []
    for i, u in enumerate((0.0, 0.33, 0.66, 1.0)):
        xx = x * (0.038 + u * 0.075)
        zz = 1.795 + 0.012 * math.sin(u * math.pi) - 0.004 * u
        p, n = on_face(xx, zz, 0.012)
        pts.append((p, 0.0165 - 0.005 * u))
    els = [capsule(pts[i][0], pts[i + 1][0], (pts[i][1] + pts[i + 1][1]) / 2, k=3) for i in range(3)]
    brow = metaball(f'kas.{s}', els, res=0.004)
    finish(brow, M['kas'], [f'brow.{s}'])

# biyik (uclari hafif yukari kivrik) + keci sakal
mus = []
for x in (1, -1):
    prev = None
    for u, dz, r in ((0.0, 0.0, 0.016), (0.03, -0.002, 0.0165), (0.055, -0.010, 0.014),
                     (0.075, -0.018, 0.011), (0.088, -0.014, 0.008), (0.094, -0.004, 0.006)):
        p, n = on_face(x * u, 1.628 + dz, r * 0.75)
        if prev:
            mus.append(capsule(prev[0], p, (prev[1] + r) / 2, k=2.5))
        prev = (p, r)
must = metaball('biyik', mus, res=0.004)
finish(must, M['sakal'], ['head'])

goat = []
for x, z, r in ((0, 1.574, 0.011), (0.013, 1.571, 0.010), (-0.013, 1.571, 0.010), (0, 1.552, 0.019),
                (0.024, 1.552, 0.015), (-0.024, 1.552, 0.015), (0, 1.53, 0.022), (0.03, 1.535, 0.014),
                (-0.03, 1.535, 0.014), (0, 1.512, 0.018), (0.016, 1.518, 0.016), (-0.016, 1.518, 0.016)):
    p, n = on_face(x, z, r * 0.35)
    goat.append(ball(p, r, k=2.6))
beard = metaball('sakal', goat, res=0.005)
finish(beard, M['sakal'], ['head'])

# ---------------------------------------------------------------- agiz (sekil anahtarli)
def mouth_mesh():
    N = 14
    mz = 1.598
    p0, n0 = on_face(0, mz, 0.0)
    rows = []
    me = bpy.data.meshes.new('agiz')
    verts, faces, mats = [], [], []

    def build(open_, wide, smile, rnd):
        out = []
        for row in range(3):
            for i in range(N + 1):
                u = -1 + 2 * i / N
                hw = 0.046 * wide
                x = u * hw
                top = 0.004 * (1 - u * u) + smile * 0.014 * u * u
                low = -(0.0025 + open_ * 0.024 + rnd * 0.008) * (1 - u * u) ** (0.8 - 0.3 * rnd) + smile * 0.014 * u * u
                z = mz + [top, top + (low - top) * 0.22, low][row]
                hit = bvh.ray_cast(Vector((x, -0.6, z)), Vector((0, 1, 0)))
                pos = hit[0] + hit[1] * 0.0035 if hit[0] else Vector((x, p0.y, z))
                out.append(pos)
        return out

    base = build(0, 0.95, 0.35, 0)
    for v in base:
        verts.append(v)
    for row in range(2):
        for i in range(N):
            a = row * (N + 1) + i
            faces.append((a, a + N + 1, a + N + 2, a + 1))
            mats.append(1 if row == 0 else 0)
    me.from_pydata(verts, [], faces)
    o = bpy.data.objects.new('agiz', me)
    scene.collection.objects.link(o)
    o.data.materials.append(M['agiz'])
    o.data.materials.append(M['dis'])
    for p, m in zip(o.data.polygons, mats):
        p.material_index = m
        p.use_smooth = True
    o.shape_key_add(name='Basis')
    for name, args in (('ac', (1, 0.95, 0.15, 0)), ('o', (0.75, 0.62, 0.0, 1)),
                       ('genis', (0.35, 1.18, 0.35, 0)), ('gulumse', (0.05, 1.08, 0.9, 0)),
                       ('uzgun', (0.0, 0.92, -0.6, 0))):
        sk = o.shape_key_add(name=name)
        for i, v in enumerate(build(*args)):
            sk.data[i].co = v
    g = o.vertex_groups.new(name='head')
    g.add(list(range(len(verts))), 1.0, 'REPLACE')
    mod = o.modifiers.new('Armature', 'ARMATURE')
    mod.object = rig
    o.parent = rig
    PARTS.append(o)


mouth_mesh()

# ---------------------------------------------------------------- sac
hair = []
for i in range(650):
    az = random.uniform(-math.pi, math.pi)              # 0 = on (-y)
    # sac cizgisi: alinda yuksek, yanlarda kulak ustu, arkada ense
    front = math.cos(az)                                 # 1 on, -1 arka
    side = abs(math.sin(az))
    min_el = 0.62 * max(front, 0) ** 1.5 + 0.18 * side - 0.55 * max(-front, 0)
    el = random.uniform(min_el, 1.45)
    if el > 1.45:
        continue
    d = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    c = Vector((0, 0.012, 1.745))
    rad = Vector((0.182 * d.x, 0.19 * d.y, 0.205 * d.z)).length
    top_boost = max(0, d.z) ** 2 * 0.028 * (1 if side < 0.8 else 0.4)
    side_thin = 0.025 if (side > 0.75 and d.z < 0.55) else 0.0
    p = c + d * (rad + 0.012 + top_boost - side_thin)
    s = random.uniform(0.026, 0.04) * (1.1 if d.z > 0.5 else 0.75 if side > 0.75 else 1.0)
    hair.append(ball(p, s, k=random.uniform(1.6, 2.6)))
# alna dusen bukleler
for x, z, s in ((0.05, 1.895, 0.03), (-0.035, 1.905, 0.033), (0.0, 1.915, 0.03), (0.095, 1.875, 0.028),
                (-0.09, 1.88, 0.03), (0.12, 1.86, 0.026), (-0.125, 1.855, 0.026)):
    p, n = on_face(x, z, 0.018)
    hair.append(ball(p, s, k=2.2))
hair_o = metaball('sac', hair, res=0.007)
tex = bpy.data.textures.new('bukle', 'VORONOI')
tex.noise_scale = 0.045
disp = hair_o.modifiers.new('bukle', 'DISPLACE')
disp.texture = tex
disp.strength = 0.010
disp.mid_level = 0.5
tex2 = bpy.data.textures.new('bukle2', 'CLOUDS')
tex2.noise_scale = 0.03
disp2 = hair_o.modifiers.new('bukle2', 'DISPLACE')
disp2.texture = tex2
disp2.strength = 0.02
bpy.context.view_layer.objects.active = hair_o
for m in list(hair_o.modifiers):
    bpy.ops.object.modifier_apply(modifier=m.name)
sm = hair_o.modifiers.new('yumusat', 'SMOOTH')
sm.factor = 0.6
sm.iterations = 2
bpy.ops.object.modifier_apply(modifier='yumusat')
finish(hair_o, M['sac'], ['head'])

# ---------------------------------------------------------------- govde (orgu kazak)
torso = metaball('kazak', [
    ell((0, 0.005, 1.30), (0.205, 0.145, 0.15)),
    ell((0, -0.005, 1.10), (0.20, 0.15, 0.16)),
    ell((0, 0.0, 0.96), (0.195, 0.14, 0.09)),
    capsule((-0.19, 0.01, 1.385), (0.19, 0.01, 1.385), 0.075),
    ell((0, -0.03, 1.33), (0.15, 0.12, 0.08)),
], res=0.012)
finish(torso, M['kazak'], ['hips', 'spine', 'chest'], power=3)
collar = torus('yaka', (0, 0.008, 1.445), 0.072, 0.022, ribs=36)
finish(collar, M['kazak'], ['chest'])
hem = torus('etek', (0, 0.0, 0.905), 0.19, 0.03, z_scale=1.2, ribs=80, segs=96)
finish(hem, M['kazak'], ['hips'])

for s, x in (('L', 1), ('R', -1)):
    sh = Vector((0.20 * x, 0.01, 1.385))
    el_ = Vector((0.31 * x, 0.01, 1.14))
    wr = Vector((0.37 * x, -0.02, 0.92))
    sleeve = metaball(f'kol.{s}', [
        ball(sh, 0.075), capsule(sh, el_, 0.066), capsule(el_, wr + (el_ - wr).normalized() * 0.02, 0.058),
    ], res=0.011)
    finish(sleeve, M['kazak'], [f'shoulder.{s}', f'upperarm.{s}', f'forearm.{s}'], power=6)
    d = (wr - el_).normalized()
    cuff = torus(f'manset.{s}', (0, 0, 0), 0.05, 0.018, ribs=24, segs=40)
    cuff.data.transform(Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4())
    cuff.data.transform(Matrix.Translation(wr))
    finish(cuff, M['kazak'], [f'forearm.{s}'])

    # el: avuc + isaret parmagi + diger parmaklar + basparmak (ayri kemikler)
    hd = (Vector(BONES[f'hand.{s}'][1]) - Vector(BONES[f'hand.{s}'][0])).normalized()
    hw = Vector(BONES[f'hand.{s}'][0])
    palm = metaball(f'avuc.{s}', [
        ell(hw + hd * 0.045 + Vector((0, -0.01, 0)), (0.024, 0.048, 0.05)),
        capsule(hw - hd * 0.02, hw + hd * 0.02, 0.036),
    ], res=0.005)
    finish(palm, M['ten'], [f'hand.{s}', f'forearm.{s}'], power=6)
    a, b = Vector(BONES[f'index.{s}'][0]), Vector(BONES[f'index.{s}'][1])
    mid = a + (b - a) * 0.55 + Vector((0, -0.006, 0))
    idx = metaball(f'isaret.{s}', [capsule(a, mid, 0.0115), capsule(mid, b, 0.0105)], res=0.004)
    finish(idx, M['ten'], [f'index.{s}'])
    a, b = Vector(BONES[f'fingers.{s}'][0]), Vector(BONES[f'fingers.{s}'][1])
    fing = []
    for k, off in enumerate((-0.018, 0.0, 0.018)):
        o_ = Vector((0, off, 0))
        ln = (1.0, 0.95, 0.78)[k]
        fing.append(capsule(a + o_, a + o_ + (b - a) * ln, 0.011 - 0.0008 * k))
    fo = metaball(f'parmak.{s}', fing, res=0.004)
    finish(fo, M['ten'], [f'fingers.{s}'])
    a, b = Vector(BONES[f'thumb.{s}'][0]), Vector(BONES[f'thumb.{s}'][1])
    th = metaball(f'basparmak.{s}', [capsule(a, b, 0.0125)], res=0.004)
    finish(th, M['ten'], [f'thumb.{s}'])

    # bacak + ayakkabi
    hp = Vector((0.105 * x, 0, 0.93))
    kn = Vector((0.11 * x, 0, 0.50))
    an = Vector((0.11 * x, 0.015, 0.11))
    leg = metaball(f'bacak.{s}', [
        ell((0.09 * x, 0.0, 0.93), (0.11, 0.12, 0.08)),
        capsule(hp, kn, 0.082), capsule(kn, an, 0.07),
    ], res=0.011)
    finish(leg, M['pantolon'], ['hips', f'thigh.{s}', f'shin.{s}'], power=8)
    shoe = metaball(f'ayakkabi.{s}', [
        ell((0.11 * x, 0.025, 0.055), (0.055, 0.07, 0.05)),
        ell((0.11 * x, -0.07, 0.045), (0.058, 0.08, 0.042)),
        ell((0.11 * x, -0.125, 0.04), (0.05, 0.045, 0.036)),
    ], res=0.007)
    finish(shoe, M['ayakkabi'], [f'foot.{s}'])

belt = torus('kemer', (0, 0.0, 0.875), 0.185, 0.02, z_scale=1.3, segs=72)
finish(belt, M['pantolon'], ['hips'])

# ---------------------------------------------------------------- disa aktarim
for o in PARTS:
    o.select_set(True)
rig.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_yup=True,
                          export_skins=True, export_morph=True, export_animations=False,
                          export_apply=False)
print("GLB:", OUT, "parca:", len(PARTS), "kose:", sum(len(o.data.vertices) for o in PARTS))

if PREVIEW:
    import os
    os.makedirs(PREVIEW, exist_ok=True)
    w = bpy.data.worlds.new('w')
    scene.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.62, 0.7, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = 0.6
    sun = bpy.data.objects.new('gunes', bpy.data.lights.new('gunes', 'SUN'))
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(-35))
    scene.collection.objects.link(sun)
    cam = bpy.data.objects.new('kam', bpy.data.cameras.new('kam'))
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.render.resolution_x = scene.render.resolution_y = 640
    scene.view_settings.view_transform = 'AgX'
    for name, loc, look, lens in (('on', (0, -3.2, 1.2), (0, 0, 1.05), 40), ('yuz', (0.35, -1.25, 1.75), (0, 0, 1.70), 60),
                                  ('yan', (2.6, -1.8, 1.4), (0, 0, 1.05), 40)):
        cam.location = loc
        cam.data.lens = lens
        cam.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = os.path.join(PREVIEW, name + '.png')
        bpy.ops.render.render(write_still=True)
    print("onizleme:", PREVIEW)
