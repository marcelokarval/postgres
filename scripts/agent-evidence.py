#!/usr/bin/env python3
"""Prepare review material and report drift; never promote progress records."""
import argparse
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('progress', REPO / 'scripts/check-progress.py')
progress = importlib.util.module_from_spec(spec)
spec.loader.exec_module(progress)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_hash(root, name):
    path = Path(name)
    if not name or path.is_absolute() or '..' in path.parts:
        raise ValueError('invalid path: ' + str(name))
    target = (root / path).resolve()
    if not target.is_relative_to(root.resolve()) or not target.is_file():
        raise ValueError('missing or external path: ' + name)
    return sha(target.read_bytes())


def git(repo, *args):
    return subprocess.run(['git', *args], cwd=repo, capture_output=True, check=True).stdout


def candidate(repo, task_id, commit, paths, results):
    tasks = progress.plan(repo / 'openspec')
    if task_id not in tasks:
        raise ValueError('unknown task')
    if not re.fullmatch('[0-9a-f]{40}', commit):
        raise ValueError('commit must be a full SHA')
    git(repo, 'merge-base', '--is-ancestor', commit, 'HEAD')
    if not paths or len(set(paths)) != len(paths):
        raise ValueError('scope must contain unique paths')
    entries = progress.read(repo / 'openspec/coverage/scope.json')
    matches = [entry for entry in entries.values() if entry[3] + '/' + entry[5] == task_id]
    if matches:
        entry = matches[0]
        base = repo / 'openspec/changes' / entry[3]
        if not base.exists():
            archived = list((repo / 'openspec/changes/archive').glob('????-??-??-' + entry[3]))
            if len(archived) != 1:
                raise ValueError('rule scope')
            base = archived[0]
        spec_path = (base / 'specs' / entry[4] / 'spec.md').relative_to(repo).as_posix()
        if spec_path not in paths:
            raise ValueError('rule spec missing from scope: ' + spec_path)
    scope = {}
    for path in sorted(paths):
        scope[path] = file_hash(repo, path)
        if sha(git(repo, 'show', commit + ':' + path)) != scope[path]:
            raise ValueError('scope differs from commit: ' + path)
    expected = {(case, level) for case in tasks[task_id]['cases'] for level in tasks[task_id]['levels']}
    actual = [(r.get('case'), r.get('level')) for r in results]
    if len(actual) != len(expected) or set(actual) != expected:
        raise ValueError('case/level coverage mismatch')
    prepared = []
    for result in results:
        result = dict(result)
        for field in ('command', 'expected', 'observed', 'environment', 'artifact'):
            if not isinstance(result.get(field), str) or not result[field].strip():
                raise ValueError('missing result field: ' + field)
        if result.get('status') not in ('PASS', 'FAIL', 'BLOCKED'):
            raise ValueError('invalid status')
        if result['level'] == 'T2' and not re.fullmatch(r'sha256:[0-9a-f]{64}', result.get('image', '')):
            raise ValueError('T2 requires image digest')
        result['sha256'] = file_hash(repo / 'openspec/evidence', result['artifact'])
        if not (repo / 'openspec/evidence' / result['artifact']).stat().st_size:
            raise ValueError('empty artifact')
        prepared.append(result)
    fingerprint = tasks[task_id]['fingerprint']
    binding = {'commit': commit, 'fingerprint': fingerprint, 'scope_sha256': progress.digest(scope),
               'results_sha256': progress.digest(prepared)}
    return {'task': task_id, 'candidate_only': True, 'commit': commit, 'fingerprint': fingerprint,
            'scope': scope, 'results': prepared, 'review_binding': binding,
            'reviews_required': ['technical', 'semantic'], 'review_status': 'PENDING'}


def invalidation(repo, tasks, records):
    direct = {}
    for key, rec in records.items():
        reasons = []
        if key not in tasks:
            direct[key] = ['unknown task']
            continue
        if rec.get('fingerprint') != tasks[key]['fingerprint']:
            reasons.append('fingerprint')
        if rec.get('state') in {'IMPLEMENTED', 'VERIFIED', 'REVIEWED', 'DONE'}:
            for dependency in tasks[key]['requires']:
                if records.get(dependency, {}).get('state') != 'DONE':
                    reasons.append('dependency:' + dependency)
        scope = rec.get('scope', {})
        commit = rec.get('commit')
        commit_valid = False
        if scope:
            try:
                if not isinstance(commit, str) or not re.fullmatch('[0-9a-f]{40}', commit):
                    raise ValueError('invalid commit')
                git(repo, 'merge-base', '--is-ancestor', commit, 'HEAD')
                commit_valid = True
            except (ValueError, subprocess.CalledProcessError):
                reasons.append('commit')
        for path, digest in scope.items():
            try:
                if file_hash(repo, path) != digest:
                    reasons.append('scope:' + path)
            except ValueError:
                reasons.append('scope:' + path)
            try:
                if commit_valid and sha(git(repo, 'show', commit + ':' + path)) != digest:
                    reasons.append('scope_commit:' + path)
            except subprocess.CalledProcessError:
                reasons.append('scope_commit:' + path)
        results = rec.get('results', [])
        for result in results:
            try:
                if file_hash(repo / 'openspec/evidence', result.get('artifact', '')) != result.get('sha256'):
                    reasons.append('artifact:' + str(result.get('artifact')))
            except ValueError:
                reasons.append('artifact:' + str(result.get('artifact')))
        for review in rec.get('reviews', []):
            if (review.get('commit') != rec.get('commit') or review.get('fingerprint') != rec.get('fingerprint')
                    or review.get('scope_sha256') != progress.digest(scope)
                    or review.get('results_sha256') != progress.digest(results)):
                reasons.append('review_binding:' + str(review.get('kind')))
        if reasons:
            direct[key] = sorted(set(reasons))
    affected = set(direct)
    changed = True
    while changed:
        changed = False
        for key, task in tasks.items():
            if key not in affected and affected.intersection(task['requires']):
                affected.add(key)
                changed = True
    return {'direct': direct, 'dependent': sorted(affected - set(direct)),
            'note': 'Drift report only; missing scope or reviews are not validated here. Run check-progress.py.'}


