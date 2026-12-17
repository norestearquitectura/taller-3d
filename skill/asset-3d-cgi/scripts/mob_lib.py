# mob_lib.py - libreria de NoresteArquitectura para modelar assets CGI (muebles, luminarias,
# decoracion, artefactos) en Blender 4.x y entregarlos para D5 Render y/o SketchUp con texturas PBR.
#
# Uso desde el script de cada asset (ver plantilla_asset.py):
#   import sys; sys.path.insert(0, r"<carpeta scripts de la skill>")
#   import mob_lib as L
#   L.setup("MOB-sillon-cuero-madera", ROOT)
#   ...modelar con L.member / L.cyl / L.sphere / L.lathe / L.rbox / L.extrude / L.grid_surface...
#   L.finish(); L.previews(); L.export()
# Linea de comando:  blender -b --python <asset>.py -- preview
#                    blender -b --python <asset>.py -- export d5,skp     (formatos: d5, skp, fbx, obj, glb)
#
# Convenciones: metros; X ancho, Y profundidad (frente en Y=0 hacia atras), Z altura.
# El origen final queda centrado en planta y apoyado en el piso (Z=0).
import bpy, bmesh, math, os, sys, shutil, re
import numpy as np
from mathutils import Vector, Matrix

C = {}  # contexto: name, root, tex, col, mode, formats


