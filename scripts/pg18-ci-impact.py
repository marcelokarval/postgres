#!/usr/bin/env python3
"""Report required checks for changed paths; selection is not execution evidence."""
import json
import os
from pathlib import Path
import yaml
import subprocess
import sys

IMAGE_FILES = {'scripts/check-pg18-harness.py', 'scripts/test-pg18-harness.py',
               'Dockerfile-18', 'flake.nix', 'flake.lock', 'scripts/validate-pg18.sh',
               'scripts/check-pg18-sources.py', 'scripts/triage-pg18-failure.sh',
               'scripts/promote-pg18-safe-outs.sh', '.github/workflows/pg18-validation.yml',
               'scripts/create-pg18-cloudimg-vm.sh', 'scripts/run-pg18-persistent-nix-validate.sh',
               'scripts/pg18-runtime-status.sh', 'scripts/promote-pg18-stack.sh',
               'scripts/smoke-pg18-full-parity.sh', 'ci/extensions-diff.sh',
               'ci/postgresql-diff.sh', 'docker/postgres18.portainer.stack.yml',
               'scripts/enable-kvm-preflight.sh', 'cloud-init/pg18-runner-user-data.tpl.yaml',
               'scripts/swarm-profile.py', 'scripts/test-swarm-profile.py', 'scripts/test-swarm-load.py'}
DDL_SCRIPTS = {'scripts/test-ddl-dryrun-proof.py', 'scripts/run-ddl-pg18-proof.sh',
               'scripts/apply-ddl-package.sh', 'scripts/proof-ddl-base-lab.sh',
               'scripts/proof-prop4you-ddl-lab.sh', 'scripts/ddl-plan.py',
               'scripts/test-ddl-plan.py', 'scripts/test-domain-identity.py',
               'scripts/ddl-history.py', 'scripts/test-ddl-history.py',
               'scripts/test-domain-migration.py', 'scripts/test-domain-projections.py',
               'scripts/test-lab-lifecycle.py', 'scripts/ddl-atomic.py',
               'scripts/test-ddl-atomic.py', 'scripts/test-projections-lab.py', 'packages/karval-pglite/tenant-candidate.mjs',
               'packages/karval-pglite/jsonb-candidate.mjs',
               'packages/karval-pglite/pool-candidate.mjs', 'packages/karval-pglite/envelope-candidate.mjs',
               'scripts/ddl-lab-guard.py', 'scripts/test-ddl-lab-guard.py', 'scripts/test-atomic-pg18.py',
               'scripts/proof-prop4you-lfg-jsonschema-registry.sh',
               'scripts/proof-prop4you-lfg-projection-candidate-board.sh',
               'scripts/proof-prop4you-lfg-systemarea-autocomplete-geography.sh',
               'scripts/extract-prop4you-reiq-path-candidates.py',
               'scripts/ingest-prop4you-reiq-raws-lab.py'}
BRIDGE_SCRIPTS = {'scripts/smoke-pg18-realtime-v2.sh', 'scripts/smoke-pg18-postgrest-rls-stack.sh',
                  'scripts/proof-pg18-postgrest-web.sh', 'scripts/serve-pg18-postgrest-web-proof.py'}
CONTROL = {'scripts/check-pg18-harness.py', 'scripts/test-pg18-harness.py',
           'scripts/run-pg18-t2.py', 'scripts/test-pg18-t2.py',
           'scripts/test-pg187.py', 'scripts/agent-queue.py', 'scripts/agent-evidence.py',
           'scripts/test-agent-queue.py', 'scripts/test-agent-evidence.py',
           'scripts/pg18-ci-impact.py', 'scripts/test-pg18-ci-impact.py',
           'scripts/pg18-check-results.py', 'scripts/test-pg18-check-results.py',
           'scripts/pg18-runtime-proof.py', 'scripts/test-pg18-runtime-proof.py',
           '.github/workflows/ci.yml'}
