#!/usr/bin/env python3
"""Qualify native port selection using disposable copies of an exact package."""
import argparse
from release_host_identity import host_identity
import contextlib
import json
import os
from pathlib import Path
import shutil
import re
import socket
import subprocess
import tempfile
import time


def reserve(count):
    for attempt in range(100):
        peers=[]
        try:
            first=socket.socket();peers.append(first);first.bind(('127.0.0.1',0));first.listen()
            start=first.getsockname()[1]
            if start+count>65535: raise OSError('Range exceeds ceiling')
            for port in range(start+1,start+count):
                peer=socket.socket();peers.append(peer);peer.bind(('127.0.0.1',port));peer.listen()
            return start,peers
        except OSError:
            for peer in peers:peer.close()
    raise RuntimeError('Cannot reserve a contiguous test range')


def check(package, output):
    output.mkdir(parents=True,exist_ok=False)
    if os.name=='nt':
        from check_help_release import prepare_windows_console
        from check_windows_release import Guest
        prepare_windows_console()
    else:
        from check_release import Guest
    from port_selection import bind_listener
    first, blockers = reserve(1)
    try:
        with socket.socket() as listener:
            selected=bind_listener(listener,'127.0.0.1',first)
            assert first<selected<min(first+100,65536)
    finally:
        for blocker in blockers:blocker.close()
    results=[]
    for mode in ('direct','ip232'):
        for scenario,count,strict in [('free',0,'NO'),('collisions',3,'NO'),('strict',1,'YES'),('exhausted',100,'NO')]:
            with tempfile.TemporaryDirectory(prefix='rcpm-ports-') as temporary:
                root=Path(temporary)/'board with spaces';root.mkdir()
                for name in ('runtime','drivers','disks','conf','state','uploads'):
                    shutil.copytree(package/name,root/name)
                for p in package.glob('Start-RCPM.*'):shutil.copy2(p,root/p.name)
                start,blockers=reserve(max(count,1))
                if not count:
                    for blocker in blockers:blocker.close()
                    blockers=[]
                settings=f'MODE={mode}\nADDRESS=127.0.0.1\nPORT={start}\n'
                # Omitted setting is exercised by the collision scenario.
                if scenario!='collisions':settings+=f'STRICT_PORT={strict}\n'
                (root/'RCPM.CONF').write_text(settings)
                guest=Guest(root,output/(mode+'-'+scenario),start) if os.name=='nt' else Guest(root,output/(mode+'-'+scenario))
                try:
                    status=root/'state/listening-port'
                    failed=scenario in ('strict','exhausted')
                    if failed:
                        deadline=time.monotonic()+30
                        while guest.process.poll() is None and time.monotonic()<deadline:guest.collect(.1)
                        assert guest.process.poll() is not None,'Failed selection did not abort'
                        assert guest.process.returncode!=0,'Failed selection returned success'
                        assert not status.exists(),'Failed selection published status'
                        results.append(dict(mode=mode,scenario=scenario,passed=True,aborted=True))
                    else:
                        guest.wait(b'RCP/M modem ready.' if mode=='direct' else b'ATE0Q0V0S0=0M0S10=25X1H0',timeout=180)
                        if mode=='ip232':
                            guest.wait(b'\n0\n' if os.name=='nt' else b'\n0\r\n');guest.collect(3)
                        pid,selected,address=status.read_text().split();selected=int(selected)
                        if mode=='ip232':
                            endpoint=re.search(rb'virtual modem endpoint 127\.0\.0\.1:(\d+)',guest.local)
                            assert endpoint,'Private modem endpoint was not announced'
                            assert not start<=int(endpoint.group(1))<start+100,'Private endpoint consumed a caller candidate'
                        assert start+count<=selected<min(start+100,65536)
                        if not count:assert selected==start
                        launcher=root/'runtime'/('rcpm.exe' if os.name=='nt' else 'rcpm')
                        report=subprocess.check_output([str(launcher),'--status'],text=True)
                        assert f'{address}:{selected}' in report
                        assert str(selected).encode() in guest.local
                        if os.name=='nt':
                            guest.caller=socket.create_connection(('127.0.0.1',selected),timeout=5)
                            deadline=time.monotonic()+60
                            while b'A0:SYSTEM>' not in guest.remote:
                                assert time.monotonic()<deadline,'Caller login timed out'
                                if mode=='direct':guest.caller.sendall(b'\r')
                                guest.collect(.4)
                        else:guest.connect(selected,kick=mode=='direct',timeout=60)
                        assert b'PORT-SCAN-OK' in guest.command('ECHO PORT-SCAN-OK')
                        if mode=='ip232':
                            boundary=len(guest.local);guest.caller.close();guest.caller=None
                            guest.wait(b'ATE0Q0V0S0=0M0S10=25X1H0',start=boundary);guest.collect(3)
                        guest.stop()
                        stopped=subprocess.run([str(launcher),'--status'],capture_output=True)
                        assert stopped.returncode!=0,'Stopped board reported a live listener'
                        results.append(dict(mode=mode,scenario=scenario,passed=True,requested_port=start,actual_port=selected,caller=True,status=True,clean_stop=True))
                    assert (root/'RCPM.CONF').read_text()==settings,'Configuration was rewritten'
                finally:
                    if (root/'state/tcpser.log').exists():shutil.copy2(root/'state/tcpser.log',output/(mode+'-'+scenario+'-tcpser.log'))
                    guest.close()
                    for blocker in blockers:blocker.close()
    result=dict(passed=True,host=host_identity(),platform=os.name,python_listener_collision=True,results=results)
    (output/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--package',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();check(a.package.resolve(),a.output.resolve())