def setup(name, root, mode=None, formats=None):
    """Escena vacia, coleccion del asset y carpetas estandar."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scn = bpy.context.scene
    scn.unit_settings.system = "METRIC"
    col = bpy.data.collections.new(name)
    scn.collection.children.link(col)
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if mode is None:
        mode = args[0] if args else "preview"
    if formats is None:
        formats = args[1] if len(args) > 1 else "d5"
    if isinstance(formats, str):
        formats = {f.strip().lower() for f in formats.split(",") if f.strip()}
    C.update(name=name, root=root, tex=os.path.join(root, "texturas"), col=col, mode=mode, formats=formats)
    for d in ("texturas", "previews", "_scripts"):
        os.makedirs(os.path.join(root, d), exist_ok=True)
    return col


def slug(s):
    s = s.lower()
    for a, b in (("á", "a"), ("é", "e"), ("í", "i"), ("ó", "o"), ("ú", "u"), ("ñ", "n")):
        s = s.replace(a, b)
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")


# ------------------------------------------------------------------ texturas
def _load_rgba(path):
    im = bpy.data.images.load(path)
    w, h = im.size
    a = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)
    bpy.data.images.remove(im)
    return a


def _save(a, path, fmt, colorspace="sRGB"):
    h, w = a.shape[:2]
    if a.shape[2] == 3:
        a = np.concatenate([a, np.ones((h, w, 1), np.float32)], axis=2)
    out = bpy.data.images.new(os.path.basename(path), w, h)
    out.colorspace_settings.name = colorspace
    out.pixels = a.ravel()
    out.filepath_raw = path
    out.file_format = fmt
    out.save()
    bpy.data.images.remove(out)


def seamless(src, mat_name, crop=0.06, target=None, contrast=1.0):
    """Foto/IA -> <slug>_BaseColor.jpg sin costuras: recorta bordes (vineteado), lleva el color
    medio a `target` (sRGB 0-255, tomado de la foto del mueble) y espeja 2x2.
    Si el archivo ya existe lo reutiliza: borrarlo para regenerar."""
    dst = os.path.join(C["tex"], slug(mat_name) + "_BaseColor.jpg")
    if os.path.exists(dst):
        return dst
    a = _load_rgba(src)
    h, w = a.shape[:2]
    cx, cy = int(w * crop), int(h * crop)
    a = a[cy:h - cy, cx:w - cx].copy()
    if target is not None:
        mean = a[..., :3].reshape(-1, 3).mean(axis=0)
        tgt = np.array(target, dtype=np.float32) / 255.0
        a[..., :3] = np.clip((a[..., :3] - mean) * contrast + tgt, 0, 1)
    top = np.concatenate([a, a[:, ::-1]], axis=1)
    full = np.concatenate([top, top[::-1, :]], axis=0)
    _save(full, dst, "JPEG")
    return dst


def pbr_maps(base_path, rough=0.5, rough_var=0.15, height_strength=2.0, blur=1):
    """Deriva del BaseColor (que debe ser sin costuras) los mapas para render:
    <slug>_Normal.png (DirectX, para D5), <slug>_Normal_GL.png (OpenGL, Blender/glTF)
    y <slug>_Roughness.jpg. Usa diferencias periodicas para que sigan siendo sin costuras."""
    stem = base_path.rsplit("_BaseColor", 1)[0]
    n_dx, n_gl, r_p = stem + "_Normal.png", stem + "_Normal_GL.png", stem + "_Roughness.jpg"
    if all(os.path.exists(p) for p in (n_dx, n_gl, r_p)):
        return n_dx, n_gl, r_p
    a = _load_rgba(base_path)[..., :3]
    lum = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    for _ in range(blur):  # suavizado periodico 3x3
        lum = sum(np.roll(np.roll(lum, i, 0), j, 1) for i in (-1, 0, 1) for j in (-1, 0, 1)) / 9.0
    lo, hi = np.percentile(lum, 2), np.percentile(lum, 98)
    hgt = np.clip((lum - lo) / max(hi - lo, 1e-4), 0, 1)
    dx = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) * 0.5 * height_strength
    dy = (np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)) * 0.5 * height_strength
    nz = 1.0 / np.sqrt(dx * dx + dy * dy + 1)
    nx, ny = -dx * nz, -dy * nz  # filas de Blender van de abajo hacia arriba -> ny es +V (OpenGL)
    gl = np.stack([nx * 0.5 + 0.5, ny * 0.5 + 0.5, nz * 0.5 + 0.5], axis=2)
    dxn = gl.copy(); dxn[..., 1] = 1.0 - dxn[..., 1]  # DirectX = verde invertido
    _save(gl, n_gl, "PNG", "Non-Color")
    _save(dxn, n_dx, "PNG", "Non-Color")
    r = np.clip(rough + (0.5 - hgt) * 2 * rough_var, 0.02, 1.0)  # zonas oscuras (poros, veta) mas asperas
    _save(np.stack([r, r, r], axis=2), r_p, "JPEG", "Non-Color")
    return n_dx, n_gl, r_p


MATS = {}  # nombre -> dict(info para LEEME_D5 y export)


def material(name, base=None, color=(0.5, 0.5, 0.5), rough=0.5, metal=0.0, normal=0.4,
             rough_var=0.15, tile_m=None):
    """Material PBR simple (D5 no lee nodos complejos): Image->BaseColor, Image->Roughness,
    Image->NormalMap->Normal. `base` es un *_BaseColor.jpg de seamless(); si es None, color liso.
    `tile_m` = medida real del tile en metros (solo informativo para el LEEME)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    info = dict(name=name, base=base, rough=rough, metal=metal, normal=normal, color=color, tile=tile_m)
    if base:
        n_dx, n_gl, r_p = pbr_maps(base, rough, rough_var)
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(base, check_existing=True)
        nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
        tr = nt.nodes.new("ShaderNodeTexImage"); tr.image = bpy.data.images.load(r_p, check_existing=True)
        tr.image.colorspace_settings.name = "Non-Color"
        nt.links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])
        tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = bpy.data.images.load(n_gl, check_existing=True)
        tn.image.colorspace_settings.name = "Non-Color"; tn.name = "MOB_NORMAL"
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = normal
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
        info.update(normal_dx=n_dx, normal_gl=n_gl, rough_map=r_p)
    else:
        bsdf.inputs["Base Color"].default_value = (*color, 1)
    m.diffuse_color = (*color, 1)
    MATS[name] = info
    return m


# ------------------------------------------------------------------ geometria
def to_object(name, bm, mat, smooth_angle=35):
    me = bpy.data.meshes.new(name)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    if hasattr(me, "use_auto_smooth"):  # Blender 4.0
        me.use_auto_smooth = True
        me.auto_smooth_angle = math.radians(smooth_angle)
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    C["col"].objects.link(ob)
    if not hasattr(me, "use_auto_smooth"):  # Blender 4.1+
        try:
            bpy.context.view_layer.objects.active = ob
            ob.select_set(True)
            bpy.ops.object.shade_smooth_by_angle(angle=math.radians(smooth_angle))
            ob.select_set(False)
        except Exception:
            pass
    return ob


def fill_cut(bm, co, no, keep_positive):
    """Corta con un plano y tapa el agujero (cortes contra piso o en una altura)."""
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no,
                           clear_inner=keep_positive, clear_outer=not keep_positive)
    edges = [e for e in bm.edges if e.is_boundary]
    if edges:
        bmesh.ops.holes_fill(bm, edges=edges, sides=0)


_seed = [0.0]


