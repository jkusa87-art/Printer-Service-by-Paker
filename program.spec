# PyInstaller: pyinstaller program.spec
import sys
from PyInstaller.utils.hooks import collect_all, collect_submodules, copy_metadata
sys.path.insert(0, "desktop")
from wersja import WERSJA
d, b, h = [("web", "web"), ("desktop/silnik/epson.toml", "silnik"), ("desktop/silnik/canon.json", "silnik"), ("desktop/silnik/liczniki.json", "silnik"), ("sterownik/USBPcapSetup-1.5.4.0.exe", "sterownik")], [], ["epson_print_conf", "epson_usb_bridge"]
for m in ("pysnmp", "epson_usb", "pysnmp_sync_adapter", "epson_escp2", "pyprintlpr"):
    x = collect_all(m); d += x[0]; b += x[1]; h += x[2]
h += collect_submodules("webview.platforms") if sys.platform == "win32" else []
wersja = None
if sys.platform == "win32":
    from PyInstaller.utils.win32.versioninfo import (FixedFileInfo, StringFileInfo, StringStruct, StringTable,
                                                     VarFileInfo, VarStruct, VSVersionInfo)
    n = tuple(map(int, WERSJA.split("."))) + (0,)
    wersja = VSVersionInfo(ffi=FixedFileInfo(filevers=n, prodvers=n), kids=[
        StringFileInfo([StringTable("040904B0", [StringStruct(k, v) for k, v in {
            "CompanyName": "PakerSoft", "FileDescription": "Printer Service by Paker", "FileVersion": WERSJA,
            "ProductName": "Printer Service by Paker", "ProductVersion": WERSJA,
            "LegalCopyright": "Copyright © 2026 PakerSoft (pakersoft.com) – AGPL v3"}.items()])]),
        VarFileInfo([VarStruct("Translation", [0x0409, 1200])])])
a = Analysis(["desktop/main.py"], pathex=["desktop", "desktop/silnik"], datas=d, binaries=b, hiddenimports=h,
             excludes=["tkinter", "pytest", "playwright"])
exe = EXE(PYZ(a.pure), a.scripts, exclude_binaries=True, name="PakerPrinterService", console=False,
          icon="installer/program.ico", version=wersja)
COLLECT(exe, a.binaries, a.datas, name="PakerPrinterService")
