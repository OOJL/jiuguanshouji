#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Fetch the pinned upstream, apply our overlay, build and verify an APK."""
from pathlib import Path
import hashlib, os, platform, shutil, subprocess, sys, zipfile

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = 'https://github.com/doomedskull1011/SillyTavernAndroid.git'
TAG = 'v2.0.0'
COMMIT_PREFIX = '66f63d1'
WORK = ROOT / 'work/upstream'
OUT = ROOT / 'dist'

def run(cmd, cwd=None, capture=False):
    print('+', ' '.join(map(str, cmd)), flush=True)
    p = subprocess.run(list(map(str,cmd)), cwd=cwd, check=True, text=True, capture_output=capture)
    return p.stdout.strip() if capture else None

def main():
    if not shutil.which('git') or not shutil.which('java'):
        raise SystemExit('Install Git, Git LFS and JDK 17, or use the GitHub Actions workflow.')
    sdk = os.environ.get('ANDROID_HOME') or os.environ.get('ANDROID_SDK_ROOT')
    if not sdk:
        guess = Path.home() / ('AppData/Local/Android/Sdk' if os.name=='nt' else 'Library/Android/sdk' if sys.platform=='darwin' else 'Android/Sdk')
        if guess.is_dir(): sdk = str(guess)
    if not sdk or not (Path(sdk) / 'platforms/android-34/android.jar').is_file():
        raise SystemExit('Android SDK platform 34 is required. Set ANDROID_HOME.')
    os.environ['ANDROID_HOME'] = sdk
    os.environ['ANDROID_SDK_ROOT'] = sdk
    run(['git','lfs','version'])
    # Rebuild a fresh checkout; do not touch any user's existing repository or data.
    if WORK.exists():
        raise SystemExit(f'Build checkout already exists: {WORK}. Rename or delete work/upstream before another build.')
    WORK.parent.mkdir(parents=True,exist_ok=True)
    run(['git','clone','--branch',TAG,'--depth','1',UPSTREAM,WORK])
    commit = run(['git','rev-parse','HEAD'],WORK,True)
    if not commit.startswith(COMMIT_PREFIX):
        raise SystemExit(f'Unexpected upstream commit: {commit}; review before building.')
    run(['git','lfs','pull'],WORK)
    assets = WORK / 'app/src/main/assets'
    for filename in ('payload.zip','git.zip','npm.zip'):
        p=assets/filename
        if not p.is_file() or not zipfile.is_zipfile(p):
            raise SystemExit(f'Invalid or missing LFS payload: {p}')
        with zipfile.ZipFile(p) as z:
            if not z.namelist(): raise SystemExit(f'Empty payload: {p}')
    libs=list((WORK/'app/src/main/jniLibs/arm64-v8a').glob('*.so'))
    if not libs: raise SystemExit('ARM64 native runtime missing.')
    for p in libs:
        with p.open('rb') as f:
            if f.read(4)!=b'\x7fELF': raise SystemExit(f'Invalid native library or LFS pointer: {p}')
    run([sys.executable, ROOT/'scripts/apply_overlay.py',WORK])
    # Default debug signing is local to this build environment. Optional release signing
    # uses existing environment secrets, never includes passwords or keys in output.
    props = ['TAVERN_KEYSTORE','TAVERN_STORE_PASSWORD','TAVERN_KEY_ALIAS','TAVERN_KEY_PASSWORD']
    values=[os.environ.get(k) for k in props]
    if any(values) and not all(values): raise SystemExit('Provide all four signing variables or none.')
    release=all(values)
    signing_file=WORK/'keystore.properties'
    def esc(s): return s.replace('\\','\\\\').replace('\n','\\n').replace('\r','\\r').replace('=','\\=').replace(':','\\:').replace(' ','\\ ')
    if release:
        key=Path(values[0]).expanduser().resolve()
        if not key.is_file(): raise SystemExit('Signing keystore does not exist.')
        signing_file.write_text('\n'.join(f'{k}={esc(v)}' for k,v in zip(('storeFile','storePassword','keyAlias','keyPassword'),(str(key),*values[1:])))+'\n',encoding='ascii',errors='backslashreplace')
    try:
        if os.name=='nt': cmd=['cmd.exe','/d','/c','gradlew.bat']
        else: cmd=['bash','gradlew']
        run(cmd+['--no-daemon', 'assembleRelease' if release else 'assembleDebug'], WORK)
    finally:
        if signing_file.exists(): signing_file.unlink()
    variant='release' if release else 'debug'
    apk=WORK/f'app/build/outputs/apk/{variant}/app-{variant}.apk'
    if not apk.is_file(): raise SystemExit('Expected APK output missing.')
    with zipfile.ZipFile(apk) as z:
        files=set(z.namelist())
        required={'AndroidManifest.xml','classes.dex','assets/payload.zip','assets/git.zip','assets/npm.zip'}
        if not required<=files or not any(n.startswith('lib/arm64-v8a/') and n.endswith('.so') for n in files):
            raise SystemExit('APK does not contain all required assets and ARM64 runtime.')
    tool_dirs=sorted((Path(sdk)/'build-tools').glob('*'),reverse=True)
    sign_tool=next((p/('apksigner.bat' if os.name=='nt' else 'apksigner') for p in tool_dirs if (p/('apksigner.bat' if os.name=='nt' else 'apksigner')).is_file()),None)
    if not sign_tool: raise SystemExit('Install Android SDK Build Tools (apksigner).')
    run(['cmd.exe','/d','/c',sign_tool,'verify','--verbose',apk] if os.name=='nt' else [sign_tool,'verify','--verbose',apk])
    OUT.mkdir(exist_ok=True)
    name=f'HyperOS-Tavern-2.0.0-hyperos.2-{variant}.apk'
    dest=OUT/name
    shutil.copy2(apk,dest)
    with dest.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
    (OUT/(name+'.sha256')).write_text(f'{digest}  {name}\n',encoding='ascii')
    (OUT/'BUILD-INFO.txt').write_text(f'Upstream: {UPSTREAM}\nTag: {TAG}\nCommit: {commit}\nVariant: {variant}\nApp ID: dev.aibo.hyperostavern\nArchitecture: arm64-v8a\n',encoding='utf-8')
    print(f'APK: {dest}\nSHA256: {digest}')

if __name__=='__main__': main()
