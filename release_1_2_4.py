#!/usr/bin/env python3
"""Build unpublished 1.2.4 candidates from pinned 1.2.3 guest media."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import urllib.request
import zipfile

from release_1_2_3 import sha, plain_manual, archive, unpack, source_files
from prepare_release_1_2_2 import source as modem_source, REVISION
from patch_tcpser_ports import patch as patch_modem

ROOT = Path(__file__).resolve().parent
BASES = {
 'common': ('rcpm-v1.2.3-common.zip','41e808b87ef4dbd8fd24c7f38cf0d40a6983e53dd325a5bfe92d035fa93964b9'),
 'macos-arm64': ('rcpm-v1.2.3-macos-arm64.zip','c13063d6d5d9c674b82cdb5e3d8bccf274b81caedde2012acdb995fb2abc74fe'),
 'linux-arm64': ('rcpm-v1.2.3-linux-arm64.tar.gz','371de792d30ccd0ee268b93fe447634c63c8adc57fa8c56a93c378edf3e46b88'),
 'linux-x64': ('rcpm-v1.2.3-linux-x64.tar.gz','2b05e63c14304ac108411b4ff745d01b2b1012d6dec50e41fe6435b41b81f4e2'),
 'windows-x64': ('rcpm-v1.2.3-windows-x64.zip','0b11ff6d2bebe22a3dc60d102ed41136110390c5d187149b17e1f35ca2d15086')}


def run(*args, **kwargs):
    return subprocess.run([p.as_posix() if isinstance(p,Path) else str(p) for p in args],check=True,**kwargs)


def fetch(platform, inputs):
    inputs.mkdir(parents=True,exist_ok=True)
    name, digest = BASES[platform]; path=inputs/name
    if not path.exists():
        run('gh','release','download','v1.2.3','--repo','CPMArchives/rcpm-cpmsim','--pattern',name,'--dir',inputs)
    if sha(path)!=digest: raise ValueError('Published base mismatch: '+name)
    return path


def refresh_docs(root):
    for name in ('SYSOP-GUIDE','USER-GUIDE'):
        src=ROOT/'docs'/(name+'.md')
        shutil.copy2(src,root/'docs'/src.name)
        (root/'docs'/(name+'.DOC')).write_text(plain_manual(src.read_text(encoding='utf-8')),encoding='ascii')
    for name in ('INSTALLATION.DOC','DISK-IMAGES.DOC'):
        shutil.copy2(ROOT/'packaging'/name,root/'docs'/name)
    for name in ('automatic-port-selection.md','RELEASE-NOTES-1.2.4.md'):
        shutil.copy2(ROOT/'docs'/name,root/'docs'/name)
    shutil.copy2(ROOT/'docs/RELEASE-NOTES-1.2.4.md',root/'docs/RELEASE-NOTES.md')
    project=root/'source/rcpm'
    if project.exists(): shutil.rmtree(project)
    for name in source_files():
        src=ROOT/name
        if src.is_file():
            dst=project/name;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)


def windows_build(root, work, cygwin):
    if not cygwin: raise ValueError('Windows build requires --cygwin')
    os.environ['PATH']=str(cygwin/'bin')+os.pathsep+os.environ['PATH']
    def posix(path):
        return subprocess.check_output([str(cygwin/'bin/cygpath.exe'),'-u',str(path)],text=True).strip()
    # Build through Cygwin Python so POSIX compiler argv is never reparsed as
    # a Windows command line (notably the quoted CONFDIR/DISKSDIR macros).
    bash=cygwin/'bin/bash.exe'
    run(bash,'-lc','python3 "$1" "$2" --toolchain / --output "$3"','runtime',
        posix(ROOT/'build_windows_runtime.py'),posix(root/'source/upstream/z80pack'),posix(work/'emulator'))
    helper=work/'build_windows_tools.py'
    helper.write_text("import sys\nfrom pathlib import Path\nsys.path.insert(0,sys.argv[1])\n"
        "from windows.build_support import build_launcher,build_probe\n"
        "w=Path(sys.argv[2])\nbuild_launcher(Path('/'),w/'launcher')\n"
        "build_probe(Path('/'),w/'probe',w/'emulator/host.o')\n")
    run(bash,'-lc','python3 "$1" "$2" "$3"','launcher',posix(helper),posix(ROOT),posix(work))
    shutil.copy2(work/'emulator/cpmsim.exe',root/'runtime/cpmsim.exe')
    shutil.copy2(work/'launcher/rcpm.exe',root/'runtime/rcpm.exe')
    shutil.copy2(work/'probe/host-probe.exe',root/'qualification/host-probe.exe')
    source=work/'tcpser'
    modem_source(root/'source/tcpser-upstream.tar.gz',source);patch_modem(source)
    run(bash,'-lc','cd "$1" && make CC=gcc CFLAGS="-O2 -Wall -static-libgcc"','build',posix(source))
    shutil.copy2(source/'tcpser.exe',root/'runtime/tcpser.exe')
    shutil.copy2(cygwin/'bin/cygwin1.dll',root/'runtime/cygwin1.dll')
    installed=(cygwin/'etc/setup/installed.db').read_text()
    filename=next(line.split()[1] for line in installed.splitlines() if line.startswith('cygwin '))
    version=filename.removeprefix('cygwin-').split('.tar')[0]
    url='https://mirrors.kernel.org/sourceware/cygwin/src/release/cygwin/'
    name='cygwin-'+version+'-src.tar.xz'
    target=root/'source/cygwin-source.tar.xz'
    urllib.request.urlretrieve(url+name,target)
    rows=urllib.request.urlopen(url+'sha512.sum').read().decode().splitlines()
    checks={r.split()[1].lstrip('*'):r.split()[0] for r in rows if len(r.split())==2}
    if hashlib.sha512(target.read_bytes()).hexdigest()!=checks.get(name): raise ValueError('Cygwin source mismatch')
    return source


def build(platform, inputs, output, cygwin=None):
    output.mkdir(parents=True,exist_ok=False)
    base=fetch(platform,inputs)
    root=unpack(base,output/'expanded',platform)
    manifest_path=root/('COMMON-MANIFEST.json' if platform=='common' else 'metadata/MANIFEST.json')
    original=json.loads(manifest_path.read_text())
    oldfiles=original if platform=='common' else {**original['common'],**original['host']}
    retained={n:h for n,h in oldfiles.items() if n.startswith(('disks/','drivers/'))}
    work=output/'native';work.mkdir()
    if platform!='common':
        if platform=='windows-x64':
            native_path=os.environ['PATH']
            try:source=windows_build(root,work,cygwin)
            finally:os.environ['PATH']=native_path
        else:
            run('python3',ROOT/'build_modem_runtime.py',root/'source/upstream/z80pack',work/'cpmsim')
            shutil.copy2(work/'cpmsim',root/'runtime/cpmsim')
            shutil.copy2(work/'cpmsim.features.json',root/'runtime/cpmsim.features.json')
            flags=['-mmacosx-version-min=11.0'] if platform.startswith('macos') else ['-D_XOPEN_SOURCE=700']
            run('cc',*flags,'-std=c99','-O2','-Wall','-Wextra','-Werror',ROOT/'packaging/launcher.c','-o',root/'runtime/rcpm')
            source=work/'tcpser';modem_source(root/'source/tcpser-upstream.tar.gz',source);patch_modem(source)
            run('make','-C',source,'CC=cc','CFLAGS=-O2 -Wall '+(' '.join(flags) if platform.startswith('macos') else '-D_DEFAULT_SOURCE'))
            shutil.copy2(source/'tcpser',root/'runtime/tcpser')
            if platform.startswith('linux'):
                from build_linux_release import audit_native
                for name in ('cpmsim','rcpm','tcpser'): audit_native(root/'runtime'/name,platform.split('-')[1])
        shutil.rmtree(root/'source/tcpser')
        shutil.copytree(source,root/'source/tcpser',ignore=shutil.ignore_patterns('*.o','tcpser','tcpser.exe'))
        shutil.copy2(ROOT/'packaging/native/TCPSER-COPYING',root/'source/tcpser/COPYING')
    if platform!='common':
        metadata=root/'metadata'
        for name in ('BUILD-HOST.json','LAUNCHER-VALIDATION.json'):
            previous=metadata/name
            if previous.exists(): previous.rename(metadata/(previous.stem+'-BASE-1.2.3.json'))
        info_path=metadata/'PACKAGE.json'
        info=json.loads(info_path.read_text()) if info_path.exists() else {}
        suffix='.exe' if platform=='windows-x64' else ''
        info.update(version='v1.2.4',platform=platform,base_archive_sha256=sha(base),
                    launcher_sha256=sha(root/('runtime/rcpm'+suffix)),
                    tcpser_sha256=sha(root/('runtime/tcpser'+suffix)))
        info_path.write_text(json.dumps(info,indent=2)+'\n')
        tcps=metadata/'TCPSER.json'
        if tcps.exists():
            data=json.loads(tcps.read_text());data.update(sha256=info['tcpser_sha256'],revision=REVISION,port_selection=True)
            tcps.write_text(json.dumps(data,indent=2)+'\n')
        (metadata/'BUILD-HOST.json').write_text(json.dumps(dict(version='v1.2.4',platform=platform,
            automatic_port_selection=True,qualification='See final release VALIDATION.json',
            rebuilt=[f'runtime/{n}{suffix}' for n in ('rcpm','cpmsim','tcpser')],
            retained_tools='Hash-pinned v1.2.3 platform tools; baseline receipt retained separately'),indent=2)+'\n')
    refresh_docs(root)
    if (root/'RCPM.CONF').exists(): shutil.copy2(ROOT/'packaging/RCPM.CONF',root/'RCPM.CONF')
    for name in ('README.txt','LINUX-README.txt','WINDOWS-README.txt'):
        if (root/name).exists():
            raw=(root/name).read_bytes()
            try:text=raw.decode('utf-8')
            except UnicodeDecodeError:text=raw.decode('cp1252')
            text=text.replace('1.2.3','1.2.4')
            text+='\nPORT is a starting point. STRICT_PORT=NO is default; YES requires the exact port.\nUse the actual startup port or --status. See docs/automatic-port-selection.md.\n'
            (root/name).write_text(text,encoding='utf-8')
    assert not (root/'SYSOP.DOC').exists()
    assert all(sha(root/n)==h for n,h in retained.items()),'Guest media or drivers changed'
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    receipt=dict(version='v1.2.4',platform=platform,source_commit=commit,
                 source_dirty=bool(subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=ROOT,text=True).strip()),
                 base_archive_sha256=sha(base),
                 published=False,guest_media_and_drivers_unchanged=True,retained_media_sha256=retained,
                 native_sha256={p.relative_to(root).as_posix():sha(p) for p in (root/'runtime').glob('*') if p.is_file()} if platform!='common' else {},
                 manual_sources={n:sha(ROOT/'docs'/(n+'.md')) for n in ('USER-GUIDE','SYSOP-GUIDE')})
    (root/'metadata').mkdir(exist_ok=True)
    (root/'metadata/RELEASE-1.2.4.json').write_text(json.dumps(receipt,indent=2)+'\n')
    files={p.relative_to(root).as_posix():sha(p) for p in root.rglob('*') if p.is_file() and p!=manifest_path}
    if platform=='common': manifest=files
    else:
        common={n:h for n,h in files.items() if n in original['common'] or n.startswith(('docs/','source/rcpm/','metadata/RELEASE-1.2.4'))}
        manifest={**original,'version':'v1.2.4','status':'release-candidate-qualification-pending','common':common,'host':{n:h for n,h in files.items() if n not in common}}
    manifest_path.write_text(json.dumps(manifest,indent=2)+'\n')
    suffix='.zip' if platform in ('common','macos-arm64','windows-x64') else '.tar.gz'
    dest=output/('rcpm-v1.2.4-'+platform+suffix);archive(root,dest)
    result=dict(platform=platform,package=str(root.resolve()),archive=str(dest.resolve()),sha256=sha(dest),receipt=receipt)
    (output/'BUILT.json').write_text(json.dumps(result,indent=2)+'\n')
    (output/'SHA256SUMS').write_text(sha(dest)+'  '+dest.name+'\n')
    print(json.dumps(result),flush=True)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--platform',choices=BASES,required=True)
    p.add_argument('--inputs',type=Path,default=Path('inputs'));p.add_argument('--output',type=Path,required=True)
    p.add_argument('--cygwin',type=Path)
    a=p.parse_args();build(a.platform,a.inputs.resolve(),a.output.resolve(),a.cygwin)
