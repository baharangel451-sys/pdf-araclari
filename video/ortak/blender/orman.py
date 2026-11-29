# Orman varliklari (Blender 5.x, bpy) -> tek GLB, her varlik adlandirilmis kok nesne.
# Calistirma: python3 video/ortak/blender/orman.py <cikti.glb> [onizleme.png]
# Hayvanlarin hareketli parcalari ayri, adlandirilmis alt nesnelerdir (kanat.L, bacak.FL ...);
# Three.js bunlari pivot noktalarindan dondurur.
import bpy, bmesh, sys, math, random
from mathutils import Vector, Matrix, noise

OUT = sys.argv[1] if len(sys.argv) > 1 else 'orman.glb'
PREVIEW = sys.argv[2] if len(sys.argv) > 2 else None
K = 1 / 0.575
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
ROOTS = []


def srgb(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple([x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1.0])


def mat(name, hexc, rough=0.7, vcol=False, metal=0.0, alpha=None):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    b = nt.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = srgb(hexc)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if vcol:
        a = nt.nodes.new('ShaderNodeVertexColor')
        a.layer_name = 'Col'
        nt.links.new(a.outputs['Color'], b.inputs['Base Color'])
    if alpha is not None:
        b.inputs['Alpha'].default_value = alpha
    return m


def link(o):
    scene.collection.objects.link(o)
    return o


def mesh_obj(name, bm, material=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = link(bpy.data.objects.new(name, me))
    if material:
        o.data.materials.append(material)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def metaball(name, elements, res=0.05):
    mb = bpy.data.metaballs.new(name)
    mb.resolution = res
    mb.render_resolution = res
    o = link(bpy.data.objects.new(name, mb))
    for e in elements:
        el = mb.elements.new(type=e.get('t', 'BALL'))
        el.co = e['co']
        if e.get('t') == 'CAPSULE':
            el.radius = e['r'] * K
            el.size_x = e['s']
            el.rotation = e['q']
        elif e.get('t') == 'ELLIPSOID':
            mx = max(e['s'])
            el.radius = mx * K
            el.size_x, el.size_y, el.size_z = [v / mx for v in e['s']]
        else:
            el.radius = e['s'] * K
        el.stiffness = e.get('k', 2.0)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    mo = link(bpy.data.objects.new(name, me))
    for p in mo.data.polygons:
        p.use_smooth = True
    return mo


def cap(a, b, r, k=2.0):
    a, b = Vector(a), Vector(b)
    d = b - a
    return {'t': 'CAPSULE', 'co': (a + b) / 2, 's': d.length / 2, 'r': r,
            'q': Vector((1, 0, 0)).rotation_difference(d.normalized()), 'k': k}


def ball(co, s, k=2.0):
    return {'co': Vector(co), 's': s, 'k': k}


def ell(co, s):
    return {'t': 'ELLIPSOID', 'co': Vector(co), 's': s}


def vcolor(o, fn):
    """fn(konum, normal) -> (r,g,b) dogrusal renk."""
    me = o.data
    ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
    for poly in me.polygons:
        for li in poly.loop_indices:
            v = me.vertices[me.loops[li].vertex_index]
            c = fn(v.co, v.normal)
            ca.data[li].color = (*c, 1.0)


def root(name, children):
    r = link(bpy.data.objects.new(name, None))
    for c in children:
        c.parent = r
    ROOTS.append(r)
    return r


def place(o, loc):
    o.location = loc
    return o


def lin(h):
    return srgb(h)[:3]


def mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def disp(o, scale, strength, kind='CLOUDS'):
    t = bpy.data.textures.new(o.name + '_t', kind)
    t.noise_scale = scale
    m = o.modifiers.new('d', 'DISPLACE')
    m.texture = t
    m.strength = strength
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier='d')


# ================================================================ AGACLAR
def trunk_tree(name, seed, height=7.0, spread=2.6, n_blobs=9):
    random.seed(seed)
    els = [cap((0, 0, -0.3), (0, 0, height * 0.55), 0.38, k=2.0),
           cap((0, 0, height * 0.5), (0.1, 0.05, height * 0.75), 0.28)]
    for rr in range(5):  # kokler
        a = rr / 5 * math.tau + random.random() * 0.5
        els.append(cap((0, 0, 0.45), (math.cos(a) * 0.6, math.sin(a) * 0.6, -0.25), 0.15))
    branch_ends = []
    for bi in range(5):
        a = bi / 5 * math.tau + random.random() * 0.6
        h0 = height * random.uniform(0.45, 0.65)
        end = Vector((math.cos(a) * spread * 0.7, math.sin(a) * spread * 0.7, h0 + random.uniform(1.2, 2.0)))
        els.append(cap((0, 0, h0), end, 0.15))
        branch_ends.append(end)
    trunk = metaball(name + '_govde', els, res=0.09)
    disp(trunk, 0.25, 0.08)
    bark_a, bark_b = lin('#5B3F2C'), lin('#3A281C')
    vcolor(trunk, lambda p, n: mix(bark_a, bark_b, 0.5 + 0.5 * noise.noise(Vector((p.x * 3, p.y * 3, p.z * 0.6)))))
    trunk.data.materials.append(mat('kabuk', '#ffffff', 0.9, vcol=True))
    # yaprak kumelesi: govde + dallarin ucunda sisirilmis kureler
    blobs = []
    centers = [Vector((0, 0, height * 0.88))] + branch_ends
    for i in range(n_blobs):
        c = centers[i % len(centers)] + Vector((random.uniform(-0.7, 0.7), random.uniform(-0.7, 0.7), random.uniform(0, 1.0)))
        r = random.uniform(1.3, 1.9) * (1.15 if i == 0 else 1)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r)
        for v in bm.verts:
            v.co = v.co * Vector((1, 1, 0.8)) + c
        blobs.append(bm)
    bm = bmesh.new()
    for b in blobs:
        tmp = bpy.data.meshes.new('t')
        b.to_mesh(tmp)
        bm.from_mesh(tmp)
        bpy.data.meshes.remove(tmp)
        b.free()
    canopy = mesh_obj(name + '_tac', bm)
    disp(canopy, 0.6, 0.45)
    disp(canopy, 0.18, 0.12)
    ga, gb, gc = lin('#2E6B2A'), lin('#4F9A35'), lin('#1C4220')
    zmin = min(v.co.z for v in canopy.data.vertices)
    zmax = max(v.co.z for v in canopy.data.vertices)

    def leafcol(p, n):
        h = (p.z - zmin) / (zmax - zmin)
        c = mix(gc, ga, min(1, h * 1.4))
        c = mix(c, gb, max(0, n.z) * h * 0.8)
        j = 0.5 + 0.5 * noise.noise(p * 0.9)
        return mix(c, mix(c, lin('#7DB03E'), 0.6), j * 0.35)

    vcolor(canopy, leafcol)
    canopy.data.materials.append(mat('yaprak_kume', '#ffffff', 0.85, vcol=True))
    # yaprak kartlari (Three.js'te yaprak dokusu alir): tac yuzeyine dagitilir
    leaves = bmesh.new()
    uvl = leaves.loops.layers.uv.new('UVMap')
    verts = canopy.data.vertices
    for i in range(1400):
        v = verts[random.randrange(len(verts))]
        n = v.normal
        if n.z < -0.6:
            continue
        p = v.co + n * random.uniform(0.0, 0.25)
        s = random.uniform(0.32, 0.5)
        t1 = n.cross(Vector((0, 0, 1)))
        if t1.length < 0.1:
            t1 = Vector((1, 0, 0))
        t1.normalize()
        rot = Matrix.Rotation(random.uniform(0, math.tau), 3, n)
        t1 = rot @ t1
        t2 = n.cross(t1)
        q = [p - t1 * s - t2 * s, p + t1 * s - t2 * s, p + t1 * s + t2 * s, p - t1 * s + t2 * s]
        f = leaves.faces.new([leaves.verts.new(x) for x in q])
        for loop, uv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
            loop[uvl].uv = uv
    lo = mesh_obj(name + '_yaprak', leaves, mat('yaprak_kart', '#5FA23C', 0.8))
    for p in lo.data.polygons:
        p.use_smooth = False
    hcol = lambda p, n: mix(gc, gb, min(1, max(0, (p.z - zmin) / (zmax - zmin)) * 1.2))
    vcolor(lo, hcol)
    return root(name, [trunk, canopy, lo])


