# PyInstaller spec for Quill GitHub.
import os
from PyInstaller.utils.hooks import collect_all

quill_datas, quill_binaries, quill_hiddenimports = collect_all("quill")
nacl_datas, nacl_binaries, nacl_hiddenimports = collect_all("nacl")

a = Analysis(
    ["launcher.py"],
    pathex=[],
    binaries=quill_binaries + nacl_binaries,
    datas=quill_datas + nacl_datas,
    hiddenimports=quill_hiddenimports + nacl_hiddenimports,
    excludes=["torch", "numpy.f2py", "PIL", "Pillow", "matplotlib", "scipy"],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, exclude_binaries=True, name="QuillGitHub", console=False)
coll = COLLECT(exe, a.binaries, a.datas, name="QuillGitHub", upx=False)
