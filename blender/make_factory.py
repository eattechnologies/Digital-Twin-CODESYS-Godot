# Run: blender -b --python blender/make_factory.py
# Builds a realistic factory hall (PBR textures, bevels, industrial props) in Godot units
# (1 unit = 100 mm, Y up) and exports models/factory/Factory.glb.
# Blender is Z up: Godot (x, y, z) -> Blender (x, -z, y). glTF export converts back to Y up.
import bpy, bmesh, math, os
import numpy as np
from mathutils import Matrix

FLOOR_Y = -0.72                 # top of the floor in Godot coordinates
HX, HZ, H = 45.0, 35.0, 34.0    # half sizes of the hall and wall height
TEX = 512

bpy.ops.wm.read_factory_settings(use_empty=True)

# ----------------------------------------------------------------- texture generation
RNG = np.random.default_rng(11)


def noise(n, cx, cy):
    g = RNG.random((cy, cx))
    yi = np.arange(n) * cy / n
    xi = np.arange(n) * cx / n
    y0 = yi.astype(int)
    x0 = xi.astype(int)
    ty = yi - y0
    tx = xi - x0
    ty = ty * ty * (3 - 2 * ty)
    tx = tx * tx * (3 - 2 * tx)
    y1 = (y0 + 1) % cy
    x1 = (x0 + 1) % cx
    a = g[np.ix_(y0, x0)]
    b = g[np.ix_(y0, x1)]
    c = g[np.ix_(y1, x0)]
    d = g[np.ix_(y1, x1)]
    tx = tx[None, :]
    ty = ty[:, None]
    return (a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + d * tx) * ty


def fbm(n, cx, cy, octaves=5):
    out = np.zeros((n, n))
    amp = 1.0
    tot = 0.0
    for o in range(octaves):
        out += amp * noise(n, cx * 2 ** o, cy * 2 ** o)
        tot += amp
        amp *= 0.5
    return out / tot


def norm01(a):
    return (a - a.min()) / max(1e-6, a.max() - a.min())