def pine(name, seed, height=9.0):
    random.seed(seed)
    trunk = metaball(name + '_govde', [cap((0, 0, -0.2), (0, 0, height), 0.22)], res=0.08)
    vcolor(trunk, lambda p, n: lin('#4A3224'))
    trunk.data.materials.append(mat('kabuk', '#ffffff', 0.9, vcol=True))
    bm = bmesh.new()
    layers = 6
    for i in range(layers):
        z = height * 0.08 + i * (height * 0.8 / layers)
        r = 2.0 * (1 - i / layers) + 0.4
        tmp = bmesh.new()
        bmesh.ops.create_cone(tmp, cap_ends=True, segments=14, radius1=r, radius2=0.05, depth=height * 0.32)
        for v in tmp.verts:
            v.co.z += z + height * 0.16
            # dalgali etek
            a = math.atan2(v.co.y, v.co.x)
            v.co.z -= 0.18 * math.sin(a * 7 + i) * (Vector((v.co.x, v.co.y, 0)).length / r)
        m = bpy.data.meshes.new('t')
        tmp.to_mesh(m)
        tmp.free()
        bm.from_mesh(m)
        bpy.data.meshes.remove(m)
    c = mesh_obj(name + '_tac', bm)
    sub = c.modifiers.new('s', 'SUBSURF')
    sub.levels = 1
    bpy.context.view_layer.objects.active = c
    bpy.ops.object.modifier_apply(modifier='s')
    disp(c, 0.4, 0.15)
    a_, b_ = lin('#1E4A2C'), lin('#3F7A3E')
    vcolor(c, lambda p, n: mix(a_, b_, max(0, n.z) * 0.8 + 0.2 * noise.noise(p)))
    c.data.materials.append(mat('cam_yaprak', '#ffffff', 0.85, vcol=True))
    return root(name, [trunk, c])