def member(name, p0, p1, a, b, up, mat, tile=0.45, bevel=0.003, ext0=0.0, ext1=0.0,
           floor=False, top_z=None):
    """Pieza escuadrada (madera/metal) de p0 a p1, seccion a x b, cantos redondeados,
    veta a lo largo de la pieza (UV en metros/tile). floor=True la corta plana en Z=0;
    top_z la corta horizontal arriba. up orienta el lado b."""
    p0, p1, up = Vector(p0), Vector(p1), Vector(up)
    ax = (p1 - p0).normalized()
    Lg = (p1 - p0).length + ext0 + ext1
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector(((v.co.x + 0.5) * Lg, v.co.y * a, v.co.z * b))
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=3, profile=0.5,
                        affect="EDGES", clamp_overlap=True)
    uvl = bm.loops.layers.uv.new("UVMap")
    _seed[0] += 0.173
    off = _seed[0]  # desfasa la veta entre piezas para que no se repita
    for f in bm.faces:
        n = f.normal
        for l in f.loops:
            c = l.vert.co
            if abs(n.x) > 0.8:
                l[uvl].uv = (c.y / tile + off, c.z / tile)
            elif abs(n.z) >= abs(n.y):
                l[uvl].uv = (c.y / tile + off, c.x / tile)
            else:
                l[uvl].uv = (c.z / tile + off + 0.37, c.x / tile)
    z = (up - ax * up.dot(ax)).normalized()
    y = z.cross(ax)
    s = p0 - ax * ext0
    M = Matrix(((ax.x, y.x, z.x, s.x), (ax.y, y.y, z.y, s.y), (ax.z, y.z, z.z, s.z), (0, 0, 0, 1)))
    bm.transform(M)
    if floor:
        fill_cut(bm, (0, 0, 0), (0, 0, 1), True)
    if top_z is not None:
        fill_cut(bm, (0, 0, top_z), (0, 0, 1), False)
    for f in bm.faces:  # tapas nuevas: proyeccion en planta
        if abs(f.normal.z) > 0.99 and len(f.verts) > 6:
            for l in f.loops:
                l[uvl].uv = (l.vert.co.x / tile, l.vert.co.y / tile)
    return to_object(name, bm, mat)


def cyl(name, p0, p1, r, mat, tile=0.45, n=32, cap_bevel=0.0015, smooth=50):
    """Cilindro de p0 a p1 (varillas, tarugos, patas torneadas rectas, caños) con tapas biseladas."""
    p0, p1 = Vector(p0), Vector(p1)
    ax = (p1 - p0).normalized(); Lg = (p1 - p0).length
    t1 = ax.orthogonal().normalized(); t2 = ax.cross(t1)
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    ds = [0, cap_bevel, Lg - cap_bevel, Lg]; rs = [r - cap_bevel, r, r, r - cap_bevel]
    rings = []
    for d, ri in zip(ds, rs):
        rings.append([bm.verts.new(p0 + ax * d + (t1 * math.cos(2 * math.pi * i / n) + t2 * math.sin(2 * math.pi * i / n)) * ri)
                      for i in range(n)])
    for k in range(3):
        for i in range(n):
            j = (i + 1) % n
            f = bm.faces.new((rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]))
            for l, (ii, kk) in zip(f.loops, ((i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1))):
                l[uvl].uv = (ii * 2 * math.pi * r / n / tile, ds[kk] / tile)
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[3])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return to_object(name, bm, mat, smooth)


def cyl_x(name, x0, x1, y, z, r, mat, n=32, cap_bevel=0.0015, tile=0.45):
    return cyl(name, (x0, y, z), (x1, y, z), r, mat, tile, n, cap_bevel)


def sphere(name, c, r, mat, scale=(1, 1, 1), seg=24):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r, calc_uvs=True)
    for v in bm.verts:
        v.co = Vector((v.co.x * scale[0] + c[0], v.co.y * scale[1] + c[1], v.co.z * scale[2] + c[2]))
    return to_object(name, bm, mat, 80)


def apply_mods(ob):
    bpy.context.view_layer.objects.active = ob
    for o in bpy.context.selected_objects:
        o.select_set(False)
    ob.select_set(True)
    for m in list(ob.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)
    ob.select_set(False)


def solidify(ob, t, offset=-1, bevel=0.0):
    """Espesor a una superficie (cascos, chapas, cuero) y bisel opcional; aplica."""
    md = ob.modifiers.new("solid", "SOLIDIFY"); md.thickness = t; md.offset = offset; md.use_even_offset = True
    if bevel:
        mb = ob.modifiers.new("bevel", "BEVEL"); mb.width = bevel; mb.segments = 3
        mb.limit_method = "ANGLE"; mb.angle_limit = math.radians(50)
    apply_mods(ob)
    return ob


