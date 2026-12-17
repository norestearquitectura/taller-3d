# EJEMPLO COMPLETO (aprobado por el estudio): sillon cuero suela + nogal + almohadon capitone.
# Copiarlo a <proyecto>/_scripts/<mueble>_blender.py y adaptar medidas/piezas.
# Blender 4.x:  blender -b --python sillon_blender.py -- [preview|export]
import sys, os, math
SKILL_SCRIPTS = os.path.expanduser(r"~\.claude\skills\asset-3d-cgi\scripts")
sys.path.insert(0, SKILL_SCRIPTS)
import bmesh
from mathutils import Vector
import mob_lib as L

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = "MOB-sillon-cuero-madera"
L.setup(NAME, ROOT)
TEX = L.C["tex"]

# ---------------------------------------------------------------- materiales (texturas IA -> sin costuras, color de la foto)
T_WOOD, T_LEATHER, T_FABRIC = 0.45, 0.40, 0.28   # tamaño real del tile (m)
b_nogal = L.seamless(os.path.join(TEX, "nogal_color.png"), "Madera nogal", 0.02, (96, 52, 32), 1.1)
b_cuero = L.seamless(os.path.join(TEX, "cuero_color.jpg"), "Cuero suela", 0.06, (160, 74, 42), 1.2)
b_tela = L.seamless(os.path.join(TEX, "tela_color.jpg"), "Tela beige", 0.10, (182, 170, 148), 0.8)
M_NOGAL = L.material("Madera nogal", b_nogal, (0.30, 0.17, 0.09), rough=0.42, normal=0.35, tile_m=T_WOOD)
M_CUERO = L.material("Cuero suela", b_cuero, (0.55, 0.25, 0.12), rough=0.48, normal=0.5, tile_m=T_LEATHER)
M_TELA = L.material("Tela beige", b_tela, (0.78, 0.72, 0.62), rough=0.9, rough_var=0.05, normal=0.7, tile_m=T_FABRIC)
M_HILO = L.material("Hilo costura", None, (0.86, 0.80, 0.68), rough=0.7)
M_ACERO = L.material("Acero satinado", None, (0.62, 0.62, 0.60), rough=0.32, metal=1.0)

# ---------------------------------------------------------------- medidas
W_OUT = 0.355; TH = 0.045
XC = W_OUT - TH / 2; X_IN = W_OUT - TH
def leg_y(z):  return 0.030 + 0.050 * z / 0.27          # pata delantera inclinada
def post_y(z): return 0.675 - 0.150 * z / 0.605         # parante trasero inclinado
Z0 = 0.262
def zs(x, y):  # cara superior del casco curvo del asiento
    base = Z0 + 0.030 * ((0.22 - y) / 0.20) ** 2 if y < 0.22 else Z0 + 0.016 * ((y - 0.22) / 0.28) ** 2
    return base + 0.012 * (abs(x) / 0.335) ** 4
SHELL_T = 0.02
def zsb(x, y): return zs(x, y) - SHELL_T

# ---------------------------------------------------------------- bastidor
for s, lado in ((-1, "I"), (1, "D")):
    xc = s * XC
    L.member(f"Pata_Delantera_{lado}", (xc + s * 0.012, leg_y(-0.03), -0.03), (xc, leg_y(0.34), 0.34),
             0.052, TH, (1, 0, 0), M_NOGAL, T_WOOD, floor=True, top_z=zsb(xc, leg_y(0.29)))
    L.member(f"Parante_Trasero_{lado}", (xc + s * 0.010, post_y(-0.03), -0.03), (xc, post_y(0.605), 0.605),
             0.055, TH, (1, 0, 0), M_NOGAL, T_WOOD, bevel=0.004, floor=True)
    zr = 0.215
    L.member(f"Larguero_Lateral_{lado}", (xc, leg_y(zr), zr), (xc, post_y(zr), zr),
             0.035, 0.070, (0, 0, 1), M_NOGAL, T_WOOD, ext0=-0.01, ext1=-0.01)
for nm, y_, dz, a, b in (("Travesano_Delantero", 0.085, 0.0275, 0.030, 0.055),
                         ("Travesano_Asiento_Trasero", 0.440, 0.025, 0.040, 0.050)):
    z_ = zsb(0, y_) - dz
    L.member(nm, (-X_IN - 0.01, y_, z_), (X_IN + 0.01, y_, z_), a, b, (0, 0, 1), M_NOGAL, T_WOOD)
z_rs = 0.150
L.member("Travesano_Trasero_Bajo", (-X_IN - 0.01, post_y(z_rs), z_rs), (X_IN + 0.01, post_y(z_rs), z_rs),
         0.030, 0.065, (0, 0, 1), M_NOGAL, T_WOOD)