def bush(name, seed, berries=True):
    random.seed(seed)
    bm = bmesh.new()
    for i in range(6):
        tmp = bmesh.new()
        r = random.uniform(0.45, 0.7)
        bmesh.ops.create_icosphere(tmp, subdivisions=3, radius=r)
        c = Vector((random.uniform(-0.5, 0.5), random.uniform(-0.5, 0.5), r * 0.8 + random.uniform(0, 0.3)))
        for v in tmp.verts:
            v.co += c
        m = bpy.data.meshes.new('t')
        tmp.to_mesh(m)
        tmp.free()
        bm.from_mesh(m)
        bpy.data.meshes.remove(m)
    b = mesh_obj(name + '_govde', bm)
    disp(b, 0.25, 0.12)
    a_, b_ = lin('#2C5E26'), lin('#5A9A3A')
    vcolor(b, lambda p, n: mix(a_, b_, max(0, n.z) * 0.7 + 0.3 * (0.5 + 0.5 * noise.noise(p * 2))))
    b.data.materials.append(mat('cali', '#ffffff', 0.85, vcol=True))
    kids = [b]
    if berries:
        bb = bmesh.new()
        verts = b.data.vertices
        for i in range(70):
            v = verts[random.randrange(len(verts))]
            if v.normal.z < -0.2:
                continue
            tmp = bmesh.new()
            bmesh.ops.create_uvsphere(tmp, u_segments=10, v_segments=6, radius=random.uniform(0.045, 0.06))
            for vv in tmp.verts:
                vv.co += v.co + v.normal * 0.04
            m = bpy.data.meshes.new('t')
            tmp.to_mesh(m)
            tmp.free()
            bb.from_mesh(m)
            bpy.data.meshes.remove(m)
        kids.append(mesh_obj(name + '_meyve', bb, mat('meyve', '#C8202E', 0.25)))
    return root(name, kids)