def subsurf(ob, levels=2):
    md = ob.modifiers.new("sub", "SUBSURF"); md.levels = levels; md.render_levels = levels
    apply_mods(ob)
    return ob


def grid_surface(name, nx, ny, fn, mat, tile=0.4, smooth=60):
    """Superficie (u,v en 0..1) -> fn(u,v) = (x,y,z). Para cuero, tapizados, asientos curvos.
    UV en metros reales a lo largo de u y v."""
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    P = [[Vector(fn(i / nx, j / ny)) for i in range(nx + 1)] for j in range(ny + 1)]
    su = [[0.0] * (nx + 1) for _ in range(ny + 1)]; sv = [[0.0] * (nx + 1) for _ in range(ny + 1)]
    for j in range(ny + 1):
        for i in range(1, nx + 1):
            su[j][i] = su[j][i - 1] + (P[j][i] - P[j][i - 1]).length
    for i in range(nx + 1):
        for j in range(1, ny + 1):
            sv[j][i] = sv[j - 1][i] + (P[j][i] - P[j - 1][i]).length
    V = [[bm.verts.new(P[j][i]) for i in range(nx + 1)] for j in range(ny + 1)]
    for j in range(ny):
        for i in range(nx):
            f = bm.faces.new((V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]))
            for l, (ii, jj) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                l[uvl].uv = (su[jj][ii] / tile, sv[jj][ii] / tile)
    return to_object(name, bm, mat, smooth)


# ------------------------------------------------------------------ cierre
def finish(expected_cm=None):
    """Centra en planta, apoya en el piso y reporta medidas. expected_cm=(W,D,H) para comparar."""
    objs = list(C["col"].objects)
    mn = Vector((1e9, 1e9, 1e9)); mx = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        for v in o.data.vertices:
            c = o.matrix_world @ v.co
            mn = Vector(map(min, mn, c)); mx = Vector(map(max, mx, c))
    shift = Vector((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z))
    for o in objs:
        o.data.transform(Matrix.Translation(shift))
    size = [round(v * 100, 1) for v in (mx - mn)]
    faces = sum(len(o.data.polygons) for o in objs)
    msg = f"RESULT size_cm {size} faces {faces} objects {len(objs)}"
    if expected_cm:
        msg += " delta_cm " + str([round(s - e, 1) for s, e in zip(size, expected_cm)])
    print(msg)
    C["size_cm"] = size; C["shift"] = shift
    return size


def previews(views=(("34", -38, 16), ("frente", 0, 6), ("lado", 90, 4), ("atras", 165, 14)), res=(1100, 1400)):
    """Guarda el .blend y renderiza vistas Eevee en previews/ para comparar con la foto."""
    scn = bpy.context.scene
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(C["root"], C["name"] + ".blend"))
    if C["mode"] not in ("preview", "export"):
        return
    H = C.get("size_cm", [70, 70, 70])[2] / 100
    scn.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in scn.render.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
    try:
        scn.eevee.use_gtao = True; scn.eevee.use_soft_shadows = True
    except Exception:
        pass
    vts = [i.identifier for i in scn.view_settings.bl_rna.properties["view_transform"].enum_items]
    scn.view_settings.view_transform = "AgX" if "AgX" in vts else "Filmic"
    scn.render.resolution_x, scn.render.resolution_y = res
    w = bpy.data.worlds.new("w"); scn.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.85, 0.85, 0.85, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.45
    tmp = []
    bpy.ops.mesh.primitive_plane_add(size=20); fl = bpy.context.active_object; tmp.append(fl)
    fl.data.materials.append(material("_piso", None, (0.55, 0.55, 0.55), rough=0.8))
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 3.0, 5), rotation=(math.radians(90), 0, 0))
    wl = bpy.context.active_object; tmp.append(wl)
    wl.data.materials.append(material("_pared", None, (0.9, 0.9, 0.88), rough=0.9))
    sun = bpy.data.objects.new("_sol", bpy.data.lights.new("_sol", "SUN")); scn.collection.objects.link(sun); tmp.append(sun)
    sun.data.energy = 1.8; sun.data.angle = math.radians(8); sun.rotation_euler = (math.radians(45), 0, math.radians(-40))
    ar = bpy.data.objects.new("_area", bpy.data.lights.new("_area", "AREA")); scn.collection.objects.link(ar); tmp.append(ar)
    ar.data.energy = 150; ar.data.size = 3; ar.location = (-2, -2.5, 2.5)
    ar.rotation_euler = (Vector((0, 0, 0.3)) - ar.location).to_track_quat("-Z", "Y").to_euler()
    cam = bpy.data.objects.new("_cam", bpy.data.cameras.new("_cam")); scn.collection.objects.link(cam); tmp.append(cam)
    scn.camera = cam; cam.data.lens = 60
    span = max(C.get("size_cm", [70, 70, 70])) / 100
    dist = 1.0 + 2.6 * span
    tgt = Vector((0, 0, H * 0.46))
    for tag, az, el in views:
        a, e = math.radians(az), math.radians(el)
        cam.location = tgt + Vector((dist * math.cos(e) * math.sin(a), -dist * math.cos(e) * math.cos(a), dist * math.sin(e)))
        cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
        scn.render.filepath = os.path.join(C["root"], "previews", f"preview_{tag}.png")
        bpy.ops.render.render(write_still=True)
    for o in tmp:
        bpy.data.objects.remove(o, do_unlink=True)
    for n in ("_piso", "_pared"):
        MATS.pop(n, None)
    print("RESULT previews", os.path.join(C["root"], "previews"))


