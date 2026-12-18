# Instalar Taller 3D con Claude

Instructivo para que una sesión de Claude Code instale Taller 3D en otra computadora con Windows.

## Qué pegarle a Claude
Abrí Claude Code en la otra computadora (app de escritorio de Claude → pestaña **Code**) y pegá esto:

> Instalá Taller 3D en esta computadora siguiendo https://github.com/norestearquitectura/taller-3d/blob/main/INSTALAR-CON-CLAUDE.md (sección "Pasos para Claude"). Antes de descargar o instalar cada programa, preguntame.

---

## Pasos para Claude
Respondé en español. Antes de cada descarga o instalación, decile a la persona qué vas a bajar y de dónde, y esperá su sí. Usá PowerShell.

### 1. Revisar lo que ya hay
```powershell
Get-ChildItem "C:\Program Files\Blender Foundation" -Recurse -Filter blender.exe -ErrorAction SilentlyContinue | Select-Object -First 1 FullName
Get-Command python, git, codex, gemini -ErrorAction SilentlyContinue | Select-Object Name, Source
Test-Path "$env:APPDATA\Claude\claude-code"
```
Contale a la persona qué encontraste.

### 2. Instalar lo que falte (con su permiso)
- **Blender 4.x o 5.x:** `winget install --id BlenderFoundation.Blender -e`
- **Python 3:** `winget install --id Python.Python.3.12 -e`
- **Git:** opcional. Sin Git, en el paso 3 se usa el ZIP.

Después de instalar, abrí una terminal nueva o refrescá el PATH:
```powershell
$env:Path = [Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [Environment]::GetEnvironmentVariable("Path","User")
```

### 3. Bajar el repositorio
El repositorio es público. Guardalo en `$HOME\taller-3d`:
```powershell
git clone https://github.com/norestearquitectura/taller-3d "$HOME\taller-3d"
```
Sin Git:
```powershell
Invoke-WebRequest https://github.com/norestearquitectura/taller-3d/archive/refs/heads/main.zip -OutFile "$env:TEMP\taller-3d.zip"
Expand-Archive "$env:TEMP\taller-3d.zip" "$env:TEMP\taller-3d-src" -Force
Move-Item "$env:TEMP\taller-3d-src\taller-3d-main" "$HOME\taller-3d"
```

### 4. Correr el instalador
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "$HOME\taller-3d\instalar.ps1"
```
El instalador:
- copia la skill a `~\.claude\skills\asset-3d-cgi`;
- crea la carpeta de trabajo `Documentos\Taller 3D` (con `Mobiliario`, `Assets` y `_pedidos`);
- dice qué falta.

Comprobá que la skill quedó instalada:
```powershell
Test-Path "$HOME\.claude\skills\asset-3d-cgi\SKILL.md"
```

### 5. Instalar la burbuja (app de Windows)
No necesita .NET ni permisos de administrador:
```powershell
Invoke-WebRequest https://github.com/norestearquitectura/taller-3d/releases/latest/download/Taller3D.zip -OutFile "$env:TEMP\Taller3D.zip"
Expand-Archive "$env:TEMP\Taller3D.zip" "$HOME\Taller3D-app" -Force
$exe = Get-ChildItem "$HOME\Taller3D-app" -Recurse -Filter Taller3D.exe | Select-Object -First 1
$lnk = (New-Object -ComObject WScript.Shell).CreateShortcut("$([Environment]::GetFolderPath('Programs'))\Taller 3D.lnk")
$lnk.TargetPath = $exe.FullName; $lnk.Save()
Start-Process $exe.FullName
```
Así la burbuja también queda en el menú Inicio como **Taller 3D**.

Si la persona es del estudio y prefiere la versión dentro de Claude: que pida el link del artifact Taller 3D, lo abra en la app de escritorio de Claude y elija **⋯ → Instalar como app**.

### 6. Elegir la IA que modela
En la burbuja, el **engranaje** muestra la carpeta de trabajo y la **IA que modela**:
- **Claude:** ya funciona con la app de escritorio de Claude.
- **Codex o Gemini:** su línea de comandos tiene que estar instalada y con la cuenta iniciada (`codex`, `gemini`).
- **otra:** escribí su comando en `~\.claude\asset-3d-cgi.json`, en `agente_cmd` (el README trae un ejemplo).

### 7. Probar
Pedile a la persona que pegue (Ctrl+V) una foto de un mueble en la burbuja, elija OBJ y toque **✓**.
- En unos minutos el modelo aparece en la burbuja.
- Si falla, leé `Documentos\Taller 3D\_pedidos\<último>\agente.log` y contale qué pasó.

### 8. Cerrar
Resumí qué se instaló, dónde quedó cada cosa y qué falta, si falta algo. Las referencias para entender el proyecto son `README.md` y `AGENTS.md` del repositorio.