# ================================================================ BITKILER
def flower(name, n_pet=6, pet_len=0.075, pet_w=0.035, h=0.32):
    stem = metaball(name + '_sap', [cap((0, 0, 0), (0.01, 0, h * 0.5), 0.007), cap((0.01, 0, h * 0.5), (0, 0, h), 0.006)], res=0.006)
    leafbm = bmesh.new()
    for side in (1, -1):
        pts = [Vector((0, 0, h * 0.25)), Vector((side * 0.05, 0.015, h * 0.35)), Vector((side * 0.1, 0, h * 0.33)),
               Vector((side * 0.05, -0.015, h * 0.3))]
        leafbm.faces.new([leafbm.verts.new(p) for p in pts])
    lf = mesh_obj(name + '_yaprak', leafbm)
    stem_m = mat('sap', '#3E7D2E', 0.7)
    stem.data.materials.append(stem_m)
    lf.data.materials.append(stem_m)
    pb = bmesh.new()
    for i in range(n_pet):
        a = i / n_pet * math.tau
        d = Vector((math.cos(a), math.sin(a), 0))
        t = Vector((-d.y, d.x, 0))
        ring = []
        for j in range(6):
            u = j / 5
            w = math.sin(u * math.pi) * pet_w * (1 - 0.3 * u)
            z = h + 0.02 * math.sin(u * math.pi * 0.9) - 0.01 * u
            p = d * (0.012 + u * pet_len)
            ring.append((p + t * w + Vector((0, 0, z)), p - t * w + Vector((0, 0, z)), Vector((0, 0, z + 0.004 * math.sin(u * math.pi)))))
        vs = [(pb.verts.new(a_), pb.verts.new(b_), pb.verts.new(c_)) for a_, b_, c_ in ring]
        for j in range(5):
            pb.faces.new([vs[j][0], vs[j + 1][0], vs[j + 1][2], vs[j][2]])
            pb.faces.new([vs[j][2], vs[j + 1][2], vs[j + 1][1], vs[j][1]])
    pet = mesh_obj(name + '_tac', pb, mat('tac_yaprak', '#FFFFFF', 0.55))
    ctr = metaball(name + '_orta', [ell((0, 0, h + 0.008), (0.022, 0.022, 0.012))], res=0.005)
    ctr.data.materials.append(mat('cicek_orta', '#F2B01E', 0.6))
    return root(name, [stem, lf, pet, ctr])


def mushroom(name, cap_col, spots, h=0.18, r=0.11):
    stem = metaball(name + '_sap', [cap((0, 0, 0), (0, 0, h), 0.03), ball((0, 0, 0.01), 0.04)], res=0.008)
    stem.data.materials.append(mat('mantar_sap', '#EDE3CF', 0.7))
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=r)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.15 * r], context='VERTS')
    for v in bm.verts:
        v.co.z = v.co.z * 0.7 + h
    c = mesh_obj(name + '_sapka', bm, mat(name + '_sapka_m', cap_col, 0.45))
    kids = [stem, c]
    if spots:
        sb = bmesh.new()
        random.seed(len(name))
        for i in range(12):
            a = random.uniform(0, math.tau)
            el = random.uniform(0.25, 1.2)
            p = Vector((math.cos(a) * math.cos(el) * r, math.sin(a) * math.cos(el) * r, math.sin(el) * r * 0.7 + h))
            tmp = bmesh.new()
            bmesh.ops.create_uvsphere(tmp, u_segments=8, v_segments=4, radius=0.012)
            for v in tmp.verts:
                v.co = Vector((v.co.x, v.co.y, v.co.z * 0.4)) + p * 1.01
            m = bpy.data.meshes.new('t')
            tmp.to_mesh(m)
            tmp.free()
            sb.from_mesh(m)
            bpy.data.meshes.remove(m)
        kids.append(mesh_obj(name + '_benek', sb, mat('benek', '#FFF6E6', 0.6)))
    return root(name, kids)


def rock(name, seed, s=1.0):
    random.seed(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=s)
    for v in bm.verts:
        v.co *= Vector((random.uniform(0.9, 1.3), random.uniform(0.8, 1.1), random.uniform(0.5, 0.7)))
    o = mesh_obj(name + '_m', bm)
    disp(o, 0.5, 0.25 * s)
    a_, b_, moss = lin('#6E6A62'), lin('#9A958A'), lin('#4E7A2E')
    vcolor(o, lambda p, n: mix(mix(a_, b_, 0.5 + 0.5 * noise.noise(p * 3)), moss, max(0, n.z - 0.55) * 1.6))
    o.data.materials.append(mat('kaya', '#ffffff', 0.85, vcol=True))
    return root(name, [o])


