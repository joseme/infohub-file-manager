# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_all

datas, binaries, hiddenimports = [], [], []
for pkg in ("flet", "flet_web"):
    d, b, h = collect_all(pkg)
    datas += d
    binaries += b
    hiddenimports += h

a = Analysis(
    ["app.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports + ["dotenv", "requests"],
    hookspath=[],
    runtime_hooks=[],
    excludes=["pytest", "unittest", "IPython", "matplotlib", "numpy", "scipy", "pandas"],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="infohub-file-manager",
    debug=False,
    bootloader_ignore_signals=False,
    strip=True,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    # Con consola: es la ventana que se cierra para salir del File Manager
    # (la interfaz corre en el navegador).
    console=True,
    # Ícono del .exe en Windows; en Linux PyInstaller lo ignora (el .deb y el
    # .rpm llevan su propio ícono).
    icon="packaging/icons/infohub-file-manager.ico",
)
