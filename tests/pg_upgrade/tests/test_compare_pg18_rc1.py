import importlib.util
import contextlib
import io
import json
from unittest import mock
from pathlib import Path
import tempfile
import unittest

PATH = Path(__file__).resolve().parents[1] / 'scripts/compare_pg18_rc1.py'
spec = importlib.util.spec_from_file_location('compare_pg18_rc1', PATH)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

class ComparisonTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.id = 'sha256:' + 'a' * 64
        self.log = self.root / 'log'
        self.status = self.root / 'status'
        self.inspect = self.root / 'inspect'
        self.status.write_text('0\n')
        self.inspect.write_text(self.id + '\n')
        self.lines = ['== starting disposable PG18 smoke ==', 'image=' + mod.DIGEST_REF, 'expected_image_id=' + self.id, 'container=example', '-- version/preload --', 'PostgreSQL 18.0 on x86_64', mod.PRELOAD] + mod.MARKERS[2:]
        self.lines.remove(mod.WAL_MARKER)
        self.lines.insert(self.lines.index('-- library-only surfaces --'), 'ERROR:  UPDATE requires a WHERE clause')
        self.write()

    def write(self):
        self.log.write_text('\n'.join(self.lines) + '\n')

    def check(self):
        return mod.check(self.log, self.status, self.inspect, self.id, mod.DIGEST_REF, '18.0', 'RC1', rc_profile=True)

    def test_success_and_hash(self):
        self.assertEqual(len(self.check()['log_sha256']), 64)

    def test_rejections(self):
        original = self.lines[:]
        for mutation in ('duplicate', 'order', 'version', 'image', 'id', 'trailing', 'missing', 'header_order', 'error', 'missing_error', 'error_outside'):
            with self.subTest(mutation=mutation):
                self.lines = original[:]
                if mutation == 'duplicate': self.lines.append('PG18_FULL_PARITY_SMOKE_OK')
                elif mutation == 'order': self.lines[7], self.lines[8] = self.lines[8], self.lines[7]
                elif mutation == 'version': self.lines[5] = 'PostgreSQL 18.01 on x86_64'
                elif mutation == 'image': self.lines[1] = 'image=local:tag'
                elif mutation == 'id': self.lines[2] = 'expected_image_id=sha256:' + 'b' * 64
                elif mutation == 'trailing': self.lines.append('extra')
                elif mutation == 'header_order': self.lines[1], self.lines[2] = self.lines[2], self.lines[1]
                elif mutation == 'error': self.lines.insert(-1, 'ERROR: unexpected diagnostic with secret')
                elif mutation == 'missing_error': self.lines.remove('ERROR:  UPDATE requires a WHERE clause')
                elif mutation == 'error_outside':
                    self.lines.remove('ERROR:  UPDATE requires a WHERE clause')
                    self.lines.insert(self.lines.index('-- functional probes --'), 'ERROR:  UPDATE requires a WHERE clause')
                else: self.lines.remove('OK:pgmq')
                self.write()
                with self.assertRaises(mod.Invalid): self.check()

    def test_cli_and_invalid_ids_and_release(self):
        other_id = 'sha256:' + 'b' * 64
        candidate = self.root / 'candidate.log'
        candidate_inspect = self.root / 'candidate.inspect'
        candidate_inspect.write_text(other_id + '\n')
        candidate.write_text(('\n'.join(self.lines).replace('-- create extension smoke --', mod.WAL_MARKER + '\n-- create extension smoke --') + '\n').replace(mod.DIGEST_REF, other_id).replace(self.id, other_id).replace('PostgreSQL 18.0 on', 'PostgreSQL 18.7 on'))
        release = self.root / 'release'
        release.write_text('registry digest: ' + mod.DIGEST_REF.split('@')[1] + '\ndigest-pinned reference: ' + mod.DIGEST_REF + '\n')
        sha = 'c' * 40
        args = ['compare', '--rc-log', str(self.log), '--rc-status', str(self.status), '--rc-inspect', str(self.inspect), '--rc-id', self.id, '--candidate-log', str(candidate), '--candidate-status', str(self.status), '--candidate-inspect', str(candidate_inspect), '--candidate-id', other_id, '--candidate-sha', sha]
        def run(arguments):
            out, err = io.StringIO(), io.StringIO()
            with mock.patch.object(mod, 'RELEASE', release), mock.patch.object(mod.sys, 'argv', arguments), mock.patch.object(mod.subprocess, 'run', return_value=mock.Mock(stdout=sha + '\n')), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                result = mod.main()
            return result, out.getvalue(), err.getvalue()
        result, out, _ = run(args)
        self.assertEqual(result, 0)
        self.assertEqual(json.loads(out)['result'], 'structural_match')
        candidate_original = candidate.read_text()
        candidate.write_text(candidate_original.replace(mod.WAL_MARKER + '\n', ''))
        self.assertEqual(run(args)[0], 1)
        candidate.write_text(candidate_original)
        for bad in ('sha256:' + '0' * 64, mod.DIGEST_REF.split('@')[1], self.id):
            mutated = args[:]
            mutated[mutated.index('--candidate-id') + 1] = bad
            self.assertEqual(run(mutated)[0], 1)
        release.write_text(release.read_text() + 'registry digest: sha256:' + 'd' * 64 + '\n')
        self.assertEqual(run(args)[0], 1)

    def test_prepare_strict_and_profiles(self):
        source = self.root / 'smoke'
        original = mod.SMOKE.read_bytes()
        source.write_bytes(original)
        output = self.root / 'prepared'
        meta = mod.prepare_rc1(source, output)
        start, end = original.index(mod.BLOCK_START), original.index(mod.BLOCK_END)
        self.assertEqual(output.read_bytes(), original[:start] + original[end:])
        self.assertEqual(len(meta['prepared_sha256']), 64)
        with self.assertRaises(mod.Invalid): mod.prepare_rc1(source, output)
        for changed in (original.replace(mod.BLOCK_START, b''), original.replace(mod.BLOCK_END, mod.BLOCK_END * 2), original.replace(b'show output_plugin_libraries;', b'show changed;')):
            source.write_bytes(changed)
            with self.assertRaises(mod.Invalid): mod.prepare_rc1(source, self.root / 'another')
        self.lines.insert(self.lines.index('-- create extension smoke --'), mod.WAL_MARKER)
        self.write()
        with self.assertRaises(mod.Invalid): self.check()

    def test_expected_safeupdate_error(self):
        self.check()

    def test_status_and_inspect(self):
        for file, value in ((self.status, '1\n'), (self.status, '0\n0\n'), (self.inspect, 'sha256:' + 'b' * 64 + '\n')):
            with self.subTest(file=file, value=value):
                old = file.read_text()
                file.write_text(value)
                with self.assertRaises(mod.Invalid): self.check()
                file.write_text(old)

if __name__ == '__main__':
    unittest.main()
