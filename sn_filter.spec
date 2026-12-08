# PyInstaller build spec for the SN Filter desktop app.
# Build with:  pyinstaller --clean --noconfirm sn_filter.spec
# Output:      dist/SN Filter.exe  (one file, no console window)
from PyInstaller.utils.hooks import collect_data_files

datas = collect_data_files("customtkinter")  # themes and fonts CustomTkinter loads at runtime

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=[],
    hookspath=[],
    runtime_hooks=[],
    excludes=["matplotlib", "IPython", "pytest"],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="SN Filter",
    debug=False,
    strip=False,
    upx=False,
    console=False,  # set True to see print() output and errors while debugging
    icon=None,      # e.g. "assets/sn_filter.ico"
)
