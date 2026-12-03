# 📂 InfoHub File Manager

Panel de control web para sincronizar archivos locales con **AnythingLLM / InfoHub** de forma automática. Gestiona workspaces, sube documentos y genera descripciones de imágenes con IA usando Ollama local.

---

## ✨ Características

- **🔄 Sincronización automática**: Sube archivos nuevos y detecta cambios en carpetas locales.
- **📁 Organización por workspaces**: Crea workspaces en AnythingLLM automáticamente según la estructura de tus carpetas.
- **🖼️ Descripciones de imágenes con IA**: Genera descripciones detalladas de imágenes usando modelos de visión de Ollama local (ej. `llava`, `llava-phi3`).
- **🧹 Limpieza inteligente**: Detecta archivos eliminados localmente y sincroniza el estado con InfoHub.
- **🖥️ Interfaz web moderna**: Panel de control construido con Flet, accesible desde el navegador.
- **🔒 Seguridad**: Claves API y configuración sensible gestionadas mediante variables de entorno (`.env`), nunca subidas al repositorio.

---

## ⚠️ Con el InfoHub v1 (octubre de 2026)

- **Planillas:** InfoHub carga cada hoja de un `.xlsx` como un documento aparte (`planilla.xlsx-<hoja>-<uuid>.json`). La limpieza las reconoce y no las borra mientras el archivo exista.
- **Workspaces protegidos:** `protected_workspaces` (o `PROTECTED_WORKSPACES`) lista los workspaces que el file manager (y `sync_bot.py`, aunque lleguen por un alias como `odoo` -> `odoo17`) no sincroniza ni limpia, porque se cargan aparte. Por defecto, `tributacion` y `odoo17`, del piloto de Infohub Chat.
- **Lotes:** los embeddings se mandan de a 10 documentos y el borrado de a 20, para que cada pedido termine antes del corte del proxy de producción (60 s). Tras un corte, se espera a que InfoHub termine en lugar de reenviar, porque reenviar duplica documentos.
- **Borrado real:** la limpieza ahora borra con la ruta completa (`carpeta/archivo.json`). Antes, InfoHub respondía 200 sin borrar nada, así que la primera limpieza puede quitar huérfanos acumulados.
- **Motor de embeddings:** InfoHub usa el embedder `builtin` (all-MiniLM, 384 dims, sin API externa). La intent previa con `generic-openai` apuntando a commandcode falló porque ese gateway no expone `/embeddings`; y OpenRouter (bge-m3, 1024 dims) quedó sin créditos. Al cambiar de motor se cambia la dimensión del vector: el índice LanceDB del workspace debe borrarse (carpeta `storage/lancedb/<slug>.lance`) y los documentos re-embederse desde el área (re-corrida del sync). El LLM de chat usa commandcode vía `GENERIC_OPEN_AI_*` con la key Anthropic del proveedor.
- **Simular Limpieza:** el botón muestra, por workspace, qué documentos borraría y qué archivos subiría la carga completa, sin cambiar nada en InfoHub. La lista completa queda en el log. Úsalo antes de cada carga completa contra producción.

## 🌐 Idiomas

La interfaz está en español e inglés, con la misma regla que InfoHub, Infohub Chat y el DMS:

1. la elección del usuario en el selector (barra superior o diálogo de inicio de sesión), guardada en ese navegador o equipo;
2. si no eligió, el idioma de la instancia de InfoHub (`GET /api/system/instance-language`);
3. si InfoHub no responde, español.

- **Cambio al instante:** la pantalla se vuelve a armar sin cerrar la sesión ni salir del modo demo. El selector no actúa mientras corre una operación.
- **Textos:** `i18n.py` (`ES` es la fuente). `tests/i18n_test.py` falla si a `EN` le falta una clave o un campo de formato. El idioma es de cada sesión, porque en la versión web varias comparten el proceso.
- **Recorrido:** `assets/tour/tour.js` tiene los pasos en los dos idiomas y lee la elección del localStorage de Flutter (`flutter.infohubFm.language`).
- **Sin traducir:** los mensajes del log (`infohub.log`), `sync_bot.py` y la guía `USER_GUIDE_ES.md`.

## 🚀 Requisitos

