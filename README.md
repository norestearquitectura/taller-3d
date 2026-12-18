# Taller 3D — noreste ARQ.

Pasa la foto de un mueble u objeto a un modelo 3D a escala, listo para arrastrar a D5 Render, SketchUp, Rhino, 3ds Max, Blender o Cinema 4D (FBX, OBJ o GLB, con Z arriba). Una IA lo modela en Blender siguiendo la skill `asset-3d-cgi`: puede ser Claude, Codex, Gemini o la que configures.

| Parte | Qué es |
|---|---|
| `index.html` | La burbuja Taller 3D: una ventana de 8 × 8 cm en la esquina de la pantalla, con un visor 360 de la biblioteca. Se le pegan fotos para pedir modelos nuevos. |
| `native/` | La misma burbuja como app de Windows (`Taller3D.exe`), sin necesidad de Claude. |
| `skill/asset-3d-cgi` | La skill: cómo modelar en Blender con código (medidas reales, texturas PBR) y exportar un archivo por programa. |
| `AGENTS.md` | Lo que tiene que hacer cualquier IA con un pedido. |

**Cómo se conectan:** al confirmar un pedido, la burbuja lanza en segundo plano la IA elegida con la orden. La IA modela con la skill, marca el pedido como hecho y la burbuja muestra el modelo nuevo. No hay que pegar nada.

## Requisitos
- Windows 10 u 11.
- [Blender](https://www.blender.org/download/) 4.x o 5.x, y Python 3.
- Una IA de línea de comandos, con su cuenta iniciada:
  - **Claude Code:** viene con la [app de escritorio de Claude](https://claude.ai/download).
  - **Codex CLI** (`codex`) o **Gemini CLI** (`gemini`).
  - Otra: cualquier agente que vea imágenes, escriba archivos y corra comandos.
- SketchUp 2021 o posterior, solo si vas a entregar `.skp`.

## Instalación
Para instalarlo con ayuda de Claude en otra computadora, seguí [INSTALAR-CON-CLAUDE.md](INSTALAR-CON-CLAUDE.md).

1. Descargá este repositorio: **Code → Download ZIP**, y descomprimilo.
2. Clic derecho en `instalar.ps1` → **Ejecutar con PowerShell**. Copia la skill, crea la carpeta de trabajo `Documentos\Taller 3D` y revisa qué tenés instalado.
3. Abrí la burbuja de una de estas dos formas:
   - **App de Windows (con cualquier IA):** bajá `Taller3D.zip` de [Releases](../../releases), descomprimilo donde quieras y abrí `Taller3D.exe`. No necesita instalar nada más.
   - **Dentro de Claude:** pedí el link del artifact Taller 3D, abrilo en la app de escritorio de Claude, elegí **⋯ → Instalar como app** y tocá **dar acceso**.

## Uso
1. **Nuevo modelo:** pegá fotos con Ctrl+V, soltalas sobre la burbuja o usá **+**. Si querés, escribí el nombre y el alto real en cm. Elegí el formato y tocá **✓**.
   - La IA lo modela sola, en unos minutos. Mientras trabaja, el número sobre **+** titila; al terminar, la burbuja muestra el modelo.
   - Si un pedido quedó pendiente, tocá el número sobre **+** y se lanza.
   - Sirven fotos de catálogo, de ambiente o planos con cotas.
   - Cada pedido usa la cuenta de IA de quien lo hace.
2. **Biblioteca:**
   - **‹ ›** pasa de modelo, y arrastrar el visor lo gira.
   - **▾** cambia de formato. **+ FBX** y los demás que falten se generan solos (SKP necesita SketchUp instalado).
   - **↓** abre la carpeta del archivo, con el archivo marcado, sin copiarlo. El `.obj` sale suelto, con su `.mtl` y las texturas al lado, para arrastrarlo directo al programa.
   - El tacho descarta el modelo con dos toques y lo manda a la papelera.
3. **Engranaje:**
   - **Carpeta:** dónde se guarda todo (`Mobiliario\`, `Assets\` y `_pedidos\`). Si es una carpeta compartida (OneDrive, Drive para escritorio o red), todo el equipo ve la misma biblioteca.
   - **IA que modela:** Claude, Codex, Gemini u otra.
4. **Atajo:** Ctrl+Shift+3 muestra la burbuja.

### Usar otra IA
Elegí **otra** en el engranaje y escribí su comando en `~\.claude\asset-3d-cgi.json`, en `agente_cmd`. `{prompt}` se reemplaza por la instrucción y `{orden}` por la ruta de `orden.txt`. Ejemplo:
```json
{ "biblioteca": "C:\\Users\\vos\\Documents\\Taller 3D", "agente": "otro", "agente_cmd": "mi-agente --auto \"{prompt}\"" }
```
La calidad del modelo depende de la IA: tiene que poder mirar las fotos y escribir el script de Blender.

## Cómo se guarda cada modelo
```
<carpeta de trabajo>\Mobiliario\MOB-<tipo>-<descriptor>\
  entrega\     un archivo por programa + manifest.json
  previews\    vistas y el visor 360 (.glb)
  texturas\    mapas PBR
  _scripts\    el script de Blender del modelo
  LEEME.txt    medidas y tabla de materiales
```

## Para quien mantiene la app
- Cada pedido queda en `_pedidos\<fecha>\`: fotos, `pedido.json` (estado), `orden.txt`, `encargo.cmd` y `agente.log` con lo que hizo la IA.
- `index.html` es el mismo en las dos burbujas. En la de Windows, `native/bridge.js` imita la API de escritorio de Claude.
- Después de cambiar `index.html`:
  - actualizá el artifact de Claude;
  - recompilá el `.exe`:
    ```
    cd native
    dotnet publish -c Release -r win-x64 --self-contained true -p:PublishSingleFile=true -p:EnableCompressionInSingleFile=true -p:IncludeNativeLibrariesForSelfExtract=true -p:DebugType=none -o ..\dist\Taller3D
    ```
  - y subilo como Release.
