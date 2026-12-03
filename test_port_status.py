"""Verify selected-port reporting and the Docker entrypoint's mapping policy."""
import importlib
import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch

from port_selection import bind_listener
from test_native_service import service

REPO = Path(__file__).resolve().parent


class PortStatus(unittest.TestCase):
    def test_service_status_uses_selected_port(self):
        supervisor = service.Supervisor(REPO, REPO, REPO/'tcpser', '127.0.0.1',4000,25232,24000)
        with socket.socket() as blocker, socket.socket() as listener:
            blocker.bind(('127.0.0.1',0));blocker.listen()
            start = blocker.getsockname()[1]
            supervisor.requested_port = start
            supervisor.port = bind_listener(listener,'127.0.0.1',start)
            supervisor.guest = Mock(pid=123);supervisor.guest.poll.return_value=None
            supervisor.modem = Mock(pid=124);supervisor.modem.poll.return_value=None
            supervisor.ready = True
            with _pair() as pair:
                client, server = pair
                worker=threading.Thread(target=supervisor.handle,args=(server,));worker.start()
                client.sendall(b'{"action":"status"}\n')
                with client.makefile('rb') as stream: result=json.loads(stream.readline())['result']
                worker.join(timeout=2);self.assertFalse(worker.is_alive())
            self.assertEqual(result['port'],listener.getsockname()[1])
            self.assertEqual(result['requested_port'],start)
            self.assertNotEqual(result['port'],start)
            self.assertEqual(result['strict_port'],'NO')

    def test_windows_status_keeps_configuration_start(self):
        with patch.object(sys,'path',[str(REPO/'packaging/windows'),*sys.path]):
            admin=importlib.import_module('win_admin')
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary)
            cfg=dict(address='127.0.0.1',port=4000)
            (root/'admin.json').write_text(json.dumps(cfg))
            worker=admin.Worker(root);worker.port=4003
            state=worker.status()
            self.assertEqual((state['port'],state['requested_port'],state['strict_port']),(4003,4000,'NO'))
            self.assertEqual(json.loads((root/'admin.json').read_text()),cfg)

    def test_docker_exact_default_and_explicit_override(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);(root/'runtime').mkdir();(root/'.rcpm-installed').touch()
            launcher=root/'runtime/rcpm';launcher.write_text('#!/bin/sh\nif [ "${1:-}" = --help ]; then echo --strict-port; exit 0; fi\nprintf "%s\\n" "$@"\n');launcher.chmod(0o755)
            entry=root/'entrypoint.sh'
            entry.write_text((REPO/'packaging/docker/entrypoint.sh').read_text().replace('/data',str(root)))
            for args,expected in [([],['--address','0.0.0.0','--strict-port','YES']),
                                  (['--strict-port','NO'],['--address','0.0.0.0','--strict-port','YES','--strict-port','NO'])]:
                result=subprocess.run(['sh',str(entry),*args],capture_output=True,text=True,check=True)
                self.assertEqual(result.stdout.splitlines(),expected)
            launcher.write_text('#!/bin/sh\nif [ "${1:-}" = --help ]; then echo old-exact-launcher; exit 0; fi\nprintf "%s\\n" "$@"\n')
            result=subprocess.run(['sh',str(entry)],capture_output=True,text=True,check=True)
            self.assertEqual(result.stdout.splitlines(),['--address','0.0.0.0'])


class _pair:
    def __enter__(self):
        self.sockets=socket.socketpair();return self.sockets
    def __exit__(self,*args):
        for endpoint in self.sockets:endpoint.close()


if __name__=='__main__':unittest.main()
