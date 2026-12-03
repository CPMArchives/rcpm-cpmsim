#!/usr/bin/env python3
"""Fresh-board regression beyond port selection, with the current RBBS format."""
import argparse
from release_host_identity import host_identity
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import tempfile
import time


def check(package, output, command_timeout=180):
    output.mkdir(parents=True,exist_ok=False)
    if os.name=='nt':
        from check_help_release import prepare_windows_console
        from check_windows_release import Guest
        prepare_windows_console()
    else:from check_release import Guest
    with tempfile.TemporaryDirectory(prefix='rcpm-124-regression-') as temporary:
        root=Path(temporary)/'relocated board with spaces';shutil.copytree(package,root)
        with socket.socket() as peer:peer.bind(('127.0.0.1',0));port=peer.getsockname()[1]
        conf=root/'RCPM.CONF';conf.write_text(conf.read_text().replace('PORT=4000','PORT='+str(port)))
        launcher=root/'runtime'/('rcpm.exe' if os.name=='nt' else 'rcpm')
        if os.name=='nt':
            probe=root/'qualification/host-probe.exe'
            tested=subprocess.check_output([str(probe)],cwd=output,stderr=subprocess.STDOUT)
            assert b'HOST-PROBES-PASS' in tested
            (output/'host-probes.log').write_bytes(tested)
        secrets=None
        for attempt in range(2):
            guest=Guest(root,output/('run-'+str(attempt)),port) if os.name=='nt' else Guest(root,output/('run-'+str(attempt)))
            def command(text):
                boundary=len(guest.remote)
                for char in (text+'\r').encode('ascii'):
                    guest.caller.sendall(bytes([char]));guest.collect(.025)
                return guest.wait(b'A0:SYSTEM>',remote=True,start=boundary,timeout=command_timeout)
            try:
                guest.wait(b'RCP/M modem ready.',timeout=180)
                selected=int((root/'state/listening-port').read_text().split()[1])
                if os.name=='nt':guest.port=selected;guest.connect()
                else:guest.connect(selected,timeout=60)
                duplicate=Guest(root,output/('duplicate-'+str(attempt)),selected) if os.name=='nt' else Guest(root,output/('duplicate-'+str(attempt)))
                try:
                    deadline=time.monotonic()+15
                    while duplicate.process.poll() is None and time.monotonic()<deadline:duplicate.collect(.1)
                    duplicate.collect(.2)
                    assert duplicate.process.returncode==1
                    assert b'already running' in duplicate.local,bytes(duplicate.local)
                finally:duplicate.close()
                assert b'SIGMV001' in command('DIR SIGM:SIGMV001.LBR')
                assert b'CPMUG093' in command('DIR CPMUG:CPMUG093.LBR')
                listing=command('MOUNT /L');assert b'GAMES' in listing and b'GUIDES' in listing
                command('MOUNT GAMES');assert b'ADV' in command('DIR J1:ADV.COM')
                command('MOUNT GUIDES');assert b'documentation only' in command('LT J:README.TXT')
                start=len(guest.remote)
                for char in b'RBBS\r':guest.caller.sendall(bytes([char]));guest.collect(.04)
                guest.wait(b'Enter your name:',remote=True,start=start)
                private=(root/'SYSOP.DOC').read_bytes()
                if secrets is not None:assert private==secrets
                secrets=private
                directory=(root/'disks/drivei.dsk').read_bytes()[:32768]
                entries=[directory[n:n+32] for n in range(0,32768,32)
                         if directory[n]==15 and bytes(c & 127 for c in directory[n+1:n+12])==b'USERS   CCC']
                assert len(entries)==1
                block=int.from_bytes(entries[0][16:18],'little')
                with (root/'disks/drivei.dsk').open('rb') as stream:stream.seek(block*2048);users=stream.read(256)
                value=re.search(b'RBBS sysop password: ([A-Z0-9]+)',private).group(1)
                assert users[165:172]==value+b'\0'
                if os.name=='nt':
                    subprocess.check_output([str(probe),'--private',str(root/'SYSOP.DOC')])
                else:assert (root/'SYSOP.DOC').stat().st_mode & 0o077==0
                guest.stop()
            finally:guest.close()
    result=dict(passed=True,command_timeout=command_timeout,host=host_identity(),duplicate_refused=True,archives_and_public_mounts=True,rbbs_41=True,
                private_credential_record=True,restart_preserves_credentials=True,clean_shutdown=True,
                windows_host_probes=os.name=='nt')
    (output/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--package',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--command-timeout',type=float,default=180)
    a=p.parse_args();check(a.package.resolve(),a.output.resolve(),a.command_timeout)
