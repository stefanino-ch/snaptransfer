# -*- mode: python ; coding: utf-8 -*-

data_files_to_add = [
					('../src/gui/appIcon.ico', 'gui')
					]

a = Analysis(
    ['../src/snaptransfer.py'],
    pathex=[],
    binaries=[],
    datas=data_files_to_add,
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False)

# Add additional folders
a.datas += Tree('../src/user_help', prefix='user_help')
a.datas += Tree('../src/translations', prefix='translations')

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='snaptransfer',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='../src/gui/appIcon.ico')

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='snaptransfer')
