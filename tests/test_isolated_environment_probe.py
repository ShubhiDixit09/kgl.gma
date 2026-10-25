import hashlib
from pathlib import Path
import tempfile
import unittest

from scripts.probe_isolated_test_environments import interface_checks_passed, verify_bundle


class IsolatedEnvironmentProbeTests(unittest.TestCase):
    def test_empty_or_incomplete_import_observations_cannot_pass(self):
        row = {'group':'fastapi-missing-modules','install_returncode':0,'probe_returncode':0,
               'probe':{'is_virtual_environment':True,'outside_environment_package_paths':0,'modules':{}}}
        self.assertFalse(interface_checks_passed(row, ['dirty_equals','inline_snapshot']))
        row['probe']['modules'] = {'dirty_equals':{'imported':True}}
        self.assertFalse(interface_checks_passed(row, ['dirty_equals','inline_snapshot']))
        row['probe']['modules']['inline_snapshot'] = {'imported':True}
        self.assertTrue(interface_checks_passed(row, ['dirty_equals','inline_snapshot']))
        row['probe']['outside_environment_package_paths'] = 1
        self.assertFalse(interface_checks_passed(row, ['dirty_equals','inline_snapshot']))

    def test_fixture_discovery_and_exit_status_both_required(self):
        row = {'group':'requests-httpbin20','install_returncode':0,'probe_returncode':0,
               'fixture_returncode':1,'fixture_names_observed':['httpbin','httpbin_secure'],
               'probe':{'is_virtual_environment':True,'outside_environment_package_paths':0,
                        'modules':{'httpbin':{'imported':True}}}}
        self.assertFalse(interface_checks_passed(row, ['httpbin']))
        row['fixture_returncode'] = 0
        self.assertTrue(interface_checks_passed(row, ['httpbin']))
        row['fixture_names_observed'] = ['httpbin']
        self.assertFalse(interface_checks_passed(row, ['httpbin']))

    def test_frozen_identity_accepts_exact_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp) / 'group'; directory.mkdir()
            raw = b'known staged wheel bytes'
            (directory / 'package.whl').write_bytes(raw)
            groups = [{'group':'group','wheels':[{'filename':'package.whl',
                       'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}]}]
            verify_bundle(tmp, groups)
            # Same size is not enough: corrupted content must be rejected.
            (directory / 'package.whl').write_bytes(b'x' * len(raw))
            with self.assertRaises(ValueError):
                verify_bundle(tmp, groups)

    def test_extra_or_missing_wheels_rejected_before_installation(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp) / 'group'; directory.mkdir()
            groups = [{'group':'group','wheels':[{'filename':'package.whl',
                       'bytes':1,'sha256':hashlib.sha256(b'a').hexdigest()}]}]
            with self.assertRaises(ValueError):
                verify_bundle(tmp, groups)
            (directory / 'package.whl').write_bytes(b'a')
            (directory / 'unplanned.whl').write_bytes(b'b')
            with self.assertRaises(ValueError):
                verify_bundle(tmp, groups)


if __name__ == '__main__':
    unittest.main()
