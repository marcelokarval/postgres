#!/usr/bin/env python3
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('inventory', Path(__file__).with_name('platform-inventory.py'))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class InventoryTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for path in ('base/0001.sql', 'projects/prop4you/matrix/0001.sql', 'other/0001.sql'):
            f = self.root / 'database/ddl' / path
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text('-- synthetic\n')
        self.commit = 'a' * 40
        self.data = {'commit': self.commit, 'digest': mod.DIGEST, 'postgres_version': '18.0',
                     'binaries': ['postgres'], 'installed_extensions': ['pgcrypto'],
                     'preload': ['pgaudit'], 'exercised_functions': ['base.example']}

    def runner(self, data):
        path = self.root / 'runner'
        path.write_text('#!/usr/bin/env python3\nprint(' + repr(json.dumps(data)) + ')\n')
        path.chmod(0o700)
        return path

    def test_without_runner_is_deterministic_and_blocked(self):
        a = mod.inventory(self.root, self.commit)
        self.assertEqual(a, mod.inventory(self.root, self.commit))
        self.assertEqual(a['current']['status'], 'BLOCKED')
        self.assertEqual([d['maturity'] for d in a['ddl']], ['accepted', 'unclassified', 'experimental'])

    def test_runner_categories_are_distinct_and_deterministic(self):
        runner = self.runner(self.data)
        a = mod.inventory(self.root, self.commit, runner)
        self.assertEqual(a, mod.inventory(self.root, self.commit, runner))
        self.assertEqual(a['current']['status'], 'OBSERVED')
        for key in mod.CATEGORIES:
            self.assertEqual(a['current'][key], self.data[key])
        self.assertNotIn('PASS', json.dumps(a))

    def test_mismatch_and_bad_data_do_not_promote_or_leak(self):
        for update in ({'digest': 'sha256:' + '0'*64}, {'commit': 'b'*40},
                       {'binaries': ['secret with spaces']}, {'preload': 'pgaudit'}):
            with self.subTest(update=update):
                data = {**self.data, **update}
                a = mod.inventory(self.root, self.commit, self.runner(data))
                self.assertEqual(a['current']['status'], 'BLOCKED')
                self.assertNotIn('secret with spaces', json.dumps(a))

    def test_runner_rejects_urls_paths_and_credentials(self):
        for field in ('postgres_version', *mod.CATEGORIES):
            for value in ('https://user:secret@example.com/x', 'user:secret', 'dir/file', 'user@host'):
                with self.subTest(field=field, value=value):
                    data = {**self.data, field: value if field == 'postgres_version' else [value]}
                    output = mod.inventory(self.root, self.commit, self.runner(data))
                    self.assertEqual(output['current']['status'], 'BLOCKED')
                    self.assertNotIn(value, json.dumps(output))

    def test_missing_and_failing_runner_blocked(self):
        self.assertEqual(mod.inventory(self.root, self.commit, self.root / 'missing')['current']['status'], 'BLOCKED')
        runner = self.root / 'fail'
        runner.write_text('#!/bin/sh\necho private >&2\nexit 1\n')
        runner.chmod(0o700)
        self.assertNotIn('private', json.dumps(mod.inventory(self.root, self.commit, runner)))
        self.assertEqual(mod.inventory(self.root, self.commit, runner)['current']['status'], 'BLOCKED')


if __name__ == '__main__':
    unittest.main()
