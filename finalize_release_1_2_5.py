#!/usr/bin/env python3
"""Require all exact 1.2.5 packages and qualification artifacts before publication."""
import argparse
import json
from pathlib import Path
import shutil
import tempfile
from release_1_2_3 import sha,unpack,plain_manual
from release_1_2_5 import BASES,ROOT,RBBS_SHA,STARTER
from finalize_release_1_2_4 import one

def finalize(inputs,output,commit,run):
    output.mkdir(parents=True,exist_ok=False)
    report=dict(version='v1.2.5',source_commit=commit,qualification_run=run,platforms={},docker={},administration={})
    media=None;common_retained=None
    expected=json.loads((STARTER/'expected-manifest.json').read_text())
    for platform in BASES:
        folder=inputs/('v1.2.5-'+platform)
        ext='.zip' if platform in ('common','macos-arm64','windows-x64') else '.tar.gz'
        package=one(folder,'rcpm-v1.2.5-'+platform+ext)
        with tempfile.TemporaryDirectory() as temp:
            root=unpack(package,Path(temp),platform)
            receipt=json.loads((root/'metadata/RELEASE-1.2.5.json').read_text())
            assert receipt['version']=='v1.2.5' and receipt['source_commit']==commit and receipt['source_dirty'] is False
            assert receipt['base_archive_sha256']==BASES[platform][1]
            m=receipt['media']
            assert m['rbbs_archive_sha256']==RBBS_SHA and m['rbbs_version']=='4.3.0' and m['starter']==expected and m['unchanged_unrelated_files']
            for n,h in m['images'].items():assert sha(root/'disks'/n)==h
            assert sha(root/'docs/command-help-coverage-1.2.5.json')==m['coverage_sha256']
            if media is None:media=m
            else:assert media==m,'Guest media differs across platforms'
            assert all(sha(root/n)==h for n,h in receipt['retained_files'].items())
            fixed={n:h for n,h in receipt['retained_files'].items() if n.startswith(('disks/','drivers/'))}
            if common_retained is None:common_retained=fixed
            else:assert common_retained==fixed
            for n in ('USER-GUIDE','SYSOP-GUIDE'):
                source=root/'source/rcpm/docs'/(n+'.md')
                assert sha(source)==receipt['manual_sources'][n]
                assert (root/'docs'/(n+'.DOC')).read_text(encoding='ascii')==plain_manual(source.read_text(encoding='utf-8'))
            assert not (root/'SYSOP.DOC').exists()
            evidence={}
            if platform!='common':
                for name in ('ports','transports','help','regression'):
                    r=json.loads(one(folder,name+'/result.json').read_text());assert r['passed'],(platform,name)
                    evidence[name]=r
                    if name=='ports':assert len(r['results'])==8
                    if name=='help':assert r['topics_opened']==120
                    if name=='regression':
                        for key in ('rbbs_43','starter_forums','starter_message_read','sysop_login','real_registration','post_persisted','locked_persona_denied','restart_preserves_credentials','clean_shutdown'):assert r[key],(platform,key)
                assert all(sha(root/n)==h for n,h in receipt['native_sha256'].items())
        shutil.copy2(package,output/package.name)
        report['platforms'][platform]=dict(sha256=sha(package),receipt=receipt,evidence=evidence)
        if platform!='common':
            addon=one(folder,'rcpm-admin-v0.1.2-'+platform+ext)
            ev=one(folder,'admin-checks.json') if platform.startswith('linux') else one(folder,'admin-checks/VALIDATION.json')
            r=json.loads(ev.read_text());assert r['passed']
            shutil.copy2(addon,output/addon.name)
            report['administration'][platform]=dict(version='0.1.2',compatible_rcpm='v1.2.5',sha256=sha(addon),evidence=r)
    arm=inputs/'v1.2.5-windows-arm64-evidence'
    for n in ('ports-arm64','transports-arm64','regression-arm64'):
        assert json.loads(one(arm,n+'/result.json').read_text())['passed']
    assert json.loads(one(arm,'admin-arm64/VALIDATION.json').read_text())['passed']
    report['windows_arm64']=dict(execution='x64 emulation',ports=json.loads(one(arm,'ports-arm64/result.json').read_text()),transports=json.loads(one(arm,'transports-arm64/result.json').read_text()),regression=json.loads(one(arm,'regression-arm64/result.json').read_text()),administration=json.loads(one(arm,'admin-arm64/VALIDATION.json').read_text()))
    for arch in ('arm64','x64'):
        folder=inputs/('v1.2.5-linux-'+arch);evidence={}
        for mode in ('direct','ip232'):
            r=json.loads(one(folder,'docker-'+mode+'/result.json').read_text())
            assert r['published_tcp_login'] and r['container_replacement_preserves_credentials'] and r['rbbs_entry']
            evidence[mode]=r
        package=one(folder,'rcpm-v1.2.5-docker-'+arch+'.tar.gz')
        shutil.copy2(package,output/package.name);report['docker'][arch]=dict(sha256=sha(package),evidence=evidence)
    (output/'VALIDATION.json').write_text(json.dumps(report,indent=2)+'\n')
    shutil.copy2(ROOT/'docs/RELEASE-NOTES-1.2.5.md',output/'RELEASE-NOTES.md')
    for n in ('USER-GUIDE','SYSOP-GUIDE'):
        (output/(n+'.DOC')).write_text(plain_manual((ROOT/'docs'/(n+'.md')).read_text(encoding='utf-8')),encoding='ascii')
    (output/'SHA256SUMS').write_text(''.join(sha(p)+'  '+p.name+'\n' for p in sorted(output.iterdir()) if p.is_file() and p.name!='SHA256SUMS'))
    print('Fully qualified release files:',output,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inputs',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--commit',required=True);p.add_argument('--run',required=True)
    a=p.parse_args();finalize(a.inputs.resolve(),a.output.resolve(),a.commit,a.run)
