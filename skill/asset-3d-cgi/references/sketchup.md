# Generar el .skp (SketchUp Pro 2022 local, por computer-use)

`export ... skp` deja `_scripts/<NAME>_tris.txt` y `_scripts/mob_cfg.txt`. Con esos datos, `scripts/tris_a_skp.rb` arma las caras con UV y aristas suavizadas en unos 35 s para 70.000 triángulos, y guarda `entrega/<NAME>.skp`.

**No importar DAE.** El importador Collada de SketchUp 2022 cerró el programa con un modelo de 35.000 caras.

## Pasos
1. `request_access(["SketchUp Pro 2022"])` y `open_application`.
2. En la bienvenida, buscá con `app_ax_find` el texto "Arquitectura" que tiene debajo "Centímetros" y hacé `app_click` con su `element_index`. Los clics por coordenadas en esa pantalla web no funcionan.
3. `app_list_windows`, después `app_menu` → `["Extensiones","Desarrollador","Consola Ruby"]`. La consola aparece como una ventana propia.
4. Comprobá que la consola responde: `app_type` en el AXTextArea de entrada (`element_index` 0) con `puts 6*7`, y después `app_key` `return` sobre ese campo. Tiene que imprimir 42.
5. Ejecutá el script (rutas con `/`):
   ```
   $MOB_CFG='<asset>/_scripts/mob_cfg.txt'; load File.expand_path('~/.claude/skills/asset-3d-cgi/scripts/tris_a_skp.rb')
   ```
6. Leé `_scripts/skp_log.txt`, esperando a que aparezca `saved=` o `ERROR`. Tiene que mostrar `size_cm` igual al de Blender y `saved=true`. Un `sin_uv` de hasta ~10 % es aceptable: esas caras usan la proyección por defecto.

Para una tanda de assets, repetí del paso 5 en adelante después de abrir un modelo nuevo (Archivo › Nuevo) por cada uno.

## Resultado
- Componente `<NAME>` en la etiqueta `Mobiliario`, con un grupo por pieza.
- Materiales con la textura de color a escala.
- La figura de escala de la plantilla, borrada.
- Archivo guardado en formato 2021.
- Una vista exportada en `previews/<NAME>_vista_skp.png`; además `entrega/manifest.json` pasa el .skp a "listo".

## Problemas conocidos
- **El texto no entra** porque SketchUp es la ventana activa del usuario: pedile que haga clic en otra ventana y reintentá. No escales a pantalla completa.
- **Error "ya es un archivo guardado":** el script solo trabaja en un modelo nuevo sin guardar, para no borrar un proyecto. Abrí uno nuevo.
- **SketchUp pregunta si guardar cambios** de un archivo del usuario: cancelá y consultá. No descartes su trabajo.
- **Error de sintaxis** después de editar el .rb: chequealo sin ejecutar con `RubyVM::InstructionSequence.compile_file('<ruta>') && 'OK'`.
