---
name: asset-3d-cgi
description: "Convierte una imagen de referencia (o una serie de imágenes) de un mueble u objeto en un asset 3D de calidad render, con medidas reales y texturas PBR, y entrega en el chat (tarjeta de descarga) el archivo listo para importar en el programa que se pida: D5 Render, SketchUp, Rhino, 3ds Max, Blender, Cinema 4D (FBX), OBJ o GLB. Sirve para sillones, sillas, mesas, luminarias, jarrones, objetos de decoración, artefactos y cualquier asset de equipamiento. Usa Blender local, texturas generadas con IA y SketchUp 2022 local. Úsala siempre que el usuario pase una foto o referencia de un objeto y quiera el modelo 3D, que pida assets o mobiliario para render, para D5, con texturas, para CGI o para la biblioteca del estudio, que mande varias imágenes para modelar en tanda, o cuando un modelo simple de cajas no alcanzó, aunque no nombre la skill. Para un componente rápido y liviano dentro de un .skp existente está imagen-a-3d-mobiliario."
---

# Referencia → asset 3D para render (NoresteArquitectura)

Entrada: una o varias imágenes, y medidas si las hay.
Salida: un archivo por programa en `entrega/` de cada asset, listo para arrastrar al programa de modelado o render, entregado como tarjeta de descarga en el chat.

Todo se modela en Blender, con un script de Python por asset que se apoya en `scripts/mob_lib.py`. Los generadores de 3D a partir de imagen (Magnific 3D, Meshy) piden plan pago y dejan mallas pesadas y difíciles de corregir, así que no se usan.

