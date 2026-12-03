"""Tests for ConfigManager"""

import json
from pathlib import Path
from unittest.mock import patch

import pytest

from config_manager import ConfigManager, DEFAULTS, FIELDS_SCHEMA


class TestConfigManager:
    """Tests for ConfigManager loading, saving, and field access."""

    def test_load_non_existent_file_applies_defaults(self, tmp_path: Path):
        """Loading a non-existent config file should result in defaults."""
        config_path = tmp_path / "nonexistent.json"
        assert not config_path.exists()

        cm = ConfigManager(config_path)
        assert cm.get("app_title") == DEFAULTS["app_title"]
        assert cm.get("anythingllm_base_url") == "http://localhost:3000"
        assert cm.get("watched_folders_root") == ""

    def test_load_saves_to_file_roundtrip(self, tmp_path: Path):
        """Save and reload should preserve all values."""
        config_path = tmp_path / "test_config.json"
        cm = ConfigManager(config_path)

        # Modify a few values
        cm.set("app_title", "Custom Title")
        cm.set("anythingllm_api_key", "test-key-123")
        cm.set("watched_folders_root", "/some/path")
        cm.set("image_description_active", False)

        assert cm.save() is True
        assert config_path.exists()

        # Reload from the saved file
        cm2 = ConfigManager(config_path)
        assert cm2.get("app_title") == "Custom Title"
        assert cm2.get("anythingllm_api_key") == "test-key-123"
        assert cm2.get("watched_folders_root") == "/some/path"
        assert cm2.get("image_description_active") is False

    def test_load_from_valid_file(self, tmp_path: Path):
        """Loading from a config file should read all values correctly."""
        data = {
            "app_title": "My App",
            "app_port": 9000,
            "anythingllm_api_key": "key-from-file",
            "anythingllm_base_url": "https://custom.example.com",
        }
        config_path = tmp_path / "valid_config.json"
        with open(config_path, "w") as f:
            json.dump(data, f)

        cm = ConfigManager(config_path)
        assert cm.get("app_title") == "My App"
        assert cm.get("app_port") == 9000
        assert cm.get("anythingllm_api_key") == "key-from-file"

        # Missing keys should fall back to defaults
        assert cm.get("ollama_model") == "llava:latest"

    def test_load_corrupt_json_uses_defaults(self, tmp_path: Path):
        """Corrupt JSON should fall back to defaults without crashing."""
        config_path = tmp_path / "corrupt.json"
        config_path.write_text("{invalid json here}")

        cm = ConfigManager(config_path)
        # Should have loaded defaults
        assert cm.get("app_title") == DEFAULTS["app_title"]
        assert cm.get("app_port") == DEFAULTS["app_port"]

    def test_load_corrupt_json_records_error(self, tmp_path: Path):
        config_path = tmp_path / "corrupt.json"
        config_path.write_text("{invalid json here}")

        cm = ConfigManager(config_path)

        assert cm.last_error is not None

    def test_load_valid_json_clears_error(self, tmp_path: Path):
        config_path = tmp_path / "valid.json"
        config_path.write_text('{"app_port": 9999}')

        cm = ConfigManager(config_path)

        assert cm.last_error is None
        assert cm.get("app_port") == 9999

    def test_save_write_failure_returns_false(self, tmp_path: Path):
        """When the config file cannot be written, save() should return False."""
        cm = ConfigManager(tmp_path / "valid_config.json")
        cm.set("app_title", "Test")

        with patch("builtins.open", side_effect=PermissionError("No write perm")):
            assert cm.save() is False

    def test_get_default_fallback(self, tmp_path: Path):
        """get() should return the provided default when key doesn't exist."""
        cm = ConfigManager(tmp_path / "empty.json")
        assert cm.get("nonexistent_key", "fallback") == "fallback"
        assert cm.get("nonexistent_key") is None

    def test_set_and_get_all(self, tmp_path: Path):
        """set() and get_all() should work correctly."""
        cm = ConfigManager(tmp_path / "test.json")
        cm.set("watched_folders_root", "/my/folder")
        assert cm.get("watched_folders_root") == "/my/folder"

        all_config = cm.get_all()
        assert isinstance(all_config, dict)
        assert all_config["watched_folders_root"] == "/my/folder"
        # Defaults should also be present
        assert "app_title" in all_config

    def test_update(self, tmp_path: Path):
        """update() should merge provided data into config."""
        cm = ConfigManager(tmp_path / "test.json")
        cm.update({"watched_folders_root": "/updated", "app_port": 9999})

        assert cm.get("watched_folders_root") == "/updated"
        assert cm.get("app_port") == 9999
        # Other defaults should remain
        assert cm.get("app_title") == DEFAULTS["app_title"]

    def test_get_schema_returns_static_schema(self):
        """get_schema() should return the schema list."""
        schema = ConfigManager.get_schema()
        assert schema == FIELDS_SCHEMA
        assert len(schema) > 0
        # Check structure
        for field in schema:
            assert "key" in field
            assert "label" in field
            assert "type" in field

    def test_get_schema_is_independent_copy(self):
        """get_schema() should not leak mutations."""
        schema = ConfigManager.get_schema()
        schema.append({"key": "fake", "label": "Fake", "type": "text"})
        assert len(ConfigManager.get_schema()) == len(FIELDS_SCHEMA)

    def test_default_port_value(self, tmp_path: Path):
        """The default app_port should be 8500."""
        cm = ConfigManager(tmp_path / "new.json")
        assert cm.get("app_port") == 8500

    def test_save_preserves_full_json_structure(self, tmp_path: Path):
        """After save, the JSON file should contain all keys (defaults + overrides)."""
        config_path = tmp_path / "full_test.json"
        cm = ConfigManager(config_path)
        cm.set("watched_folders_root", "/infohub/docs")
        cm.set("anythingllm_api_key", "secret-abc")
        cm.save()

        with open(config_path) as f:
            saved = json.load(f)

        assert saved["watched_folders_root"] == "/infohub/docs"
        assert saved["anythingllm_api_key"] == "secret-abc"
        assert saved["app_port"] == 8500  # default preserved

    def test_set_non_string_value(self, tmp_path: Path):
        """set() should handle non-string values like int and bool."""
        cm = ConfigManager(tmp_path / "types.json")
        cm.set("app_port", 3000)
        cm.set("image_description_active", False)
        cm.save()

        cm2 = ConfigManager(tmp_path / "types.json")
        assert cm2.get("app_port") == 3000
        assert cm2.get("image_description_active") is False