def log_(name):
    o = metaball(name + '_m', [cap((-1.2, 0, 0.25), (1.2, 0, 0.3), 0.25)], res=0.04)
    disp(o, 0.15, 0.03)
    a_, b_ = lin('#5A3E2A'), lin('#3B6A2A')
    vcolor(o, lambda p, n: mix(a_, b_, max(0, n.z - 0.4) * 1.5))
    o.data.materials.append(mat('kutuk', '#ffffff', 0.9, vcol=True))
    return root(name, [o])


def fern(name):
    bm = bmesh.new()
    random.seed(3)
    for i in range(9):
        a = i / 9 * math.tau + random.random() * 0.3
        d = Vector((math.cos(a), math.sin(a), 0))
        t = Vector((-d.y, d.x, 0))
        L = random.uniform(0.45, 0.65)
        prev = None
        for j in range(9):
            u = j / 8
            p = d * u * L + Vector((0, 0, 0.35 * math.sin(u * math.pi * 0.8) + 0.02))
            w = 0.09 * math.sin(u * math.pi) + 0.005
            cur = (bm.verts.new(p + t * w), bm.verts.new(p - t * w))
            if prev:
                bm.faces.new([prev[0], cur[0], cur[1], prev[1]])
            prev = cur
    o = mesh_obj(name + '_m', bm, mat('egrelti', '#3F8A34', 0.75))
    return root(name, [o])


# ================================================================ HAYVANLAR
def bird(name, body_col, wing_col, belly_col):
    body = metaball(name + '_govde', [ell((0, 0, 0), (0.045, 0.09, 0.045)), ball((0, -0.075, 0.03), 0.035),
                                      cap((0, 0.07, 0.0), (0, 0.13, 0.01), 0.012)], res=0.006)
    bc = lin(body_col)
    be = lin(belly_col)
    vcolor(body, lambda p, n: mix(bc, be, max(0, -n.z) * 1.2))
    body.data.materials.append(mat(name + '_m', '#ffffff', 0.6, vcol=True))
    beak = metaball(name + '_gaga', [cap((0, -0.1, 0.03), (0, -0.135, 0.025), 0.008)], res=0.003)
    beak.data.materials.append(mat('gaga', '#E8A21C', 0.4))
    eye_m = mat('kus_goz', '#0A0A0A', 0.1)
    eyes = []
    for x in (1, -1):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=0.008)
        for v in bm.verts:
            v.co += Vector((x * 0.024, -0.09, 0.045))
        eyes.append(mesh_obj(name + '_goz', bm, eye_m))
    kids = [body, beak] + eyes
    for side, x in (('L', 1), ('R', -1)):
        bm = bmesh.new()
        pts = [(0, -0.03, 0), (0.07, -0.05, 0), (0.15, -0.02, 0), (0.17, 0.02, 0), (0.08, 0.05, 0), (0, 0.04, 0)]
        bm.faces.new([bm.verts.new(Vector((x * p[0], p[1], p[2]))) for p in pts])
        w = mesh_obj(name + f'_kanat.{side}', bm, mat(name + '_kanat_m', wing_col, 0.6))
        sol = w.modifiers.new('s', 'SOLIDIFY')
        sol.thickness = 0.008
        bpy.context.view_layer.objects.active = w
        bpy.ops.object.modifier_apply(modifier='s')
        w.location = (x * 0.03, 0, 0.02)
        w.data.transform(Matrix.Translation((0, 0, 0)))
        kids.append(w)
    return root(name, kids)


