"""
ConfigManager - Loads and saves app configuration from config.json
"""

import json
import logging
import os
import sys
from pathlib import Path

logger = logging.getLogger(__name__)

# PyInstaller onefile: __file__ resolves inside the ephemeral _MEIPASS extraction
# dir, so assets/ must be anchored to the real executable's location instead.
# resolve(): instalado, /usr/bin/infohub-file-manager es un enlace a /opt/...
BASE_DIR = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).parent
FROZEN = bool(getattr(sys, "frozen", False))
APP_DIR_NAME = "InfoHub File Manager"


def user_data_dir(platform: str = sys.platform, env=os.environ, home: Path | None = None) -> Path:
    """Carpeta de datos del usuario: config.json, .env e infohub.log.

    El ejecutable instalado (Setup.exe, .deb, .rpm) vive en una carpeta que el
    usuario no puede escribir (/opt, Program Files), así que sus datos van aquí.
    """
    home = home or Path.home()
    if platform.startswith("win"):
        base = env.get("APPDATA")
        return (Path(base) if base else home / "AppData" / "Roaming") / APP_DIR_NAME
    if platform == "darwin":
        return home / "Library" / "Application Support" / APP_DIR_NAME
    base = env.get("XDG_CONFIG_HOME")
    return (Path(base) if base else home / ".config") / "infohub-file-manager"


def resolve_data_dir() -> Path:
    """INFOHUB_FM_DATA_DIR manda; el ejecutable usa la carpeta del usuario y el
    código fuente (desarrollo, contenedor) su propia carpeta, como siempre."""
    if os.getenv("INFOHUB_FM_DATA_DIR"):
        return Path(os.environ["INFOHUB_FM_DATA_DIR"])
    return user_data_dir() if FROZEN else BASE_DIR


def migrate_portable_config(data_dir: Path, base_dir: Path) -> bool:
    """Hasta la v1.4.0 el ejecutable guardaba config.json y .env junto a sí
    mismo. La primera vez que corre una versión nueva desde esa carpeta, los
    copia a la de datos para no perder la configuración. Devuelve si copió."""
    if data_dir == base_dir:
        return False
    copied = False
    for name in ("config.json", ".env"):
        old, new = base_dir / name, data_dir / name
        if old.is_file() and not new.exists():
            try:
                data_dir.mkdir(parents=True, exist_ok=True)
                new.write_bytes(old.read_bytes())
                copied = True
            except OSError as e:
                logger.warning(f"No se pudo copiar {old} a {new}: {e}")
    return copied


DATA_DIR = resolve_data_dir()
if FROZEN:
    migrate_portable_config(DATA_DIR, BASE_DIR)
# CONFIG_FILE permite guardarlo en otro lado, p. ej. en el volumen /data del
# contenedor (instalador de InfoHub): así sobrevive a reconstruir la imagen.
CONFIG_FILE = Path(os.getenv("CONFIG_FILE") or DATA_DIR / "config.json")

DEFAULTS = {
    "app_title": "InfoHub File Manager",
    "app_port": 8500,
    "log_level": "INFO",
    "log_file": "infohub.log",
    "anythingllm_api_key": "",
    "anythingllm_base_url": "http://localhost:3000",
    "ollama_base_url": "http://localhost:11434",
    "ollama_model": "llava:latest",
    "image_description_active": True,
    "watched_folders_root": "",
    # Se administran fuera del file manager (piloto de Infohub Chat).
    "protected_workspaces": "tributacion, odoo17",
}

FIELDS_SCHEMA = [
    {"key": "app_title", "label": "Titulo de la App", "type": "text"},
    {"key": "app_port", "label": "Puerto", "type": "number"},
    {"key": "anythingllm_api_key", "label": "API Key InfoHub", "type": "password"},
    {"key": "anythingllm_base_url", "label": "URL InfoHub", "type": "text"},
    {"key": "ollama_base_url", "label": "URL Ollama", "type": "text"},
    {"key": "ollama_model", "label": "Modelo Ollama", "type": "text"},
    {"key": "image_description_active", "label": "Descripciones de Imagenes", "type": "bool"},
    {"key": "watched_folders_root", "label": "Carpeta a sincronizar", "type": "text"},
    {"key": "protected_workspaces", "label": "Workspaces protegidos (separados por coma)", "type": "text"},
    {"key": "log_level", "label": "Nivel de Log", "type": "select", "options": ["DEBUG", "INFO", "WARNING", "ERROR"]},
    {"key": "log_file", "label": "Archivo de Log", "type": "text"},
]


class ConfigManager:
    def __init__(self, config_path=None):
        self.config_path = Path(config_path) if config_path else CONFIG_FILE
        self._config = {}
        self.last_error = None
        self.load()

    def load(self):
        try:
            if self.config_path.exists():
                with open(self.config_path, "r", encoding="utf-8") as f:
                    self._config = json.load(f)
                logger.info(f"Config loaded from {self.config_path}")
            else:
                self._config = {}
                logger.warning("No config file found, using defaults")
        except Exception as e:
            logger.error(f"Error loading config: {e}")
            self._config = {}
            self.last_error = str(e)

        for key, value in DEFAULTS.items():
            if key not in self._config:
                self._config[key] = value

    def save(self):
        try:
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(self._config, f, indent=2, ensure_ascii=False)
            logger.info(f"Config saved to {self.config_path}")
            return True
        except Exception as e:
            logger.error(f"Error saving config: {e}")
            return False

    def get(self, key, default=None):
        return self._config.get(key, default)

    def set(self, key, value):
        self._config[key] = value

    def get_all(self):
        return dict(self._config)

    def update(self, data: dict):
        self._config.update(data)

    @staticmethod
    def get_schema():
        # Copia: quien la modifique no altera el esquema compartido.
        return [dict(field) for field in FIELDS_SCHEMA]
