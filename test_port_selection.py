"""Actual C and Python listener binds, bounded failure paths, and startup policy."""
import ctypes
import errno
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch

from port_selection import bind_listener

REPO = Path(__file__).resolve().parent


class PythonPorts(unittest.TestCase):
    def allocate(self, listener, address, port, strict='NO'):
        return bind_listener(listener, address, port, strict)

    def reserve(self, count):
        for attempt in range(100):
            sockets = []
            try:
                first = socket.socket(); sockets.append(first)
                first.bind(('127.0.0.1', 0)); first.listen()
                start = first.getsockname()[1]
                if start + count > 65535:
                    raise OSError('Range ends too high')
                for port in range(start + 1, start + count):
                    listener = socket.socket(); sockets.append(listener)
                    listener.bind(('127.0.0.1', port)); listener.listen()
                for listener in sockets:
                    self.addCleanup(listener.close)
                return start
            except OSError:
                for listener in sockets: listener.close()
        self.fail('Could not reserve a contiguous test port range')

    def test_free_port_and_ownership(self):
        start = self.reserve(1)
        # Collision selects the next port and keeps it bound through listen.
        with socket.socket() as listener:
            selected = self.allocate(listener, '127.0.0.1', start)
            self.assertEqual(selected, start + 1)
            with socket.create_connection(('127.0.0.1', selected), timeout=2):
                peer, _ = listener.accept(); peer.close()
            with socket.socket() as competitor:
                with self.assertRaises(OSError): competitor.bind(('127.0.0.1', selected))

    def test_free_start_is_retained(self):
        with socket.socket() as available:
            available.bind(('127.0.0.1', 0)); start = available.getsockname()[1]
        with socket.socket() as listener:
            self.assertEqual(self.allocate(listener, '127.0.0.1', start), start)

    def test_multiple_collisions(self):
        start = self.reserve(3)
        with socket.socket() as listener:
            self.assertEqual(self.allocate(listener, '127.0.0.1', start), start + 3)

    def test_strict_free_start_is_retained(self):
        with socket.socket() as available:
            available.bind(('127.0.0.1', 0)); start = available.getsockname()[1]
        with socket.socket() as listener:
            self.assertEqual(self.allocate(listener, '127.0.0.1', start, 'YES'), start)

    def test_strict_collision(self):
        start = self.reserve(1)
        with socket.socket() as listener:
            with self.assertRaises(OSError) as caught:
                self.allocate(listener, '127.0.0.1', start, 'YES')
            self.assertEqual(caught.exception.errno, errno.EADDRINUSE)

    def test_exhaustion(self):
        start = self.reserve(100)
        with socket.socket() as listener:
            with self.assertRaises(OSError) as caught:
                self.allocate(listener, '127.0.0.1', start)
            self.assertEqual(caught.exception.errno, errno.EADDRINUSE)

    def test_other_bind_failure(self):
        with socket.socket() as listener:
            with self.assertRaises(OSError) as caught:
                self.allocate(listener, '192.0.2.1', 4000)
            self.assertNotEqual(caught.exception.errno, errno.EADDRINUSE)

    def test_no_retry_for_permission_or_listen_failure(self):
        for error in (errno.EACCES, errno.EMFILE, errno.EINVAL):
            listener = Mock(); listener.bind.side_effect = OSError(error, 'forced failure')
            with self.assertRaises(OSError): bind_listener(listener, '127.0.0.1', 4000)
            self.assertEqual(listener.bind.call_count, 1)
        listener = Mock(); listener.listen.side_effect = OSError(errno.EACCES, 'listen failure')
        with self.assertRaises(OSError): bind_listener(listener, '127.0.0.1', 4000)
        self.assertEqual(listener.bind.call_count, 1)

    def test_upper_bound(self):
        listener = Mock(); listener.bind.side_effect = OSError(errno.EADDRINUSE, 'busy')
        with self.assertRaises(OSError): bind_listener(listener, '127.0.0.1', 65535)
        self.assertEqual(listener.bind.call_count, 1)

    def test_invalid_policy_and_port(self):
        for strict, port in [('maybe', 4000), ('NO', 0), ('NO', 65536)]:
            listener = Mock()
            with self.assertRaises(ValueError): bind_listener(listener, '127.0.0.1', port, strict)
            listener.bind.assert_not_called()


