# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller build definition for the windowed game executable."""

from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files

project_root = Path(SPECPATH).parent
source_root = project_root / "src"
entry_point = source_root / "philippine_governance_simulator" / "__main__.py"

# pygame_gui ships its default theme and translation files as package data.
# The HUD bundles the Material Icons Outlined font and its license as well.
ui_assets = source_root / "philippine_governance_simulator" / "ui" / "assets"
datas = collect_data_files("pygame_gui") + [
    (str(ui_assets), "philippine_governance_simulator/ui/assets"),
]

analysis = Analysis(
    [str(entry_point)],
    pathex=[str(source_root)],
    binaries=[],
    datas=datas,
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(analysis.pure)

executable = EXE(
    pyz,
    analysis.scripts,
    analysis.binaries,
    analysis.datas,
    [],
    name="Philippine Governance Simulator",
    version=str(project_root / "packaging" / "version_info.txt"),
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