def _select_col():
    for o in bpy.context.selected_objects:
        o.select_set(False)
    objs = list(C["col"].objects)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    return objs


def dump_tris(objs, out):
    """Triangulos en pulgadas + UV por objeto y material -> lo lee tris_a_skp.rb en SketchUp.
    (El importador DAE de SketchUp 2022 se cuelga con mallas de este tamaño.)"""
    dg = bpy.context.evaluated_depsgraph_get()
    M2IN = 1 / 0.0254
    with open(out, "w", encoding="utf-8") as f:
        for m in bpy.data.materials:
            if not m.use_nodes or m.name.startswith("_"):
                continue
            bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if not bsdf:
                continue
            img = ""
            lk = bsdf.inputs["Base Color"].links
            if lk and lk[0].from_node.type == "TEX_IMAGE":
                img = bpy.path.abspath(lk[0].from_node.image.filepath)
            c = m.diffuse_color
            rgb = [int(round(max(0, min(1, v)) ** (1 / 2.2) * 255)) for v in c[:3]]
            f.write("M\t%s\t%d %d %d\t%s\n" % (m.name, rgb[0], rgb[1], rgb[2], img))
        for ob in objs:
            if ob.type != "MESH":
                continue
            ev = ob.evaluated_get(dg)
            me = ev.to_mesh(); me.calc_loop_triangles()
            uv = me.uv_layers.active.data if me.uv_layers.active else None
            mw = ob.matrix_world
            f.write("O\t%s\n" % ob.name)
            cur = None
            for t in me.loop_triangles:
                mat = ob.material_slots[t.material_index].material.name if ob.material_slots else ""
                if mat != cur:
                    f.write("S\t%s\n" % mat); cur = mat
                vals = []
                for li, vi in zip(t.loops, t.vertices):
                    p = mw @ me.vertices[vi].co
                    u, v = (uv[li].uv if uv else (0.0, 0.0))
                    vals += ["%.4f" % (p.x * M2IN), "%.4f" % (p.y * M2IN), "%.4f" % (p.z * M2IN), "%.5f" % u, "%.5f" % v]
                f.write("T " + " ".join(vals) + "\n")
            ev.to_mesh_clear()


