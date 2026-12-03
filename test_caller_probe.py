"""Exercise real HELP socket transactions, including the HELPC menu exit."""
import socket
import threading
import time
import unittest
from caller_probe import probe_help


class CallerProbe(unittest.TestCase):
    def transaction(self, menu):
        client,server=socket.socketpair();self.addCleanup(client.close);self.addCleanup(server.close)
        errors=[]
        def peer():
            try:
                request=b''
                while not request.endswith(b'\r'):request+=server.recv(32)
                self.assertEqual(request,b'HELP\r')
                if menu:
                    server.sendall(b'HUMONGOUS RCP/M - ONLINE HELP\r\n'+b'help text '*20+b'Enter Selection')
                    self.assertEqual(server.recv(1),b'\x03')
                    server.sendall(b'\r\nA0:SYSTEM>')
                else:server.sendall(b'help text '*20+b'A0:SYSTEM>')
            except BaseException as error:errors.append(error)
        worker=threading.Thread(target=peer,daemon=True);worker.start()
        reply=probe_help(client,time.monotonic()+3)
        worker.join(3);self.assertFalse(worker.is_alive());self.assertFalse(errors)
        self.assertIn(b'A0:SYSTEM>',reply)

    def test_interactive_menu_is_exited(self):self.transaction(True)
    def test_legacy_listing_is_accepted(self):self.transaction(False)

    def test_transaction_deadline_is_bounded(self):
        client,server=socket.socketpair();self.addCleanup(client.close);self.addCleanup(server.close)
        with self.assertRaisesRegex(RuntimeError,'timed out'):
            probe_help(client,time.monotonic()+.05)


if __name__=='__main__':unittest.main()
