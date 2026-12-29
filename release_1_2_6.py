#!/usr/bin/env python3
"""Package the reviewed host fixes on checksum-pinned v1.2.5 media."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
from release_1_2_3 import archive, sha, source_files, unpack
from release_1_2_5 import fetch

ROOT = Path(__file__).resolve().parent
BASES = {
    'common': 'fe01d264809c96b881bdaa95a582e39c0aac3d484f0c61193a67757b16ca5a1b',
    'macos-arm64': '730d9c8ae54a8271849832c6069953764ee0621c05025d4c4b5ca8f00de93143',
    'windows-x64': '99592743a4ff08f2ea6c7738e2dc76408f0327d7d93278541638ff29feb84e78',
    'linux-arm64': '2a74814ac40a482f8f92150435896f5ce873786656fe0f9a525bc26f629aacf5',
    'linux-x64': 'f3bda82dca84a5d900558e69f0c8894ade0dc83666340668d96f13d18a915bd0',
}


def build(platform, inputs, output, toolchain=None):
    output.mkdir(parents=True, exist_ok=False)
    ext = '.tar.gz' if platform.startswith('linux') else '.zip'
    base = fetch(inputs, 'rcpm-v1.2.5-'+platform+ext, BASES[platform],
                 'CPMArchives/rcpm-cpmsim', 'v1.2.5')
    root = unpack(base, output/'expanded', platform)
    manifest_path = root/('COMMON-MANIFEST.json' if platform == 'common' else 'metadata/MANIFEST.json')
    old = json.loads(manifest_path.read_text())
    old_files = old if platform == 'common' else {**old['common'], **old['host']}
    rebuilt = []
    if platform == 'windows-x64':
        if toolchain is None:raise ValueError('Windows build requires --toolchain')
        from build_windows_runtime import build as build_runtime
        from windows.build_support import build_probe
        native = output/'native'
        build_runtime(root/'source/upstream/z80pack', toolchain, native)
        shutil.copy2(native/'cpmsim.exe', root/'runtime/cpmsim.exe')
        probe = build_probe(toolchain, output/'probe', native/'host.o')
        shutil.copy2(probe, root/'qualification/host-probe.exe')
        bind_probe = root/'qualification/bind-probe.exe'
        subprocess.run([str(toolchain/'bin/x86_64-w64-mingw32-gcc'), '-std=c99', '-O2',
                        '-Wall', '-Wextra', '-Werror', '-I'+str(ROOT/'windows'),
                        str(ROOT/'windows/bind_probe.c'), '-static', '-lws2_32',
                        '-o', str(bind_probe)], check=True)
        rebuilt = ['runtime/cpmsim.exe', 'qualification/host-probe.exe', 'qualification/bind-probe.exe']
        shutil.copytree(ROOT/'windows', root/'source/host-windows/windows', dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        for name in ('BUILD.json', 'build.log'):
            shutil.copy2(native/name, root/'source/host-windows/build-records/emulator'/name)
    retained = {n:h for n,h in old_files.items()
                if n.startswith(('runtime/', 'drivers/', 'disks/')) and n not in rebuilt}
    assert all(sha(root/n) == h for n,h in retained.items())
    project = root/'source/rcpm'
    shutil.rmtree(project)
    for name in source_files():
        source = ROOT/name
        if source.is_file():
            target = project/name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
    for name in ('RELEASE-NOTES.md', 'RELEASE-NOTES-1.2.6.md'):
        shutil.copy2(ROOT/'docs/RELEASE-NOTES-1.2.6.md', root/'docs'/name)
    for name in ('README.txt', 'LINUX-README.txt', 'WINDOWS-README.txt'):
        path = root/name
        if path.exists():path.write_bytes(path.read_bytes().replace(b'1.2.5', b'1.2.6'))
    for name in ('PACKAGE.json', 'BUILD-HOST.json'):
        path = root/'metadata'/name
        if path.exists():
            record = json.loads(path.read_text())
            record.update(version='v1.2.6', rebuilt=rebuilt,
                          retained_tools='Verified v1.2.5 native tools except listed rebuilds')
            path.write_text(json.dumps(record, indent=2)+'\n')
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    dirty = bool(subprocess.check_output(['git', 'status', '--porcelain', '--untracked-files=no'], cwd=ROOT))
    receipt = dict(version='v1.2.6', platform=platform, source_commit=commit, source_dirty=dirty,
                   base_archive_sha256=sha(base), retained_files=retained,
                   rebuilt={n:sha(root/n) for n in rebuilt},
                   administration_supervisor_sha256=sha(ROOT/'packaging/native/rcpm_service.py'))
    (root/'metadata/RELEASE-1.2.6.json').write_text(json.dumps(receipt, indent=2)+'\n')
    assert not (root/'SYSOP.DOC').exists()
    files = {p.relative_to(root).as_posix():sha(p) for p in root.rglob('*') if p.is_file() and p != manifest_path}
    if platform == 'common':manifest = files
    else:
        common = {n:h for n,h in files.items() if n in old['common'] or n.startswith(('source/rcpm/', 'docs/'))}
        manifest = {**old, 'version':'v1.2.6', 'status':'release', 'common':common,
                    'host':{n:h for n,h in files.items() if n not in common}}
    manifest_path.write_text(json.dumps(manifest, indent=2)+'\n')
    destination = output/('rcpm-v1.2.6-'+platform+ext)
    archive(root, destination)
    result = dict(package=str(root.resolve()), archive=str(destination.resolve()), sha256=sha(destination), receipt=receipt)
    (output/'BUILT.json').write_text(json.dumps(result, indent=2)+'\n')
    print(destination, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--platform', choices=BASES, required=True)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--toolchain', type=Path)
    args = parser.parse_args()
    build(args.platform, args.inputs.resolve(), args.output.resolve(),
          args.toolchain.resolve() if args.toolchain else None)
