#!/usr/bin/env python3
"""Generate from the repository snapshot, or compare a fresh generation with the checked-in tree."""
import argparse
import hashlib
import datetime
import email.utils
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[3]
SDK = Path(__file__).resolve().parent
VERSION = '7.14.0'
SHA256 = 'e03186835022ca02da4aa95e3967b6a3b6d44c2e5f7606e6d5c22466f519c757'
URL = f'https://repo.maven.apache.org/maven2/org/openapitools/openapi-generator-cli/{VERSION}/openapi-generator-cli-{VERSION}.jar'
FALLBACK_URL = URL.replace('repo.maven.apache.org/maven2/', 'repo1.maven.org/maven2/')
RETRYABLE_STATUS = {429, 500, 502, 503, 504}
ATTEMPTS = 3
MAX_DELAY = 10
JAR = Path(os.environ.get('OPENAPI_GENERATOR_JAR', f'/tmp/openapi-generator-cli-{VERSION}.jar'))
TARGETS = {
    'python': ('python', 'packageName=karval_sdk,projectName=karval-sdk,packageVersion=0.1.0,hideGenerationTimestamp=true'),
    'typescript': ('typescript-fetch', 'npmName=karval-sdk,npmVersion=0.1.0,supportsES6=true,hideGenerationTimestamp=true'),
    'dart': ('dart', 'pubName=karval_sdk,pubVersion=0.1.0,hideGenerationTimestamp=true'),
}

def retry_delay(error, attempt):
    """Bound server-requested delay, accepting both HTTP Retry-After forms."""
    value = error.headers.get('Retry-After') if isinstance(error, urllib.error.HTTPError) and error.headers else None
    if value:
        try:
            delay = int(value)
        except ValueError:
            try:
                date = email.utils.parsedate_to_datetime(value)
                if date.tzinfo is None:
                    date = date.replace(tzinfo=datetime.timezone.utc)
                delay = (date - datetime.datetime.now(datetime.timezone.utc)).total_seconds()
            except (TypeError, ValueError, OverflowError):
                delay = 2 ** attempt
        return min(MAX_DELAY, max(0, delay))
    return min(MAX_DELAY, 2 ** attempt)


def transient(error):
    if isinstance(error, urllib.error.HTTPError):
        return error.code in RETRYABLE_STATUS
    if isinstance(error, urllib.error.URLError):
        return isinstance(error.reason, (TimeoutError, ConnectionError))
    return isinstance(error, (TimeoutError, ConnectionError))


def ensure_jar():
    if JAR.exists():
        if hashlib.sha256(JAR.read_bytes()).hexdigest() != SHA256:
            raise SystemExit(f'Generator SHA-256 mismatch: {JAR}')
        return

    for url in (URL, FALLBACK_URL):
        for attempt in range(ATTEMPTS):
            try:
                with urllib.request.urlopen(url, timeout=120) as response:
                    data = response.read()
            except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
                if not transient(error):
                    raise
                if attempt + 1 < ATTEMPTS:
                    time.sleep(retry_delay(error, attempt))
                    continue
                if url == FALLBACK_URL:
                    raise
                break
            if hashlib.sha256(data).hexdigest() != SHA256:
                raise SystemExit('Generator download SHA-256 mismatch')
            # The temporary file shares the destination filesystem for atomic replacement.
            temp_name = None
            try:
                with tempfile.NamedTemporaryFile(dir=JAR.parent, prefix=f'.{JAR.name}.', delete=False) as temp:
                    temp_name = temp.name
                    temp.write(data)
                os.replace(temp_name, JAR)
            finally:
                if temp_name is not None and os.path.exists(temp_name):
                    os.unlink(temp_name)
            return

def files(root):
    return {p.relative_to(root): p.read_bytes() for p in root.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix != '.pyc'}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true', help='replace checked-in generated tree')
    args = parser.parse_args()
    ensure_jar()
    with tempfile.TemporaryDirectory(prefix='sdk-generation-') as tmp:
        out = Path(tmp)
        # Generator 7.14.0 asserts non-null for all required fields, including
        # required-but-nullable fields. Override only that upstream template line.
        with zipfile.ZipFile(JAR) as jar:
            template = jar.read('dart2/serialization/native/native_class.mustache').decode()
        old = '''          assert(json[key] != null, 'Required key "{{{classname}}}[$key]" has a null value in JSON.');'''
        new = '''          if (<String>{ {{#vars}}{{#required}}{{^isNullable}}r'{{{baseName}}}', {{/isNullable}}{{/required}}{{/vars}}}.contains(key)) {
            assert(json[key] != null, 'Required key "{{{classname}}}[$key]" has a null value in JSON.');
          }'''
        if template.count(old) != 1:
            raise SystemExit('Unexpected Dart template: nullable fix must match exactly once')
        template_dir = out / '_templates' / 'serialization' / 'native'
        template_dir.mkdir(parents=True)
        (template_dir / 'native_class.mustache').write_text(template.replace(old, new))
        for name, (generator, properties) in TARGETS.items():
            command = ['java', '-jar', str(JAR), 'generate', '-i', str(ROOT / 'examples/fastapi/openapi.json'),
                       '-g', generator, '-o', str(out / name), '--additional-properties', properties]
            if name == 'dart':
                command.extend(['-t', str(out / '_templates')])
            subprocess.run(command, check=True, stdout=subprocess.DEVNULL)
        shutil.rmtree(out / '_templates')
        # Retain only distributable sources and their package metadata.
        keep = {'python': {'karval_sdk', 'pyproject.toml', 'requirements.txt', 'setup.py', 'setup.cfg', 'README.md', 'docs'},
                'typescript': {'src', 'package.json', 'tsconfig.json', 'tsconfig.esm.json'},
                'dart': {'lib', 'pubspec.yaml', 'analysis_options.yaml'}}
        for name, allowed in keep.items():
            for child in (out / name).iterdir():
                if child.name not in allowed:
                    shutil.rmtree(child) if child.is_dir() else child.unlink()
        # Normalize generator whitespace before writing or comparing the tree.
        # All retained generator output is UTF-8 text.
        for path in out.rglob('*'):
            if path.is_file():
                content = path.read_text(encoding='utf-8')
                lines = [line.rstrip(' \t') for line in content.splitlines()]
                while lines and not lines[-1]:
                    lines.pop()
                path.write_text('\n'.join(lines) + '\n', encoding='utf-8', newline='\n')
        target = SDK / 'generated'
        if args.write:
            shutil.rmtree(target, ignore_errors=True)
            shutil.copytree(out, target)
            print('Generated SDKs updated')
        else:
            expected, actual = files(target), files(out)
            changed = sorted(str(p) for p in expected.keys() | actual.keys() if expected.get(p) != actual.get(p))
            if changed:
                raise SystemExit('SDK drift:\n' + '\n'.join(changed))
            print('No SDK drift')

if __name__ == '__main__':
    main()
