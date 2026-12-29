#!/usr/bin/env python3
"""Exercise the actual POSIX launcher initialization on an isolated synthetic disk fixture."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from release_1_2_5 import accounts,build_starter,ROOT,STARTER

class StarterTests(unittest.TestCase):
    def test_fresh_persona_records_and_restart(self):
        with tempfile.TemporaryDirectory() as temporary:
            p=Path(temporary)
            build_starter(p/'starter')
            assert json.loads((p/'starter/manifest.json').read_text())==json.loads((STARTER/'expected-manifest.json').read_text())
            existing=p/'existing';existing.mkdir()
            real=bytearray(accounts.persona_record(b'SYSOP'));real[31]=ord('!');real[37:44]=b'UNINIT\0'
            (existing/'USERS.CCC').write_bytes(accounts.header(1)+real)
            (existing/'READPOS.CCC').write_bytes(accounts.pos_header()+accounts.persona_pos(b'SYSOP'))
            accounts.merge(existing,p/'starter/ACCOUNT-SEED',p/'merged')
            seed=(p/'merged/USERS.CCC').read_bytes()
            (p/'disks').mkdir();(p/'state').mkdir()
            path=p/'disks/drivei.dsk'
            image=bytearray(b'\xe5'*32768+bytes(2048*2))
            image[:32]=bytes(32);image[0]=15;image[1:12]=b'USERS   CCC';image[15]=11;image[16]=16
            image[32768:32768+len(seed)]=seed
            path.write_bytes(image)
            source=p/'test.c';source.write_text('#define main release_launcher_main\n#include "'+str(ROOT/'packaging/launcher.c')+'"\n#undef main\nint main(void) { initialize(); return 0; }\n')
            exe=p/'test';subprocess.run(['cc','-std=c99','-D_XOPEN_SOURCE=700','-O2','-Wall','-Wextra','-Werror',str(source),'-o',str(exe)],check=True)
            subprocess.run([str(exe)],cwd=p,check=True)
            doc=(p/'SYSOP.DOC').read_bytes();pwd=re.search(rb'RBBS sysop password: ([A-Z0-9]{6})',doc).group(1)
            expected=bytearray(image);expected[32768+165:32768+172]=pwd+b'\0'
            self.assertEqual(path.read_bytes(),expected)
            subprocess.run([str(exe)],cwd=p,check=True)
            self.assertEqual((p/'SYSOP.DOC').read_bytes(),doc);self.assertEqual(path.read_bytes(),expected)
            (p/'state/initialized').unlink()
            refused=subprocess.run([str(exe)],cwd=p,capture_output=True)
            self.assertNotEqual(refused.returncode,0);self.assertIn(b'already contains operator state',refused.stderr)
            self.assertEqual(path.read_bytes(),expected)
            image[32768+2*128+31]=ord('+');path.write_bytes(image)
            refused=subprocess.run([str(exe)],cwd=p,capture_output=True)
            self.assertNotEqual(refused.returncode,0);self.assertIn(b'Unexpected active account',refused.stderr)
            self.assertEqual(path.read_bytes(),image)
if __name__=='__main__':unittest.main()
