"""Offline tests for the pinned generator download."""
import datetime
import hashlib
import importlib.util
import io
from pathlib import Path
import tempfile
import unittest
from unittest import mock
import urllib.error

spec = importlib.util.spec_from_file_location('sdk_generate', Path(__file__).parents[1] / 'sdk' / 'generate.py')
generate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(generate)


def http_error(code, headers=None):
    return urllib.error.HTTPError('https://example.test', code, 'error', headers or {}, None)


class DownloadTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.jar = Path(self.tmp.name) / 'generator.jar'
        self.data = b'verified generator bytes'
        self.jar_patch = mock.patch.object(generate, 'JAR', self.jar)
        self.jar_patch.start()
        self.addCleanup(self.jar_patch.stop)
        self.hash_patch = mock.patch.object(generate, 'SHA256', hashlib.sha256(self.data).hexdigest())
        self.hash_patch.start()
        self.addCleanup(self.hash_patch.stop)
        self.sleep = mock.patch.object(generate.time, 'sleep').start()
        self.addCleanup(mock.patch.stopall)

    def test_valid_cache_is_used_and_invalid_cache_fails(self):
        self.jar.write_bytes(self.data)
        with mock.patch.object(generate.urllib.request, 'urlopen') as open_url:
            generate.ensure_jar()
            open_url.assert_not_called()
            self.jar.write_bytes(b'bad')
            with self.assertRaisesRegex(SystemExit, 'SHA-256 mismatch'):
                generate.ensure_jar()
            open_url.assert_not_called()

    def test_retry_then_success_with_bounded_retry_after(self):
        with mock.patch.object(generate.urllib.request, 'urlopen', side_effect=[http_error(429, {'Retry-After': '999'}), io.BytesIO(self.data)]) as open_url:
            generate.ensure_jar()
        self.assertEqual(self.jar.read_bytes(), self.data)
        self.sleep.assert_called_once_with(generate.MAX_DELAY)
        self.assertEqual(open_url.call_count, 2)
        self.assertEqual(list(self.jar.parent.iterdir()), [self.jar])

    def test_fallback_after_exhausted_transient_errors(self):
        errors = [http_error(503) for _ in range(generate.ATTEMPTS)]
        with mock.patch.object(generate.urllib.request, 'urlopen', side_effect=errors + [io.BytesIO(self.data)]) as open_url:
            generate.ensure_jar()
        self.assertEqual(open_url.call_args_list[-1].args[0], generate.FALLBACK_URL)
        self.assertEqual(self.jar.read_bytes(), self.data)

    def test_exhaustion_does_not_create_jar(self):
        with mock.patch.object(generate.urllib.request, 'urlopen', side_effect=[http_error(429) for _ in range(2 * generate.ATTEMPTS)]) as open_url:
            with self.assertRaises(urllib.error.HTTPError):
                generate.ensure_jar()
        self.assertEqual(open_url.call_count, 2 * generate.ATTEMPTS)
        self.assertFalse(self.jar.exists())

    def test_permanent_http_error_is_not_retried(self):
        with mock.patch.object(generate.urllib.request, 'urlopen', side_effect=http_error(404)) as open_url:
            with self.assertRaises(urllib.error.HTTPError):
                generate.ensure_jar()
        self.assertEqual(open_url.call_count, 1)
        self.sleep.assert_not_called()

    def test_wrong_content_is_never_written_or_retried(self):
        with mock.patch.object(generate.urllib.request, 'urlopen', return_value=io.BytesIO(b'html error')) as open_url:
            with self.assertRaisesRegex(SystemExit, 'SHA-256 mismatch'):
                generate.ensure_jar()
        self.assertFalse(self.jar.exists())
        self.assertEqual(open_url.call_count, 1)

    def test_atomic_replace_failure_cleans_temporary_file(self):
        with mock.patch.object(generate.urllib.request, 'urlopen', return_value=io.BytesIO(self.data)), mock.patch.object(generate.os, 'replace', side_effect=OSError('failed')):
            with self.assertRaises(OSError):
                generate.ensure_jar()
        self.assertEqual(list(self.jar.parent.iterdir()), [])

    def test_retry_after_date_invalid_and_negative(self):
        future = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=1)
        header = generate.email.utils.format_datetime(future, usegmt=True)
        self.assertEqual(generate.retry_delay(http_error(429, {'Retry-After': header}), 0), generate.MAX_DELAY)
        self.assertEqual(generate.retry_delay(http_error(429, {'Retry-After': 'invalid'}), 1), 2)
        self.assertEqual(generate.retry_delay(http_error(429, {'Retry-After': '-1'}), 0), 0)

    def test_timeout_is_transient_but_other_url_errors_are_not(self):
        self.assertTrue(generate.transient(urllib.error.URLError(TimeoutError())))
        self.assertFalse(generate.transient(urllib.error.URLError('invalid URL')))


if __name__ == '__main__':
    unittest.main()
