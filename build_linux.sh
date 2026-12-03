#!/usr/bin/env bash
# Compila el File Manager para Linux y arma sus instaladores en dist/instaladores:
#   infohub-file-manager_amd64.deb              Debian, Ubuntu, Mint
#   infohub-file-manager.x86_64.rpm             Fedora, RHEL, openSUSE
#   infohub-file-manager-linux-x86_64.tar.gz    ejecutable suelto + assets
#   instalar.sh, instalar.ps1                    comando de una línea del piloto
# Los nombres no llevan la versión: así el Chat los enlaza con
# releases/latest/download/<nombre>. La versión va dentro del paquete.
# Compilar en python:3.12-bullseye (glibc 2.31) para que corra en distros viejas.
set -euo pipefail
cd "$(dirname "$0")"

VERSION="${VERSION:-$(git describe --tags --abbrev=0 2>/dev/null || echo 0.0.0)}"
export VERSION="${VERSION#v}"

if [ ! -d "venv" ]; then
    python3 -m venv venv
fi
source venv/bin/activate
pip install --upgrade pip
# Versiones fijadas en requirements.txt y requirements-build.txt
pip install -r requirements-build.txt
pyinstaller build.spec --clean
chmod +x dist/infohub-file-manager
# El ejecutable sirve assets/ desde su propia carpeta (BASE_DIR en config_manager.py)
rm -rf dist/assets
cp -r assets dist/assets

# nfpm arma el .deb y el .rpm desde packaging/linux/nfpm.yaml. Versión fijada
# y verificada con su suma SHA-256.
NFPM_VERSION=2.49.0
NFPM_SHA256=2afaa5ffb5e3493402e31e7c67a5a1fb42133e3f66fc315ca0051934125561c7
NFPM="build/tools/nfpm"
if [ ! -x "$NFPM" ]; then
    mkdir -p build/tools
    tarball="build/tools/nfpm_${NFPM_VERSION}_Linux_x86_64.tar.gz"
    curl -fsSL -o "$tarball" "https://github.com/goreleaser/nfpm/releases/download/v${NFPM_VERSION}/nfpm_${NFPM_VERSION}_Linux_x86_64.tar.gz"
    echo "${NFPM_SHA256}  ${tarball}" | sha256sum -c -
    tar -xzf "$tarball" -C build/tools nfpm
fi

# Permisos limpios en el paquete, sea cual sea el umask de quien compila.
chmod -R u=rwX,go=rX dist/assets packaging/linux packaging/icons
chmod 755 dist/infohub-file-manager packaging/linux/*.sh

out=dist/instaladores
rm -rf "$out"
mkdir -p "$out"
"$NFPM" pkg --config packaging/linux/nfpm.yaml --packager deb --target "$out/infohub-file-manager_amd64.deb"
"$NFPM" pkg --config packaging/linux/nfpm.yaml --packager rpm --target "$out/infohub-file-manager.x86_64.rpm"
tar -czf "$out/infohub-file-manager-linux-x86_64.tar.gz" -C dist infohub-file-manager assets
# Scripts del comando de instalación que da la página del piloto: bajan el
# instalador de la misma release y escriben la conexión en el .env.
install -m 644 packaging/instalar.sh packaging/instalar.ps1 "$out/"
(cd "$out" && for f in *; do sha256sum "$f" > "$f.sha256"; done)

echo ""
echo "Build OK (v${VERSION}):"
ls -l "$out"
