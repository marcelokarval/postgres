#!/usr/bin/env python3
import importlib.util
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('evidence', Path(__file__).with_name('agent-evidence.py'))
e = importlib.util.module_from_spec(spec)
spec.loader.exec_module(e)


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.repo = Path(self.temp.name)
        def git(*args):
            return subprocess.run(['git', *args], cwd=self.repo, check=True, capture_output=True).stdout.decode().strip()
        self.git = git
        git('init', '-q')
        git('config', 'user.email', 'test@example.invalid')
        git('config', 'user.name', 'Test')
        (self.repo / 'code').write_text('version one')
        evidence = self.repo / 'openspec/evidence'
        evidence.mkdir(parents=True)
        (evidence / 'out.txt').write_text('sanitized output')
        coverage = self.repo / 'openspec/coverage'
        coverage.mkdir()
        (coverage / 'scope.json').write_text('{}')
        git('add', 'code', 'openspec/evidence/out.txt')
        git('commit', '-qm', 'first')
        self.commit = git('rev-parse', 'HEAD')
        self.tasks = {'a/1': {'fingerprint': 'fp', 'cases': ['OK', 'EX'], 'levels': ['T0'], 'requires': [], 'phase': '1'},
                      'a/2': {'fingerprint': 'fp2', 'cases': [], 'levels': ['T2'], 'requires': ['a/1'], 'phase': '1'},
                      'b/1': {'fingerprint': 'fp3', 'cases': [], 'levels': ['T0'], 'requires': [], 'phase': '2'}}
        self.results = [dict(case=c, level='T0', status='PASS', command='test', expected='yes', observed='yes',
                             environment='local', artifact='out.txt') for c in ('OK', 'EX')]

    def build(self, **kwargs):
        with patch.object(e.progress, 'plan', return_value=self.tasks):
            return e.candidate(self.repo, kwargs.get('task', 'a/1'), kwargs.get('commit', self.commit),
                               kwargs.get('paths', ['code']), kwargs.get('results', self.results))

    def test_candidate_binding_and_no_approval(self):
        candidate = self.build()
        self.assertTrue(candidate['candidate_only'])
        self.assertEqual(candidate['review_status'], 'PENDING')
        self.assertNotIn('reviews', candidate)
        self.assertEqual(candidate['review_binding']['results_sha256'], e.progress.digest(candidate['results']))
        self.assertEqual(candidate['results'][0]['sha256'], e.file_hash(self.repo / 'openspec/evidence', 'out.txt'))

    def test_reject_nonancestor_scope_drift_and_missing_cases(self):
        with self.assertRaises(subprocess.CalledProcessError):
            self.build(commit='0' * 40)
        (self.repo / 'code').write_text('different')
        with self.assertRaisesRegex(ValueError, 'differs'):
            self.build()
        with self.assertRaises(ValueError):
            self.build(paths=['../outside'])
        (self.repo / 'code').write_text('version one')
        with self.assertRaisesRegex(ValueError, 'coverage'):
            self.build(results=self.results[:1])

    def test_t2_requires_digest(self):
        self.tasks['a/1']['levels'] = ['T2']
        results = [dict(r, level='T2') for r in self.results]
        with self.assertRaisesRegex(ValueError, 'digest'):
            self.build(results=results)
        self.assertEqual(len(self.build(results=[dict(r, image='sha256:' + 'a' * 64) for r in results])['results']), 2)

    def test_selective_invalidation_artifact_and_bindings(self):
        c = self.build()
        rec = dict(c, reviews=[dict(c['review_binding'], kind='technical')])
        records = {'a/1': rec, 'b/1': {'fingerprint': 'fp3'}}
        self.assertEqual(e.invalidation(self.repo, self.tasks, records)['direct'], {})
        (self.repo / 'openspec/evidence/out.txt').write_text('changed')
        report = e.invalidation(self.repo, self.tasks, records)
        self.assertIn('artifact:out.txt', report['direct']['a/1'])
        self.assertEqual(report['dependent'], ['a/2'])
        self.assertNotIn('b/1', report['direct'])
        rec['results'][0]['command'] = 'changed'
        self.assertIn('review_binding:technical', e.invalidation(self.repo, self.tasks, records)['direct']['a/1'])

    def test_reopened_or_missing_dependency_invalidates_advanced_record(self):
        tasks = dict(self.tasks)
        tasks['a/3'] = {'fingerprint': 'fp4', 'cases': [], 'levels': ['T0'], 'requires': ['a/2'], 'phase': '1'}
        records = {'a/1': {'state': 'DONE', 'fingerprint': 'fp'},
                   'a/2': {'state': 'VERIFIED', 'fingerprint': 'fp2'},
                   'b/1': {'state': 'IN_PROGRESS', 'fingerprint': 'fp3'}}
        self.assertEqual(e.invalidation(self.repo, tasks, records)['direct'], {})
        for state in ('BLOCKED', 'IN_PROGRESS', None):
            if state is None:
                del records['a/1']
            else:
                records['a/1']['state'] = state
            report = e.invalidation(self.repo, tasks, records)
            self.assertIn('dependency:a/1', report['direct']['a/2'])
            self.assertIn('a/3', report['dependent'])
            self.assertNotIn('b/1', report['direct'])
        # Operationally pending work does not claim a completed prerequisite.
        records['a/2']['state'] = 'IN_PROGRESS'
        self.assertNotIn('a/2', e.invalidation(self.repo, tasks, records)['direct'])

    def test_scope_and_fingerprint_invalidation(self):
        c = self.build()
        (self.repo / 'code').unlink()
        c['fingerprint'] = 'old'
        report = e.invalidation(self.repo, self.tasks, {'a/1': c})
        self.assertEqual(report['direct']['a/1'], ['fingerprint', 'scope:code'])

    def test_projection_uses_separate_t2_intervals(self):
        tasks = {}
        records = {}
        for i in range(3):
            for level in ('T0', 'T2'):
                key = f'{level}/{i}'
                tasks[key] = {'levels': [level], 'phase': '1'}
                records[key] = {'state': 'DONE', 'owner': 'agent', 'commit': ('a' if level == 'T0' else 'b') * 39 + str(i)}
        tasks['pending-t2'] = {'levels': ['T2'], 'phase': '1'}
        tasks['pending-t0'] = {'levels': ['T0'], 'phase': '1'}
        def fake_git(repo, *args):
            commit = args[-1]
            return str(int(commit[-1]) * (20 if commit[0] == 'b' else 10)).encode()
        with patch.object(e, 'git', side_effect=fake_git):
            group = e.metrics(self.repo, tasks, records, {'T0': 'ddl', 'T2': 'api', 'pending-t0': 'ddl', 'pending-t2': 'api'})['groups'][0]
            self.assertEqual(group['projection']['remaining_seconds_estimate'], 30)
            del records['T2/2']
            self.assertIsNone(e.metrics(self.repo, tasks, records, {'T0': 'ddl', 'T2': 'api', 'pending-t0': 'ddl', 'pending-t2': 'api'})['groups'][0]['projection'])

    def test_candidate_requires_rule_spec_and_archived_spec(self):
        coverage = self.repo / 'openspec/coverage/scope.json'
        coverage.write_text(json.dumps({'BR-X': ['P', 'PH', 'T0', 'a', 'domain', '1']}))
        spec = self.repo / 'openspec/changes/a/specs/domain/spec.md'
        spec.parent.mkdir(parents=True)
        spec.write_text('rule')
        self.git('add', spec.relative_to(self.repo).as_posix())
        self.git('commit', '-qm', 'spec')
        self.commit = self.git('rev-parse', 'HEAD')
        with self.assertRaisesRegex(ValueError, 'rule spec missing'):
            self.build()
        self.assertIn(spec.relative_to(self.repo).as_posix(), self.build(paths=['code', spec.relative_to(self.repo).as_posix()])['scope'])
        archive = self.repo / 'openspec/changes/archive/2026-01-01-a'
        archive.parent.mkdir(parents=True)
        (self.repo / 'openspec/changes/a').rename(archive)
        self.git('add', '-A')
        self.git('commit', '-qm', 'archive')
        self.commit = self.git('rev-parse', 'HEAD')
        archived = (archive / 'specs/domain/spec.md').relative_to(self.repo).as_posix()
        self.assertIn(archived, self.build(paths=['code', archived])['scope'])

    def test_invalidation_rejects_unknown_nonancestor_commit_only_for_scoped(self):
        candidate = self.build()
        original_branch = self.git('branch', '--show-current')
        self.git('checkout', '-qb', 'other')
        (self.repo / 'code').write_text('other')
        self.git('commit', '-qam', 'other')
        other = self.git('rev-parse', 'HEAD')
        self.git('checkout', '-q', original_branch)
        candidate['commit'] = other
        report = e.invalidation(self.repo, self.tasks, {'a/1': candidate, 'b/1': {'fingerprint': 'fp3'}})
        self.assertIn('commit', report['direct']['a/1'])
        self.assertNotIn('b/1', report['direct'])
        candidate['commit'] = '0' * 40
        self.assertIn('commit', e.invalidation(self.repo, self.tasks, {'a/1': candidate})['direct']['a/1'])
        candidate['commit'] = self.commit
        candidate['scope']['code'] = '0' * 64
        reasons = e.invalidation(self.repo, self.tasks, {'a/1': candidate})['direct']['a/1']
        self.assertIn('scope_commit:code', reasons)
        self.assertIn('scope:code', reasons)

    def test_metrics_invalid_and_missing_sha_never_invokes_git(self):
        records = {'a/1': {'state': 'DONE', 'owner': 'agent', 'commit': '--help'},
                   'b/1': {'state': 'DONE', 'owner': 'agent'}}
        with patch.object(e, 'git') as git:
            report = e.metrics(self.repo, self.tasks, records, {'a': 'ddl', 'b': 'infra'})
            git.assert_not_called()
        self.assertEqual(report['missing_commit_tasks'], ['a/1', 'b/1'])
        self.assertEqual(report['groups'], [])

    def test_metrics_totals_by_front_and_agent_include_untimed_done(self):
        records = {'a/1': {'state': 'DONE', 'owner': 'agent', 'commit': self.commit},
                   'a/2': {'state': 'DONE', 'owner': 'agent', 'commit': 'bad'},
                   'b/1': {'state': 'BLOCKED', 'owner': 'other'}}
        report = e.metrics(self.repo, self.tasks, records, {'a': 'ddl', 'b': 'infra'})
        self.assertEqual(report['by_front']['ddl'], {'tasks': 2, 'declared_done': 2, 'remaining': 0, 'timed_done': 1})
        self.assertEqual(report['by_front']['infra'], {'tasks': 1, 'declared_done': 0, 'remaining': 1, 'timed_done': 0})
        self.assertEqual(report['by_agent']['agent'], {'assigned_tasks': 2, 'declared_done': 2, 'timed_done': 1})
        self.assertEqual(report['by_agent']['other'], {'assigned_tasks': 1, 'declared_done': 0, 'timed_done': 0})
        with self.assertRaisesRegex(ValueError, 'front missing'):
            e.metrics(self.repo, self.tasks, records, {'a': 'ddl'})

    def test_metrics_no_invented_t2_projection(self):
        self.tasks['a/1']['levels'] = ['T0']
        records = {'a/1': {'state': 'DONE', 'owner': 'agent', 'commit': self.commit}}
        report = e.metrics(self.repo, self.tasks, records, {'a': 'ddl', 'b': 'infra'})
        self.assertIsNone(report['groups'][0]['projection'])
        records['a/1']['commit'] = '0' * 40
        self.assertEqual(e.metrics(self.repo, self.tasks, records, {'a': 'ddl', 'b': 'infra'})['missing_commit_tasks'], ['a/1'])


if __name__ == '__main__':
    unittest.main()
