# -*- mode: python ; coding: utf-8 -*-
# Сборка: python -m PyInstaller --noconfirm ProxyCoach.spec  ->  dist/ProxyCoach.exe

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=[],
    datas=[
        ("config/default_2560x1080.json", "config"),
        ("assets/icon.ico", "assets"),
    ],
    hiddenimports=["pynput.keyboard._win32", "pynput.mouse._win32", "pynput._util.win32"],
    hookspath=[],
    runtime_hooks=[],
    # всё, что из Qt не нужно: так exe заметно легче
    excludes=[
        "PySide6.QtMultimedia", "PySide6.QtMultimediaWidgets", "PySide6.QtNetwork",
        "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtQuickWidgets", "PySide6.QtQuick3D",
        "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtWebChannel",
        "PySide6.QtPdf", "PySide6.QtCharts", "PySide6.QtDataVisualization", "PySide6.QtGraphs",
        "PySide6.Qt3DCore", "PySide6.Qt3DRender", "PySide6.QtSql", "PySide6.QtTest",
        "PySide6.QtOpenGL", "PySide6.QtOpenGLWidgets", "PySide6.QtSvg", "PySide6.QtBluetooth",
        "PySide6.QtPositioning", "PySide6.QtSensors", "PySide6.QtSerialPort",
        "matplotlib", "pytest",
    ],
    noarchive=False,
)

splash = Splash(
    "assets/splash.png",
    binaries=a.binaries,
    datas=a.datas,
    text_pos=(46, 344),
    text_size=9,
    text_color="#8a8a9c",
    minify_script=True,
    always_on_top=True,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    splash,
    splash.binaries,
    [],
    name="ProxyCoach",
    debug=False,
    strip=False,
    upx=False,
    console=False,
    icon="assets/icon.ico",
    version="version_info.txt",
)
