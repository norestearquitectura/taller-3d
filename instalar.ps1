# Taller 3D - instalador (Windows)
# Copia la skill asset-3d-cgi a Claude y crea la carpeta de trabajo.
# Uso: clic derecho > "Ejecutar con PowerShell", o:  powershell -ExecutionPolicy Bypass -File instalar.ps1
$ErrorActionPreference = "Stop"
$aqui = Split-Path -Parent $MyInvocation.MyCommand.Path
$skills = Join-Path $HOME ".claude\skills"
$cfg = Join-Path $HOME ".claude\asset-3d-cgi.json"

Write-Host "`nTaller 3D - noreste ARQ.`n"

# 1. Skill
New-Item -ItemType Directory -Force $skills | Out-Null
$dst = Join-Path $skills "asset-3d-cgi"
if (Test-Path $dst) { Write-Host "Actualizando la skill en $dst" } else { Write-Host "Instalando la skill en $dst" }
Copy-Item (Join-Path $aqui "skill\asset-3d-cgi") $skills -Recurse -Force

# 2. Carpeta de trabajo (se puede cambiar despues desde la burbuja, boton engranaje)
$raiz = $null
if (Test-Path $cfg) { try { $raiz = (Get-Content $cfg -Raw | ConvertFrom-Json).biblioteca } catch {} }
if (-not $raiz) {
  $raiz = Join-Path ([Environment]::GetFolderPath("MyDocuments")) "Taller 3D"
  $json = @{ biblioteca = $raiz } | ConvertTo-Json
  [IO.File]::WriteAllText($cfg, $json, (New-Object Text.UTF8Encoding $false))
}
foreach ($s in "Mobiliario", "Assets", "_pedidos") { New-Item -ItemType Directory -Force (Join-Path $raiz $s) | Out-Null }
Write-Host "Carpeta de trabajo: $raiz"

# 3. Requisitos
$bl = Get-ChildItem "C:\Program Files\Blender Foundation" -Recurse -Filter blender.exe -ErrorAction SilentlyContinue | Select-Object -First 1
if ($bl) { Write-Host "Blender: $($bl.FullName)" } else { Write-Host "FALTA Blender 4.x o 5.x: https://www.blender.org/download/  (o: winget install BlenderFoundation.Blender)" -ForegroundColor Yellow }
if (Get-Command python -ErrorAction SilentlyContinue) { Write-Host "Python: ok" } else { Write-Host "FALTA Python 3: winget install Python.Python.3.12" -ForegroundColor Yellow }
$su = Get-ChildItem "C:\Program Files\SketchUp" -Recurse -Filter SketchUp.exe -ErrorAction SilentlyContinue | Select-Object -First 1
if ($su) { Write-Host "SketchUp: $($su.FullName)" } else { Write-Host "SketchUp no encontrado (solo hace falta para entregar .skp)" }

$ias = @()
if (Test-Path "$env:APPDATA\Claude\claude-code") { $ias += "Claude Code" }
foreach ($c in "claude", "codex", "gemini") { if (Get-Command $c -ErrorAction SilentlyContinue) { $ias += $c } }
if ($ias) { Write-Host "IA para modelar: $(($ias | Select-Object -Unique) -join ', ')" } else { Write-Host "FALTA una IA de linea de comandos: app de escritorio de Claude (https://claude.ai/download), Codex CLI o Gemini CLI" -ForegroundColor Yellow }
Write-Host "`nListo. Abri Taller3D.exe (Releases del repositorio) o la app Taller 3D desde Claude (menu ... > Instalar como app).`n"
