# D5 Render y texturas: detalles

## Qué lee D5 (verificado dic. 2026)
- D5 importa .skp (SketchUp 2017+), .fbx, .3dm y .d5a. Las versiones 2.6 en adelante leen los materiales básicos del FBX, pero no los nodos complejos. Por eso mob_lib arma cada material con tres nodos simples: Image→Base Color, Image→Roughness, Image→Normal Map.
- D5 espera los mapas normales en **DirectX** (verde invertido respecto de Blender y glTF). `export()` embebe los `*_Normal.png` en DirectX en `<NAME>_D5.fbx`. Los `*_Normal_GL.png` van en los FBX, OBJ y GLB para los demás programas. Todos quedan además sueltos en `texturas/`.
- Del .skp D5 toma solo el color/textura de cada material. Normal y Roughness se cargan a mano en el panel de material de D5, con los archivos y valores que trae `LEEME.txt`. Los nombres (`_BaseColor`, `_Normal`, `_Roughness`) son los que D5 usa para asignar cada mapa a su canal al importar texturas por lote.
- Si D5 trae el FBX sin texturas (versiones viejas), importar el .skp, o asignar los mapas de `texturas/` a mano.
- Escala: el FBX sale con `apply_unit_scale` (Blender en metros, FBX en cm). Después de importar, verificar en D5 que las medidas den las de `LEEME.txt`.
- **.skp o FBX:** el .skp sirve si el proyecto se trabaja en SketchUp con LiveSync de D5, porque el mueble vive dentro del modelo. El FBX es mejor para importarlo directo en D5 o en la biblioteca de assets, porque trae los mapas PBR.

## Generar texturas base (Magnific `images_generate`, uso gratis)
Pedir una vista **plana, cenital, con luz pareja, sin viñeteado ni sombras, sin objetos**, en relación 1:1. Ejemplos que funcionaron:
- "flat top-down photo of walnut wood grain texture, straight long grain, even studio lighting, no vignette, no shadows, seamless material scan, 1:1"
- "flat close-up of vegetable-tanned cognac leather texture, subtle pores and natural creases, even lighting, no vignette, material scan"
- "flat top-down photo of beige boucle/linen upholstery fabric weave, even lighting, no vignette, material scan"

Guardar el resultado como `texturas/<material>_color.jpg`. `L.seamless()` se encarga de lo que la IA hace mal:
- `crop` recorta el viñeteado de los bordes: entre 0,02 y 0,10.
- `target` lleva el color medio al de la foto del mueble, en sRGB 0-255. Medilo en la foto mirando un área iluminada de forma neutra.
- `contrast` controla cuánta variación queda: 0,8 para tela, 1,1 a 1,2 para madera y cuero.
- Por último espeja la imagen 2×2 para que no tenga costuras.

Para regenerar una textura, borrar su `*_BaseColor.jpg` y sus mapas derivados.

Magnific `images_pbr_maps` puede dar mapas PBR mejores que los derivados por luminancia, si el plan lo permite. Si se usan, guardarlos con los mismos nombres (`<slug>_Normal.png` en DirectX, `<slug>_Normal_GL.png`, `<slug>_Roughness.jpg`) antes de correr `export`: `pbr_maps()` reutiliza los archivos que ya existen.

## Valores orientativos de material (Principled / D5)
| Material | rough | rough_var | normal | tile_m |
|---|---|---|---|---|
| Madera aceitada (nogal, roble) | 0.40–0.50 | 0.15 | 0.3–0.4 | 0.40–0.60 |
| Madera laqueada | 0.15–0.25 | 0.05 | 0.15 | 0.5 |
| Cuero suela / vaqueta | 0.45–0.55 | 0.15 | 0.5 | 0.35–0.45 |
| Tela lisa / lino | 0.85–0.95 | 0.05 | 0.6–0.8 | 0.20–0.30 |
| Bouclé | 0.95 | 0.05 | 1.0 | 0.15–0.20 |
| Metal satinado | 0.30–0.40, metal 1 | sin textura | – | – |
| Metal pintado negro | 0.40, metal 0 | sin textura | – | – |
| Mármol pulido | 0.10–0.15 | 0.05 | 0.1 | 0.6–1.0 |
