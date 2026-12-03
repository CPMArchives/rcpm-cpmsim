"""Verify a frozen candidate and its already-passed native evidence."""
import argparse
import json
from pathlib import Path
from release_1_2_3 import sha,unpack

SOURCE='d69654e'


def verify(folder, output, platform):
    built=json.loads(next(folder.rglob('BUILT.json')).read_text())
    package=next(folder.rglob('rcpm-v1.2.4-'+platform+'.zip'))
    assert sha(package)==built['sha256']
    receipt=built['receipt'];assert receipt['source_commit'].startswith(SOURCE) and receipt['source_dirty'] is False
    root=unpack(package,output,platform)
    for name,digest in receipt['native_sha256'].items():assert sha(root/name)==digest
    for name in ('ports','transports','help'):
        record=json.loads(next(folder.rglob(name+'/result.json')).read_text());assert record['passed']
        if name=='help':assert record['topics_opened']==120
        if name=='transports':assert record['launcher_sha256']==receipt['native_sha256']['runtime/rcpm'+('.exe' if platform=='windows-x64' else '')]
    print(root,flush=True)
    return root


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--platform',required=True);a=p.parse_args();verify(a.input.resolve(),a.output.resolve(),a.platform)
