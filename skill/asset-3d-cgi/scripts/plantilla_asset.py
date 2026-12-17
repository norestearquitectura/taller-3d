# PLANTILLA - asset CGI (mueble, luminaria, objeto de decoracion, artefacto).
# Copiar a <asset>/_scripts/<asset>_blender.py y reemplazar la seccion PIEZAS.
#   blender -b --python <asset>_blender.py -- preview            (iterar contra la referencia)
#   blender -b --python <asset>_blender.py -- export d5,skp  (formatos: d5, skp, fbx, obj, glb; solo los pedidos)
# Metros. X ancho (centrado), Y profundidad (frente en Y=0 hacia atras), Z altura (piso = 0).
import sys, os, math
sys.path.insert(0, os.path.expanduser(r"~\.claude\skills\asset-3d-cgi\scripts"))
import bmesh
from mathutils import Vector
import mob_lib as L

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = os.path.basename(ROOT)               # la carpeta ya se llama MOB-/AST-<tipo>-<descriptor>
EXPECTED_CM = (45.0, 45.0, 60.0)            # ancho, profundidad, alto (pedidos o estimados)
L.setup(NAME, ROOT)
TEX = L.C["tex"]

# ---- MATERIALES: textura IA en texturas/<x>_color.jpg -> sin costuras, color medio de la referencia
T_WOOD = 0.45                               # tamaño real de un tile (m)
M_MADERA = L.material("Madera roble",
                      L.seamless(os.path.join(TEX, "madera_color.jpg"), "Madera roble", 0.04, (150, 110, 75)),
                      (0.45, 0.32, 0.20), rough=0.45, normal=0.35, tile_m=T_WOOD)
M_METAL = L.material("Metal negro", None, (0.04, 0.04, 0.04), rough=0.35, metal=1.0)

# ---- PIEZAS (ejemplo: mesa auxiliar con pie torneado y tapa redonda; reemplazar)
R_TOP, H = 0.225, 0.60
L.lathe("Tapa", [(0, H - 0.025), (R_TOP - 0.004, H - 0.025), (R_TOP, H - 0.021), (R_TOP, H - 0.004),
                 (R_TOP - 0.004, H), (0, H)], M_MADERA, n=64, tile=T_WOOD)
L.lathe("Pie", [(0.018, 0.03), (0.022, 0.20), (0.016, 0.40), (0.020, H - 0.025)], M_MADERA, tile=T_WOOD)
L.lathe("Base", [(0.0, 0.0), (0.16, 0.0), (0.16, 0.012), (0.03, 0.03), (0.0, 0.03)], M_METAL, n=64)
# Otros constructores:
# L.member("Pata", p0, p1, a, b, up, M, tile, bevel=0.003, floor=True)   pieza escuadrada con veta
# L.rbox("Estante", center, (sx, sy, sz), M, bevel=0.003, grain="x")      caja con cantos redondeados
# L.extrude("Tapa", [(x, y), ...], z0, z1, M)                             perfil en planta extruido
# L.cyl("Varilla", p0, p1, r, M) / L.sphere("Perilla", c, r, M, scale)
# s = L.grid_surface("Cuero", nu, nv, lambda u, v: (x, y, z), M, tile); L.solidify(s, 0.003)
# tapizados: cubo subdividido deformado + L.subsurf  (ver references/ejemplo_sillon.py)

# ---- CIERRE
L.finish(expected_cm=EXPECTED_CM)
L.previews()
L.export()
