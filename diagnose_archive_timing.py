#!/usr/bin/env python3
"""Compare frozen archive-directory latency; no publication or clock changes."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import socket
import tempfile
import time
from check_release import Guest,extract_package
from release_1_2_3 import sha


def observe(label, archive, output, timeout, baseline_cpu=None):
    output.mkdir(parents=True,exist_ok=False)
    record=dict(label=label,archive_sha256=sha(archive),command_timeout=timeout)
    with tempfile.TemporaryDirectory(prefix='rcpm-archive-diagnostic-') as temporary:
        root=extract_package(archive,Path(temporary)/'expanded')
        if baseline_cpu is not None:shutil.copy2(baseline_cpu,root/'runtime/cpmsim')
        record['native_sha256']={n:sha(root/n) for n in ('runtime/rcpm','runtime/cpmsim','runtime/tcpser')}
        record['archive_disk_sha256']=sha(root/'disks/drivep.dsk')
        with socket.socket() as peer:peer.bind(('127.0.0.1',0));port=peer.getsockname()[1]
        config=root/'RCPM.CONF';config.write_text(config.read_text().replace('PORT=4000','PORT='+str(port)))
        guest=Guest(root,output/'console');started=time.monotonic()
        try:
            guest.wait(b'RCP/M modem ready.',timeout=180)
            guest.connect(port,timeout=60)
            record['boot_and_login_seconds']=round(time.monotonic()-started,3)
            started=time.monotonic();boundary=len(guest.remote)
            for char in b'DIR SIGM:SIGMV001.LBR\r':guest.caller.sendall(bytes([char]));guest.collect(.025)
            reply=guest.wait(b'A0:SYSTEM>',remote=True,start=boundary,timeout=timeout)
            record['directory_seconds']=round(time.monotonic()-started,3)
            assert b'SIGMV001' in reply,reply
            record['passed']=True
            guest.stop()
        except Exception as error:
            record.update(passed=False,error=str(error),elapsed_seconds=round(time.monotonic()-started,3))
        finally:guest.close()
    (output/'result.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record),flush=True)
    return record


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--baseline',type=Path,required=True);p.add_argument('--candidate',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--timeout',type=int,default=180)
    args=p.parse_args();args.output.mkdir(parents=True,exist_ok=False)
    records=[observe(label,path.resolve(),args.output/label,args.timeout) for label,path in
             [('published-1.2.3',args.baseline),('candidate-1.2.4',args.candidate)]]
    if not records[1]['passed']:
        with tempfile.TemporaryDirectory() as temporary:
            old=extract_package(args.baseline.resolve(),Path(temporary))
            records.append(observe('diagnostic-candidate-with-published-cpu',args.candidate.resolve(),
                args.output/'mixed-cpu',args.timeout,old/'runtime/cpmsim'))
    assert len({r['archive_disk_sha256'] for r in records})==1
    (args.output/'comparison.json').write_text(json.dumps(records,indent=2)+'\n')
