#!/usr/bin/env bash
# Instala el File Manager en Linux y lo deja conectado a InfoHub.
# La página del piloto (Infohub Chat) da el comando ya armado:
#   curl -fsSL https://github.com/joseme/infohub-file-manager/releases/latest/download/instalar.sh \
#     | bash -s -- --url 'https://infohub.ejemplo.com' --usuario 'ana'
# Baja el .deb o el .rpm de la misma release, lo instala, escribe
# ANYTHINGLLM_BASE_URL e INFOHUB_USERNAME en el .env del usuario y abre el
# File Manager. --solo-env escribe el .env sin instalar nada.
set -euo pipefail

falla() { echo "ERROR: $*" >&2; exit 1; }

# Todo va dentro de main, que se llama en la última línea: con «curl | bash»,
# bash lee el script de la entrada estándar, y si apt o sudo la leyeran antes
# de tiempo se comerían el resto del script.
main() {
BASE="https://github.com/joseme/infohub-file-manager/releases/latest/download"
URL=""
USUARIO=""
SOLO_ENV=0
ABRIR=1

while [ $# -gt 0 ]; do
    case "$1" in
        --url) URL="${2:-}"; shift 2 ;;
        --usuario) USUARIO="${2:-}"; shift 2 ;;
        --base) BASE="${2:-}"; shift 2 ;;
        --solo-env) SOLO_ENV=1; shift ;;
        --no-abrir) ABRIR=0; shift ;;
        *) falla "opción desconocida: $1" ;;
    esac
done

# Los valores llegan de la página del piloto; igual se validan, porque van a
# un archivo que lee el File Manager.
[ -n "$URL" ] || falla "falta --url (la URL de InfoHub que muestra la página del piloto)."
[[ "$URL" =~ ^https?://[^[:space:]\"\'\`\$\\]+$ ]] || falla "la URL de InfoHub no es válida: $URL"
URL="${URL%/}"
[ -z "$USUARIO" ] || [[ "$USUARIO" =~ ^[A-Za-z0-9._@+-]+$ ]] || falla "el usuario no es válido: $USUARIO"

# Con sudo, el .env es del usuario que lo lanzó, no de root.
DUENO="$(id -un)"
CASA="$HOME"
if [ "$(id -u)" -eq 0 ] && [ -n "${SUDO_USER:-}" ] && [ "$SUDO_USER" != root ]; then
    DUENO="$SUDO_USER"
    CASA="$(getent passwd "$SUDO_USER" | cut -d: -f6)"
fi
if [ "$DUENO" = "$(id -un)" ] && [ -n "${XDG_CONFIG_HOME:-}" ]; then
    DATOS="$XDG_CONFIG_HOME/infohub-file-manager"
else
    DATOS="$CASA/.config/infohub-file-manager"
fi

como_root() {
    if [ "$(id -u)" -eq 0 ]; then "$@"
    elif command -v sudo >/dev/null 2>&1; then sudo "$@"
    else falla "hace falta sudo (o ejecutarlo como root) para instalar el paquete."
    fi
}

instalar() {
    [ "$(uname -m)" = x86_64 ] || falla "el File Manager solo está compilado para x86_64 (este equipo es $(uname -m))."
    command -v curl >/dev/null 2>&1 || falla "hace falta curl."
    local paquete
    TMP="$(mktemp -d)"
    trap 'rm -rf "$TMP"' EXIT
    local tmp="$TMP"
    # apt descarga como el usuario _apt: la carpeta tiene que poder leerla.
    chmod 755 "$tmp"
    if command -v apt-get >/dev/null 2>&1; then
        paquete=infohub-file-manager_amd64.deb
    elif command -v dnf >/dev/null 2>&1 || command -v yum >/dev/null 2>&1 || command -v zypper >/dev/null 2>&1; then
        paquete=infohub-file-manager.x86_64.rpm
    else
        falla "no se encontró apt, dnf, yum ni zypper. Descarga infohub-file-manager-linux-x86_64.tar.gz de $BASE"
    fi

    echo "Descargando $paquete..."
    curl -fSL --progress-bar -o "$tmp/$paquete" "$BASE/$paquete"
    if curl -fsSL -o "$tmp/$paquete.sha256" "$BASE/$paquete.sha256" 2>/dev/null; then
        (cd "$tmp" && sha256sum -c --quiet "$paquete.sha256") || falla "la suma SHA-256 de $paquete no coincide."
    else
        echo "Aviso: la release no trae $paquete.sha256; se instala sin verificar la suma." >&2
    fi
    chmod 644 "$tmp/$paquete"

    echo "Instalando (puede pedir tu contraseña de sudo)..."
    if command -v apt-get >/dev/null 2>&1; then
        como_root env DEBIAN_FRONTEND=noninteractive apt-get install -y "$tmp/$paquete" </dev/null
    elif command -v dnf >/dev/null 2>&1; then
        como_root dnf install -y "$tmp/$paquete" </dev/null
    elif command -v yum >/dev/null 2>&1; then
        como_root yum install -y "$tmp/$paquete" </dev/null
    else
        como_root zypper --non-interactive install --allow-unsigned-rpm "$tmp/$paquete" </dev/null
    fi
}

# Reemplaza ANYTHINGLLM_BASE_URL e INFOHUB_USERNAME y deja el resto del .env
# como estaba (puede tener la API key u otros ajustes).
escribir_env() {
    local env="$DATOS/.env" nuevo
    mkdir -p "$DATOS"
    nuevo="$(mktemp "$DATOS/.env.XXXXXX")"
    if [ -f "$env" ]; then
        grep -v -E '^[[:space:]]*(export[[:space:]]+)?(ANYTHINGLLM_BASE_URL|INFOHUB_USERNAME)[[:space:]]*=' "$env" >"$nuevo" || true
    fi
    {
        echo "ANYTHINGLLM_BASE_URL=$URL"
        [ -z "$USUARIO" ] || echo "INFOHUB_USERNAME=$USUARIO"
    } >>"$nuevo"
    chmod 600 "$nuevo"
    mv "$nuevo" "$env"
    if [ "$DUENO" != "$(id -un)" ]; then
        chown -R "$DUENO": "$DATOS"
    fi
    echo "Conexión guardada en $env"
}

[ "$SOLO_ENV" -eq 1 ] || instalar
escribir_env

if [ "$SOLO_ENV" -eq 0 ] && [ "$ABRIR" -eq 1 ]; then
    if [ "$DUENO" != "$(id -un)" ]; then
        echo "Listo. Abre «InfoHub File Manager» desde el menú de aplicaciones."
    elif [ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]; then
        echo "Abriendo el File Manager en el navegador..."
        nohup infohub-file-manager </dev/null >/dev/null 2>&1 &
    else
        echo "Listo. Ejecuta: infohub-file-manager  (y abre http://127.0.0.1:8500/)"
    fi
fi
}

main "$@"
