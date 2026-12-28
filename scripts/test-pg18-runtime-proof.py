#!/usr/bin/env python3
import copy
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('runtime', Path(__file__).with_name('pg18-runtime-proof.py'))
runtime = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runtime)

class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.required = runtime.impact.image_checks()
        sha, version, image = 'a' * 40, '18.7', 'sha256:' + 'b' * 64
        self.data = {'sha': sha, 'version': version, 'image': image, 'results': []}
        for index, check in enumerate(self.required):
            log = self.dir / f'phase-{index}.txt'
            content = f'sanitized {check}\n'
            if check == runtime.DOCKER:
                content += f'expected_image_id={image}\nPG18_FULL_PARITY_SMOKE_OK\n'
            log.write_text(content)
            self.data['results'].append({'check': check, 'sha': sha, 'version': version,
                'status': 'PASS', 'log': log.name, 'sha256': hashlib.sha256(log.read_bytes()).hexdigest(),
                'sanitized': True, 'steps': {'14-docker-build': 'PASS', '15-docker-image-test': 'PASS', 'full-parity-smoke': 'PASS'} if check == runtime.DOCKER else {},
                'image': image if check == runtime.DOCKER else None})

    def validate(self, data):
        return runtime.validate(data, self.dir, self.required, '18.7')

    def test_complete_declaration(self):
        self.assertEqual(self.validate(self.data)['status'], 'COMPLETE_DECLARATION')

    def test_missing_failure_skipped_and_mixed_revisions(self):
        for mutation in ('missing', 'FAIL', 'SKIPPED', 'sha', 'version', 'duplicate', 'image'):
            data = copy.deepcopy(self.data)
            if mutation == 'missing': data['results'].pop()
            elif mutation == 'duplicate': data['results'].append(copy.deepcopy(data['results'][0]))
            elif mutation in ('FAIL', 'SKIPPED'): data['results'][0]['status'] = mutation
            elif mutation == 'sha': data['results'][0]['sha'] = 'c' * 40
            elif mutation == 'version': data['results'][0]['version'] = '18.6'
            else: next(r for r in data['results'] if r['check'] == runtime.DOCKER)['image'] = 'sha256:' + 'c' * 64
            with self.subTest(mutation=mutation), self.assertRaises(ValueError): self.validate(data)

    def test_docker_steps_and_logs_fail_closed(self):
        for mutation in ('step_missing', 'step_skip', 'hash', 'sanitized', 'path', 'empty', 'digest'):
            data = copy.deepcopy(self.data)
            docker = next(r for r in data['results'] if r['check'] == runtime.DOCKER)
            path = self.dir / docker['log']
            original = path.read_bytes()
            if mutation == 'step_missing': docker['steps'].pop('14-docker-build')
            elif mutation == 'step_skip': docker['steps']['15-docker-image-test'] = 'SKIPPED'
            elif mutation == 'hash': docker['sha256'] = '0' * 64
            elif mutation == 'sanitized': docker['sanitized'] = False
            elif mutation == 'path': docker['log'] = '../log.txt'
            elif mutation == 'empty': path.write_text('')
            else: data['image'] = 'sha256:' + '0' * 64
            with self.subTest(mutation=mutation), self.assertRaises(ValueError): self.validate(data)
            path.write_bytes(original)

    def test_logs_must_have_distinct_paths_and_content(self):
        data = copy.deepcopy(self.data)
        data['results'][1]['log'] = './' + data['results'][0]['log']
        data['results'][1]['sha256'] = data['results'][0]['sha256']
        with self.assertRaisesRegex(ValueError, 'caminho de log duplicado'):
            self.validate(data)
        data = copy.deepcopy(self.data)
        source, dest = (self.dir / data['results'][i]['log'] for i in (0, 1))
        dest.write_bytes(source.read_bytes())
        data['results'][1]['sha256'] = data['results'][0]['sha256']
        with self.assertRaisesRegex(ValueError, 'conteúdo de log duplicado'):
            self.validate(data)

    def test_wrong_pin_and_smoke_marker_rules(self):
        with self.assertRaisesRegex(ValueError, 'versão PG18 inválida'):
            runtime.validate(self.data, self.dir, self.required, '18.6')
        image = self.data['image']
        ident = f'expected_image_id={image}'
        ok = 'PG18_FULL_PARITY_SMOKE_OK'
        for content in (f'expected_image_id=sha256:{"c" * 64}\n{ok}\n', f'{ident}\n',
                        f'{ident}\nexpected_image_id=sha256:{"c" * 64}\n{ok}\n',
                        f'{ident}\n{ident}\n{ok}\n', f'{ident}\n{ok}\n{ok}\n',
                        f'{ok}\n{ident}\n'):
            data = copy.deepcopy(self.data)
            docker = next(r for r in data['results'] if r['check'] == runtime.DOCKER)
            path = self.dir / docker['log']
            path.write_text(content)
            docker['sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
            with self.subTest(content=content), self.assertRaisesRegex(ValueError, 'smoke exige identidade única'):
                self.validate(data)

    def test_cli_complete_at_head_and_current_pin(self):
        head = subprocess.check_output(['git', '-C', str(runtime.ROOT), 'rev-parse', 'HEAD'], text=True).strip()
        config = subprocess.check_output(['git', '-C', str(runtime.ROOT), 'show', head + ':nix/config.nix'], text=True)
        version = re.search(r'"18"\s*=\s*\{\s*version\s*=\s*"(18\.[0-9]+(?:\.[0-9]+)?)"\s*;', config).group(1)
        data = copy.deepcopy(self.data)
        data['sha'], data['version'] = head, version
        for record in data['results']:
            record['sha'], record['version'] = head, version
        path = self.dir / 'manifest.json'
        path.write_text(json.dumps(data))
        result = subprocess.run([sys.executable, str(Path(runtime.__file__)), str(path)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['status'], 'COMPLETE_DECLARATION')

    def test_cli_rejects_duplicate_json_keys(self):
        path = self.dir / 'manifest.json'
        path.write_text('{"sha":"a", "sha":"b"}')
        result = subprocess.run([sys.executable, str(Path(runtime.__file__)), str(path)], capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b'duplicada', result.stderr)

if __name__ == '__main__': unittest.main()