def bee(name):
    body = metaball(name + '_govde', [ell((0, 0.02, 0), (0.012, 0.02, 0.012)), ball((0, -0.012, 0.002), 0.01),
                                      ball((0, -0.027, 0.004), 0.008)], res=0.002)
    y_, b_ = lin('#F2B21B'), lin('#1A1410')
    vcolor(body, lambda p, n: b_ if (p.y > 0 and math.sin(p.y * 330) > 0.2) or p.y < -0.02 else y_)
    body.data.materials.append(mat('ari', '#ffffff', 0.5, vcol=True))
    kids = [body]
    for side, x in (('L', 1), ('R', -1)):
        bm = bmesh.new()
        n = 10
        vs = [bm.verts.new(Vector((x * (0.002 + 0.024 * (0.5 - 0.5 * math.cos(a))), 0.01 * math.sin(a) + 0.003, 0)))
              for a in [i / n * math.tau for i in range(n)]]
        bm.faces.new(vs)
        w = mesh_obj(name + f'_kanat.{side}', bm, mat('ari_kanat', '#DDEEFF', 0.1, alpha=0.45))
        w.location = (x * 0.006, -0.006, 0.01)
        kids.append(w)
    return root(name, kids)


def fish(name, col_a, col_b):
    body = metaball(name + '_govde', [ell((0, 0, 0), (0.035, 0.13, 0.055)), ell((0, 0.11, 0), (0.012, 0.05, 0.03))], res=0.006)
    a_, b_ = lin(col_a), lin(col_b)
    vcolor(body, lambda p, n: mix(a_, b_, max(0, -n.z) * 0.9 + 0.2 * math.sin(p.y * 60) * max(0, n.z)))
    body.data.materials.append(mat(name + '_m', '#ffffff', 0.3, vcol=True))
    bm = bmesh.new()
    bm.faces.new([bm.verts.new(Vector(p)) for p in ((0, 0.15, 0), (0, 0.24, 0.06), (0, 0.22, 0), (0, 0.24, -0.06))])
    tail = mesh_obj(name + '_kuyruk', bm, mat(name + '_yuzgec', col_a, 0.4))
    tail.location = (0, 0.0, 0)
    eb = bmesh.new()
    for x in (1, -1):
        bmesh.ops.create_uvsphere(eb, u_segments=8, v_segments=6, radius=0.009)
        for v in eb.verts:
            if v.co.length < 0.02:
                v.co += Vector((x * 0.026, -0.08, 0.015))
    eyes = mesh_obj(name + '_goz', eb, mat('balik_goz', '#080808', 0.1))
    return root(name, [body, tail, eyes])


def deer(name):
    c_body, c_belly = lin('#A8683A'), lin('#E9D3B4')
    body = metaball(name + '_govde', [ell((0, 0, 0.95), (0.2, 0.45, 0.22)), ell((0, -0.38, 1.02), (0.15, 0.18, 0.2)),
                                      cap((0, -0.45, 1.1), (0, -0.62, 1.45), 0.09), ball((0, 0.42, 1.08), 0.07)], res=0.03)
    vcolor(body, lambda p, n: mix(c_body, c_belly, max(0, -n.z - 0.2) * 1.5))
    dm = mat('geyik', '#ffffff', 0.75, vcol=True)
    body.data.materials.append(dm)
    head = metaball(name + '_bas', [ell((0, -0.68, 1.55), (0.08, 0.1, 0.08)), cap((0, -0.72, 1.53), (0, -0.88, 1.47), 0.045),
                                    ell((0.08, -0.62, 1.65), (0.025, 0.02, 0.07)), ell((-0.08, -0.62, 1.65), (0.025, 0.02, 0.07))], res=0.012)
    vcolor(head, lambda p, n: c_belly if p.y < -0.84 else c_body)
    head.data.materials.append(dm)
    nose = metaball(name + '_burun', [ball((0, -0.9, 1.47), 0.022)], res=0.006)
    nose.data.materials.append(mat('burun', '#1A1210', 0.3))
    eb = bmesh.new()
    for x in (1, -1):
        tmp = bmesh.new()
        bmesh.ops.create_uvsphere(tmp, u_segments=10, v_segments=6, radius=0.017)
        for v in tmp.verts:
            v.co += Vector((x * 0.065, -0.74, 1.58))
        m = bpy.data.meshes.new('t')
        tmp.to_mesh(m)
        tmp.free()
        eb.from_mesh(m)
        bpy.data.meshes.remove(m)
    eyes = mesh_obj(name + '_goz', eb, mat('kus_goz', '#0A0A0A', 0.1))
    head.parent = None
    kids = [body, head, nose, eyes]
    # bacaklar: her biri pivotu kalcada olan ayri nesne
    for tag, x, y in (('FL', 0.12, -0.3), ('FR', -0.12, -0.3), ('BL', 0.12, 0.32), ('BR', -0.12, 0.32)):
        leg = metaball(name + f'_bacak.{tag}', [cap((0, 0, 0), (0, 0.02, -0.45), 0.05), cap((0, 0.02, -0.45), (0, -0.02, -0.88), 0.028),
                                                 ell((0, -0.02, -0.9), (0.03, 0.04, 0.03))], res=0.012)
        vcolor(leg, lambda p, n: lin('#2A1A12') if p.z < -0.85 else c_body)
        leg.data.materials.append(dm)
        leg.location = (x, y, 0.92)
        kids.append(leg)
    return root(name, kids)


