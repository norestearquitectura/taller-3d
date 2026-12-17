# Taller 3D: instrucciones para cualquier IA

Este archivo es para agentes de IA (Claude Code, Codex, Gemini CLI u otro) que modelan los pedidos de la burbuja Taller 3D.

## Qué te piden
La burbuja guarda cada pedido en `<carpeta de trabajo>\_pedidos\<fecha>\`:
- `foto_1.*`, `foto_2.*`…: las referencias (fotos de catálogo, de ambiente o planos con cotas).
- `pedido.json`: `formatos`, `nombre`, `alto_cm` (puede ser null) y `estado`.
- `orden.txt`: la orden completa. Es lo primero que tenés que leer.

## Cómo se modela
Seguí la skill `asset-3d-cgi`: `skill/asset-3d-cgi/SKILL.md` en este repositorio, o `~\.claude\skills\asset-3d-cgi\SKILL.md` en la máquina, donde la copia `instalar.ps1`.
- El modelo se arma en Blender con un script de Python por asset, apoyado en `scripts/mob_lib.py`.
- Las medidas son reales, en cm, con Z hacia arriba.
- Tenés que poder ver las imágenes, escribir archivos y correr Blender por línea de comandos.

## Qué tenés que dejar
- El asset en `<carpeta de trabajo>\Mobiliario\MOB-…` (muebles) o `\Assets\AST-…` (el resto), con `entrega\` (los archivos de cada formato y `manifest.json`) y `previews\<NOMBRE>_visor.glb`. Ese GLB es el que muestra el visor de la burbuja.
- Al terminar, en `pedido.json`: `"estado": "hecho"` y `"asset": "<NOMBRE>"`. Si no se pudo: `"estado": "error"` y `"detalle"` con el motivo.

Trabajás sin nadie mirando: no hagas preguntas. Lo que falte, estimalo y anotalo en `LEEME.txt`.