# ---------------------------------------------------------------- casco del asiento (planta superelipse, doble curvatura)
def superellipse(u, v, hx, hy, cy, p=6.0):
    m = max(abs(u), abs(v))
    k = m / (abs(u) ** p + abs(v) ** p) ** (1 / p) if m > 0 else 1
    return hx * u * k, cy + hy * v * k
def shell_fn(u, v):
    x, y = superellipse(-1 + 2 * u, -1 + 2 * v, 0.335, 0.24, 0.26)
    return (x, y, zs(x, y))
shell = L.grid_surface("Asiento_Casco", 28, 24, shell_fn, M_NOGAL, T_WOOD, 40)
L.solidify(shell, SHELL_T, -1, bevel=0.004)

# ---------------------------------------------------------------- almohadon con capitone (cubo subdividido deformado)
HX, HY, CY, TC = 0.322, 0.235, 0.265, 0.122
TUFTS = [(x, CY + dy) for x in (-0.16, 0.0, 0.16) for dy in (-0.075, 0.075)]
bm = bmesh.new()
bmesh.ops.create_cube(bm, size=2.0)
bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=15, use_grid_fill=True)
uvl = bm.loops.layers.uv.new("UVMap")
for f in bm.faces:  # UV antes de deformar
    n = f.normal
    for l in f.loops:
        c = l.vert.co
        if abs(n.z) > 0.5:   l[uvl].uv = (c.x * HX / T_FABRIC, c.y * HY / T_FABRIC)
        elif abs(n.x) > 0.5: l[uvl].uv = (c.y * HY / T_FABRIC, c.z * TC / 2 / T_FABRIC)
        else:                l[uvl].uv = (c.x * HX / T_FABRIC, c.z * TC / 2 / T_FABRIC)
for v in bm.verts:
    u, w_, h = v.co.x, v.co.y, v.co.z
    m = max(abs(u), abs(w_))
    x, y = superellipse(u, w_, HX, HY, CY, 5.0)
    t01 = (h + 1) / 2
    thick = TC * (1 - 0.48 * m ** 6)
    bulge = 0.030 * math.sin(math.pi * t01) * m ** 5          # panza lateral
    x *= 1 + bulge / HX * 0.9; y = CY + (y - CY) * (1 + bulge / HY * 0.9)
    z = zs(x, y) + 0.002 + t01 * thick
    if t01 > 0.5:
        wt = ((t01 - 0.5) * 2) ** 2
        for (tx, ty) in TUFTS:                                # hundimientos del capitone
            z -= 0.024 * wt * math.exp(-((x - tx) ** 2 + (y - ty) ** 2) / 0.034 ** 2)
        z -= 0.004 * wt * math.exp(-((y - CY) ** 2) / 0.02 ** 2)
    v.co = Vector((x, y, z))
cush = L.subsurf(L.to_object("Almohadon", bm, M_TELA, 80), 2)
def top_z_at(ob, x, y):
    return min(((v.co.x - x) ** 2 + (v.co.y - y) ** 2, v.co.z) for v in ob.data.vertices if v.normal.z > 0.5)[1]
for i, (tx, ty) in enumerate(TUFTS):
    L.sphere(f"Boton_{i + 1:02d}", (tx, ty, top_z_at(cush, tx, ty) + 0.002), 0.011, M_TELA, (1, 1, 0.45), 16)

# ---------------------------------------------------------------- respaldo: brazos, varillas, perillas
TILT = math.radians(18)
B = Vector((0.470, 0.403)); LL = 0.282
SU = Vector((math.sin(TILT), math.cos(TILT))); SN = Vector((-math.cos(TILT), math.sin(TILT)))
def P2(s, n): return B + SU * s + SN * n
R_DOW, R_KNOB = 0.014, 0.019
X_ARM_IN, X_ARM_OUT = X_IN - 0.022, X_IN
HW = X_ARM_IN - 0.026
for s, lado in ((-1, "I"), (1, "D")):
    xa = s * (X_ARM_IN + X_ARM_OUT) / 2
    a0, a1 = P2(-0.035, 0), P2(LL + 0.035, 0)
    L.member(f"Respaldo_Brazo_{lado}", (xa, a0.x, a0.y), (xa, a1.x, a1.y), 0.044, 0.022, (1, 0, 0), M_NOGAL, T_WOOD, bevel=0.005)
for nm, s_ in (("Inf", 0.0), ("Sup", LL)):
    c = P2(s_, 0)
    L.cyl_x(f"Respaldo_Varilla_{nm}", -X_ARM_OUT, X_ARM_OUT, c.x, c.y, R_DOW, M_NOGAL)
    for sg, lado in ((-1, "I"), (1, "D")):
        L.sphere(f"Perilla_{nm}_{lado}", (sg * (X_ARM_OUT + R_KNOB * 0.75), c.x, c.y), R_KNOB, M_NOGAL, (0.85, 1, 1))