def surface(kind, color, metal=0.0):
    """Returns albedo (n,n,3), roughness (n,n), metallic (n,n), height (n,n)."""
    n = TEX
    col = np.array(color, dtype=np.float32)
    if kind == "concrete":
        pores = (noise(n, 96, 96) > 0.86) * 0.35
        h = norm01(fbm(n, 4, 4, 6)) - pores
        v = 0.78 + 0.35 * norm01(fbm(n, 3, 3, 4))
        alb = col[None, None, :] * (v * (1 - 0.5 * pores))[..., None]
        rough = 0.82 + 0.15 * norm01(fbm(n, 8, 8, 3))
    elif kind == "floor":
        h = norm01(fbm(n, 6, 6, 5)) * 0.4
        stains = norm01(fbm(n, 3, 3, 4)) ** 2.0
        scuff = (noise(n, 2, 64) * noise(n, 64, 2)) ** 0.5
        v = 0.85 + 0.25 * norm01(fbm(n, 5, 5, 4)) - 0.30 * stains - 0.08 * scuff
        alb = col[None, None, :] * v[..., None]
        rough = 0.45 + 0.35 * norm01(fbm(n, 4, 4, 4)) + 0.20 * stains
        j = 3
        for p in (0, n // 2):          # slab joints, 2 x 2 slabs per texture
            for k in range(-j, j + 1):
                r = (p + k) % n
                alb[r, :, :] *= 0.45
                alb[:, r, :] *= 0.45
                h[r, :] -= 0.5
                h[:, r] -= 0.5
                rough[r, :] = 0.95
                rough[:, r] = 0.95
    elif kind == "paint":
        streak = norm01(noise(n, 5, 80) * 0.7 + fbm(n, 6, 40, 4) * 0.5)
        dirt = norm01(fbm(n, 3, 3, 5))
        h = 0.5 + 0.08 * fbm(n, 24, 24, 3)
        v = 0.95 - 0.22 * streak ** 2 - 0.12 * dirt
        alb = col[None, None, :] * v[..., None]
        rough = 0.55 + 0.30 * norm01(fbm(n, 10, 10, 3))
    elif kind == "brushed":
        h = norm01(noise(n, 2, 160) * 0.6 + noise(n, 3, 300) * 0.4)
        scratches = (noise(n, 1, 220) > 0.93) * 0.25
        v = 0.85 + 0.25 * h - scratches + 0.1 * norm01(fbm(n, 4, 4, 3))
        alb = col[None, None, :] * v[..., None]
        rough = 0.30 + 0.30 * norm01(fbm(n, 6, 40, 3)) + scratches * 0.5
        h = h * 0.25
    elif kind == "wood":
        warp = fbm(n, 3, 3, 3) * 0.12
        rows = np.arange(n)[:, None] / n
        cols = np.arange(n)[None, :] / n
        plank = np.floor((rows + warp) * 6)
        grain = np.sin(cols * 2 * math.pi * 14 + fbm(n, 4, 4, 4) * 9)
        pv = (plank * 0.37) % 1.0
        v = 0.70 + 0.15 * grain + 0.2 * pv
        alb = col[None, None, :] * v[..., None]
        h = 0.5 + 0.1 * grain
        edge = np.abs(((rows + warp) * 6) % 1.0 - 0.5) > 0.47
        alb = np.where(edge[..., None], alb * 0.4, alb)
        rough = np.full((n, n), 0.85)
    elif kind == "hazard":
        yy, xx = np.mgrid[0:n, 0:n] / n
        stripe = (((xx + yy) * 8) % 1.0) < 0.5
        base = np.where(stripe[..., None], np.array([0.92, 0.72, 0.05]), np.array([0.05, 0.05, 0.05]))
        dirt = norm01(fbm(n, 4, 4, 4))
        alb = base * (0.85 + 0.2 * dirt[..., None])
        h = 0.5 + 0.04 * fbm(n, 20, 20, 3)
        rough = 0.6 + 0.2 * dirt
    else:
        raise ValueError(kind)
    met = np.full((n, n), metal, dtype=np.float32)
    return np.clip(alb, 0, 1), np.clip(rough, 0.05, 1), met, h


def height_to_normal(h, strength):
    dx = np.roll(h, -1, 1) - np.roll(h, 1, 1)
    dy = np.roll(h, -1, 0) - np.roll(h, 1, 0)
    nx, ny, nz = -dx * strength, -dy * strength, np.ones_like(h)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    return np.stack([nx / ln, ny / ln, nz / ln], axis=-1) * 0.5 + 0.5


def make_image(name, rgb, srgb):
    n = rgb.shape[0]
    img = bpy.data.images.new(name, n, n, alpha=False)
    img.colorspace_settings.name = "sRGB" if srgb else "Non-Color"
    rgba = np.ones((n, n, 4), dtype=np.float32)
    rgba[..., :3] = rgb
    img.pixels.foreach_set(rgba.ravel())
    img.update()
    # Save to disk and re-pack so the exporter sees real PNG data (packing raw generated pixels exported black)
    import os, tempfile
    tmp = os.path.join(tempfile.gettempdir(), name + ".png")
    img.filepath_raw = tmp
    img.file_format = "PNG"
    img.save()
    img.pack()
    return img


MATS = {}
UVSCALE = {}


def pbr(name, kind, color, metal=0.0, uv=4.0, bump=3.0):
    alb, rough, met, h = surface(kind, color, metal)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for nd in list(nt.nodes):
        if nd.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(nd)
    out = [nd for nd in nt.nodes if nd.type == "OUTPUT_MATERIAL"][0]
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(b.outputs["BSDF"], out.inputs["Surface"])
    ti = nt.nodes.new("ShaderNodeTexImage")
    ti.image = make_image(name + "_alb", alb, True)
    nt.links.new(ti.outputs["Color"], b.inputs["Base Color"])
    orm = np.stack([np.ones_like(rough), rough, met], axis=-1)
    to = nt.nodes.new("ShaderNodeTexImage")
    to.image = make_image(name + "_orm", orm, False)
    sp = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(to.outputs["Color"], sp.inputs["Color"])
    nt.links.new(sp.outputs["Green"], b.inputs["Roughness"])
    nt.links.new(sp.outputs["Blue"], b.inputs["Metallic"])
    tn = nt.nodes.new("ShaderNodeTexImage")
    tn.image = make_image(name + "_nrm", height_to_normal(h, bump), False)
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    MATS[name] = m
    UVSCALE[name] = uv


def solid(name, rgb, rough=0.6, metal=0.0, emit=0.0, uv=4.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*rgb, 1)
        b.inputs["Emission Strength"].default_value = emit
    MATS[name] = m
    UVSCALE[name] = uv


pbr("floor", "floor", (0.80, 0.81, 0.83), 0.0, uv=12.0, bump=2.0)
pbr("wall", "paint", (0.93, 0.93, 0.91), 0.0, uv=8.0)
pbr("wall_low", "paint", (0.72, 0.05, 0.07), 0.0, uv=8.0)
pbr("concrete", "concrete", (0.62, 0.62, 0.60), 0.0, uv=8.0, bump=4.0)
pbr("steel", "brushed", (0.62, 0.64, 0.67), 0.9, uv=6.0)
pbr("steel_dark", "brushed", (0.36, 0.38, 0.41), 0.85, uv=6.0)
pbr("roof", "brushed", (0.86, 0.87, 0.89), 0.7, uv=8.0)
pbr("yellow", "paint", (0.90, 0.68, 0.04), 0.1, uv=6.0)
pbr("orange", "paint", (0.72, 0.07, 0.08), 0.15, uv=6.0)
pbr("red", "paint", (0.70, 0.07, 0.05), 0.15, uv=6.0)
pbr("pipe", "paint", (0.68, 0.12, 0.10), 0.5, uv=4.0)
pbr("pipe2", "paint", (0.12, 0.38, 0.68), 0.5, uv=4.0)
pbr("wood", "wood", (0.62, 0.45, 0.26), 0.0, uv=6.0)
pbr("blue", "paint", (0.12, 0.30, 0.58), 0.1, uv=6.0)
pbr("hazard", "hazard", (1, 1, 1), 0.0, uv=5.0)
pbr("white", "paint", (0.93, 0.93, 0.94), 0.05, uv=6.0)
pbr("green", "paint", (0.06, 0.50, 0.20), 0.0, uv=6.0)
pbr("lane_white", "paint", (0.95, 0.95, 0.95), 0.0, uv=6.0)
solid("glass", (0.65, 0.82, 1.0), 0.2, 0.0, 4.0)
solid("lamp", (1.0, 0.93, 0.80), 0.5, 0.0, 15.0)
solid("exit", (0.1, 1.0, 0.3), 0.5, 0.0, 6.0)
solid("alarm", (1.0, 0.1, 0.1), 0.5, 0.0, 6.0)
solid("rubber", (0.03, 0.03, 0.03), 0.9, 0.0)

# ----------------------------------------------------------------- geometry helpers
BM = {k: bmesh.new() for k in MATS}


def box(cx, cy, cz, sx, sy, sz, mat, bevel=True):
    """Axis aligned box in Godot coordinates (center, full size)."""
    bm = BM[mat]
    mtx = Matrix.Translation((cx, -cz, cy)) @ Matrix.Diagonal((sx, sz, sy, 1.0))
    r = bmesh.ops.create_cube(bm, size=1.0, matrix=mtx)
    md = min(sx, sy, sz)
    if bevel and md > 0.18:
        edges = {e for v in r["verts"] for e in v.link_edges}
        w = min(0.08, md * 0.12)
        bmesh.ops.bevel(bm, geom=list(edges), offset=w, segments=2, profile=0.5, affect="EDGES")


def cyl(cx, cy, cz, rad, length, axis, mat, seg=20):
    # create_cone builds along local Z, which is Godot Y in Blender coordinates
    if axis == "x":
        rot = Matrix.Rotation(math.pi / 2, 4, "Y")
    elif axis == "z":
        rot = Matrix.Rotation(math.pi / 2, 4, "X")
    else:
        rot = Matrix.Identity(4)
    t = Matrix.Translation((cx, -cz, cy))
    bmesh.ops.create_cone(BM[mat], cap_ends=True, cap_tris=False, segments=seg,
                          radius1=rad, radius2=rad, depth=length, matrix=t @ rot)


# ----------------------------------------------------------------- the hall
y0 = FLOOR_Y
y1 = FLOOR_Y + H

# floor slab + wall skirting
box(0, y0 - 0.5, 0, HX * 2, 1.0, HZ * 2, "floor", bevel=False)
for cx, cz, sx, sz in [(0, -HZ + 0.4, HX * 2, 0.6), (0, HZ - 0.4, HX * 2, 0.6),
                       (-HX + 0.4, 0, 0.6, HZ * 2), (HX - 0.4, 0, 0.6, HZ * 2)]:
    box(cx, y0 + 0.6, cz, sx, 1.2, sz, "concrete")

# robot cell safety markings and walkways (painted lines)
X0, X1, Z0, Z1 = -14.0, 16.0, -14.0, 14.0
w = 0.35
for cx, cz, sx, sz in [((X0 + X1) / 2, Z0, X1 - X0, w), ((X0 + X1) / 2, Z1, X1 - X0, w),
                       (X0, (Z0 + Z1) / 2, w, Z1 - Z0), (X1, (Z0 + Z1) / 2, w, Z1 - Z0)]:
    box(cx, y0 + 0.01, cz, sx, 0.02, sz, "yellow", bevel=False)
def lane(cx, cz, sx, sz):
    box(cx, y0 + 0.01, cz, sx, 0.02, sz, "green", bevel=False)
    if sx > sz:
        for e in (-1, 1):
            box(cx, y0 + 0.015, cz + e * (sz / 2 - 0.15), sx, 0.02, 0.25, "lane_white", bevel=False)
    else:
        for e in (-1, 1):
            box(cx + e * (sx / 2 - 0.15), y0 + 0.015, cz, 0.25, 0.02, sz, "lane_white", bevel=False)


def zone(cx, cz, sx, sz, m="yellow", t=0.3):
    for e in (-1, 1):
        box(cx, y0 + 0.012, cz + e * sz / 2, sx + t, 0.02, t, m, bevel=False)
        box(cx + e * sx / 2, y0 + 0.012, cz, t, 0.02, sz, m, bevel=False)


lane(-24, 0, 5.0, HZ * 2 - 6)           # main pedestrian lane (long)
lane(0, -24, HX * 2 - 8, 5.0)           # cross lane behind the cell
lane(0, 24, HX * 2 - 8, 5.0)            # cross lane in front of the cell
zone(-36, -21.5, 17, 14)                # storage zones, one outline each
zone(-36, -5.5, 17, 14)
zone(-36, 27, 17, 14)
zone(29, -21.5, 17, 14)
zone(34, 29, 17, 14)
zone(-30, 9.5, 24, 14)
zone(20, -22, 22, 11, "red")            # workbench area
for cx, cz in [(X0, Z0), (X1, Z0), (X0, Z1), (X1, Z1)]:
    box(cx, y0 + 0.015, cz, 2.0, 0.03, 2.0, "hazard", bevel=False)
for i in range(-3, 4):                      # floor drain grates
    box(i * 12.0 + 6, y0 + 0.01, 24, 0.8, 0.02, 10.0, "steel_dark", bevel=False)

# walls
box(0, y0 + H / 2, -HZ, HX * 2, H, 0.5, "wall", bevel=False)
box(0, y0 + H / 2, HZ, HX * 2, H, 0.5, "wall", bevel=False)
box(-HX, y0 + H / 2, 0, 0.5, H, HZ * 2, "wall", bevel=False)
box(HX, y0 + H / 2, 0, 0.5, H, HZ * 2, "wall", bevel=False)
for cx, cz, sx, sz in [(0, -HZ + 0.3, HX * 2, 0.2), (0, HZ - 0.3, HX * 2, 0.2),
                       (-HX + 0.3, 0, 0.2, HZ * 2), (HX - 0.3, 0, 0.2, HZ * 2)]:
    box(cx, y0 + 4.2, cz, sx, 6.0, sz, "wall_low", bevel=False)
for cx, cz, sx, sz in [(0, -HZ + 0.42, HX * 2, 0.1), (0, HZ - 0.42, HX * 2, 0.1),
                       (-HX + 0.42, 0, 0.1, HZ * 2), (HX - 0.42, 0, 0.1, HZ * 2)]:
    box(cx, y0 + 7.3, cz, sx, 0.4, sz, "steel", bevel=False)

# windows with frames (clerestory)
WY = y0 + 25
for i in range(-4, 5):
    for sgn, wall_z in ((-1, -HZ + 0.3), (1, HZ - 0.3)):
        box(i * 9.5, WY, wall_z, 6.0, 4.0, 0.08, "glass", bevel=False)
        box(i * 9.5, WY + 2.1, wall_z - sgn * 0.05, 6.4, 0.3, 0.3, "steel_dark")
        box(i * 9.5, WY - 2.1, wall_z - sgn * 0.05, 6.4, 0.3, 0.3, "steel_dark")
        for k in (-3.1, 0.0, 3.1):
            box(i * 9.5 + k, WY, wall_z - sgn * 0.05, 0.25, 4.2, 0.3, "steel_dark")
for i in range(-3, 4):
    for sgn, wall_x in ((-1, -HX + 0.3), (1, HX - 0.3)):
        box(wall_x, WY, i * 9.5, 0.08, 4.0, 6.0, "glass", bevel=False)
        box(wall_x - sgn * 0.05, WY + 2.1, i * 9.5, 0.3, 0.3, 6.4, "steel_dark")
        box(wall_x - sgn * 0.05, WY - 2.1, i * 9.5, 0.3, 0.3, 6.4, "steel_dark")
        for k in (-3.1, 0.0, 3.1):
            box(wall_x - sgn * 0.05, WY, i * 9.5 + k, 0.3, 4.2, 0.25, "steel_dark")

# roll-up door in the front wall
DX = 30.0
box(DX, y0 + 11, HZ - 0.4, 22.0, 22.0, 0.2, "steel")
for k in range(22):
    box(DX, y0 + 0.5 + k * 1.0, HZ - 0.55, 20.0, 0.9, 0.15, "steel" if k % 2 else "roof")
box(DX - 11.2, y0 + 11, HZ - 0.5, 0.8, 23.0, 0.8, "yellow")
box(DX + 11.2, y0 + 11, HZ - 0.5, 0.8, 23.0, 0.8, "yellow")
box(DX, y0 + 22.8, HZ - 0.5, 23.2, 0.8, 0.8, "yellow")
box(DX, y0 + 24.2, HZ - 0.5, 20.0, 2.0, 0.8, "steel_dark")


# steel I-beam columns along both long walls + base plates + hazard guards
def i_column(x, z, h, flange_along_x=True):
    fw, ft, wt, wd = 1.4, 0.18, 0.14, 1.4
    if flange_along_x:
        box(x, y0 + h / 2, z - wd / 2, fw, h, ft, "white", bevel=False)
        box(x, y0 + h / 2, z + wd / 2, fw, h, ft, "white", bevel=False)
        box(x, y0 + h / 2, z, wt, h, wd, "white", bevel=False)
    else:
        box(x - wd / 2, y0 + h / 2, z, ft, h, fw, "white", bevel=False)
        box(x + wd / 2, y0 + h / 2, z, ft, h, fw, "white", bevel=False)
        box(x, y0 + h / 2, z, wd, h, wt, "white", bevel=False)
    box(x, y0 + 0.2, z, 2.4, 0.4, 2.4, "steel")
    for dx in (-0.9, 0.9):
        for dz in (-0.9, 0.9):
            cyl(x + dx, y0 + 0.55, z + dz, 0.12, 0.5, "y", "steel", 8)
    box(x, y0 + 2.2, z, 1.7, 3.6, 1.7, "hazard")


for ix in range(-4, 5):
    for sz in (-1, 1):
        i_column(ix * 10.0, sz * (HZ - 1.6), H)
for iz in range(-3, 4):
    for sx in (-1, 1):
        i_column(sx * (HX - 1.6), iz * 10.0, H, False)

# roof: slabs with skylight gaps so the sun comes through
for ix in range(-4, 5):
    box(ix * 10.0, y1 + 0.2, 0, 6.0, 0.4, HZ * 2 + 1.0, "roof")
    box(ix * 10.0, y1 - 1.2, 0, 0.7, 1.4, HZ * 2, "white", bevel=False)
    box(ix * 10.0 + 5.0, y1 - 0.4, 0, 0.5, 0.6, HZ * 2, "white", bevel=False)
for iz in range(-3, 4):
    box(0, y1 - 0.5, iz * 10.0, HX * 2, 0.5, 0.5, "white", bevel=False)

# hanging luminaires (LED high bay)
for ix in range(-3, 4):
    for iz in range(-2, 3):
        x, z = ix * 12.0, iz * 12.0
        cyl(x, y1 - 3.0, z, 0.05, 4.0, "y", "steel", 6)
        box(x, y1 - 5.2, z, 4.2, 0.35, 1.3, "steel_dark")
        box(x, y1 - 5.45, z, 3.8, 0.1, 1.0, "lamp", bevel=False)

# andon boards (status lights) hanging over the robot cell
for ax, az in ((-9.0, -14.0), (11.0, 14.0)):
    for sx_ in (-1, 1):
        cyl(ax + sx_ * 3.0, y1 - 5.0, az, 0.05, 8.0, "y", "steel", 6)
    box(ax, y1 - 9.5, az, 8.0, 3.0, 0.5, "white")
    box(ax, y1 - 9.5, az + 0.3, 7.4, 2.4, 0.1, "steel_dark", bevel=False)
    box(ax - 2.4, y1 - 9.5, az + 0.38, 1.6, 1.6, 0.1, "exit", bevel=False)
    box(ax, y1 - 9.5, az + 0.38, 1.6, 1.6, 0.1, "lamp", bevel=False)
    box(ax + 2.4, y1 - 9.5, az + 0.38, 1.6, 1.6, 0.1, "alarm", bevel=False)

# overhead bridge crane
CZ = HZ - 3.5
for sgn in (-1, 1):
    box(0, y1 - 8.0, sgn * CZ, HX * 2 - 4, 0.9, 0.9, "red")
    for i in range(-4, 5):
        box(i * 10.0, y1 - 6.5, sgn * (CZ + 0.9), 0.4, 3.0, 0.4, "steel_dark")
bx = -18.0
box(bx, y1 - 8.9, 0, 1.4, 1.2, CZ * 2 + 1.0, "red")
for sgn in (-1, 1):
    box(bx, y1 - 8.2, sgn * CZ, 2.6, 0.8, 1.6, "steel_dark")
    cyl(bx - 1.0, y1 - 8.0, sgn * CZ, 0.4, 0.4, "z", "rubber", 12)
    cyl(bx + 1.0, y1 - 8.0, sgn * CZ, 0.4, 0.4, "z", "rubber", 12)
box(bx, y1 - 10.4, 6, 2.6, 1.6, 2.6, "orange")
cyl(bx, y1 - 14.0, 6, 0.08, 6.0, "y", "steel_dark", 6)
box(bx, y1 - 17.2, 6, 0.8, 0.6, 0.6, "steel_dark")
box(bx, y1 - 18.0, 6, 0.3, 1.2, 0.3, "steel")

# ducting and cable trays
for k in range(2):
    box(0, y1 - 4.2 - k * 0.2, 22 - k * 6, HX * 2 - 6, 2.6, 2.6, "roof")
    for i in range(-4, 5):
        box(i * 10.0 + 2.5, y1 - 2.6, 22 - k * 6, 0.25, 3.0, 0.25, "steel_dark", bevel=False)
for k in range(3):
    cyl(0, y1 - 4.5 - k * 0.9, -HZ + 1.6, 0.35, HX * 2 - 4, "x", ["pipe", "pipe2", "pipe"][k], 20)
for i in range(-4, 5):
    box(i * 10.0 + 2, y1 - 6.0, -HZ + 1.6, 0.2, 5.0, 0.2, "steel_dark", bevel=False)
box(HX - 3, y1 - 5.5, 0, 1.6, 0.25, HZ * 2 - 6, "steel_dark")
for i in range(-12, 13):
    box(HX - 3, y1 - 5.4, i * 2.6, 1.4, 0.2, 0.15, "steel", bevel=False)

# wall furniture: exit signs, extinguishers, electrical panels
for x in (-38, 38):
    box(x, y0 + 21, -HZ + 0.5, 4.0, 1.4, 0.3, "exit")
box(-HX + 0.5, y0 + 21, 20, 0.3, 1.4, 4.0, "exit")
for z, side in ((-HZ + 3.8, 0), (HZ - 3.8, 1)):
    for x in (-25, 5, 35):
        cyl(x, y0 + 7, z, 0.9, 5.0, "y", "red", 16)
        box(x, y0 + 10, z, 0.6, 0.6, 0.6, "steel_dark")
        box(x, y0 + 12.5, z + (0.5 if side == 0 else -0.5), 3.0, 3.0, 0.1, "red", bevel=False)
for i in range(3):
    box(-HX + 0.8, y0 + 12, -20 + i * 5.0, 1.0, 9.0, 4.0, "steel")
    box(-HX + 1.35, y0 + 14, -20 + i * 5.0, 0.1, 0.6, 0.6, "orange", bevel=False)


# pallets, crates, barrels (human scale)
def pallet(x, z):
    for k in range(3):
        box(x, y0 + 0.4, z - 4 + k * 4.0, 12.0, 0.8, 1.2, "wood")
    for k in range(4):
        box(x - 5.2 + k * 3.5, y0 + 1.4, z, 1.6, 1.0, 10.0, "wood")
    for k in range(5):
        box(x, y0 + 2.0, z - 4.5 + k * 2.25, 12.0, 0.25, 1.4, "wood", bevel=False)


def crate(x, y, z, s, m="wood"):
    box(x, y + s / 2, z, s, s, s, m)
    for k in (-1, 1):
        box(x, y + s / 2, z + k * s * 0.5, s * 0.9, 0.5, 0.15, "steel_dark", bevel=False)


def stack(x, z, nx_, nz_, ny_, size=4.5):
    pallet(x, z)
    for a in range(nx_):
        for b in range(nz_):
            for c in range(ny_):
                crate(x - 3 + a * (size + 0.1), y0 + 2.2 + c * size, z - 3 + b * (size + 0.1), size,
                      "wood" if (a + b + c) % 3 else "blue")


stack(-36, -26, 2, 2, 3)
stack(-36, -10, 2, 2, 2)
stack(-36, 22, 2, 2, 2)
stack(26, -26, 2, 2, 3)
stack(34, 24, 2, 2, 1)
for i in range(6):
    px = -30 + (i % 3) * 7.0
    pz = 6 + (i // 3) * 7.0
    cyl(px, y0 + 4.5, pz, 3.0, 9.0, "y", ["blue", "red", "blue"][i % 3], 20)
    cyl(px, y0 + 9.05, pz, 2.9, 0.2, "y", "steel_dark", 20)
for i in range(4):
    cyl(-40.5, y0 + 7.5, -20 + i * 2.6, 1.1, 14.0, "y", "steel", 14)
    cyl(-40.5, y0 + 15.0, -20 + i * 2.6, 0.6, 1.5, "y", "steel_dark", 10)

# shelving along the left wall
for i in range(4):
    z = -4 + i * 9.5
    for lvl in range(4):
        box(-42.5, y0 + 3 + lvl * 4.5, z, 3.0, 0.3, 8.6, "orange")
        if lvl < 3 and i % 2 == 0:
            for c in range(3):
                crate(-42.5, y0 + 3.15 + lvl * 4.5, z - 2.8 + c * 2.8, 2.6, "wood")
    for sz in (-4.3, 4.3):
        for sx in (-1.4, 1.4):
            box(-42.5 + sx, y0 + 8.5, z + sz, 0.35, 17.0, 0.35, "steel")

# workbench near the cell
BX, BZ = 20.0, -22.0
box(BX, y0 + 9, BZ, 18.0, 1.0, 7.0, "wood")
for dx in (-8.5, 8.5):
    for dz in (-3.0, 3.0):
        box(BX + dx, y0 + 4.2, BZ + dz, 0.8, 8.4, 0.8, "steel_dark")
box(BX, y0 + 2.0, BZ, 17.0, 0.4, 6.0, "steel")
box(BX - 6, y0 + 10.5, BZ, 3.0, 2.0, 3.0, "steel_dark")
box(BX + 4, y0 + 10.2, BZ + 1, 4.0, 1.5, 2.0, "red")

# control cabinets + status tower near the cell
for i in range(4):
    cx = 22 + i * 8.2
    box(cx, y0 + 10, -31, 8.0, 20.0, 4.0, "steel")
    box(cx, y0 + 10, -28.9, 7.2, 18.5, 0.1, "steel_dark", bevel=False)
    box(cx, y0 + 15, -28.8, 1.2, 1.2, 0.1, "exit", bevel=False)
cyl(18.0, y0 + 2.0, -26, 0.3, 4.0, "y", "steel_dark", 8)
cyl(18.0, y0 + 4.6, -26, 0.5, 1.2, "y", "red", 12)
cyl(18.0, y0 + 5.8, -26, 0.5, 1.2, "y", "yellow", 12)
cyl(18.0, y0 + 7.0, -26, 0.5, 1.2, "y", "exit", 12)

# ----------------------------------------------------------------- UVs and mesh output
for name, bm in BM.items():
    if not bm.faces:
        continue
    bm.normal_update()
    uv = bm.loops.layers.uv.new("UVMap")
    s = UVSCALE[name]
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for lp in f.loops:
            p = lp.vert.co
            if ax == 0:
                u, v = p.y, p.z
            elif ax == 1:
                u, v = p.x, p.z
            else:
                u, v = p.x, p.y
            lp[uv].uv = (u / s, v / s)
    me = bpy.data.meshes.new("Mesh_" + name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(MATS[name])
    ob = bpy.data.objects.new("Factory_" + name, me)
    bpy.context.scene.collection.objects.link(ob)

out = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "models", "factory", "Factory.glb"))
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_apply=True)
print("EXPORTED", out, os.path.getsize(out))