KNOWN_CONTROL = {
    '.github/actionlint.yaml',
    '.github/actionlint.yml',
    '.github/actions/build-ami/action.yml',
    '.github/actions/check-docker-image-changes/action.yml',
    '.github/actions/nix-build-retry/action.yml',
    '.github/actions/nix-install-ephemeral/action.yml',
    '.github/actions/nix-install-self-hosted/action.yml',
    '.github/actions/shared-checkout/action.yml',
    '.github/workflows/ami-release-nix-single.yml',
    '.github/workflows/ami-release-nix.yml',
    '.github/workflows/base-image-nightly.yml',
    '.github/workflows/check-shellscripts.yml',
    '.github/workflows/ci.yml',
    '.github/workflows/cli-release.yml',
    '.github/workflows/cli-smoke-test.yml',
    '.github/workflows/docker-image-test.yml',
    '.github/workflows/dockerhub-release-matrix.yml',
    '.github/workflows/manual-docker-release.yml',
    '.github/workflows/mirror-postgrest.yml',
    '.github/workflows/mirror.yml',
    '.github/workflows/nix-build.yml',
    '.github/workflows/nix-dependency-analysis.yml',
    '.github/workflows/nix-eval.yml',
    '.github/workflows/openspec-coverage.yml',
    '.github/workflows/pg18-validation-self-hosted.yml',
    '.github/workflows/pg18-validation.yml',
    '.github/workflows/publish-migrations-prod.yml',
    '.github/workflows/publish-migrations-staging.yml',
    '.github/workflows/publish-nix-pgupgrade-bin-flake-version.yml',
    '.github/workflows/publish-nix-pgupgrade-scripts.yml',
    '.github/workflows/qemu-image-build.yml',
    '.github/workflows/test.yml',
    '.github/workflows/testinfra-ami-build.yml',
    '.github/workflows/update-flake-lock-non-critical.yml',
    '.github/workflows/update-flake-lock.yml',
    'scripts/bootstrap-pg18-runner.sh',
    'scripts/check-mermaid.mjs',
    'scripts/check-platform-docs.py',
    'scripts/check-progress.py',
    'scripts/check-spec-coverage.py',
    'scripts/check-workflows.py',
    'scripts/governance-docs.py',
    'scripts/onboarding-reservations.py',
    'scripts/platform-inventory.py',
    'scripts/test-governance-docs.py',
    'scripts/test-governance-mermaid.py',
    'scripts/test-governance-proof.py',
    'scripts/test-onboarding.py',
    'scripts/test-pg18-sources.py',
    'scripts/test-platform-docs.py',
    'scripts/test-platform-inventory.py',
    'scripts/test-progress.py',
    'scripts/test-spec-coverage.py',
    'scripts/test-workflows.py',
}
CHECKS = {
    'image': [],  # selected from the checked-out workflow below
    'ddl': ['ci.yml:check-release-version', 'DDL installation (no CI job)', 'domain regression (no PG18 CI job)'],
    'integration': ['ci.yml:check-release-version', 'openspec-coverage.yml:mock-and-lab', 'PG18 integration (no CI job)'],
    'bridge': ['bridge PG18 integration (no CI job)'],
    'docs': ['ci.yml:check-release-version', 'openspec-coverage.yml:traceability'],
    'control': ['ci.yml:check-release-version', 'openspec-coverage.yml:traceability'],
}

WORKFLOW = Path(__file__).resolve().parent.parent / '.github/workflows/pg18-validation.yml'
SPLIT_PHASES = {
    'pg18-build': {'full', 'slim'},
    'pg18-checks': {'checks-extensions', 'checks-pgmq', 'checks-postgis', 'checks-packages'},
}


def image_checks(workflow=None):
    """Select only known job layouts; reject unknown or incomplete matrices."""
    text = (WORKFLOW if workflow is None else Path(workflow)).read_text(encoding='utf-8')
    try:
        document = yaml.load(text, Loader=yaml.BaseLoader)
    except yaml.YAMLError as exc:
        raise ValueError('invalid PG18 workflow YAML') from exc
    if not isinstance(document, dict) or not isinstance(document.get('jobs'), dict):
        raise ValueError('PG18 workflow has no jobs mapping')
    jobs = document['jobs']
    if not all(isinstance(job, dict) for job in jobs.values()):
        raise ValueError('invalid PG18 workflow job')

    old = {'pg18-build-and-checks', 'pg18-docker-runtime'}
    split = {'pg18-sources', 'pg18-build', 'pg18-checks', 'pg18-docker-runtime'}
    if set(jobs) == old:
        if any(not isinstance(job.get('strategy', {}), dict) or 'matrix' in job.get('strategy', {})
               for job in jobs.values()):
            raise ValueError('unexpected matrix in combined workflow')
        return [f'pg18-validation.yml:{job}' for job in sorted(old)]
    if set(jobs) != split:
        raise ValueError('unknown PG18 workflow jobs; review impact mapping')
    for job in ('pg18-sources', 'pg18-docker-runtime'):
        strategy = jobs[job].get('strategy', {})
        if not isinstance(strategy, dict) or 'matrix' in strategy:
            raise ValueError(f'unexpected strategy for {job}')
    required = ['pg18-validation.yml:pg18-sources', 'pg18-validation.yml:pg18-docker-runtime']
    for job, expected in SPLIT_PHASES.items():
        strategy = jobs[job].get('strategy')
        matrix = strategy.get('matrix') if isinstance(strategy, dict) else None
        if not isinstance(matrix, dict) or set(matrix) != {'phase'}:
            raise ValueError(f'missing or unsupported matrix for {job}')
        values = matrix['phase']
        if (not isinstance(values, list) or any(not isinstance(v, str) for v in values)
                or len(values) != len(expected) or set(values) != expected):
            raise ValueError(f'unknown or incomplete matrix for {job}')
        required.extend(f'pg18-validation.yml:{job}[{value}]' for value in sorted(values))
    return required