class CPorts(PythonPorts):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(); cls.addClassCleanup(cls.tmp.cleanup)
        wrapper = Path(cls.tmp.name) / 'listener.c'
        wrapper.write_text('''#include <arpa/inet.h>
#include <sys/socket.h>
''' + '#include "' + str(REPO / 'emulator/rcpm_listener.h') + '"\n' + '''
int allocate(int fd, const char *host, int port, int strict, const char *path) {
    struct sockaddr_in address; memset(&address, 0, sizeof(address));
    address.sin_family = AF_INET; address.sin_port = htons(port);
    if (inet_pton(AF_INET, host, &address.sin_addr) != 1) { errno = EINVAL; return -1; }
    if (rcpm_listen_port(fd, &address, strict, path, 4)) return -1;
    return ntohs(address.sin_port);
}
''')
        library = Path(cls.tmp.name) / 'listener.so'
        subprocess.run(['cc','-std=c99','-Wall','-Wextra','-Werror','-shared','-fPIC',str(wrapper),'-o',str(library)],check=True)
        cls.lib = ctypes.CDLL(str(library), use_errno=True)
        cls.lib.allocate.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_int, ctypes.c_char_p]

    def allocate(self, listener, address, port, strict='NO', path=None):
        selected = self.lib.allocate(listener.fileno(), address.encode(), port, int(strict == 'YES'),
                                     os.fsencode(path) if path else None)
        if selected < 0: raise OSError(ctypes.get_errno(), 'C listener failed')
        return selected

    def test_upper_bound(self):
        with socket.socket() as blocker:
            try:
                blocker.bind(('127.0.0.1',65535)); blocker.listen()
            except OSError as error:
                if error.errno != errno.EADDRINUSE: raise
            with socket.socket() as listener:
                with self.assertRaises(OSError) as caught:
                    self.allocate(listener,'127.0.0.1',65535)
                self.assertEqual(caught.exception.errno,errno.EADDRINUSE)

    def test_private_endpoint_is_excluded(self):
        start = self.reserve(1)
        with patch.dict(os.environ,RCPM_PRIVATE_PORT=str(start+1)):
            with socket.socket() as listener:
                self.assertEqual(self.allocate(listener,'127.0.0.1',start),start+2)
            with socket.socket() as listener:
                with self.assertRaises(OSError): self.allocate(listener,'127.0.0.1',start+1,'YES')

    def test_status_after_success_only(self):
        status = Path(self.tmp.name) / 'status'
        status.unlink(missing_ok=True)
        start = self.reserve(1)
        with socket.socket() as listener:
            with self.assertRaises(OSError): self.allocate(listener, '127.0.0.1', start, 'YES', status)
        self.assertFalse(status.exists())
        with socket.socket() as listener:
            selected = self.allocate(listener, '127.0.0.1', start, path=status)
            self.assertEqual(status.read_text().split(), [str(os.getpid()), str(selected), '127.0.0.1'])

