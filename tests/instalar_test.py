"""packaging/instalar.sh: el comando de la página del piloto deja la conexión
en el .env del usuario. Se prueba con --solo-env (no instala nada)."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "packaging" / "instalar.sh"

pytestmark = pytest.mark.skipif(shutil.which("bash") is None, reason="hace falta bash")


def run(tmp_path: Path, *args: str) -> subprocess.CompletedProcess:
    env = {**os.environ, "XDG_CONFIG_HOME": str(tmp_path)}
    # Igual que el comando del piloto: el script llega por la entrada estándar.
    return subprocess.run(
        ["bash", "-s", "--", *args, "--solo-env"],
        input=SCRIPT.read_text(encoding="utf-8"),
        env=env,
        capture_output=True,
        text=True,
    )


def env_file(tmp_path: Path) -> Path:
    return tmp_path / "infohub-file-manager" / ".env"


def test_writes_url_and_username(tmp_path: Path):
    r = run(tmp_path, "--url", "https://infohub.ejemplo.com/", "--usuario", "ana.p")
    assert r.returncode == 0, r.stderr
    assert env_file(tmp_path).read_text(encoding="utf-8") == (
        "ANYTHINGLLM_BASE_URL=https://infohub.ejemplo.com\nINFOHUB_USERNAME=ana.p\n"
    )
    assert env_file(tmp_path).stat().st_mode & 0o777 == 0o600


def test_keeps_other_settings(tmp_path: Path):
    env_file(tmp_path).parent.mkdir(parents=True)
    env_file(tmp_path).write_text(
        "ANYTHINGLLM_API_KEY=abc\nANYTHINGLLM_BASE_URL=http://viejo\nINFOHUB_USERNAME=otro\nAPP_PORT=8600\n",
        encoding="utf-8",
    )
    r = run(tmp_path, "--url", "http://192.168.1.5:3001")
    assert r.returncode == 0, r.stderr
    assert env_file(tmp_path).read_text(encoding="utf-8") == (
        "ANYTHINGLLM_API_KEY=abc\nAPP_PORT=8600\nANYTHINGLLM_BASE_URL=http://192.168.1.5:3001\n"
    )


def test_the_app_reads_it(tmp_path: Path):
    from dotenv import dotenv_values

    run(tmp_path, "--url", "https://infohub.ejemplo.com", "--usuario", "ana@empresa.com")
    assert dotenv_values(env_file(tmp_path)) == {
        "ANYTHINGLLM_BASE_URL": "https://infohub.ejemplo.com",
        "INFOHUB_USERNAME": "ana@empresa.com",
    }


@pytest.mark.parametrize(
    "args",
    [
        [],
        ["--url", "infohub.ejemplo.com"],
        ["--url", "https://x.com/$(id)"],
        ["--url", "https://x.com/a b"],
        ["--url", "https://x.com", "--usuario", "a'b"],
        ["--url", "https://x.com", "--usuario", "a;rm"],
    ],
)
def test_rejects_unsafe_values(tmp_path: Path, args):
    r = run(tmp_path, *args)
    assert r.returncode != 0
    assert not env_file(tmp_path).exists()
