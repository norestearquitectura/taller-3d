# Entrega: tarjeta de descarga en el chat

Cada asset termina con un archivo autocontenido por programa en `entrega/`, más `entrega/manifest.json`. El manifest lo escribe `mob_lib.export()`. `tris_a_skp.rb` marca el .skp como listo cuando lo guarda. `scripts/entregas.py` lee los manifest y dice qué falta mandar.

| Formato | Archivo | Se importa en |
|---|---|---|
| `d5` | `<NAME>_D5.fbx` (texturas embebidas, Normal DirectX) | D5 Render: arrastrar al visor o Import Model |
| `skp` | `<NAME>.skp` (texturas dentro) | SketchUp: Archivo → Importar, o arrastrar como componente |
| `fbx` | `<NAME>.fbx` (texturas embebidas, Normal OpenGL) | Rhino, 3ds Max, Blender, Cinema 4D |
| `obj` | `<NAME>.obj` + `.mtl` + texturas al lado | cualquier programa; se arrastra directo (en el chat mandá los tres) |
| `glb` | `<NAME>.glb` | visores web, Unreal, Unity, Twinmotion |

## 1. Listar lo que hay que mandar
```
python "<skill>\scripts\entregas.py" pendientes "<carpeta del asset>" ["<otro asset>" ...]
```
Sin carpetas, revisa toda la biblioteca (`Mobiliario\` y `Assets\`). La salida es JSON con dos campos: `archivos`, las rutas absolutas listas y sin entregar, y `tabla`, un resumen en markdown.

## 2. Mandar según dónde corre la sesión
**Si SendUserFile funciona** (app de escritorio de Claude):
1. Mandá cada archivo de `archivos` con `display: "attach"`. Eso arma la tarjeta de descarga, y desde ahí se arrastra al programa.
2. Mandá la vista 3/4 como imagen.
3. Marcá lo enviado:
   ```
   python entregas.py marcar <archivo> [...]
   ```

**Si SendUserFile no está o responde "switched off"** (extensión de VS Code, terminal):
1. Dá un enlace markdown clickeable a cada archivo y a la carpeta `entrega/`. Esos archivos ya se pueden arrastrar desde el Explorador al programa.
2. Pedile al usuario, en un párrafo propio y con estas instrucciones, que abra la conversación en la app de escritorio:
   - Abrir **Claude (app de escritorio) → Code → historial** y elegir esta conversación (misma carpeta de proyecto). En terminal también sirve `claude --resume`.
   - Escribir **"entregá"**.
   - Al recibir "entregá", Claude corre `entregas.py pendientes` y manda las tarjetas.
3. No marques nada como entregado: el manifest queda pendiente hasta que se mande la tarjeta.

No subas archivos a Drive ni a otra nube salvo que el usuario lo pida.

## 3. Cerrar
Pegá la `tabla` de entregas.py y, por asset:
- qué archivo arrastrar a qué programa;
- medidas finales contra las pedidas;
- supuestos (medidas estimadas, texturas IA con mapas derivados).

`LEEME.txt` en la raíz del asset trae la tabla de materiales por si hace falta ajustar en el programa. Las texturas sueltas están en `texturas/`.

Si se pide re-exportar, `export()` limpia `entrega/` (conserva el .skp) y reescribe el manifest con `entregado: false`. Así la versión nueva se vuelve a mandar.
