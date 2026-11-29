import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
import sys
import zipfile

from scripts.check_release import check_release


@unittest.skipIf(sys.version_info < (3, 11), 'Release validation requires Python 3.11+')
class ReleaseCheckTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.project = root / 'pyproject.toml'
        self.project.write_text('[project]\nname = "ukrnet-mail-mcp"\nversion = "0.1.0"\n')
        self.notes = root / 'notes.md'
        self.notes.write_text('# v0.1.0\n\nRelease notes.\n')
        self.plugin = root / 'plugin.json'
        self.marketplace = root / 'marketplace.json'
        self.write_plugin('0.1.0')
        self.write_marketplace('v0.1.0')
        self.dist = root / 'dist'
        self.dist.mkdir()
        self.metadata = b'Metadata-Version: 2.1\nName: ukrnet-mail-mcp\nVersion: 0.1.0\n\n'
        self.make_artifacts()

    def write_plugin(self, version):
        self.plugin.write_text(json.dumps({'name': 'ukrnet-mail', 'version': version}))

    def write_marketplace(self, ref, name='ukrnet-mail'):
        self.marketplace.write_text(json.dumps({
            'plugins': [{'name': name, 'source': {'source': 'url', 'ref': ref}}],
        }))

    def make_artifacts(self):
        with zipfile.ZipFile(self.dist / 'ukrnet_mail_mcp-0.1.0-py3-none-any.whl', 'w') as archive:
            archive.writestr('ukrnet_mail_mcp-0.1.0.dist-info/METADATA', self.metadata)
        with tarfile.open(self.dist / 'ukrnet_mail_mcp-0.1.0.tar.gz', 'w:gz') as archive:
            info = tarfile.TarInfo('ukrnet_mail_mcp-0.1.0/PKG-INFO')
            info.size = len(self.metadata)
            archive.addfile(info, io.BytesIO(self.metadata))

    def check(self, tag='v0.1.0'):
        return check_release(
            self.project, tag, self.notes, self.dist,
            plugin=self.plugin, marketplace=self.marketplace,
        )

    def test_matching_release_produces_two_checksums(self):
        result = self.check()
        self.assertEqual(len(result), 2)
        self.assertTrue(all(len(digest) == 64 for _, digest in result))

    def test_rejects_tag_notes_and_artifact_mismatches(self):
        with self.assertRaises(ValueError):
            self.check('v0.1.1')
        self.notes.write_text('# v0.1.1\n')
        with self.assertRaises(ValueError):
            self.check()
        self.notes.write_text('# v0.1.0\n')
        (self.dist / 'extra').write_text('unexpected')
        with self.assertRaises(ValueError):
            self.check()

    def test_rejects_wrong_embedded_metadata(self):
        self.metadata = self.metadata.replace(b'Version: 0.1.0', b'Version: 0.2.0')
        self.make_artifacts()
        with self.assertRaises(ValueError):
            self.check()

    def test_rejects_plugin_version_mismatch(self):
        self.write_plugin('0.2.0')
        with self.assertRaisesRegex(ValueError, 'plugin.json version'):
            self.check()

    def test_rejects_marketplace_ref_mismatch(self):
        self.write_marketplace('v0.1.2')
        with self.assertRaisesRegex(ValueError, 'Marketplace ref'):
            self.check()

    def test_rejects_missing_marketplace_entry(self):
        self.write_marketplace('v0.1.0', name='another-plugin')
        with self.assertRaisesRegex(ValueError, 'exactly one'):
            self.check()

    def test_requires_plugin_and_marketplace_together(self):
        with self.assertRaisesRegex(ValueError, 'both plugin and marketplace'):
            check_release(
                self.project, 'v0.1.0', self.notes, self.dist,
                plugin=self.plugin,
            )


if __name__ == '__main__':
    unittest.main()
