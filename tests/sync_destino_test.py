"""--config de sync_bot: subir a otro InfoHub (p. ej. las bases de referencia en sc2)."""

import json
import os

import pytest

import sync_bot


def _clave(tmp_path, contenido="clave-de-prueba", modo=0o600):
    ruta = tmp_path / "sc2.key"
    ruta.write_text(contenido + "\n", encoding="utf8")
    os.chmod(ruta, modo)
    return ruta


def test_sin_destino_no_toca_el_entorno(tmp_path):
    env = {}
    assert sync_bot.aplicar_destino({}, tmp_path, env) is None
    assert env == {}


def test_fija_url_y_clave(tmp_path):
    _clave(tmp_path)
    env = {}
    cfg = {"infohub_url": "https://sc2.example.com:3001/", "api_key_archivo": "sc2.key"}
    assert sync_bot.aplicar_destino(cfg, tmp_path, env) is None
    assert env == {
        "ANYTHINGLLM_BASE_URL": "https://sc2.example.com:3001",
        "ANYTHINGLLM_API_KEY": "clave-de-prueba",
    }


def test_exige_permisos_600(tmp_path):
    _clave(tmp_path, modo=0o644)
    env = {}
    cfg = {"infohub_url": "https://sc2.example.com:3001", "api_key_archivo": "sc2.key"}
    assert "600" in sync_bot.aplicar_destino(cfg, tmp_path, env)
    assert env == {}


@pytest.mark.parametrize(
    "cfg",
    [{"infohub_url": "https://sc2.example.com:3001"}, {"api_key_archivo": "sc2.key"}],
)
def test_url_y_clave_van_juntas(tmp_path, cfg):
    assert "juntos" in sync_bot.aplicar_destino(cfg, tmp_path, {})


def test_clave_vacia_o_faltante(tmp_path):
    cfg = {"infohub_url": "https://sc2.example.com:3001", "api_key_archivo": "sc2.key"}
    assert "no se pudo leer" in sync_bot.aplicar_destino(cfg, tmp_path, {})
    _clave(tmp_path, contenido="")
    assert "vacío" in sync_bot.aplicar_destino(cfg, tmp_path, {})


def test_config_explicita_inexistente_falla(tmp_path):
    with pytest.raises(SystemExit):
        sync_bot.cargar_bot_config(tmp_path / "no-existe.json")


def test_config_explicita_mezcla_con_los_defectos(tmp_path):
    ruta = tmp_path / "sync_bot.sc2.json"
    ruta.write_text(json.dumps({"carpetas": ["Tributación CR"], "estado": "logs/estado_sync_sc2.json"}))
    cfg = sync_bot.cargar_bot_config(ruta)
    assert cfg["carpetas"] == ["Tributación CR"]
    assert cfg["estado"] == "logs/estado_sync_sc2.json"
    assert cfg["max_intentos"] == sync_bot.DEFAULTS_BOT["max_intentos"]
