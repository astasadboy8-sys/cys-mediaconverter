# -*- mode: python ; coding: utf-8 -*-

from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs, collect_submodules, collect_all

block_cipher = None

datas = [
    ('app_icon.ico', '.'),
    ('app_icon.png', '.'),
    ('web', 'web'),
]
datas += collect_data_files('customtkinter')
datas += collect_data_files('tkinterdnd2')

binaries = [
    ('bin/ffmpeg.exe', 'bin'),
]
binaries += collect_dynamic_libs('tkinterdnd2')

hiddenimports = [
    'flask',
    'werkzeug',
    'werkzeug.serving',
    'jinja2',
    'server',
    'customtkinter',
    'tkinterdnd2',
    'darkdetect',
    'PIL',
    'PIL.Image',
    'PIL.ImageOps',
    'converter_engine',
    'gui',
    'convert_cli',
]
hiddenimports += collect_submodules('customtkinter')
hiddenimports += collect_submodules('tkinterdnd2')

try:
    d, b, h = collect_all('webview')
    datas += d
    binaries += b
    hiddenimports += h
except Exception:
    hiddenimports += collect_submodules('webview')

a = Analysis(
    ['main.py'],
    pathex=['.'],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['unittest', 'pytest'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='CypressMediaConverter',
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
    icon='app_icon.ico',
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='CypressMediaConverter_Installed',
)