- Python >= 3.10
- [Ollama](https://ollama.com) instalado y corriendo localmente (solo si usas descripciones de imágenes)
- Una instancia de [AnythingLLM](https://anythingllm.com) (self-hosted o cloud) con API Key

---

## 📦 Instalación

1. Clona el repositorio:

```bash
git clone https://github.com/joseme/infohub-file-manager.git
cd infohub-file-manager
```

2. Crea y activa un entorno virtual:

```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate  # Windows
```

3. Instala las dependencias:

```bash
pip install -r requirements.txt
```

---

## ⚙️ Configuración

La app se configura de dos formas, en este orden de prioridad:

1. **`config.json`** (recomendado): se crea automáticamente en el primer arranque con los valores por defecto, y se edita desde el propio panel web (**⚙️ Configuración**) sin tocar archivos a mano.
2. **Variables de entorno / `.env`** (opcional, para overrides de despliegue): si una variable de entorno está definida, tiene prioridad sobre el valor equivalente de `config.json`. Copia `.env.example` a `.env` solo si necesitas este modo:

```bash
cp .env.example .env
```

> **Nota:** `.env` y `config.json` están incluidos en `.gitignore` — ninguno de los dos se sube al repositorio, porque ambos pueden contener tu API key.

### Variables de entorno disponibles

```ini
# AnythingLLM API Configuration
ANYTHINGLLM_API_KEY=tu-api-key-aqui
ANYTHINGLLM_BASE_URL=https://tu-instancia.anythingllm.com

# Ollama Configuration (para descripciones de imágenes)
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=bkudler/llava-phi3

# Image Description Settings (manda sobre el panel; vacío = lo decide el panel)
IMAGE_DESCRIPTION_ACTIVATE=true

# Guardas y ubicación de la configuración (servidor / instalador de InfoHub)
MONTAJES_REQUERIDOS=/mnt/infohub/carpetas   # montajes que deben estar arriba para borrar huérfanos
CONFIG_FILE=/data/config.json               # config.json fuera del código

# Application Settings
APP_PORT=8500
APP_TITLE=InfoHub File Manager

# Carpeta a sincronizar (sus subcarpetas son los workspaces)
WATCHED_FOLDERS_ROOT=/home/usuario/Documentos/Infohub

# Logging
LOG_LEVEL=INFO
LOG_FILE=infohub.log
```

### Obtener tu API Key de AnythingLLM

1. Accede a tu instancia de AnythingLLM.
2. Ve a **Settings → Tools → Developer API**.
3. Pégala en el panel **⚙️ Configuración** de la app (o en `ANYTHINGLLM_API_KEY` si usas `.env`).

---

## 📁 Estructura de carpetas esperada

Eliges **una carpeta a sincronizar** (nombre libre) desde **⚙️ Configuración → Carpeta a sincronizar** (botón de carpeta) o con `WATCHED_FOLDERS_ROOT`. Cada **subcarpeta** de esa carpeta se convierte en un workspace.

```
/home/usuario/Documentos/Infohub/        ← carpeta a sincronizar (cualquier nombre)
├── Trabajo/
│   ├── informe.pdf
│   └── presentacion.pptx
│   └── Sub/
│       └── archivo.pdf
├── Personal/
│   ├── notas.txt
│   └── foto_playa.jpg
└── Impuestos_2024/
    └── declaracion.pdf
```

- `Trabajo`, `Personal` e `Impuestos_2024` se crean como workspaces en AnythingLLM si no existen.
- Las **subcarpetas dentro de un workspace** (ej. `Trabajo/Sub/`) también se suben como archivos internos del workspace, **preservando la carpeta en el nombre remoto**: `Trabajo/Sub/archivo.pdf` se sube como `Sub__archivo.pdf`. Así, dos subcarpetas distintas con el mismo nombre de archivo (`A/informe.pdf` y `B/informe.pdf`) ya **no colisionan**.
- Los archivos colocados directamente en la carpeta a sincronizar (sin subcarpeta) siguen **ignorados**.
- Las carpetas ocultas (`.algo`) se ignoran.
- Los archivos `.image_description` y `.image_description.txt` están **excluidos** (son textos generados por la app, no documentos a subir).

> ℹ️ InfoHub/AnythingLLM **no admite carpetas anidadas reales** (su almacenamiento es `carpeta/archivo.json`), por eso la subcarpeta se codifica en el nombre del archivo con el separador `__`.

---

## ▶️ Uso

1. Asegúrate de que tu archivo `.env` esté correctamente configurado.

2. Inicia la aplicación:

```bash
python app.py
```

3. Abre tu navegador en:

```
http://localhost:8500
```

### Operaciones disponibles

| Botón | Acción |
|-------|--------|
| **📤 Carga Completa y Limpieza** | Crea workspaces automáticamente, sube archivos nuevos (incluidas subcarpetas internas), **elimina de InfoHub los archivos borrados localmente** y actualiza embeddings. |
| **🗂️ Ordenar Archivos** | Organiza documentos en los workspaces correspondientes. |
| **🧹 Limpiar Carpetas** | Elimina workspaces vacíos. |
| **🔍 Escanear Archivos** | Previsualiza carpetas y workspaces sin subir nada. |
| **🖼️ Descripciones IA** | Genera descripciones de imágenes con Ollama local. |

---

## 🤖 Bot de sincronización automática (`sync_bot.py`)

Versión headless del panel para cron: recorre `~/Documentos/Infohub/`, resuelve el
workspace de cada subcarpeta y sube los archivos que faltan o cambiaron. Reutiliza
el motor de `app.py` (`InfoHubFileManager`), sin la interfaz Flet.

```bash
./venv/bin/python sync_bot.py                    # corrida completa
./venv/bin/python sync_bot.py --dry-run          # solo reporta
./venv/bin/python sync_bot.py --carpetas "zoho-tickets" --sin-telegram
./venv/bin/python sync_bot.py --sin-esperar-locks
./venv/bin/python sync_bot.py --borrar-huerfanos # también borra los huérfanos
./venv/bin/python sync_bot.py --borrar-huerfanos --forzar-borrado  # salta las guardas (ver abajo)
```

Configuración: `sync_bot.json` (raíz, carpetas, alias de workspaces, exclusiones,
límite de intentos, locks a esperar, resumen de Telegram). La conexión sale de
`config.json` (o del `.env`).

Comportamiento:

- **Por defecto no borra nada.** Los documentos que están en el servidor y ya no
  existen localmente se listan como huérfanos en el resumen. Con
  `"borrar_huerfanos": true` en `sync_bot.json` (o el flag `--borrar-huerfanos`
  en la corrida) los borra del workspace, en lotes tolerantes a cortes del proxy.
- **Guardas contra borrados masivos** (`sync_guards.py`, también en la carga
  completa del panel). El borrado de huérfanos de un workspace se **bloquea** (y
  se avisa en el resumen y por Telegram con `⚠ BORRADO BLOQUEADO`) si:
  - la carpeta local está vacía (montaje caído, disco desconectado);
  - se borraría más de `umbral_borrado_pct` (50 %) de los documentos del
    workspace y son más de `minimo_borrado` (10);
  - la carpeta está en `montajes_requeridos` y no está montada (`os.path.ismount`).

  Una reorganización legítima dentro del mismo workspace no se bloquea (la
  corrida sube primero lo nuevo). Si se movió una carpeta entera a otro
  workspace, revisar con `--dry-run` y repetir con `--forzar-borrado`, que salta
  las dos primeras guardas pero nunca la de montaje. En el panel, los mismos
  parámetros se leen de `config.json`. Lo subido por fuentes externas
  (`logs/estado_fuentes.json`) nunca cuenta como huérfano. Montaje de carpetas de
  red: `docs/guia_montaje_smb.md`.
- **Adopta lo que ya estaba en el servidor**: si un documento coincide por nombre
  (con o sin carpeta) se registra como línea base en `logs/estado_sync.json` y no
  se vuelve a subir; los cambios posteriores se detectan por sha256.
- **Actualiza lo cambiado**: borra la copia remota exacta y sube la nueva con el
  mismo nombre que tenía en el servidor.
- **Identidad por nombre canónico completo**, no por prefijo (el matcher antiguo
  daba por subido un `.zip` porque existía un `.pdf` con el mismo número).
- **Extensiones no soportadas** (`.zip` por defecto) se ignoran y se reportan; los
  fallos se reintentan hasta `max_intentos` (3) y luego se reportan como fallidos.
- **Espera a los tres bots de normativa** (flock de `~/cr-*/logs/actualizar.lock`)
  antes de empezar, hasta `espera_max_min` minutos.
- **Resumen por Telegram** (mismo chat que los bots de normativa) y log en
  `logs/sync_AAAAMMDD_HHMM.log`.

Cron del usuario: domingos 06:30 la corrida de subida y 07:30 la corrida posterior
con `--borrar-huerfanos` (limpia documentos que quedaron en el workspace tras una
reorganización de carpetas). `crontab.txt` tiene la línea original.

---

## 🖼️ Descripciones de Imágenes con IA

Cuando activas `IMAGE_DESCRIPTION_ACTIVATE=true`, el programa:

1. Detecta imágenes (`.jpg`, `.png`, `.gif`, etc.) en tus carpetas.
2. Envía cada imagen a tu instancia local de **Ollama** con un modelo de visión (ej. `bkudler/llava-phi3`).
3. Crea un archivo de texto junto a la imagen (`.image_description.txt`) con la descripción generada.
4. Sube ese texto a InfoHub para que puedas buscar imágenes por contenido.

### Descargar el modelo en Ollama

```bash
ollama pull bkudler/llava-phi3
```

Verifica que Ollama esté corriendo:

```bash
curl http://localhost:11434/api/tags
```

---

## 🛠️ Solución de Problemas

**"Los archivos no aparecen en InfoHub"**
- Verifica que estén dentro de una **subcarpeta** (no en la raíz de la carpeta a sincronizar).
- Comprueba que `ANYTHINGLLM_API_KEY` y `ANYTHINGLLM_BASE_URL` sean correctos.
- Revisa los logs en `infohub.log`.

**"Las descripciones de imágenes fallan"**
- Confirma que Ollama está ejecutándose: `ollama serve` o `ollama list`.
- Verifica que el modelo esté descargado: `ollama pull bkudler/llava-phi3`.
- Revisa que `OLLAMA_BASE_URL` apunte a tu instancia local (`http://localhost:11434`).

---

## 📦 Distribución

Además de correr desde código fuente (`python app.py`), hay dos formas de distribuir la app:

### Instaladores (Windows y Linux)

```bash
./build_linux.sh      # dist/instaladores: .deb, .rpm, .tar.gz, instalar.sh, instalar.ps1
build_windows.bat     # dist\instaladores: infohub-file-manager-setup.exe (Inno Setup 7)
```

Todo lo que queda en `dist/instaladores` se sube a la release de GitHub. Los nombres no llevan la versión, así que `releases/latest/download/<nombre>` siempre baja la última.

Instalado, el File Manager guarda `config.json`, `.env` e `infohub.log` en la carpeta del usuario: `%APPDATA%\InfoHub File Manager` en Windows y `~/.config/infohub-file-manager` en Linux. `INFOHUB_FM_DATA_DIR` cambia esa carpeta. La primera vez que corre, una versión nueva copia ahí el `config.json` y el `.env` de un ejecutable suelto (v1.4.0 o anterior).

### Comando de instalación del piloto

La página del piloto en Infohub Chat le da a cada prospecto un comando ya armado con su URL de InfoHub y su usuario. El comando baja el instalador de la última release, lo instala sin preguntas, escribe `ANYTHINGLLM_BASE_URL` e `INFOHUB_USERNAME` en el `.env` del usuario y abre el File Manager. Así el prospecto solo tiene que escribir su contraseña.

```powershell
# Windows (PowerShell; no pide administrador)
& ([scriptblock]::Create((irm https://github.com/joseme/infohub-file-manager/releases/latest/download/instalar.ps1))) -Url 'https://infohub.ejemplo.com' -Usuario 'ana'
```

```bash
# Linux (Debian/Ubuntu con apt; Fedora/RHEL/openSUSE con dnf, yum o zypper; pide sudo)
curl -fsSL https://github.com/joseme/infohub-file-manager/releases/latest/download/instalar.sh | bash -s -- --url 'https://infohub.ejemplo.com' --usuario 'ana'
```

Los dos scripts comprueban la suma SHA-256 del instalador (`<nombre>.sha256`, que está en la misma release) y conservan el resto del `.env`, como la API key. Opciones:
- `-SoloEnv` / `--solo-env`: escribe solo el `.env`, sin instalar nada.
- `-NoAbrir` / `--no-abrir`: no abre el File Manager al terminar.

### Ejecutable suelto (PyInstaller)

`dist/infohub-file-manager` (Linux) y `dist\infohub-file-manager.exe` (Windows) también corren sin instalar, y en Linux salen además en el `.tar.gz`.

### Docker

```bash
docker compose up -d --build
```

Publica el panel en `http://localhost:8500`, montando `config.json`, `infohub.log` y `./data` como volúmenes persistentes. Ver `Dockerfile` / `docker-compose.yml`.

### Despliegue remoto

`deploy/deploy.sh` sincroniza el proyecto a un servidor remoto por `rsync` (excluyendo `venv/`, `config.json` y otros archivos locales) y levanta el contenedor con `docker compose`. Usa `deploy/config.blank.json` como plantilla si el servidor no tiene `config.json` todavía:

```bash
./deploy/deploy.sh
```

---

## 🧱 Tecnologías

- [Python](https://www.python.org/)
- [Flet](https://flet.dev/) — Framework UI multiplataforma
- [Requests](https://requests.readthedocs.io/) — Cliente HTTP
- [python-dotenv](https://saurabh-kumar.com/python-dotenv/) — Gestión de variables de entorno
- [Ollama](https://ollama.com/) — Ejecución local de modelos LLM/VLM
- [AnythingLLM](https://anythingllm.com/) — Plataforma de gestión de documentos con IA

---

## 🔒 Seguridad

- **Nunca subas tu archivo `.env`** al repositorio. Está protegido por `.gitignore`.
- Guarda tus claves API (`ANYTHINGLLM_API_KEY`) de forma segura y rota periódicamente.
- **Las variables de entorno tienen prioridad** sobre `config.json`. Si existe `ANYTHINGLLM_API_KEY` en `.env`, ese valor se usa aunque `config.json` tenga otro distinto.
- Si usas Ollama en red, asegúrate de restringir el acceso al puerto `11434`.

---

## 📄 Licencia

Este proyecto es de uso personal. Puedes adaptarlo y mejorarlo según tus necesidades.

---

## 🤝 Contribuciones

¿Tienes ideas de mejora o encontraste un bug? Siéntete libre de abrir un issue o enviar un pull request.
