# -*- mode: python ; coding: utf-8 -*-
# macOS build of Label Station -> dist/Label Station.app
# Run ./build_mac.sh instead of calling PyInstaller directly.
import os
from PyInstaller.utils.hooks import collect_submodules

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
    ['mac_app.py'], pathex=[], binaries=[], datas=datas, hiddenimports=hiddenimports,
    hookspath=[], hooksconfig={}, runtime_hooks=[], excludes=['tkinter'],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz, a.scripts, [], exclude_binaries=True,
    name='LabelStation', debug=False, bootloader_ignore_signals=False,
    strip=False, upx=False, console=False, argv_emulation=False,
    target_arch='arm64',
    codesign_identity=os.environ.get('CODESIGN_IDENTITY') or None,
    entitlements_file=None,
)
coll = COLLECT(
    exe, a.binaries, a.datas,
    strip=False, upx=False, upx_exclude=[], name='LabelStation',
)
app = BUNDLE(
    coll,
    name='Label Station.app',
    icon='assets/label_station.icns',
    bundle_identifier='com.labelstation.LabelStation',
    version='1.0.0',
    info_plist={
        'CFBundleName': 'Label Station',
        'CFBundleDisplayName': 'Label Station',
        'CFBundleVersion': '1.0.0',
        # Menu bar app: no Dock icon, no main window.
        'LSUIElement': True,
        'NSHighResolutionCapable': True,
        'NSLocalNetworkUsageDescription':
            'Label Station receives fixture patch data from grandMA3 consoles on your network.',
    },
)