class ForegroundPorts(PythonPorts):
    """Optional end-to-end tests against freshly built native runtime and tcpser."""
    @classmethod
    def setUpClass(cls):
        import shutil
        if not os.environ.get('RCPM_PORT_TEST_BASE'):
            raise unittest.SkipTest('Set RCPM_PORT_TEST_BASE to exercise the full native foreground package')
        cls.tmp = tempfile.TemporaryDirectory(); cls.addClassCleanup(cls.tmp.cleanup)
        cls.root = Path(cls.tmp.name) / 'board'; cls.root.mkdir()
        base = Path(os.environ['RCPM_PORT_TEST_BASE'])
        for name in ('runtime','disks','drivers'):
            shutil.copytree(base / name, cls.root / name)
        for name in ('state','uploads','uploads/inbox','uploads/staging'):
            (cls.root / name).mkdir(exist_ok=True)
        for source, target in [(REPO/'build/port-tests/cpmsim','cpmsim'),
                               (REPO/'build/port-tests/tcpser/tcpser','tcpser')]:
            shutil.copy2(source, cls.root/'runtime'/target)
        subprocess.run(['cc','-std=c99','-Wall','-Wextra','-Werror',str(REPO/'packaging/launcher.c'),'-o',str(cls.root/'runtime/rcpm')],check=True)

    def start_board(self, mode, port, strict=None, address='127.0.0.1', expect_success=True):
        import pty
        import signal
        import time
        config = f'MODE={mode}\nADDRESS={address}\nPORT={port}\n'
        if strict is not None: config += f'STRICT_PORT={strict}\n'
        path = self.root/'RCPM.CONF'; path.write_text(config)
        master, slave = pty.openpty()
        process = subprocess.Popen([str(self.root/'runtime/rcpm')],stdin=slave,stdout=slave,stderr=slave,start_new_session=True)
        os.close(slave)
        def cleanup():
            try: os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError: pass
            try: process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid,signal.SIGKILL);process.wait(timeout=5)
            os.close(master)
        self.addCleanup(cleanup)
        status = self.root/'state/listening-port'
        data = b''; deadline = time.monotonic()+15
        while time.monotonic()<deadline:
            import select
            if select.select([master],[],[],.05)[0]:
                try: data += os.read(master,65536)
                except OSError: pass
            if process.poll() is not None: break
            if status.exists() and b'RCP/M listening' in data: break
        self.assertEqual(path.read_text(),config,'Launcher must not rewrite RCPM.CONF')
        if not expect_success:
            self.assertIsNotNone(process.poll(),data.decode(errors='replace'))
            self.assertNotEqual(process.returncode,0)
            self.assertFalse(status.exists())
            return
        self.assertIsNone(process.poll(),data.decode(errors='replace') + ((self.root/'state/tcpser.log').read_text(errors='replace') if (self.root/'state/tcpser.log').exists() else ''))
        self.assertTrue(status.exists(),data.decode(errors='replace'))
        pid, selected, reported_address = status.read_text().split()
        selected = int(selected)
        self.assertEqual(reported_address,address)
        result = subprocess.run([str(self.root/'runtime/rcpm'),'--status'],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn(f'{address}:{selected}',result.stdout)
        self.assertIn(str(selected),data.decode(errors='replace'))
        return selected

    def test_direct_free_strict_port(self):
        with socket.socket() as available:
            available.bind(('127.0.0.1', 0)); start = available.getsockname()[1]
        self.assertEqual(self.start_board('direct',start,'YES'),start)

    def test_ip232_free_strict_port(self):
        with socket.socket() as available:
            available.bind(('127.0.0.1', 0)); start = available.getsockname()[1]
        self.assertEqual(self.start_board('ip232',start,'YES'),start)

    def test_direct_omitted_policy_collision(self):
        start = self.reserve(3)
        self.assertEqual(self.start_board('direct',start),start+3)

    def test_ip232_default_collision(self):
        start = self.reserve(3)
        selected = self.start_board('ip232',start,'NO')
        self.assertGreaterEqual(selected,start+3)
        self.assertLess(selected,start+100)

    def test_direct_strict_collision(self):
        self.start_board('direct',self.reserve(1),'YES',expect_success=False)

    def test_ip232_strict_collision(self):
        self.start_board('ip232',self.reserve(1),'YES',expect_success=False)

    def test_direct_exhaustion(self):
        self.start_board('direct',self.reserve(100),expect_success=False)

    def test_ip232_exhaustion(self):
        self.start_board('ip232',self.reserve(100),expect_success=False)

    def test_direct_noncollision_failure(self):
        self.start_board('direct',4000,address='192.0.2.1',expect_success=False)


if __name__ == '__main__': unittest.main()
