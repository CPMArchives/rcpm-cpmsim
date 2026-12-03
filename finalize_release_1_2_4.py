#!/usr/bin/env python3
"""Collect only fully qualified 1.2.4 artifacts. Never tag or publish."""
import argparse
import json
from pathlib import Path
import shutil
import tempfile
from release_1_2_3 import sha, unpack, plain_manual
from release_1_2_4 import BASES, ROOT


def one(root, pattern):
    paths=list(root.rglob(pattern))
    if len(paths)!=1:raise ValueError(f'Expected one {pattern}; found {len(paths)}')
    return paths[0]


def finalize(inputs,output,commit,run):
    output.mkdir(parents=True,exist_ok=False)
    report=dict(version='v1.2.4',source_commit=commit,qualification_run=run,published=False,platforms={},docker={},administration={})
    media=None
    for platform in BASES:
        folder=inputs/('v1.2.4-'+('macos-arm64' if platform=='common' else platform))
        suffix='.zip' if platform in ('common','macos-arm64','windows-x64') else '.tar.gz'
        package=one(folder,'rcpm-v1.2.4-'+platform+suffix)
        with tempfile.TemporaryDirectory() as temp:
            root=unpack(package,Path(temp),platform)
            receipt=json.loads((root/'metadata/RELEASE-1.2.4.json').read_text())
            assert receipt['source_commit']==commit and receipt['version']=='v1.2.4'
            assert receipt.get('source_dirty') is False,'Release candidate was built from uncommitted source'
            assert receipt['base_archive_sha256']==BASES[platform][1]
            assert receipt['guest_media_and_drivers_unchanged']
            assert all(sha(root/n)==h for n,h in receipt['retained_media_sha256'].items())
            if media is None:media=receipt['retained_media_sha256']
            else:assert media==receipt['retained_media_sha256'],'Common guest media differs across platforms'
            for name in ('USER-GUIDE','SYSOP-GUIDE'):
                source=root/'source/rcpm/docs'/(name+'.md')
                assert sha(source)==receipt['manual_sources'][name]
                assert (root/'docs'/(name+'.DOC')).read_text(encoding='ascii')==plain_manual(source.read_text(encoding='utf-8'))
                assert '1.2.4' in source.read_text(encoding='utf-8')
            assert not (root/'SYSOP.DOC').exists()
            evidence_records={}
            if platform!='common':
                for name in ('ports','transports','help','regression'):
                    evidence=json.loads(one(folder,name+'/result.json').read_text())
                    assert evidence['passed'],(platform,name)
                    evidence_records[name]=evidence
                    if name=='ports':assert len(evidence['results'])==8
                    if name=='help':assert evidence['topics_opened']==120
                assert all(sha(root/n)==h for n,h in receipt['native_sha256'].items())
        shutil.copy2(package,output/package.name)
        report['platforms'][platform]=dict(sha256=sha(package),receipt=receipt,evidence=evidence_records)
        if platform!='common':
            addon=one(folder,'rcpm-admin-v0.1.1-'+platform+('.zip' if platform in ('macos-arm64','windows-x64') else '.tar.gz'))
            evidence_path=one(folder,'admin-checks.json') if platform.startswith('linux') else one(folder,'admin-checks/VALIDATION.json')
            assert json.loads(evidence_path.read_text())['passed'],(platform,'administration')
            shutil.copy2(addon,output/addon.name)
            report['administration'][platform]=dict(version='0.1.1',compatible_rcpm='v1.2.4',sha256=sha(addon),evidence=json.loads(evidence_path.read_text()))

    arm=inputs/'v1.2.4-windows-arm64-evidence'
    for name in ('ports-arm64','transports-arm64'):
        assert json.loads(one(arm,name+'/result.json').read_text())['passed']
    assert json.loads(one(arm,'admin-arm64/VALIDATION.json').read_text())['passed']
    report['windows_arm64']=dict(execution='x64 emulation; not a native ARM64 build',
        ports=json.loads(one(arm,'ports-arm64/result.json').read_text()),
        transports=json.loads(one(arm,'transports-arm64/result.json').read_text()),
        administration=json.loads(one(arm,'admin-arm64/VALIDATION.json').read_text()))
    for arch in ('arm64','x64'):
        folder=inputs/('v1.2.4-linux-'+arch)
        docker_evidence={}
        for mode in ('direct','ip232'):
            evidence=json.loads(one(folder,'docker-'+mode+'/result.json').read_text())
            assert evidence['published_tcp_login'] and evidence['container_replacement_preserves_credentials']
            docker_evidence[mode]=evidence
        image=one(folder,'rcpm-v1.2.4-docker-'+arch+'.tar.gz');shutil.copy2(image,output/image.name)
        report['docker'][arch]=dict(sha256=sha(image),modes=['direct','ip232'],evidence=docker_evidence)
    (output/'VALIDATION.json').write_text(json.dumps(report,indent=2)+'\n')
    shutil.copy2(ROOT/'docs/RELEASE-NOTES-1.2.4.md',output/'RELEASE-NOTES.md')
    for name in ('USER-GUIDE','SYSOP-GUIDE'):
        (output/(name+'.DOC')).write_text(plain_manual((ROOT/'docs'/(name+'.md')).read_text(encoding='utf-8')),encoding='ascii')
    (output/'SHA256SUMS').write_text(''.join(sha(p)+'  '+p.name+'\n' for p in sorted(output.iterdir()) if p.is_file() and p.name!='SHA256SUMS'))
    print('Ready for publication review:',output,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--inputs',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--commit',required=True);p.add_argument('--run',required=True)
    a=p.parse_args();finalize(a.inputs.resolve(),a.output.resolve(),a.commit,a.run)