# ---------------------------------------------------------------- cuero: envuelve las dos varillas, vientre hacia atras
RW = R_DOW + 0.0015; SAG = 0.024; FLAP = 0.065
path = [(FLAP * (1 - k / 5), -RW) for k in range(6)]
path += [(RW * math.cos(-math.pi / 2 - math.pi * k / 16), RW * math.sin(-math.pi / 2 - math.pi * k / 16)) for k in range(1, 17)]
path += [(LL * k / 30, RW - SAG * math.sin(math.pi * k / 30)) for k in range(1, 30)]
path += [(LL + RW * math.cos(math.pi / 2 - math.pi * k / 16), RW * math.sin(math.pi / 2 - math.pi * k / 16)) for k in range(0, 17)]
path += [(LL - FLAP * k / 5, -RW) for k in range(1, 6)]
def leather_fn(u, v):
    j = v * (len(path) - 1); j0 = min(int(j), len(path) - 2); t = j - j0
    s_ = path[j0][0] * (1 - t) + path[j0 + 1][0] * t; n_ = path[j0][1] * (1 - t) + path[j0 + 1][1] * t
    q = P2(s_, n_)
    return (-HW + 2 * HW * u, q.x, q.y)
leather = L.grid_surface("Respaldo_Cuero", 24, len(path) - 1, leather_fn, M_CUERO, T_LEATHER, 60)
L.solidify(leather, 0.003, 0)

# costuras: puntadas en relieve sobre la cara frontal
def front_pt(s_, x):
    q = P2(s_, RW - SAG * math.sin(math.pi * s_ / LL) + 0.0019)
    return Vector((x, q.x, q.y))
sb = bmesh.new()
def dash(p, d, length=0.005, w=0.0012, h=0.0007):
    d = d.normalized(); nrm = Vector((0, SN.x, SN.y)); side = nrm.cross(d).normalized()
    c0 = p - d * length / 2
    vs = [sb.verts.new(c0 + d * a + side * b_ + nrm * c_) for a in (0, length) for b_ in (-w / 2, w / 2) for c_ in (0, h)]
    for f in [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]:
        sb.faces.new([vs[i] for i in f])
STEP = 0.009
for s_row in (0.040, LL - 0.040):
    x = -HW + 0.012
    while x < HW - 0.012:
        dash(front_pt(s_row, x), Vector((1, 0, 0))); x += STEP
for xs in (-HW + 0.11, HW - 0.11):
    s_ = 0.040
    while s_ < LL - 0.040:
        p, p2 = front_pt(s_, xs), front_pt(s_ + 0.001, xs); dash(p, p2 - p); s_ += STEP
bmesh.ops.recalc_face_normals(sb, faces=sb.faces[:])
L.to_object("Respaldo_Costuras", sb, M_HILO, 10)

# ---------------------------------------------------------------- pernos de acero, tarugos y presillas de cuero
PIV = P2(0.17, 0.0)
for s, lado in ((-1, "I"), (1, "D")):
    py = post_y(PIV.y); x0 = s * W_OUT
    L.cyl_x(f"Perno_{lado}", min(x0, x0 + s * 0.004), max(x0, x0 + s * 0.004), py, PIV.y, 0.009, M_ACERO, 24, 0.001)
    L.sphere(f"Perno_Cabeza_{lado}", (x0 + s * 0.004, py, PIV.y), 0.0065, M_ACERO, (0.5, 1, 1), 16)
    zt = 0.470; yt = post_y(zt)
    L.cyl_x(f"Tarugo_{lado}", min(x0, x0 + s * 0.016), max(x0, x0 + s * 0.016), yt, zt, 0.007, M_NOGAL, 20, 0.0015)
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    R, NL = 0.026, 36; cz = zt - R + 0.003
    xa_, xb_ = x0 + s * 0.006, x0 + s * 0.016
    rings = [[bm.verts.new((xx, yt + rr * math.sin(2 * math.pi * k / NL) * 0.75, cz + rr * math.cos(2 * math.pi * k / NL)))
              for k in range(NL)] for (xx, rr) in ((xa_, R), (xb_, R), (xb_, R + 0.003), (xa_, R + 0.003))]
    for a in range(4):
        b_ = (a + 1) % 4
        for k in range(NL):
            k2 = (k + 1) % NL
            f = bm.faces.new((rings[a][k], rings[a][k2], rings[b_][k2], rings[b_][k]))
            for l in f.loops:
                l[uvl].uv = (l.vert.co.x / T_LEATHER, l.vert.co.z / T_LEATHER)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    L.to_object(f"Presilla_Cuero_{lado}", bm, M_CUERO, 60)

# ---------------------------------------------------------------- cierre
L.finish(expected_cm=(73.7, 71.1, 71.1))
L.previews()
L.export()
