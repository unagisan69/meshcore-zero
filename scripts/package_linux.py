#!/usr/bin/env python3
"""Build the separate Debian 13 ARM64 Linux/uConsole package on its target."""
import os
import hashlib
from pathlib import Path
import platform
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]

def main():
    if platform.machine() not in ('aarch64','arm64') or sys.version_info[:2]!=(3,13) or sys.platform!='linux':
        raise SystemExit('Build on ARM64 Debian 13 / Python 3.13')
    from_version=(ROOT/'meshcore_zero/__init__.py').read_text().split('__version__ = "')[1].split('"')[0]
    version=from_version+'+linux4'
    stage=ROOT/'build/linux-stage';runtime=ROOT/'build/linux-runtime'
    fingerprint=hashlib.sha256((ROOT/'requirements-radio.lock').read_bytes()).hexdigest()
    if not (runtime/'.complete').exists() or (runtime/'.complete').read_text()!=fingerprint:
        if runtime.exists():shutil.rmtree(runtime)
        subprocess.run([sys.executable,'-m','pip','install','--only-binary=:all:','--target',str(runtime),'-r',str(ROOT/'requirements-radio.lock')],check=True)
        (runtime/'.complete').write_text(fingerprint)
    if stage.exists():shutil.rmtree(stage)
    app=stage/'usr/share/meshcore-zero-linux';app.mkdir(parents=True)
    for name in ('meshcore_zero','vendor','assets'):
        shutil.copytree(ROOT/name,app/name,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    shutil.copytree(runtime,app/'runtime',ignore=shutil.ignore_patterns('__pycache__','*.pyc','.complete'))
    # Runtime entry points must not retain the private build virtualenv path.
    for entry in (app/'runtime/bin').glob('*'):
        if entry.is_file():
            data=entry.read_bytes();first,sep,rest=data.partition(b'\n')
            if first.startswith(b'#!') and b'python' in first:
                entry.write_bytes(b'#!/usr/bin/env python3\n'+rest)
    for name in ('LICENSE','THIRD_PARTY_NOTICES.md'):shutil.copy2(ROOT/name,app/name)
    def write(path,text,mode=0o644):
        target=stage/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_text(text);target.chmod(mode)
    write('usr/bin/meshcore-zero-linux','#!/bin/sh\ncd /usr/share/meshcore-zero-linux\nexec python3 -m meshcore_zero --desktop --hardware aio-v2 "$@"\n',0o755)
    write('usr/share/applications/meshcore-zero-linux.desktop','''[Desktop Entry]
Type=Application
Name=MeshCore Zero Linux
Comment=Standalone MeshCore for uConsole AIO v2
Exec=meshcore-zero-linux
Icon=meshcore-zero-linux
Terminal=false
StartupWMClass=meshcore-zero-linux
Categories=Network;HamRadio;
''')
    icon=stage/'usr/share/icons/hicolor/512x512/apps/meshcore-zero-linux.png';icon.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/'packaging/icon.png',icon)
    write('DEBIAN/control',f'''Package: meshcore-zero-linux
Version: {version}
Architecture: arm64
Maintainer: unagisan69 <unagisan69@users.noreply.github.com>
Section: net
Priority: optional
Depends: python3 (>= 3.13), python3 (<< 3.14), python3-pil, python3-numpy, python3-spidev, chromium, psmisc, raspi-utils, pulseaudio-utils | pipewire-bin
Homepage: https://github.com/unagisan69/meshcore-zero
Description: MeshCore Zero Linux desktop for uConsole AIO v2
 Standalone SX1262 messaging with a desktop window and paired web access.
''')
    out=ROOT/'dist'/f'meshcore-zero-linux_{version}_arm64.deb';out.parent.mkdir(exist_ok=True)
    subprocess.run(['dpkg-deb','-Zgzip','--root-owner-group','--build',str(stage),str(out)],check=True)
    print(out)
if __name__=='__main__':main()