def metrics(repo, tasks, records, fronts):
    groups = defaultdict(list)
    missing_commits = []
    by_front = {}
    by_agent = {}
    for key in tasks:
        change = key.split('/', 1)[0]
        if change not in fronts:
            raise ValueError('front missing for change: ' + change)
        front = fronts[change]
        rec = records.get(key, {})
        done = rec.get('state') == 'DONE'
        totals = by_front.setdefault(front, {'tasks': 0, 'declared_done': 0, 'remaining': 0, 'timed_done': 0})
        totals['tasks'] += 1
        totals['declared_done' if done else 'remaining'] += 1
        owner = rec.get('owner')
        if isinstance(owner, str) and owner.strip():
            agent = by_agent.setdefault(owner, {'assigned_tasks': 0, 'declared_done': 0, 'timed_done': 0})
            agent['assigned_tasks'] += 1
            agent['declared_done'] += int(done)
    for key, rec in records.items():
        if key not in tasks or rec.get('state') != 'DONE':
            continue
        try:
            commit = rec.get('commit')
            if not isinstance(commit, str) or not re.fullmatch('[0-9a-f]{40}', commit):
                raise ValueError('invalid commit')
            stamp = int(git(repo, 'show', '-s', '--format=%ct', commit).strip())
        except (subprocess.CalledProcessError, ValueError):
            missing_commits.append(key)
            continue
        owner = rec.get('owner')
        front = fronts[key.split('/', 1)[0]]
        by_front[front]['timed_done'] += 1
        if isinstance(owner, str) and owner.strip():
            by_agent[owner]['timed_done'] += 1
        group = (owner if isinstance(owner, str) and owner.strip() else 'unknown', tasks[key]['phase'])
        groups[group].append((stamp, key, 'T2' in tasks[key]['levels']))
    out = []
    for (owner, phase), rows in sorted(groups.items()):
        # Distinct timestamps avoid manufacturing intervals from one batch commit.
        times = sorted({row[0] for row in rows})
        intervals = [b - a for a, b in zip(times, times[1:]) if b > a]
        pending = [k for k, t in tasks.items() if t['phase'] == phase and records.get(k, {}).get('state') != 'DONE']
        t2_times = sorted({row[0] for row in rows if row[2]})
        other_times = sorted({row[0] for row in rows if not row[2]})
        pending_t2 = sum('T2' in tasks[k]['levels'] for k in pending)
        pending_other = len(pending) - pending_t2
        projection = None
        if ((not pending_t2 or len(t2_times) >= 3) and
                (not pending_other or len(other_times) >= 3) and pending):
            # Extrapolate separately by level from observed intervals, not current agent capacity.
            seconds = 0.0
            for count, sample in ((pending_t2, t2_times), (pending_other, other_times)):
                if count:
                    seconds += count * (sample[-1] - sample[0]) / (len(sample) - 1)
            projection = {'remaining_seconds_estimate': round(seconds),
                          'basis': 'historical distinct commit intervals by level; assumes same rate'}
        out.append({'owner': owner, 'phase': phase, 'deliveries': len(rows), 'distinct_observations': len(times),
                    'intervals_seconds': intervals, 't2_distinct_observations': len(t2_times),
                    'phase_remaining': len(pending), 'projection': projection})
    return {'groups': out, 'by_front': dict(sorted(by_front.items())),
            'by_agent': dict(sorted(by_agent.items())), 'missing_commit_tasks': sorted(missing_commits),
            'note': 'Descriptive counts from declared DONE records; estimates are not validated acceptance or deadlines.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    c = sub.add_parser('candidate')
    c.add_argument('--task', required=True)
    c.add_argument('--commit', required=True)
    c.add_argument('--scope', action='append', required=True)
    c.add_argument('--result', action='append', required=True, help='path to JSON result object')
    sub.add_parser('invalidate')
    sub.add_parser('metrics')
    args = parser.parse_args()
    try:
        if args.action == 'candidate':
            result = candidate(REPO, args.task, args.commit, args.scope,
                               [progress.read(Path(p)) for p in args.result])
        else:
            tasks = progress.plan(REPO / 'openspec')
            records = progress.read(REPO / 'openspec/coverage/progress.json')
            if args.action == 'invalidate':
                result = invalidation(REPO, tasks, records)
            else:
                queue_spec = importlib.util.spec_from_file_location('agent_queue', REPO / 'scripts/agent-queue.py')
                queue = importlib.util.module_from_spec(queue_spec)
                queue_spec.loader.exec_module(queue)
                result = metrics(REPO, tasks, records, queue.FRONTS)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, OSError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        print('agent-evidence: ' + str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