class TestConfigFileFromEnv:
    """CONFIG_FILE lleva config.json fuera del código (volumen /data del contenedor)."""

    def test_config_file_env_changes_default_path(self, tmp_path: Path, monkeypatch):
        import importlib
        import config_manager

        target = tmp_path / "datos" / "config.json"
        target.parent.mkdir()
        target.write_text(json.dumps({"app_title": "Desde /data"}), encoding="utf-8")
        monkeypatch.setenv("CONFIG_FILE", str(target))
        try:
            mod = importlib.reload(config_manager)
            assert mod.CONFIG_FILE == target
            cm = mod.ConfigManager()
            assert cm.get("app_title") == "Desde /data"
            cm.set("app_title", "Guardado")
            assert cm.save() is True
            assert json.loads(target.read_text(encoding="utf-8"))["app_title"] == "Guardado"
        finally:
            monkeypatch.delenv("CONFIG_FILE")
            importlib.reload(config_manager)

    def test_without_env_uses_base_dir(self, monkeypatch):
        import importlib
        import config_manager

        monkeypatch.delenv("CONFIG_FILE", raising=False)
        monkeypatch.delenv("INFOHUB_FM_DATA_DIR", raising=False)
        mod = importlib.reload(config_manager)
        # Desde el código fuente (no congelado), los datos siguen junto al código.
        assert mod.DATA_DIR == mod.BASE_DIR
        assert mod.CONFIG_FILE == mod.BASE_DIR / "config.json"

    def test_data_dir_env(self, tmp_path: Path, monkeypatch):
        import importlib
        import config_manager

        monkeypatch.delenv("CONFIG_FILE", raising=False)
        monkeypatch.setenv("INFOHUB_FM_DATA_DIR", str(tmp_path))
        try:
            mod = importlib.reload(config_manager)
            assert mod.CONFIG_FILE == tmp_path / "config.json"
        finally:
            monkeypatch.delenv("INFOHUB_FM_DATA_DIR")
            importlib.reload(config_manager)


class TestUserDataDir:
    """Instalado, el ejecutable guarda sus datos en la carpeta del usuario."""

    def test_windows_uses_appdata(self, tmp_path: Path):
        from config_manager import user_data_dir

        assert user_data_dir("win32", {"APPDATA": str(tmp_path)}) == tmp_path / "InfoHub File Manager"

    def test_linux_uses_xdg_config(self, tmp_path: Path):
        from config_manager import user_data_dir

        assert user_data_dir("linux", {"XDG_CONFIG_HOME": str(tmp_path)}) == tmp_path / "infohub-file-manager"
        assert user_data_dir("linux", {}, home=tmp_path) == tmp_path / ".config" / "infohub-file-manager"

    def test_save_creates_the_folder(self, tmp_path: Path):
        cm = ConfigManager(tmp_path / "nueva" / "config.json")
        cm.set("app_title", "X")
        assert cm.save() is True
        assert (tmp_path / "nueva" / "config.json").is_file()


class TestMigratePortableConfig:
    """La configuración de un ejecutable suelto (v1.4.0) pasa a la carpeta del usuario."""

    def test_copies_config_and_env_once(self, tmp_path: Path):
        from config_manager import migrate_portable_config

        base, data = tmp_path / "exe", tmp_path / "datos"
        base.mkdir()
        (base / "config.json").write_text('{"app_title": "Viejo"}', encoding="utf-8")
        (base / ".env").write_text("APP_PORT=8600\n", encoding="utf-8")
        assert migrate_portable_config(data, base) is True
        assert json.loads((data / "config.json").read_text(encoding="utf-8"))["app_title"] == "Viejo"
        assert (data / ".env").read_text(encoding="utf-8") == "APP_PORT=8600\n"

        # Una configuración ya guardada en la carpeta del usuario no se pisa.
        (data / "config.json").write_text('{"app_title": "Nuevo"}', encoding="utf-8")
        assert migrate_portable_config(data, base) is False
        assert json.loads((data / "config.json").read_text(encoding="utf-8"))["app_title"] == "Nuevo"

    def test_same_folder_does_nothing(self, tmp_path: Path):
        from config_manager import migrate_portable_config

        (tmp_path / "config.json").write_text("{}", encoding="utf-8")
        assert migrate_portable_config(tmp_path, tmp_path) is False