def ddl_checks(workflow=None):
    """Require both known DDL proof variants; unknown matrix shapes block selection."""
    path = (Path(__file__).resolve().parent.parent / '.github/workflows/openspec-coverage.yml'
            if workflow is None else Path(workflow))
    try:
        document = yaml.load(path.read_text(encoding='utf-8'), Loader=yaml.BaseLoader)
        matrix = document['jobs']['ddl-pg18-proof']['strategy']['matrix']
        if not isinstance(matrix, dict) or set(matrix) != {'variant'}:
            raise ValueError('unsupported DDL proof matrix')
        variants = matrix['variant']
        if not isinstance(variants, list) or len(variants) != 2 or set(variants) != {'vanilla', 'geo'}:
            raise ValueError('unknown or incomplete DDL proof matrix')
    except (yaml.YAMLError, KeyError, TypeError) as exc:
        raise ValueError('invalid DDL proof workflow') from exc
    return [f'openspec-coverage.yml:ddl-pg18-proof[{variant}]' for variant in sorted(variants)]

def classify(path):
    areas = set()
    if path in IMAGE_FILES or path.startswith('nix/') or path.startswith(('.github/actions/nix-install-ephemeral/', 'docker/pg18-self-hosted-runner/')):
        areas.add('image')
    if path.startswith(('database/ddl/', 'database/tests/domain17/', 'database/tests/atomic17/', 'database/candidates/domain/', 'database/candidates/tenant/', 'database/candidates/jsonb/', 'database/candidates/projections/', 'docker/pg18-postgrest-rls/init/')) or path in DDL_SCRIPTS:
        areas.add('ddl')
    if path.startswith(('examples/fastapi/', 'packages/karval-pglite/', 'database/candidates/domain/', 'database/candidates/tenant/', 'database/candidates/jsonb/', 'database/candidates/projections/', 'workers/', 'docker/pg18-postgrest-rls/', 'tests/pg_upgrade/')) or path in {'scripts/test-projections-lab.py', 'docker/postgres18.portainer.stack.yml', 'scripts/smoke-pg18-full-parity.sh', 'scripts/proof-prop4you-ddl-lab.sh', 'scripts/proof-ddl-base-lab.sh', 'scripts/proof-prop4you-lfg-jsonschema-registry.sh', 'scripts/proof-prop4you-lfg-projection-candidate-board.sh', 'scripts/proof-prop4you-lfg-systemarea-autocomplete-geography.sh'}:
        areas.add('integration')
    if path in BRIDGE_SCRIPTS or path.startswith('docker/pg18-postgrest-rls/'):
        areas.add('bridge')
    if path.startswith(('docs/', 'nix/docs/')) or path in {'README.md', 'llms.txt', 'llms-full.txt', 'AGENTS.md', 'qemu_artifact.md'}:
        areas.add('docs')
    if path in CONTROL or path in KNOWN_CONTROL or path.startswith(('openspec/changes/', 'openspec/coverage/', 'openspec/evidence/')) or path == 'openspec/README.md':
        areas.add('control')
    return areas

def report(paths, sha, base):
    mapping = {p: sorted(classify(p)) for p in sorted(set(paths))}
    areas = sorted({area for values in mapping.values() for area in values})
    required = {check for area in areas for check in CHECKS[area]}
    if 'ddl' in areas:
        required.update(ddl_checks())
    if 'image' in areas:
        required.update(image_checks())
    return {'sha': sha, 'base': base, 'paths': mapping, 'areas': areas,
            'required': sorted(required),
            'unclassified': [p for p, values in mapping.items() if not values],
            'status': 'selection only; execution and omissions require independent evidence'}

def git(*args):
    return subprocess.check_output(['git', *args])

def main():
    try:
        sha = git('rev-parse', 'HEAD').decode().strip()
        event_name = os.environ['GITHUB_EVENT_NAME']
        with open(os.environ['GITHUB_EVENT_PATH'], encoding='utf-8') as event_file:
            event = json.load(event_file)
        if event_name == 'pull_request':
            base = event['pull_request']['base']['sha']
        elif event_name == 'merge_group':
            base = event['merge_group']['base_sha']
        elif event_name == 'push':
            base = event['before']
        elif event_name == 'workflow_dispatch':
            # A manual run has no change set; explicitly request all categories.
            result = report([], sha, None)
            result.update(areas=sorted(CHECKS), required=sorted({v for checks in CHECKS.values() for v in checks} | set(image_checks()) | set(ddl_checks())),
                          status='manual run: all categories selected; execution not verified')
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
        else:
            raise ValueError('unsupported event')
        if not isinstance(base, str) or len(base) != 40 or any(c not in '0123456789abcdef' for c in base) or base == '0' * 40:
            raise ValueError('missing or invalid base SHA; cannot establish impact')
        data = git('diff', '--name-only', '-z', '--no-renames', base, sha, '--')
        paths = [os.fsdecode(p) for p in data.split(b'\0') if p]
        result = report(paths, sha, base)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1 if result['unclassified'] else 0
    except (KeyError, OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f'impact BLOCKED: {exc}', file=sys.stderr)
        return 2

if __name__ == '__main__':
    sys.exit(main())