def butterfly(name, col):
    body = metaball(name + '_govde', [cap((0, -0.02, 0), (0, 0.025, 0), 0.004)], res=0.002)
    body.data.materials.append(mat('kelebek_govde', '#1A1410', 0.5))
    kids = [body]
    for side, x in (('L', 1), ('R', -1)):
        bm = bmesh.new()
        uvl = bm.loops.layers.uv.new('UVMap')
        f = bm.faces.new([bm.verts.new(Vector(p)) for p in ((0, -0.03, 0), (x * 0.05, -0.03, 0), (x * 0.05, 0.03, 0), (0, 0.03, 0))])
        for loop, uv in zip(f.loops, ((0, 1), (1, 1), (1, 0), (0, 0))):
            loop[uvl].uv = uv
        w = mesh_obj(name + f'_kanat.{side}', bm, mat(name + '_kanat_m', col, 0.6))
        kids.append(w)
    return root(name, kids)


# ================================================================ URETIM
items = [
    trunk_tree('agac_mese_1', 1), trunk_tree('agac_mese_2', 2, height=8.5, spread=3.0, n_blobs=11),
    trunk_tree('agac_mese_3', 3, height=6.0, spread=2.2, n_blobs=7),
    pine('agac_cam_1', 4), pine('agac_cam_2', 5, height=11),
    bush('cali_meyveli', 6), bush('cali_yesil', 7, berries=False),
    flower('cicek_papatya', 10, 0.06, 0.016, 0.28), flower('cicek_genis', 6, 0.07, 0.032, 0.34),
    flower('cicek_kucuk', 5, 0.045, 0.022, 0.22),
    mushroom('mantar_kirmizi', '#C2362B', True), mushroom('mantar_kahve', '#8A5A35', False, h=0.12, r=0.08),
    rock('kaya_1', 11, 1.0), rock('kaya_2', 12, 0.5), log_('kutuk'), fern('egrelti'),
    bird('kus_mavi', '#2F6FB5', '#24508A', '#E9C78A'), bird('kus_kizil', '#B8432A', '#6A2E1E', '#F0D0A0'),
    bee('ari'), fish('balik_1', '#D9822B', '#F3E3C0'), fish('balik_2', '#5C8FA8', '#E6EEF0'), deer('geyik'),
    butterfly('kelebek', '#F08A24'),
]
for o in scene.objects:
    o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_yup=True,
                          export_vertex_color='ACTIVE', export_animations=False)
print('GLB:', OUT, 'varlik:', len(ROOTS), 'ucgen:', sum(len(o.data.polygons) for o in scene.objects if o.type == 'MESH'))
for i, r in enumerate(ROOTS):
    r.location = ((i % 6) * 4.0, (i // 6) * 4.0, 0)

if PREVIEW:
    w = bpy.data.worlds.new('w')
    scene.world = w
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.6, 0.7, 0.8, 1)
    sun = link(bpy.data.objects.new('g', bpy.data.lights.new('g', 'SUN')))
    sun.data.energy = 3
    sun.rotation_euler = (math.radians(45), 0, math.radians(30))
    cam = link(bpy.data.objects.new('k', bpy.data.cameras.new('k')))
    scene.camera = cam
    cam.location = (10, -22, 16)
    cam.rotation_euler = (Vector((10, 6, 1)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 16
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    scene.render.filepath = PREVIEW
    bpy.ops.render.render(write_still=True)
