# Instala el File Manager en Windows y lo deja conectado a InfoHub.
# La pagina del piloto (Infohub Chat) da el comando ya armado, para PowerShell:
#   & ([scriptblock]::Create((irm https://github.com/joseme/infohub-file-manager/releases/latest/download/instalar.ps1))) -Url 'https://infohub.ejemplo.com' -Usuario 'ana'
# Baja infohub-file-manager-setup.exe de la misma release, lo instala sin
# preguntas para el usuario actual (no pide administrador), escribe
# ANYTHINGLLM_BASE_URL e INFOHUB_USERNAME en %APPDATA%\InfoHub File Manager\.env
# y abre el File Manager. -SoloEnv escribe el .env sin instalar nada.
# Sin acentos a proposito: PowerShell 5.1 lee los scripts como ANSI.
param(
    [Parameter(Mandatory = $true)][string]$Url,
    [string]$Usuario = "",
    [string]$Base = "https://github.com/joseme/infohub-file-manager/releases/latest/download",
    [switch]$SoloEnv,
    [switch]$NoAbrir
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"  # Invoke-WebRequest es lentisimo con la barra
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

$AppId = "{AB42D9F9-862A-4988-A242-CF2AB60FA89E}_is1"   # AppId de infohub-file-manager.iss
$Setup = "infohub-file-manager-setup.exe"

# Los valores llegan de la pagina del piloto; igual se validan, porque van a
# un archivo que lee el File Manager.
if ($Url -notmatch '^https?://[^\s"''`$\\]+$') { throw "La URL de InfoHub no es valida: $Url" }
$Url = $Url.TrimEnd("/")
if ($Usuario -and $Usuario -notmatch '^[A-Za-z0-9._@+-]+$') { throw "El usuario no es valido: $Usuario" }

function Instalar {
    if (-not [Environment]::Is64BitOperatingSystem) { throw "El File Manager solo esta compilado para Windows de 64 bits." }
    $tmp = Join-Path ([IO.Path]::GetTempPath()) ("infohub-fm-" + [guid]::NewGuid().ToString("N"))
    New-Item -ItemType Directory -Path $tmp | Out-Null
    try {
        $exe = Join-Path $tmp $Setup
        Write-Host "Descargando $Setup..."
        Invoke-WebRequest -UseBasicParsing -Uri "$Base/$Setup" -OutFile $exe
        try {
            $suma = (Invoke-WebRequest -UseBasicParsing -Uri "$Base/$Setup.sha256").Content
            if ($suma -is [byte[]]) { $suma = [Text.Encoding]::ASCII.GetString($suma) }
            $esperada = ($suma.Trim() -split '\s+')[0].ToLower()
            $real = (Get-FileHash -Algorithm SHA256 -Path $exe).Hash.ToLower()
            if ($esperada -ne $real) { throw "SUMA" }
        } catch {
            if ($_.Exception.Message -eq "SUMA") { throw "La suma SHA-256 de $Setup no coincide." }
            Write-Warning "La release no trae $Setup.sha256; se instala sin verificar la suma."
        }
        Write-Host "Instalando..."
        $p = Start-Process -FilePath $exe -Wait -PassThru -ArgumentList @(
            "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/TASKS=desktopicon")
        if ($p.ExitCode -ne 0) { throw "El instalador termino con el codigo $($p.ExitCode)." }
    } finally {
        Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
    }
}

# Reemplaza ANYTHINGLLM_BASE_URL e INFOHUB_USERNAME y deja el resto del .env
# como estaba (puede tener la API key u otros ajustes).
function Escribir-Env {
    $datos = Join-Path $env:APPDATA "InfoHub File Manager"
    New-Item -ItemType Directory -Force -Path $datos | Out-Null
    $envFile = Join-Path $datos ".env"
    $lineas = @()
    if (Test-Path $envFile) {
        $lineas = @([IO.File]::ReadAllLines($envFile) |
            Where-Object { $_ -notmatch '^\s*(export\s+)?(ANYTHINGLLM_BASE_URL|INFOHUB_USERNAME)\s*=' })
    }
    $lineas += "ANYTHINGLLM_BASE_URL=$Url"
    if ($Usuario) { $lineas += "INFOHUB_USERNAME=$Usuario" }
    # UTF-8 sin BOM: con BOM, python-dotenv no reconoce la primera variable.
    [IO.File]::WriteAllLines($envFile, [string[]]$lineas, (New-Object Text.UTF8Encoding($false)))
    Write-Host "Conexion guardada en $envFile"
}

function Ruta-Exe {
    foreach ($raiz in "HKCU:", "HKLM:") {
        $clave = "$raiz\Software\Microsoft\Windows\CurrentVersion\Uninstall\$AppId"
        $dir = (Get-ItemProperty -Path $clave -ErrorAction SilentlyContinue).InstallLocation
        if ($dir -and (Test-Path (Join-Path $dir "infohub-file-manager.exe"))) {
            return (Join-Path $dir "infohub-file-manager.exe")
        }
    }
    return (Join-Path $env:LOCALAPPDATA "Programs\InfoHub File Manager\infohub-file-manager.exe")
}

if (-not $SoloEnv) { Instalar }
Escribir-Env
if (-not $SoloEnv -and -not $NoAbrir) {
    $exe = Ruta-Exe
    if (Test-Path $exe) {
        Write-Host "Abriendo el File Manager en el navegador..."
        Start-Process -FilePath $exe
    } else {
        Write-Host "Listo. Abre 'InfoHub File Manager' desde el menu Inicio."
    }
}