## 0. Pedidos de la burbuja Taller 3D
La app Taller 3D guarda las fotos soltadas en `<raiz>\_pedidos\<id>\`, con un `pedido.json`: `{fotos, formatos, medidas: "estimar", estado: "pendiente"}`. Cuando el usuario pega "Modelá el pedido de Taller 3D en …" o pide los pedidos pendientes:
- leé el pedido: las fotos son la referencia y `formatos` responde el paso 1, así que no vuelvas a preguntar;
- estimá las medidas;
- seguí el flujo normal;
- al terminar, poné `estado: "hecho"` y `asset: "<NAME>"` en el `pedido.json`.

`export()` también deja `previews/<NAME>_visor.glb`, que la burbuja muestra girando en 360°.

## 1. Recibir y preguntar el programa
Apenas llegue la referencia, preguntá con AskUserQuestion **"¿En qué programa lo vas a importar?"** (multiSelect). Si es una tanda de imágenes, preguntá una sola vez para todas. Cada opción equivale a un formato de export:
- **D5 Render** (recomendado para render) → `d5`: FBX con texturas PBR embebidas.
- **SketchUp** → `skp`: .skp con texturas, como componente.
- **Rhino / 3ds Max / Blender / Cinema 4D** → `fbx`: FBX con texturas embebidas.
- **Otro** → `obj` (zip con texturas) o `glb` (web, Unreal, Unity, Twinmotion).

Si piden "solo geometría", usá materiales sin textura (`base=None`): es más rápido y queda para texturizar en el programa.

Si faltan medidas, preguntalas en la misma tanda de preguntas. Si el usuario no las tiene, estimalas por estándares y por proporción contra elementos conocidos (una silla tiene el asiento a 45 cm) y anotá el supuesto.

## 2. Preparar cada asset
- **Nombre:** `MOB-<tipo>-<descriptor>` para muebles, `AST-<tipo>-<descriptor>` para el resto (luminarias, decoración, artefactos). Ejemplos: `MOB-silla-cuerda-nogal`, `AST-lampara-pie-laton`.
- **Carpeta:** la raíz es la que el usuario eligió en la app Taller 3D. Obtenela con `python scripts/entregas.py raiz`; por defecto es `~\Documents\Taller 3D`. Los muebles van en `<raiz>\Mobiliario\<NAME>\` y el resto en `<raiz>\Assets\<NAME>\`. Adentro van `referencias\` (la imagen), `texturas\` y `_scripts\`.
- **Despiece:** listá las piezas con su forma, sección, material, unión e inclinación. Lo que vende el realismo:
  - cantos redondeados y veta a lo largo de cada pieza;
  - patas cortadas planas contra el piso, sin piezas flotando;
  - tapizados con volumen y caída;
  - costuras y herrajes;
  - UV en metros reales divididos por el tamaño del tile.
- **Vistas de apoyo:** si una pieza no se entiende con la imagen, generá con Magnific `images_generate` una grilla 2×2 de frente, lateral y atrás, y separala con `images_split_grid`. Solo sirve para leer la forma: las medidas mandan.
- **Texturas** (no van con "Solo geometría"): una por material con textura, con Magnific `images_generate`. Guardalas como `texturas/<x>_color.jpg`. Los prompts y los valores de material están en `references/d5_y_texturas.md`.

## 3. Modelar
Copiá `scripts/plantilla_asset.py` a `_scripts/<NAME>_blender.py` y escribí las piezas parametrizadas desde las medidas. Constructores de `mob_lib`:

| Constructor | Uso |
|---|---|
| `member` | Pieza escuadrada con veta. |
| `rbox` | Caja con cantos redondeados. |
| `extrude` | Perfil en planta extruido. |
| `lathe` | Pieza torneada o de revolución: jarrones, lámparas, pies. |
| `cyl`, `sphere` | Cilindros y esferas. |
| `tubes` | Varillas y caños curvos en un solo objeto: barandas, jaulas de alambre, estructuras tubulares. |
| `cushion` | Almohadón o tapizado blando: caja redondeada con abombado y panza. |
| `grid_surface` + `solidify` | Cueros, chapas curvas, cascos. |
| `subsurf` | Tapizados, sobre un cubo subdividido y deformado. |

Para tapizados, cueros que envuelven varillas, capitoné o costuras, copiá las técnicas de `references/ejemplo_sillon.py`, que es un asset aprobado por el estudio.

Cuando la referencia es un set (varias piezas de una misma línea), poné lo compartido en un módulo del set: materiales, jaulas, tapizados. Guardalo en `Mobiliario\_set-<nombre>\` y que cada asset tenga un script corto que lo importe. Así cambiar un color o una varilla actualiza todo el set. Hay un ejemplo en `Mobiliario\_set-varillas\set_varillas.py`. Una misma textura de tela sirve para varios colores: cambiá el `target` de `seamless`. Nombrá las piezas en castellano (`Pata_Delantera_I`). Esos nombres llegan a SketchUp y a D5.

Iterá con:
```
& "<blender.exe>" -b --python "<asset>\_scripts\<NAME>_blender.py" -- preview
```
Para ubicar Blender: `Get-ChildItem "C:\Program Files\Blender Foundation" -Recurse -Filter blender.exe`.

Leé el `RESULT size_cm … delta_cm`. Mirá `previews\preview_34.png` y `preview_lado.png` contra la referencia y corregí. Apuntá a un delta de ±1,5 cm y a 5.000–60.000 caras, según el tamaño del asset. Antes de exportar, mandale la vista 3/4 al usuario con SendUserFile. En una tanda, mandá las vistas de todos juntas.

## 4. Exportar en el formato elegido
```
& "<blender.exe>" -b --python "<asset>\_scripts\<NAME>_blender.py" -- export <formatos>
```
`<formatos>` es uno o más de `d5, skp, fbx, obj, glb`, separados por coma. También acepta alias: `sketchup`, `rhino`, `max`, `blender`, `c4d`, `web`.

`entrega/` queda solo con archivos autocontenidos, uno por programa, con las texturas adentro. La tabla está en `references/entrega.md`. Además:
- `entrega/manifest.json` registra qué hay y qué falta mandar;
- `LEEME.txt`, en la raíz del asset, trae medidas y la tabla de materiales.

## 5. Si se pidió SketchUp
Seguí `references/sketchup.md`: abrir un modelo nuevo y correr `scripts/tris_a_skp.rb` desde la Consola Ruby. **Nunca importes DAE**, porque cuelga SketchUp 2022. El script guarda `entrega/<NAME>.skp` y lo marca listo en el manifest. Verificá `_scripts/skp_log.txt`.

## 6. Entregar
Seguí `references/entrega.md`. `scripts/entregas.py pendientes` lista los archivos listos.
- **App de escritorio:** cada archivo va como tarjeta de descarga (SendUserFile `display: "attach"`), y después se marca como entregado.
- **VS Code o terminal (sin SendUserFile):** dá enlaces locales y pedile al usuario que abra esta conversación en la app de escritorio y escriba "entregá".

Cerrá con la tabla de entregas.py y, por asset: qué archivo va a qué programa, medidas contra las pedidas y supuestos (medidas estimadas, texturas IA con mapas derivados).

Si algún paso opcional de Magnific pide plan pago, avisalo con el enlace que devuelva la herramienta.
