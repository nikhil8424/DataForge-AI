# Tells PyInstaller what goes into DataForge-AI.exe. Use build-exe.ps1 to run it.
from PyInstaller.utils.hooks import collect_submodules
from PyInstaller.utils.win32.versioninfo import (
    FixedFileInfo, StringFileInfo, StringStruct, StringTable, VarFileInfo, VarStruct, VSVersionInfo,
)

version = (1, 0, 0, 0)
about = VSVersionInfo(
    FixedFileInfo(filevers=version, prodvers=version),
    [
        StringFileInfo([StringTable("040904B0", [
            StringStruct("FileDescription", "DataForge-AI"),
            StringStruct("ProductName", "DataForge-AI"),
            StringStruct("FileVersion", "1.0.0"),
            StringStruct("ProductVersion", "1.0.0"),
            StringStruct("OriginalFilename", "DataForge-AI.exe"),
        ])]),
        VarFileInfo([VarStruct("Translation", [1033, 1200])]),
    ],
)
parts = Analysis(
    ["../desktop.py"],
    pathex=[".."],
    datas=[
        ("../.next-desktop", "site"),
        ("../domains", "domains"),
        ("../routing.json", "."),
        ("../.env.example", "."),
    ],
    # Loaded by name while running, so PyInstaller cannot see it. SQL scripts need it.
    hiddenimports=collect_submodules("sqlglot"),
    # The data file replaces PostgreSQL, and the rest is never used by the app. Time zone
    # tables are 600 small files that made every start three seconds longer.
    excludes=[
        "psycopg", "psycopg_binary", "alembic", "tzdata",
        "pytest", "tkinter", "matplotlib", "PIL", "IPython",
    ],
)
# Shown from the first moment until the window is ready.
start = Splash("start.png", parts.binaries, parts.datas)
EXE(
    PYZ(parts.pure),
    parts.scripts,
    start,
    start.binaries,
    parts.binaries,
    parts.datas,
    name="DataForge-AI",
    icon="icon.ico",
    version=about,
    console=False,
    upx=False,
)
