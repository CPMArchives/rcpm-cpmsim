"""Check the optional hosting boundary without installing anything on the host."""
import importlib.util
import json
from pathlib import Path
import tempfile
import tarfile
import unittest

import build_hosting_addon as packaging
import build_admin_addon

spec = importlib.util.spec_from_file_location('addon_install',
    Path(__file__).parent / 'packaging/install_hosting_addon.py')
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)


class HostingBoundary(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)
        root = self.work / 'input'
        for name, data in {
            'Start-RCPM.sh': b'foreground launcher',
            'runtime/rcpm': b'native runtime', 'runtime/tcpser': b'modem',
            'disks/drivea.dsk': b'board data', 'drivers/direct.drv': b'driver',
            'service/rcpm.service': b'hosting unit',
            'Install-Service.sh': b'hosting installer',
            'docs/operational-monitoring.md': b'hosting manual',
        }.items():
            p = root / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(data)
        packaging.write_json(root / 'metadata/MANIFEST.json', dict(
            platform='linux-arm64', common={}, host=packaging.files(root)))
        self.base, self.addon = packaging.split(root, self.work / 'output')

    def test_base_is_independent_and_media_is_unchanged(self):
        self.assertFalse(any(packaging.hosting_file(n) for n in packaging.files(self.base)))
        self.assertEqual((self.base / 'disks/drivea.dsk').read_bytes(), b'board data')
        self.assertFalse((self.addon / 'disks').exists())
        self.assertFalse((self.addon / 'runtime').exists())
        installer.validate(self.addon, self.base)

    def test_different_base_is_rejected_before_installation(self):
        (self.base / 'disks/drivea.dsk').write_bytes(b'personalized board')
        with self.assertRaisesRegex(ValueError, 'Incompatible standard package'):
            installer.validate(self.addon, self.base)

    def test_wrong_architecture_is_rejected(self):
        p = self.base / 'metadata/MANIFEST.json'; value = json.loads(p.read_text())
        value['platform'] = 'linux-x64'; packaging.write_json(p, value)
        with self.assertRaisesRegex(ValueError, 'architectures differ'):
            installer.validate(self.addon, self.base)

    def test_tampered_addon_is_rejected_before_installation(self):
        (self.addon / 'service/rcpm.service').write_text('changed')
        with self.assertRaisesRegex(ValueError, 'Add-on checksum mismatch'):
            installer.validate(self.addon, self.base)


class AdministrationBoundary(HostingBoundary):
    """Run the same compatibility checks against the separate add-on builder."""

    def setUp(self):
        super().setUp()
        before = packaging.files(self.base)
        package = self.work / 'standard.tar.gz'
        with tarfile.open(package, 'w:gz') as archive:
            archive.add(self.base, arcname=self.base.name)
        self.addon = build_admin_addon.build(package, self.work / 'admin-output')
        self.assertEqual(packaging.files(self.base), before)


class Administration124Boundary(HostingBoundary):
    def setUp(self):
        super().setUp()
        manifest=self.base/'metadata/MANIFEST.json'
        value=json.loads(manifest.read_text());value['version']='v1.2.4'
        packaging.write_json(manifest,value)
        archive=self.work/'standard-124.tar.gz'
        with tarfile.open(archive,'w:gz') as stream:stream.add(self.base,arcname=self.base.name)
        self.addon=build_admin_addon.build(archive,self.work/'admin-124-output')
        receipt=json.loads((self.addon/'metadata/ADDON.json').read_text())
        self.assertEqual((receipt['version'],receipt['compatible_rcpm']),('0.1.1','v1.2.4'))

    def test_wrong_base_version_is_rejected(self):
        manifest=self.base/'metadata/MANIFEST.json'
        value=json.loads(manifest.read_text());value['version']='v1.2.2'
        packaging.write_json(manifest,value)
        with self.assertRaisesRegex(ValueError,'package version'):
            installer.validate(self.addon,self.base)


if __name__ == '__main__':
    unittest.main()
