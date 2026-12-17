"""entregas.py - entrega de assets 3D (NoresteArquitectura). Python 3, sin dependencias.

Lee los entrega/manifest.json que escribe mob_lib.export() y lista los archivos listos para
mandar como tarjeta de descarga (SendUserFile, app de escritorio de Claude).

  python entregas.py pendientes [carpeta ...]   -> JSON: archivos listos sin entregar + tabla
  python entregas.py marcar <archivo> [...]      -> los marca como entregados
  python entregas.py estado [carpeta ...]        -> tabla de todo (listo / pendiente / entregado)

Carpetas por defecto: las bibliotecas Mobiliario y Assets del estudio (busca */entrega/manifest.json).
"""
import json, os, sys, glob

CFG = os.path.expanduser(r"~\.claude\asset-3d-cgi.json")  # lo escribe la app Taller 3D (boton "Elegir ubicacion")


def biblioteca():
    """Carpeta raiz donde van Mobiliario\\ y Assets\\ (config compartida con la app Taller 3D)."""
    try:
        with open(CFG, encoding="utf-8-sig") as f:
            return json.load(f)["biblioteca"]
    except Exception:
        return os.path.expanduser(r"~\Documents\Taller 3D")


BIBLIOTECAS = [os.path.join(biblioteca(), s) for s in ("Mobiliario", "Assets")]


def manifests(carpetas):
    out = []
    for c in carpetas or BIBLIOTECAS:
        if os.path.isfile(os.path.join(c, "entrega", "manifest.json")):
            out.append(os.path.join(c, "entrega", "manifest.json"))
        out += glob.glob(os.path.join(c, "*", "entrega", "manifest.json"))
    return sorted(set(out))


def cargar(p):
    with open(p, encoding="utf-8-sig") as f:  # tolera BOM (PowerShell / editores de Windows)
        return json.load(f)


def mb(p):
    return round(os.path.getsize(p) / 1048576, 1) if os.path.exists(p) else None


def filas(carpetas, solo_pendientes):
    res = []
    for p in manifests(carpetas):
        m = cargar(p)
        for a in m["archivos"]:
            existe = os.path.exists(a["archivo"])
            estado = "entregado" if a.get("entregado") else (a["estado"] if existe else "falta archivo")
            if solo_pendientes and estado != "listo":
                continue
            res.append({"asset": m["asset"], "programa": a["programa"], "archivo": a["archivo"],
                        "mb": mb(a["archivo"]), "medidas_cm": m.get("medidas_cm"), "estado": estado})
    return res


def tabla(rs):
    t = ["| Asset | Programa | Archivo | MB | Medidas (cm) | Estado |", "|---|---|---|---|---|---|"]
    for r in rs:
        t.append(f"| {r['asset']} | {r['programa']} | {os.path.basename(r['archivo'])} | {r['mb']} | "
                 f"{' × '.join(str(v) for v in (r['medidas_cm'] or []))} | {r['estado']} |")
    return "\n".join(t)


def marcar(archivos):
    obj = {os.path.normcase(os.path.abspath(a)) for a in archivos}
    n = 0
    for p in manifests([]) + [os.path.join(os.path.dirname(a), "manifest.json") for a in archivos]:
        if not os.path.exists(p):
            continue
        m = cargar(p); cambio = False
        for a in m["archivos"]:
            if os.path.normcase(os.path.abspath(a["archivo"])) in obj and not a.get("entregado"):
                a["entregado"] = True; cambio = True; n += 1
        if cambio:
            with open(p, "w", encoding="utf-8") as f:
                json.dump(m, f, ensure_ascii=False, indent=2)
    print(json.dumps({"marcados": n}))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "pendientes"
    args = sys.argv[2:]
    if cmd == "raiz":
        print(biblioteca())
    elif cmd == "marcar":
        marcar(args)
    else:
        rs = filas(args, cmd == "pendientes")
        print(json.dumps({"archivos": [r["archivo"] for r in rs], "tabla": tabla(rs)}, ensure_ascii=False, indent=1))
