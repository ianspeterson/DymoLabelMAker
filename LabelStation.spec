# -*- mode: python ; coding: utf-8 -*-
import os

from PyInstaller.utils.hooks import collect_submodules

block_cipher = None

datas = [
    ('templates', 'templates'),
    ('static', 'static'),
    ('assets', 'assets'),
    ('ma_plugins', 'ma_plugins'),
    ('README.md', '.'),
]

# Ship the default label template so a fresh install can print before the user
# uploads one of their own.
if os.path.exists('LabelTemplate_2026_Python.dymo'):
    datas.append(('LabelTemplate_2026_Python.dymo', '.'))

hiddenimports = []
hiddenimports += collect_submodules('flask')
hiddenimports += collect_submodules('jinja2')
hiddenimports += collect_submodules('werkzeug')
hiddenimports += collect_submodules('requests')

a = Analysis(
    ['app.py'], pathex=[], binaries=[], datas=datas, hiddenimports=hiddenimports,
    hookspath=[], hooksconfig={}, runtime_hooks=[], excludes=[],
    win_no_prefer_redirects=False, win_private_assemblies=False,
    cipher=block_cipher, noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz, a.scripts, [], exclude_binaries=True,
    name='LabelStation', debug=False, bootloader_ignore_signals=False,
    strip=False, upx=True, console=True,
    icon='assets/label_station.ico',
)
coll = COLLECT(
    exe, a.binaries, a.zipfiles, a.datas,
    strip=False, upx=True, upx_exclude=[], name='LabelStation',
)