# ------------------------------------------------------------------ constructores genericos extra
def lathe(name, profile, mat, n=48, tile=0.3, smooth=60, cap_top=True, cap_bottom=True):
    """Solido de revolucion alrededor del eje Z (jarrones, lamparas, pies torneados, cuencos, macetas).
    profile = [(r, z), ...] de abajo hacia arriba, en metros."""
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    arc = [0.0]
    for i in range(1, len(profile)):
        arc.append(arc[-1] + math.dist(profile[i], profile[i - 1]))
    rmax = max(r for r, _ in profile) or 0.01
    rings = [[bm.verts.new((r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), z)) for k in range(n)]
             for r, z in profile]
    for j in range(len(rings) - 1):
        for k in range(n):
            k2 = (k + 1) % n
            f = bm.faces.new((rings[j][k], rings[j][k2], rings[j + 1][k2], rings[j + 1][k]))
            for l, (kk, jj) in zip(f.loops, ((k, j), (k + 1, j), (k + 1, j + 1), (k, j + 1))):
                l[uvl].uv = (2 * math.pi * rmax * kk / n / tile, arc[jj] / tile)
    if cap_bottom and profile[0][0] > 1e-5:
        bm.faces.new(list(reversed(rings[0])))
    if cap_top and profile[-1][0] > 1e-5:
        bm.faces.new(rings[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.normal_update()
    for f in bm.faces:  # caras horizontales (tapas, discos): proyeccion en planta, veta recta
        if abs(f.normal.z) > 0.9:
            for l in f.loops:
                l[uvl].uv = (l.vert.co.x / tile, l.vert.co.y / tile)
    return to_object(name, bm, mat, smooth)


def rbox(name, center, size, mat, bevel=0.004, tile=0.45, grain="x", segments=3):
    """Caja con cantos redondeados (tapas, estantes, cajones, zocalos, mesadas, bases).
    center=(x,y,z) del centro, size=(sx,sy,sz). grain = eje de la veta ('x','y','z')."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0] + center[0], v.co.y * size[1] + center[1], v.co.z * size[2] + center[2]))
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=segments, profile=0.5,
                        affect="EDGES", clamp_overlap=True)
    uvl = bm.loops.layers.uv.new("UVMap")
    g = "xyz".index(grain)
    _seed[0] += 0.173
    for f in bm.faces:
        n = f.normal
        ni = max(range(3), key=lambda i: abs(n[i]))  # eje de proyeccion
        others = [i for i in range(3) if i != ni]
        u_ax = g if g in others else others[0]       # la veta corre a lo largo de U
        v_ax = [i for i in others if i != u_ax][0]
        for l in f.loops:
            co = l.vert.co
            l[uvl].uv = (co[u_ax] / tile + _seed[0], co[v_ax] / tile)
    return to_object(name, bm, mat, 40)


def extrude(name, outline, z0, z1, mat, bevel=0.003, tile=0.45):
    """Perfil en planta (lista de (x,y) en sentido antihorario) extruido de z0 a z1:
    tapas de mesa con forma, respaldos recortados, placas, espejos, bases organicas."""
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, z0)) for x, y in outline]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)]:
        v.co.z = z1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=3, profile=0.5, affect="EDGES", clamp_overlap=True)
    uvl = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        n = f.normal
        for l in f.loops:
            co = l.vert.co
            if abs(n.z) > 0.7:
                l[uvl].uv = (co.x / tile, co.y / tile)
            elif abs(n.x) > abs(n.y):
                l[uvl].uv = (co.y / tile, co.z / tile)
            else:
                l[uvl].uv = (co.x / tile, co.z / tile)
    return to_object(name, bm, mat, 40)


def tubes(name, paths, r, mat, n=10, closed=None, tile=0.3, caps=True, smooth=70):
    """Varillas y caños curvos en UN solo objeto: barandas de alambre, jaulas, estructuras tubulares,
    patas de caño. paths = lista de polilineas [(x,y,z), ...]; closed = lista de bool (aros)."""
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    closed = closed or [False] * len(paths)
    for path, cl in zip(paths, closed):
        P = [Vector(p) for p in path]
        if len(P) < 2:
            continue
        m = len(P)
        tang = []
        for i in range(m):
            if cl:
                t = P[(i + 1) % m] - P[i - 1]
            else:
                t = P[min(i + 1, m - 1)] - P[max(i - 1, 0)]
            tang.append(t.normalized())
        nrm = tang[0].orthogonal().normalized()
        rings, s, acc = [], [], 0.0
        for i in range(m):  # transporte paralelo del marco
            if i:
                acc += (P[i] - P[i - 1]).length
                nrm = (nrm - tang[i] * nrm.dot(tang[i])).normalized()
            b = tang[i].cross(nrm)
            rings.append([bm.verts.new(P[i] + (nrm * math.cos(2 * math.pi * k / n) + b * math.sin(2 * math.pi * k / n)) * r)
                          for k in range(n)])
            s.append(acc)
        segs = m if cl else m - 1
        for i in range(segs):
            j = (i + 1) % m
            sj = s[j] if j else acc + (P[0] - P[-1]).length
            for k in range(n):
                k2 = (k + 1) % n
                f = bm.faces.new((rings[i][k], rings[i][k2], rings[j][k2], rings[j][k]))
                for l, (kk, ss) in zip(f.loops, ((k, s[i]), (k + 1, s[i]), (k + 1, sj), (k, sj))):
                    l[uvl].uv = (2 * math.pi * r * kk / n / tile, ss / tile)
        if caps and not cl:
            bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return to_object(name, bm, mat, smooth)


def cushion(name, center, size, mat, radius=0.04, crown=0.012, belly=0.008, tile=0.3, cuts=8, sub=2):
    """Almohadon / tapizado: caja redondeada blanda (radio de canto `radius`), con abombado arriba
    (`crown`) y panza en los laterales (`belly`); UV en metros reales. center = centro de la caja."""
    hx, hy, hz = size[0] / 2, size[1] / 2, size[2] / 2
    rr = min(radius, hx, hy, hz) * 0.999
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    uvl = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:  # UV en el cubo antes de deformar, escalado a metros
        n = f.normal
        for l in f.loops:
            c = l.vert.co
            if abs(n.z) > 0.5:
                l[uvl].uv = (c.x * size[0] / tile, c.y * size[1] / tile)
            elif abs(n.x) > 0.5:
                l[uvl].uv = (c.y * size[1] / tile, c.z * size[2] / tile)
            else:
                l[uvl].uv = (c.x * size[0] / tile, c.z * size[2] / tile)
    inner = Vector((hx - rr, hy - rr, hz - rr))
    for v in bm.verts:
        p = Vector((v.co.x * 2 * hx, v.co.y * 2 * hy, v.co.z * 2 * hz))
        q = Vector((max(-inner.x, min(inner.x, p.x)), max(-inner.y, min(inner.y, p.y)), max(-inner.z, min(inner.z, p.z))))
        d = p - q
        if d.length > 1e-9:
            p = q + d.normalized() * rr
        ux, uy = min(1, abs(p.x) / hx), min(1, abs(p.y) / hy)
        bump = (1 - ux ** 2) * (1 - uy ** 2)
        if p.z > 0:
            p.z += crown * bump * (p.z / hz)
        else:
            p.z += crown * 0.3 * bump * (p.z / hz)
        side = (1 - (p.z / hz) ** 2)  # panza lateral maxima a media altura
        p.x += belly * side * (p.x / hx) * (1 - uy ** 4)
        p.y += belly * side * (p.y / hy) * (1 - ux ** 4)
        v.co = p + Vector(center)
    ob = to_object(name, bm, mat, 80)
    return subsurf(ob, sub) if sub else ob


# ------------------------------------------------------------------ entrega
def _hex(color):
    return "#%02X%02X%02X" % tuple(int(round(max(0, min(1, v)) ** (1 / 2.2) * 255)) for v in color)




# Programa -> formato. Cada formato produce UN archivo autocontenido en <asset>/entrega/.
FORMATOS = {
    "d5":  ("D5 Render", "{n}_D5.fbx"),          # FBX con texturas embebidas, normal DirectX
    "skp": ("SketchUp", "{n}.skp"),               # lo arma tris_a_skp.rb (texturas dentro del .skp)
    "fbx": ("Rhino / 3ds Max / Blender / Cinema 4D", "{n}.fbx"),  # FBX embebido, normal OpenGL
    "obj": ("OBJ (cualquier programa)", "{n}.obj"),              # obj suelto + mtl + texturas al lado (se arrastra directo)
    "glb": ("Web / visores glTF", "{n}.glb"),     # glTF binario, todo adentro
}
ALIAS = {"sketchup": "skp", "su": "skp", "d5render": "d5", "rhino": "fbx", "3dsmax": "fbx", "max": "fbx",
         "blender": "fbx", "cinema": "fbx", "c4d": "fbx", "gltf": "glb", "web": "glb"}


def _norm_formats(fm):
    out = set()
    for f in fm:
        f = f.strip().lower().replace(" ", "")
        f = ALIAS.get(f, f)
        if f not in FORMATOS:
            raise ValueError(f"Formato desconocido: {f}. Usar: {', '.join(FORMATOS)}")
        out.add(f)
    return out


def _swap_normals(dx):
    for mt in bpy.data.materials:
        info = MATS.get(mt.name); tn = mt.node_tree.nodes.get("MOB_NORMAL") if mt.use_nodes else None
        if info and tn and info.get("normal_gl"):
            tn.image = bpy.data.images.load(info["normal_dx" if dx else "normal_gl"], check_existing=True)
            tn.image.colorspace_settings.name = "Non-Color"


def _fbx(path):
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, path_mode="COPY", embed_textures=True,
                             apply_unit_scale=True, mesh_smooth_type="FACE", use_mesh_modifiers=True,
                             axis_forward="Y", axis_up="Z")  # Z arriba: Rhino/SketchUp/D5 sin rotar


def _obj_zip(path, name):
    import tempfile, zipfile
    tmp = tempfile.mkdtemp(prefix="mob_obj_")
    obj = os.path.join(tmp, name + ".obj")
    bpy.ops.wm.obj_export(filepath=obj, export_selected_objects=True, export_materials=True,
                          path_mode="COPY", export_uv=True, export_normals=True,
                              forward_axis="Y", up_axis="Z")  # Z arriba
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for f in os.listdir(tmp):
            z.write(os.path.join(tmp, f), f)
    shutil.rmtree(tmp, ignore_errors=True)


def export(formats=None):
    """Entrega: UN archivo por programa pedido en <asset>/entrega/ (ver FORMATOS), listo para
    arrastrar al programa, + entrega/manifest.json que usa scripts/entregas.py para mandar las
    tarjetas de descarga. LEEME.txt (medidas + tabla de materiales) queda en la raiz del asset."""
    if C["mode"] != "export":
        return
    import json, datetime
    fm = _norm_formats(formats if formats else C.get("formats", {"d5"}))
    root, name = C["root"], C["name"]
    out = os.path.join(root, "entrega")
    if os.path.isdir(out):  # una entrega limpia por corrida
        for f in os.listdir(out):
            fp = os.path.join(out, f)
            if os.path.isdir(fp):
                shutil.rmtree(fp, ignore_errors=True)  # restos del layout viejo (entrega/texturas)
            elif not f.endswith(".skp"):
                os.remove(fp)
    os.makedirs(out, exist_ok=True)
    objs = _select_col()
    files = {k: os.path.join(out, FORMATOS[k][1].format(n=name)) for k in fm}
    _swap_normals(False)                        # OpenGL: glb, fbx generico, obj
    if "glb" in fm:
        bpy.ops.export_scene.gltf(filepath=files["glb"], export_format="GLB", use_selection=True)
    if "fbx" in fm:
        _fbx(files["fbx"])
    if "obj" in fm:
        bpy.ops.wm.obj_export(filepath=files["obj"], export_selected_objects=True, export_materials=True,
                              path_mode="COPY", export_uv=True, export_normals=True,
                              forward_axis="Y", up_axis="Z")  # Z arriba
    if "d5" in fm:                              # D5 espera normales DirectX
        _swap_normals(True); _fbx(files["d5"]); _swap_normals(False)
    # visor 360 de la app Taller 3D (no es entregable): GLB liviano en previews/
    try:
        os.makedirs(os.path.join(root, "previews"), exist_ok=True)
        bpy.ops.export_scene.gltf(filepath=os.path.join(root, "previews", name + "_visor.glb"),
                                  export_format="GLB", use_selection=True, export_image_format="JPEG")
    except Exception as e:
        print("WARN visor glb:", e)
    if "skp" in fm:
        sd = os.path.join(root, "_scripts")
        tris = os.path.join(sd, name + "_tris.txt")
        dump_tris(objs, tris)
        cfg = os.path.join(sd, "mob_cfg.txt")
        with open(cfg, "w", encoding="utf-8") as f:
            f.write(f"MOB_TRIS={tris}\nMOB_SKP={files['skp']}\nMOB_NAME={name}\n"
                    f"MOB_LOG={os.path.join(sd, 'skp_log.txt')}\n")
        print("RESULT skp_cfg", cfg.replace("\\", "/"))
    # LEEME (raiz del asset): medidas, archivos y materiales para ajustar en el programa
    rows = []
    for mt in bpy.data.materials:
        info = MATS.get(mt.name)
        if not info or mt.name.startswith("_"):
            continue
        rows.append(f"{mt.name} | {'textura' if info.get('base') else _hex(info['color'])} | "
                    f"{info['rough']} | {info['metal']} | {info['normal'] if info.get('base') else '-'} | "
                    f"{str(info['tile']) + ' m' if info.get('tile') else '-'}")
    lines = [name, f"Medidas (cm, ancho x prof x alto): {C.get('size_cm')}",
             "Origen: centro en planta, apoyado en el piso. Unidades reales.", "", "Archivos (entrega/):"]
    lines += [f"  {FORMATOS[k][0]}: {os.path.basename(files[k])}" for k in sorted(fm)]
    lines += ["", "Material | color | rugosidad | metal | fuerza normal | tile real"] + rows
    lines += ["", "Mapas sueltos (BaseColor / Normal DirectX y _GL / Roughness) en texturas/ por si hay que reasignarlos."]
    with open(os.path.join(root, "LEEME.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    man = {"asset": name, "medidas_cm": C.get("size_cm"), "creado": datetime.datetime.now().isoformat(timespec="seconds"),
           "archivos": [{"formato": k, "programa": FORMATOS[k][0], "archivo": files[k],
                         "estado": "pendiente" if k == "skp" else "listo", "entregado": False} for k in sorted(fm)]}
    with open(os.path.join(out, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    print("RESULT exported", out, sorted(fm))


export_d5 = export  # compatibilidad