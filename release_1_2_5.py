#!/usr/bin/env python3
"""Build 1.2.5 from pinned 1.2.4 releases and the published RBBS 4.3.0 build."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from release_1_2_3 import sha, plain_manual, archive, unpack, source_files

ROOT=Path(__file__).resolve().parent
VERSION='v1.2.5'
BASES={
 'common':('rcpm-v1.2.4-common.zip','74c7ddd3eae6dc55cd22597c5d69fb15e00dfde298363b1a5e09240be932201d'),
 'linux-arm64':('rcpm-v1.2.4-linux-arm64.tar.gz','57ec006deb63f03815c0215db059c6b322b156c1354e1da83da2c543f69dae36'),
 'linux-x64':('rcpm-v1.2.4-linux-x64.tar.gz','9d2d97ae5e814c81bcd4da4294c993999454662a25c6c9f917bb55122fbd2ab9'),
 'macos-arm64':('rcpm-v1.2.4-macos-arm64.zip','9348be0f8ce327549e3d58d044ced1986986143ecaeb1efd356f6918d810b5e1'),
 'windows-x64':('rcpm-v1.2.4-windows-x64.zip','306979bbbc5721ca654f1af2ff04cc15f56b0316c8a7ddffe4e8f94b42ce1d33')}
RBBS_SHA='dc38f8b1642ddc8c69ac4a3813dbd4ddfd6253c0c2a9d0c440aa096b24bd6d57'
STARTER=ROOT/'guest/rbbs-starter'
sys.path.insert(0,str(STARTER))
import accounts
from build_starter import build as build_starter, cpmtext

def run(*args,**kwargs):
    return subprocess.run([str(a) for a in args],check=True,**kwargs)

def fetch(inputs,name,digest,repo,tag):
    inputs.mkdir(parents=True,exist_ok=True);p=inputs/name
    if not p.exists():
        run('gh','release','download',tag,'--repo',repo,'--pattern',name,'--dir',inputs)
    if sha(p)!=digest:raise ValueError('Pinned input checksum mismatch: '+name)
    return p

def base_archive(platform,inputs):
    return fetch(inputs,*BASES[platform],'CPMArchives/rcpm-cpmsim','v1.2.4')

def board_archive(inputs):
    return fetch(inputs,'rbbs-4.3.0.zip',RBBS_SHA,'CPMArchives/rbbs','v4.3.0')

class Media:
    def __init__(self,root,work):
        self.root=root;self.work=work;self.tools=root/'runtime'
        self.env=dict(os.environ,DISKDEFS=str(self.tools/'diskdefs'))
    def invoke(self,drive,command,*args):
        fmt={'a':'ibm-3740','i':'z80pack-hd'}[drive]
        return run(self.tools/command,'-f',fmt,self.root/'disks'/f'drive{drive}.dsk',*args,
                   capture_output=True,env=self.env,timeout=60).stdout
    def read(self,d,spec):
        temp=self.work/'readback';temp.unlink(missing_ok=True)
        self.invoke(d,'cpmcp',spec,temp)
        return temp.read_bytes()
    def inventory(self,d):
        raw=run(
            self.tools/'cpmls','-A','-f',{'a':'ibm-3740','i':'z80pack-hd'}[d],
            self.root/'disks'/f'drive{d}.dsk',capture_output=True,env=self.env,timeout=60).stdout
        user=None;result={}
        for line in raw.decode().splitlines():
            if re.fullmatch(r'\d+:',line.strip()):user=int(line.strip()[:-1])
            elif line.strip():
                attrs,name=line.split();assert user is not None
                spec=f'{user}:{name.upper()}';data=self.read(d,spec)
                result[spec]=dict(sha256=accounts.digest(data),attributes=attrs)
        return result
    def put(self,d,spec,data,prior=None,attrs=None):
        if prior is not None:self.invoke(d,'cpmrm',spec)
        data=data+b'\x1a'*(-len(data)%128)
        temp=self.work/'payload';temp.write_bytes(data)
        self.invoke(d,'cpmcp',temp,spec)
        flags=''.join(c for c in (attrs if attrs is not None else (prior or {}).get('attributes','')) if c in '1234rsa')
        if flags:self.invoke(d,'cpmchattr',flags,spec)
        got=self.read(d,spec)
        assert got==data,(d,spec,'readback mismatch',len(got),len(data))

def prepare(inputs,out):
    """Fresh installation media only; refuse any real account or message data."""
    out.mkdir(parents=True,exist_ok=False)
    base=base_archive('linux-x64',inputs);board=board_archive(inputs)
    root=unpack(base,out/'base','linux-x64')
    src=out/'upstream';src.mkdir()
    with zipfile.ZipFile(board) as z:
        for item in z.infolist():
            p=Path(item.filename)
            if p.is_absolute() or '..' in p.parts or '\\' in item.filename:raise ValueError('Unsafe upstream archive')
        z.extractall(src)
    manifests=list(src.rglob('BUILD.json'));assert len(manifests)==1
    rb=manifests[0].parent;build=json.loads(manifests[0].read_text())
    assert build['rbbs_version']=='4.3.0'
    assert set(build['outputs'])=={'RBBS4.COM','UTIL.COM','MIGRATE.COM'}
    for n,digest in build['outputs'].items():assert sha(rb/n)==digest
    work=out/'work';work.mkdir()
    disk=Media(root,work)
    before={d:disk.inventory(d) for d in 'ai'}
    original_images={f'drive{d}.dsk':sha(root/'disks'/f'drive{d}.dsk') for d in 'ai'}
    u=disk.read('i','15:USERS.CCC');users=accounts.read_users(u)
    assert list(users)==[b'SYSOP'] and users[b'SYSOP'][31:33]==b'!\0' and users[b'SYSOP'][37:44]==b'UNINIT\0'
    for at in range(97,122,4):assert users[b'SYSOP'][at:at+4]==b'000\0'
    caller=disk.read('i','15:CALLERS.CCC');assert caller.startswith(b'MAX CALR: 0 0\0')
    old=disk.read('i','15:SUBJECTS.CCC')
    assert len(old)==128 and old[:8]==b'04\0     '
    oldnames=[old[i*8:i*8+8].decode().rstrip() for i in range(1,5)]
    assert oldnames==['PERSONAL','GENERAL','CPM','TEST']
    assert {n for n in before['i'] if n.startswith('15:') and n.endswith('.MSG')}=={'15:'+n+'.MSG' for n in oldnames}
    for n in oldnames:assert disk.read('i','15:'+n+'.MSG')==b''
    assert '15:READPOS.CCC' not in before['i']
    # Fresh V43 fixture construction, not an implicit live data migration.
    starter=out/'starter';build_starter(starter)
    expected=json.loads((STARTER/'expected-manifest.json').read_text())
    assert json.loads((starter/'manifest.json').read_text())==expected
    existing=work/'existing';existing.mkdir()
    (existing/'USERS.CCC').write_bytes(u)
    (existing/'READPOS.CCC').write_bytes(accounts.pos_header()+accounts.persona_pos(b'SYSOP'))
    merged=work/'merged';accounts.merge(existing,starter/'ACCOUNT-SEED',merged)
    assert len((merged/'USERS.CCC').read_bytes())==11*128
    allowed={'a':set(),'i':set()}
    def install(d,spec,data,attrs=None):
        disk.put(d,spec,data,before[d].get(spec),attrs)
        allowed[d].add(spec)
    for d,spec,source in [('a','15:RBBS41.COM','RBBS4.COM'),('i','13:RBUTIL41.COM','UTIL.COM')]:
        install(d,spec,(rb/source).read_bytes())
    install('i','13:RBMIGR.COM',(rb/'MIGRATE.COM').read_bytes(),before['i']['13:RBUTIL41.COM']['attributes'])
    for n in ('HELP.CCC','MSGHELP.CCC','SELHELP.CCC'):
        install('i','15:'+n,(rb/'configured'/n).read_bytes())
    disk.invoke('i','cpmrm','15:TEST.MSG');allowed['i'].add('15:TEST.MSG')
    msgattrs=before['i']['15:GENERAL.MSG']['attributes']
    for p in (starter/'MESSAGE-BASE').iterdir():
        spec='15:'+p.name
        install('i',spec,p.read_bytes(),before['i'].get(spec,{'attributes':msgattrs})['attributes'])
    install('i','15:TWITMSG.CCC',cpmtext('This account is disabled or reserved. Please use your own name.\n'))
    for n in accounts.FILES:
        install('i','15:'+n,(merged/n).read_bytes(),before['i']['15:USERS.CCC']['attributes'])
    for n in ('RBBS.HLP','RBUTIL41.HLP','SYSUTIL2.HLP'):
        install('i','14:'+n,cpmtext((ROOT/'guest/help'/n).read_text(encoding='ascii')))

    after={d:disk.inventory(d) for d in 'ai'}
    for d in 'ai':
        assert {k:v for k,v in before[d].items() if k not in allowed[d]}=={k:v for k,v in after[d].items() if k not in allowed[d]},'Unexpected guest file changes'
        for k in allowed[d]&before[d].keys()&after[d].keys():
            assert before[d][k]['attributes']==after[d][k]['attributes'],(d,k,'attribute change')
    assert disk.read('i','15:CALLERS.CCC')==caller
    assert set(accounts.read_users(disk.read('i','15:USERS.CCC')))==set(accounts.read_pos(disk.read('i','15:READPOS.CCC')))
    # The launcher deliberately uses first allocation block; verify exact extent.
    raw=(root/'disks/drivei.dsk').read_bytes()[:32768]
    dirs=[raw[i:i+32] for i in range(0,len(raw),32) if raw[i]==15 and bytes(c&127 for c in raw[i+1:i+12])==b'USERS   CCC']
    assert len(dirs)==1 and dirs[0][12]==dirs[0][14]==0 and dirs[0][15]==11
    block=int.from_bytes(dirs[0][16:18],'little');assert 16<=block<2040
    with (root/'disks/drivei.dsk').open('rb') as fd:
        fd.seek(block*2048);assert fd.read(1408)==(merged/'USERS.CCC').read_bytes()
    # Current coverage, with exact installed binary digests, derived from the
    # retained 1.2.4 command inventory. RBMIGR shares the private maintenance topic.
    coverage=json.loads((ROOT/'docs/command-help-coverage.json').read_text())
    coverage.append(dict(invocation='I13:RBMIGR',kind='COM',topic='RBUTIL41',access='SYSOP ONLY',binary_sha256=''))
    coms={d.upper()+spec[:-4]:meta for d,inv in after.items() for spec,meta in inv.items() if spec.endswith('.COM')}
    assert set(coms)=={row['invocation'] for row in coverage if row['kind']=='COM'}
    for row in coverage:
        if row['kind']=='COM':
            info=coms[row['invocation']]
            row['binary_sha256']=info['sha256']
            if row['access']=='CALLER':assert info['attributes'][3]=='4',row
    payload=out/'media';payload.mkdir()
    (payload/'COMMAND-COVERAGE.json').write_text(json.dumps(coverage,indent=2)+'\n')

    for d in 'ai':shutil.copy2(root/'disks'/f'drive{d}.dsk',payload/f'drive{d}.dsk')
    record=dict(rbbs_version='4.3.0',rbbs_archive_sha256=RBBS_SHA,rbbs_build=build,
                base_archive_sha256=sha(base),base_images=original_images,
                images={p.name:sha(p) for p in payload.glob('*.dsk')},coverage_sha256=sha(payload/'COMMAND-COVERAGE.json'),
                starter=expected,callers_sha256=accounts.digest(caller),
                unchanged_unrelated_files=True,changed_guest_files={d:sorted(allowed[d]) for d in 'ai'})
    (payload/'MEDIA.json').write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps(record,indent=2))

def refresh_docs(root):
    for name in ('USER-GUIDE','SYSOP-GUIDE'):
        source=ROOT/'docs'/(name+'.md')
        (root/'docs'/(name+'.DOC')).write_text(plain_manual(source.read_text(encoding='utf-8')),encoding='ascii')
        shutil.copy2(source,root/'docs'/source.name)
    for name in ('RELEASE-NOTES-1.2.5.md','RBBS-4.3-FORMAT.md','RBBS-4.3-UPGRADE.md'):
        shutil.copy2(ROOT/'docs'/name,root/'docs'/name)
    shutil.copy2(ROOT/'docs/RELEASE-NOTES-1.2.5.md',root/'docs/RELEASE-NOTES.md')
    project=root/'source/rcpm'
    if project.exists():shutil.rmtree(project)
    for name in source_files():
        source=ROOT/name
        if source.is_file():
            target=project/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,target)

def windows_native(root,work,toolchain):
    from build_windows_runtime import build as runtime
    from windows.build_support import build_launcher,build_probe
    build_launcher(toolchain,work/'launcher')
    runtime(root/'source/upstream/z80pack',toolchain,work/'emulator')
    build_probe(toolchain,work/'probe',work/'emulator/host.o')
    shutil.copy2(work/'launcher/rcpm.exe',root/'runtime/rcpm.exe')
    shutil.copy2(work/'emulator/cpmsim.exe',root/'runtime/cpmsim.exe')
    shutil.copy2(work/'probe/host-probe.exe',root/'qualification/host-probe.exe')
    shutil.copy2(ROOT/'windows/host.c',root/'source/host-windows/windows/host.c')
    records=root/'source/host-windows/build-records/emulator'
    for name in ('BUILD.json','build.log'):
        shutil.copy2(work/'emulator'/name,records/name)

def build(platform,inputs,media,out,cygwin=None,toolchain=None):
    out.mkdir(parents=True,exist_ok=False)
    base=base_archive(platform,inputs);root=unpack(base,out/'expanded',platform)
    record=json.loads((media/'MEDIA.json').read_text())
    assert record['rbbs_version']=='4.3.0' and record['rbbs_archive_sha256']==RBBS_SHA and record['unchanged_unrelated_files']
    assert record['starter']==json.loads((STARTER/'expected-manifest.json').read_text())
    mp=root/('COMMON-MANIFEST.json' if platform=='common' else 'metadata/MANIFEST.json')
    orig=json.loads(mp.read_text());files=orig if platform=='common' else {**orig['common'],**orig['host']}
    suffix='.exe' if platform=='windows-x64' else ''
    launcher='runtime/rcpm'+suffix
    rebuilt=[launcher]
    if platform=='windows-x64':rebuilt.append('runtime/cpmsim.exe')
    retained={n:h for n,h in files.items() if n.startswith(('disks/','drivers/','runtime/')) and n not in (*rebuilt,'disks/drivea.dsk','disks/drivei.dsk')}
    for n,h in record['images'].items():
        assert sha(media/n)==h and sha(root/'disks'/n)==record['base_images'][n]
        shutil.copy2(media/n,root/'disks'/n)
    if platform!='common':
        if platform=='windows-x64':
            work=out/'native';work.mkdir()
            if toolchain:
                windows_native(root,work,toolchain)
            else:
                if not cygwin:raise ValueError('Windows --cygwin or --toolchain required')
                bash=cygwin/'bin/bash.exe'
                def posix(p):return subprocess.check_output([str(cygwin/'bin/cygpath.exe'),'-u',str(p)],text=True).strip()
                helper=work/'build_native.py'
                helper.write_text("import sys\nfrom pathlib import Path\nsys.path.insert(0,sys.argv[1])\nfrom release_1_2_5 import windows_native\nwindows_native(Path(sys.argv[2]),Path(sys.argv[3]),Path('/'))\n")
                run(bash,'-lc','python3 "$1" "$2" "$3" "$4"','build',posix(helper),posix(ROOT),posix(root),posix(work))
        else:
            flags=['-mmacosx-version-min=11.0'] if platform.startswith('macos') else ['-D_XOPEN_SOURCE=700']
            run('cc',*flags,'-std=c99','-O2','-Wall','-Wextra','-Werror',ROOT/'packaging/launcher.c','-o',root/launcher)
            if platform.startswith('linux'):
                from build_linux_release import audit_native
                audit_native(root/launcher,platform.split('-')[1])
        info_path=root/'metadata/PACKAGE.json';info=json.loads(info_path.read_text())
        info.update(version=VERSION,platform=platform,base_archive_sha256=sha(base),launcher_sha256=sha(root/launcher),rbbs_version='4.3.0')
        info_path.write_text(json.dumps(info,indent=2)+'\n')
        prior=root/'metadata/LAUNCHER-VALIDATION.json'
        if prior.exists():prior.rename(prior.with_name('LAUNCHER-VALIDATION-BASE-1.2.4.json'))
        meta=root/'metadata/BUILD-HOST.json';old=json.loads(meta.read_text())
        old.update(version=VERSION,platform=platform,rebuilt=rebuilt,retained_tools='Hash-pinned 1.2.4 platform runtime except listed rebuilds',qualification='See final VALIDATION.json')
        meta.write_text(json.dumps(old,indent=2)+'\n')
    refresh_docs(root)
    assert sha(media/'COMMAND-COVERAGE.json')==record['coverage_sha256']
    shutil.copy2(media/'COMMAND-COVERAGE.json',root/'docs/command-help-coverage-1.2.5.json')
    for n in ('README.txt','LINUX-README.txt','WINDOWS-README.txt'):
        p=root/n
        if p.exists():
            try:s=p.read_text(encoding='utf-8')
            except UnicodeDecodeError:s=p.read_text(encoding='cp1252')
            s=s.replace('1.2.4','1.2.5').replace('4.1.02','4.3.0').replace('4.1 Edit 02','4.3.0')
            p.write_text(s+'\nRBBS 4.3.0: eight starter public forums, 48 disclosed fictional posts and nine locked accounts. Fresh media only; do not unpack over an existing board.\n')
    metadata=root/'metadata';metadata.mkdir(exist_ok=True)
    (metadata/'RBBS-FRESH.json').write_text(json.dumps(dict(rbbs_version='4.3.0',areas=['PERSONAL','GENERAL','CPM','PROGRAM','HARDWARE','SOFTWARE','ARCHIVES','RCPM-BBS','OFFTOPIC'],starter_messages=48,locked_personas=9,real_accounts=1,callers_empty=True),indent=2)+'\n')
    assert all(sha(root/n)==h for n,h in retained.items())
    assert not (root/'SYSOP.DOC').exists()
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    receipt=dict(version=VERSION,platform=platform,source_commit=commit,
                 source_dirty=bool(subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=ROOT,text=True).strip()),
                 base_archive_sha256=sha(base),media=record,retained_files=retained,
                 native_sha256={p.relative_to(root).as_posix():sha(p) for p in (root/'runtime').glob('*') if p.is_file()} if platform!='common' else {},
                 manual_sources={n:sha(ROOT/'docs'/(n+'.md')) for n in ('USER-GUIDE','SYSOP-GUIDE')})
    (metadata/'RELEASE-1.2.5.json').write_text(json.dumps(receipt,indent=2)+'\n')
    all_files={p.relative_to(root).as_posix():sha(p) for p in root.rglob('*') if p.is_file() and p!=mp}
    if platform=='common':manifest=all_files
    else:
        common={n:h for n,h in all_files.items() if n in orig['common'] or n.startswith(('docs/','source/rcpm/','metadata/RELEASE-1.2.5','metadata/RBBS-FRESH'))}
        manifest={**orig,'version':VERSION,'status':'release-candidate-qualification-pending','common':common,'host':{n:h for n,h in all_files.items() if n not in common}}
    mp.write_text(json.dumps(manifest,indent=2)+'\n')
    ext='.zip' if platform in ('common','macos-arm64','windows-x64') else '.tar.gz'
    dest=out/('rcpm-v1.2.5-'+platform+ext);archive(root,dest)
    result=dict(platform=platform,package=str(root.resolve()),archive=str(dest.resolve()),sha256=sha(dest),receipt=receipt)
    (out/'BUILT.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='action',required=True)
    m=s.add_parser('media');m.add_argument('--inputs',type=Path,default=Path('inputs'));m.add_argument('--output',type=Path,required=True)
    b=s.add_parser('package');b.add_argument('--platform',choices=BASES,required=True);b.add_argument('--inputs',type=Path,default=Path('inputs'));b.add_argument('--output',type=Path,required=True);b.add_argument('--media',type=Path,required=True);b.add_argument('--cygwin',type=Path);b.add_argument('--toolchain',type=Path)
    a=p.parse_args()
    if a.action=='media':prepare(a.inputs.resolve(),a.output.resolve())
    else:build(a.platform,a.inputs.resolve(),a.media.resolve(),a.output.resolve(),a.cygwin,a.toolchain)
