# Taller 3D — noreste ARQ.

Pasa la foto de un mueble u objeto a un modelo 3D a escala, listo para arrastrar a D5 Render, SketchUp, Rhino, 3ds Max, Blender o Cinema 4D (FBX, OBJ o GLB, con Z arriba). Funciona dentro de la app de escritorio de Claude.

| Parte | Qué es |
|---|---|
| `index.html` | La burbuja Taller 3D: una ventana de 8 × 8 cm en la esquina de la pantalla, con un visor 360 de la biblioteca. Se le pegan fotos para pedir modelos nuevos. |
| `skill/asset-3d-cgi` | La skill de Claude. Modela en Blender con código (medidas reales, texturas PBR) y exporta un archivo por programa. |

**Cómo se conectan:** al confirmar un pedido, la burbuja lanza Claude Code en segundo plano (el que trae la app de escritorio de Claude) con la orden. Claude modela con la skill, marca el pedido como hecho y la burbuja muestra el modelo nuevo. No hay que pegar nada.

## Requisitos
- Windows 10 u 11.
- [Claude](https://claude.ai/download), la app de escritorio, con una cuenta de la organización del estudio.
- [Blender](https://www.blender.org/download/) 4.x o 5.x.
- Python 3.
- SketchUp 2021 o posterior, solo si vas a entregar `.skp`.

## Instalación
1. Descargá este repositorio: **Code → Download ZIP**, y descomprimilo.
2. Clic derecho en `instalar.ps1` → **Ejecutar con PowerShell**.
   - Copia la skill a `~\.claude\skills\`.
   - Crea la carpeta de trabajo `Documentos\Taller 3D`.
   - Revisa que tengas Blender, Python y SketchUp.
3. Pedí el link de la app Taller 3D a quien la administra en el estudio. Abrilo en la app de escritorio de Claude y elegí **⋯ → Instalar como app**.
4. Abrí Taller 3D desde tus apps y tocá **dar acceso**.

## Uso
1. **Nuevo modelo:** pegá fotos con Ctrl+V, soltalas sobre la burbuja o usá **+**. Si querés, escribí el nombre y el alto real en cm. Elegí el formato y tocá **✓**.
   - Claude lo modela solo, en unos minutos. Mientras trabaja, el número sobre **+** titila; al terminar, la burbuja muestra el modelo.
   - Sirven fotos de catálogo, de ambiente o planos con cotas: Claude las interpreta.
   - Cada pedido usa la cuenta de Claude de quien lo hace.
2. **Biblioteca:**
   - **‹ ›** pasa de modelo, y arrastrar el visor lo gira.
   - **▾** cambia de formato. **+ FBX** y los demás que falten se generan solos (SKP necesita SketchUp instalado).
   - **↓** copia el archivo a Descargas, y la carpeta muestra dónde está. El `.obj` sale suelto, con su `.mtl` y las texturas al lado, para arrastrarlo directo al programa.
   - El tacho descarta el modelo con dos toques y lo manda a la papelera.
3. **Carpeta de trabajo:** el engranaje elige dónde se guarda todo: `Mobiliario\`, `Assets\` y `_pedidos\`. Si es una carpeta compartida (OneDrive, Drive para escritorio o red), todo el equipo ve la misma biblioteca.
4. **Atajo:** Ctrl+Shift+3 muestra la burbuja.

## Cómo se guarda cada modelo
```
<carpeta de trabajo>\Mobiliario\MOB-<tipo>-<descriptor>\
  entrega\     un archivo por programa + manifest.json
  previews\    vistas y el visor 360 (.glb)
  texturas\    mapas PBR o recortes de la foto
  _scripts\    el script de Blender del modelo (solo los modelados con la skill)
  LEEME.txt    medidas y tabla de materiales
```

## Para quien mantiene la app
- Cada pedido queda en `_pedidos\<fecha>\`: fotos, `pedido.json` (estado), `orden.txt` y `claude.log` con lo que hizo Claude.
- Después de cambiar `index.html`, actualizá el artifact de Claude con el archivo nuevo.
