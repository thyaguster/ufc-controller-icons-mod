"""Synthetic archive tests: no installed game or copyrighted assets required."""
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import input_icons as icons
import patcher_core as core


class ReplaceExistingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / 'sce_sys').mkdir()
        (self.root / 'sce_sys/param.json').write_text(json.dumps(dict(titleId='TEST', contentVersion='1')))
        self.archive = self.root / 'archive.bin'
        self.archive.write_bytes(b'MOD1MOD2SRC1SRC2')
        entries = []
        for i in range(2):
            source = dict(path='archive.bin', offset=8 + i*4, length=4, sha256=core.sha256(f'SRC{i+1}'.encode()))
            entries.append(dict(id=i, path='archive.bin', offset=i*4, length=4,
                                original_sha256=core.sha256(f'OLD{i+1}'.encode()),
                                known_installed_sha256=source['sha256'], operation=dict(type='copy', source=source)))
        self.profile = dict(base=dict(entries=entries, title_id='TEST', content_version='1'),
                            entries=entries, operations={}, digest='test-profile')
        self.addCleanup(patch.stopall)
        patch.object(core, 'game_running', return_value=False).start()
        patch.object(icons, '_apply_klps_colored_xbox').start()

    def run_icons(self, action='install', **kwargs):
        return icons.run(action, self.root, self.profile, **kwargs)

    def test_explicit_override_and_exact_restore_across_switches(self):
        before = self.archive.read_bytes()
        with self.assertRaisesRegex(core.PatchError, 'Unrecognized'):
            self.run_icons()
        self.assertFalse((self.root / icons.BACKUP).exists())
        self.run_icons(replace_existing=True)
        self.assertEqual(self.archive.read_bytes(), b'SRC1SRC2SRC1SRC2')
        with zipfile.ZipFile(self.root / icons.BACKUP) as z:
            self.assertEqual(json.loads(z.read('manifest.json'))['restore_kind'], 'previous-state')
        self.assertIn('Previous icon state restored', self.run_icons('restore'))
        self.assertEqual(self.archive.read_bytes(), before)
        # The saved baseline remains usable without enabling the override again.
        self.run_icons()
        self.run_icons('restore')
        self.assertEqual(self.archive.read_bytes(), before)

    def test_write_failure_rolls_back_and_retry_preserves_baseline(self):
        before = self.archive.read_bytes()
        real_write = core.GameFiles.write
        failed = False
        def fail_second(files, entry, data):
            nonlocal failed
            real_write(files, entry, data)
            if entry['id'] == 1 and not failed:
                failed = True
                raise OSError('synthetic disk failure')
        with patch.object(core.GameFiles, 'write', fail_second):
            with self.assertRaisesRegex(core.PatchError, 'all attempted writes were restored'):
                self.run_icons(replace_existing=True)
        self.assertEqual(self.archive.read_bytes(), before)
        self.run_icons()
        self.run_icons('restore')
        self.assertEqual(self.archive.read_bytes(), before)

    def test_backup_without_journal_recovers_exact_saved_state(self):
        icons.write_backup(self.root / icons.BACKUP, self.profile, {0:b'MOD1', 1:b'MOD2'})
        self.run_icons()
        self.run_icons('restore')
        self.assertEqual(self.archive.read_bytes(), b'MOD1MOD2SRC1SRC2')

    def test_incompatible_source_version_or_truncated_archive_writes_nothing(self):
        cases = [('source', b'MOD1MOD2BAD!SRC2'), ('truncated', b'MOD1'), ('version', b'MOD1MOD2SRC1SRC2')]
        for case, data in cases:
            with self.subTest(case=case):
                self.archive.write_bytes(data)
                if case == 'version':
                    (self.root / 'sce_sys/param.json').write_text(json.dumps(dict(titleId='TEST', contentVersion='2')))
                with self.assertRaises(core.PatchError):
                    self.run_icons(replace_existing=True)
                self.assertEqual(self.archive.read_bytes(), data)
                self.assertFalse((self.root / icons.BACKUP).exists())

    def test_corrupt_backup_or_external_changes_are_not_overridden(self):
        self.run_icons(replace_existing=True)
        original_backup = (self.root / icons.BACKUP).read_bytes()
        self.archive.write_bytes(b'BAD!SRC2SRC1SRC2')
        with self.assertRaisesRegex(core.PatchError, 'changed outside'):
            self.run_icons(replace_existing=True)
        self.assertEqual((self.root / icons.BACKUP).read_bytes(), original_backup)
        self.archive.write_bytes(b'SRC1SRC2SRC1SRC2')
        backup = self.root / icons.BACKUP
        with zipfile.ZipFile(backup) as z:
            parts = {name:z.read(name) for name in z.namelist()}
        parts['ranges/0000.bin'] = b'BAD!'
        with zipfile.ZipFile(backup, 'w') as z:
            for name, data in parts.items():z.writestr(name, data)
        with self.assertRaisesRegex(core.PatchError, 'integrity'):
            self.run_icons('restore')
        self.assertEqual(self.archive.read_bytes(), b'SRC1SRC2SRC1SRC2')

    def test_original_backup_schema_stays_compatible(self):
        self.archive.write_bytes(b'OLD1OLD2SRC1SRC2')
        self.run_icons()
        with zipfile.ZipFile(self.root / icons.BACKUP) as z:
            self.assertEqual(json.loads(z.read('manifest.json'))['schema'], 1)
        self.run_icons('restore')
        self.assertEqual(self.archive.read_bytes(), b'OLD1OLD2SRC1SRC2')

    def test_modified_flash_retains_unrelated_tags_and_checks_structure(self):
        def tag(kind, data):return struct.pack('<H', (kind<<6)|len(data)) + data
        def flash(marker):
            symbols = struct.pack('<HH', 2, 1) + b'button_ps\0' + struct.pack('<H', 2) + b'button_xb\0'
            body = b'\x08\0\0\x18\x01\0' + tag(77, marker) + tag(76, symbols) + tag(0, b'')
            payload = b'CWS\x09' + struct.pack('<I', len(body)+8) + zlib.compress(body) + b'\0'*256
            return struct.pack('>IBBH', len(payload), 0, 0, len(payload)) + payload
        modified = flash(b'other-mod')
        op = dict(pairs=1, decoded_sha256='0'*64)
        with self.assertRaises(core.PatchError):core.patch_flash(modified, op)
        result = core.patch_flash(modified, op, allow_modified=True)
        before = core.decode_swf(core.unframe(modified)[0])
        after = core.decode_swf(core.unframe(result)[0])
        self.assertEqual([(n,c) for n,c,_ in core.swf_symbols(after)], [('button_ps',2), ('button_xb',1)])
        for kind, pos, size in core.swf_tags(before):
            if kind != 76:self.assertEqual(before[pos:pos+size], after[pos:pos+size])
        with self.assertRaises(core.PatchError):core.patch_flash(b'broken', op, allow_modified=True)
        with self.assertRaises(core.PatchError):core.patch_flash(modified, dict(op, pairs=2), allow_modified=True)


if __name__ == '__main__':unittest.main()
